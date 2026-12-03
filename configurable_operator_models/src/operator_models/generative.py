"""Local-Pod generative sampling with durable raw records and transactional call budgets."""
from __future__ import annotations

import json
import re
from pathlib import Path
import sqlite3
import time

import requests

from .common import canonical, digest, evidence_root, now, write_json
from .models import action_order


def parse_record(text):
    """Accept a JSON object or one complete JSON fence, never arbitrary prose.

    Registered during development after Gemma returned valid objects wrapped
    in Markdown. Raw model bytes are always retained without modification.
    """
    value = text.strip()
    match = re.fullmatch(r"```(?:json)?\s*\n([\s\S]*?)\n```", value)
    if match:
        value = match.group(1)
    parsed = json.loads(value)
    if not isinstance(parsed, dict):
        raise ValueError("record_must_be_object")
    return parsed


def teacher_payload(observation):
    """Bounded named facts; the student encoder uses these same measurements."""
    req = {r["id"]: r for r in observation["requests"]}
    crews = {c["id"]: c for c in observation["crews"]}
    rows = []
    for a in observation["candidates"]:  # Preserve independently randomized display order.
        row = {"id": a["id"], "kind": a["kind"]}
        if a["kind"] == "assign":
            r, c = req[a["request_id"]], crews[a["crew"]]
            row.update(task=r["task"], age=round(r["age"], 3), urgency=None if r["urgency"] is None else round(r["urgency"], 3),
                       region=r["region"], crew=a["crew"], same_region=c["region"] == r["region"],
                       crew_report_age=round(observation["time"] - c["time"], 3),
                       verified_age=None if r["verified_at"] is None else round(observation["time"] - r["verified_at"], 3),
                       stage=a["stage"])
        rows.append(row)
    p = {k: v for k, v in observation["profile"].items() if k != "profile_id"}
    return dict(time=observation["time"], profile=p, workload=round(observation["workload"], 3),
                queue_count=len(req), free_crew_reports=sum(c["free"] for c in crews.values()),
                tree_count=sum(r["family"] == "tree" for r in req.values()),
                drainage_count=sum(r["family"] == "drainage" for r in req.values()),
                missing_urgency_count=sum(r["urgency"] is None for r in req.values()),
                total_request_age=round(sum(r["age"] for r in req.values()), 3),
                candidates=rows, history=observation["history"][-4:])


class LocalGenerator:
    def __init__(self, model, stage, config, endpoint="http://127.0.0.1:8000/v1"):
        self.model, self.stage, self.config, self.endpoint = model, stage, config, endpoint
        self.root = evidence_root() / "generations"
        self.root.mkdir(exist_ok=True)
        self.db = self.root / "calls.sqlite"
        with sqlite3.connect(self.db, timeout=60) as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.execute("CREATE TABLE IF NOT EXISTS calls (id TEXT PRIMARY KEY, stage TEXT, input_hash TEXT, status TEXT, started TEXT, finished TEXT, input_tokens INTEGER, output_tokens INTEGER, seconds REAL)")
        self.prompt = (Path(__file__).resolve().parents[2] / "prompts/teacher.txt").read_text()

    def _reserve(self, call_id, body):
        h = digest(body)
        with sqlite3.connect(self.db, timeout=60) as db:
            db.execute("BEGIN IMMEDIATE")
            existing = db.execute("SELECT input_hash,status FROM calls WHERE id=?", (call_id,)).fetchone()
            if existing:
                if existing[0] != h:
                    raise RuntimeError("Call ID input changed; cannot silently revise scientific records")
                if existing[1] == "complete":
                    return False
                raise RuntimeError("Unfinished/failed reserved call needs explicit infrastructure-recovery record")
            total = db.execute("SELECT count(*) FROM calls").fetchone()[0]
            stage_count = db.execute("SELECT count(*) FROM calls WHERE stage=?", (self.stage,)).fetchone()[0]
            if total >= self.config["resources"]["total_calls_max"]:
                raise RuntimeError("Global generative call ceiling reached")
            if self.stage == "pilot" and stage_count >= self.config["resources"]["pilot_calls_max"]:
                raise RuntimeError("Pilot call ceiling reached")
            db.execute("INSERT INTO calls (id,stage,input_hash,status,started) VALUES (?,?,?,?,?)",
                       (call_id, self.stage, h, "reserved", now()))
        return True

    def generate(self, call_id, messages, seed, max_tokens=192):
        body = dict(model=self.model, messages=messages, seed=int(seed) % (2**31 - 1),
                    max_tokens=max_tokens, temperature=self.config["decoding"]["temperature"],
                    top_p=self.config["decoding"]["top_p"])
        # Ministral's native tokenizer rejects template overrides; it is an
        # instruct model without a thinking-mode toggle. Keep the payload native.
        if self.model != "auditor_2":
            body["chat_template_kwargs"] = {"enable_thinking": False}
        path = self.root / self.stage / (digest(call_id) + ".json")
        if not self._reserve(call_id, body):
            return json.loads(path.read_text())
        started = time.perf_counter()
        try:
            response = requests.post(self.endpoint + "/chat/completions", json=body, timeout=180)
            seconds = time.perf_counter() - started
            record = dict(call_id=call_id, input_hash=digest(body), request=body, http_status=response.status_code,
                          raw=response.text, seconds=seconds, timestamp=now())
            if response.ok:
                result = response.json()
                record.update(response=result, input_tokens=result.get("usage", {}).get("prompt_tokens", 0),
                              output_tokens=result.get("usage", {}).get("completion_tokens", 0))
            write_json(path, record)
            with sqlite3.connect(self.db, timeout=60) as db:
                db.execute("UPDATE calls SET status=?,finished=?,input_tokens=?,output_tokens=?,seconds=? WHERE id=?",
                           ("complete", now(), record.get("input_tokens", 0), record.get("output_tokens", 0), seconds, call_id))
            return record
        except Exception as exc:
            write_json(path, dict(call_id=call_id, request=body, error=repr(exc), timestamp=now()))
            with sqlite3.connect(self.db, timeout=60) as db:
                db.execute("UPDATE calls SET status='infrastructure_failed',finished=? WHERE id=?", (now(), call_id))
            raise

    def decision(self, observation, call_id, seed):
        messages = [{"role": "system", "content": self.prompt},
                    {"role": "user", "content": canonical(teacher_payload(observation)).decode()}]
        failures = []
        records = []
        for attempt in range(self.config["decoding"]["schema_retries"] + 1):
            record = self.generate(f"{call_id}:attempt{attempt}", messages, seed + attempt,
                                   self.config["decoding"]["teacher_output_tokens_max"])
            records.append(record["call_id"])
            try:
                if record["http_status"] != 200:
                    raise ValueError(f"http_status:{record['http_status']}")
                if record["input_tokens"] > self.config["decoding"]["input_tokens_max"]:
                    raise ValueError("input_cap_exceeded")
                choice = record["response"]["choices"][0]
                if choice["finish_reason"] != "stop":
                    raise ValueError("generation_did_not_finish")
                raw = choice["message"]["content"]
                obj = parse_record(raw)
                if set(obj) != {"action_id", "delay"}:
                    raise ValueError("wrong_keys")
                if obj["action_id"] not in {a["id"] for a in observation["candidates"]}:
                    raise ValueError("unoffered_action")
                if type(obj["delay"]) is not int or obj["delay"] not in (1, 2, 4, 8):
                    raise ValueError("invalid_delay")
                return obj["action_id"], obj["delay"], dict(valid=True, calls=records, failures=failures)
            except (KeyError, TypeError, ValueError, IndexError) as exc:
                failures.append(str(exc))
                if record["http_status"] != 200:
                    # Infrastructure failures are not disguised as schema retries.
                    raise RuntimeError(f"Inference HTTP failure retained at {record['call_id']}: {record['raw'][:300]}") from exc
                messages = messages[:2] + [{"role": "user", "content": "Schema-only retry: return exactly action_id and integer delay as JSON. Choose an offered action; do not include prose."}]
        return "wait", 4, dict(valid=False, calls=records, failures=failures, fallback="invalid_generation_wait")
