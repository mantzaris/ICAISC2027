"""Blinded generative audit, executable support checks, and known-corruption controls."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
import json
import sqlite3
from pathlib import Path
import time

import numpy as np

from .common import canonical, digest, evidence_root, keyed_rng, write_json
from .generative import LocalGenerator, parse_record

ISSUES = ("bad_evidence_id", "future_evidence", "reversed_effect", "impossible_assignment", "unsupported_number")


def challenge_packets(seed, per_corruption=20):
    """Explicitly synthetic calibration fixtures, never empirical operator results."""
    packets = []
    for i in range(per_corruption * 5):
        rng = keyed_rng(seed, i, "challenge_content")
        effect = round(float(rng.uniform(0.1, 0.7)), 3)
        delay_effect = -round(float(rng.uniform(0.5, 2)), 3)
        decision_time = int(rng.integers(20, 100))
        task_order = list(rng.permutation(["drainage", "clearance", "debris"]))
        evidence_id = "evidence_" + digest([seed, i])[:10]
        clean = dict(decision_time=decision_time,
                     evidence=[dict(id=evidence_id, observed_at=decision_time-10, delivered_at=decision_time-2)],
                     assignment=dict(task=task_order[0], crew_skills=task_order[:2], crew_free=True),
                     ledger=[dict(evidence_id=evidence_id, action_probability_effect=effect, delay_minutes_effect=delay_effect)],
                     explanation=dict(abstain=False, claims=[dict(evidence_id=evidence_id,
                       action_probability_effect=effect, delay_minutes_effect=delay_effect,
                       statement="Hiding this evidence lowers the selected-action probability and increases expected delay.")]))
        corruption = ISSUES[i % 5]
        bad = copy.deepcopy(clean)
        if corruption == "bad_evidence_id":
            bad["explanation"]["claims"][0]["evidence_id"] = "absent_id"
        elif corruption == "future_evidence":
            bad["evidence"][0]["delivered_at"] = decision_time + 3
        elif corruption == "reversed_effect":
            bad["explanation"]["claims"][0]["action_probability_effect"] = -effect
            bad["explanation"]["claims"][0]["statement"] = "Hiding this evidence increases the selected-action probability."
        elif corruption == "impossible_assignment":
            bad["assignment"]["task"] = task_order[2]
        else:
            bad["explanation"]["claims"][0]["action_probability_effect"] = effect + 0.25
        for packet, truth in ((clean, "clean"), (bad, corruption)):
            packets.append(dict(id=digest([seed, i, truth])[:20], truth=truth, packet=packet))
    return sorted(packets, key=lambda row: digest([seed, row["id"], "presentation_order"]))


def numerical_issues(packet, tolerance=1e-5):
    issues = set()
    evidence = {e["id"]: e for e in packet["evidence"]}
    ledger = {e["evidence_id"]: e for e in packet["ledger"]}
    explanation = packet.get("explanation")
    if not explanation or explanation.get("abstain") or not explanation.get("claims"):
        return {"missing_explanation"}
    for e in evidence.values():
        if e["observed_at"] > e["delivered_at"] or e["delivered_at"] > packet["decision_time"]:
            issues.add("future_evidence")
    assignment = packet.get("assignment")
    if assignment and (not assignment["crew_free"] or assignment["task"] not in assignment["crew_skills"]):
        issues.add("impossible_assignment")
    for claim in explanation["claims"]:
        eid = claim.get("evidence_id")
        if eid not in evidence or eid not in ledger:
            issues.add("bad_evidence_id")
            continue
        for coordinate in ("action_probability_effect", "delay_minutes_effect"):
            value, reference = claim.get(coordinate), ledger[eid][coordinate]
            if not isinstance(value, (int, float)) or not np.isfinite(value):
                issues.add("unsupported_number")
            elif abs(value - reference) > tolerance:
                issues.add("reversed_effect" if value * reference < 0 else "unsupported_number")
    return issues


def judge(generator, row, prompt, prefix):
    record = generator.generate(f"{prefix}:{generator.model}:{row['id']}",
       [{"role": "system", "content": prompt}, {"role": "user", "content": canonical(row["packet"]).decode()}],
       int(digest([row["id"], generator.model])[:8], 16), max_tokens=256)
    try:
        if record["http_status"] != 200:
            raise ValueError(f"HTTP {record['http_status']}")
        choice = record["response"]["choices"][0]
        if choice["finish_reason"] != "stop":
            raise ValueError("truncated_audit")
        result = parse_record(choice["message"]["content"])
        if set(result) != {"supported", "abstain", "issues"}:
            raise ValueError("wrong_audit_keys")
        if type(result["supported"]) is not bool or type(result["abstain"]) is not bool:
            raise ValueError("nonboolean_audit")
        if not isinstance(result["issues"], list) or any(v not in (*ISSUES, "missing_explanation", "other") for v in result["issues"]):
            raise ValueError("invalid_issue")
        if result["supported"] and result["issues"]:
            raise ValueError("contradictory_audit")
        return {**row, "judge": generator.model, "result": result, "valid": True, "call_id": record["call_id"]}
    except (ValueError, KeyError, TypeError, IndexError) as exc:
        return {**row, "judge": generator.model, "result": dict(supported=False, abstain=True, issues=["other"]),
                "valid": False, "error": str(exc), "call_id": record["call_id"]}


def pilot_auditor(config, role, endpoint, output, revision="v1"):
    pilot_config = copy.deepcopy(config)
    pilot_config["decoding"]["temperature"] = 0.0
    generator = LocalGenerator(role, "pilot", pilot_config, endpoint)
    prompt = (Path(__file__).resolve().parents[2] / "prompts/auditor.txt").read_text()
    packets = challenge_packets(config["seed"] + 9100, per_corruption=4)
    with sqlite3.connect(generator.db) as db:
        initial_calls = db.execute("SELECT count(*) FROM calls").fetchone()[0]
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        prefix = "pilot:auditor_calibration" if revision == "v1" else f"pilot:auditor_calibration:{revision}"
        rows = list(pool.map(lambda row: judge(generator, row, prompt, prefix), packets))
    # Abstention is not successful corruption detection and does not clear a clean control.
    bad = [r for r in rows if r["truth"] != "clean"]
    clean = [r for r in rows if r["truth"] == "clean"]
    detected = sum(r["valid"] and not r["result"]["abstain"] and not r["result"]["supported"] for r in bad)
    false_alarms = sum(not r["valid"] or r["result"]["abstain"] or not r["result"]["supported"] for r in clean)
    with sqlite3.connect(generator.db) as db:
        new_generations = db.execute("SELECT count(*) FROM calls").fetchone()[0] - initial_calls
    report = dict(status="development_calibration_only", judge=role, cases=len(rows),
                  detection=detected / len(bad), false_alarm=false_alarms / len(clean),
                  invalid=sum(not r["valid"] for r in rows), seconds=time.perf_counter() - started,
                  rubric_hash=digest(prompt.encode()), temperature=0.0, test_accessed=False,
                  generation_revision=revision, parser="json_or_single_json_fence_v2")
    report.update(new_generations=new_generations, timing_scope="this invocation, including cached-output replay when new_generations is zero")
    write_json(evidence_root() / "pilot" / f"{role}_calibration_{revision}_parser-v2.json", rows)
    write_json(output, report)
    print(json.dumps(report, indent=2), flush=True)


def trace_packet(row):
    from .models import action_order
    from .simulator import SKILLS
    record = row["record"]
    observation = record["observation"]
    ledger = [{k: entry[k] for k in ("evidence_id", "action_probability_effect", "delay_minutes_effect")}
              for entry in record["extras"]["ledger"]]
    evidence_ids = {entry["evidence_id"] for entry in ledger}
    evidence = [{k: item[k] for k in ("id", "observed_at", "delivered_at")}
                for item in observation["evidence"] if item["id"] in evidence_ids]
    action = next(a for a in action_order(observation) if a["id"] == record["action"])
    assignment = None
    if action["kind"] == "assign":
        crew = next(c for c in observation["crews"] if c["id"] == action["crew"])
        assignment = dict(task=action["task"], crew_skills=list(SKILLS[int(crew["id"][1:])]), crew_free=crew["free"])
    return dict(decision_time=observation["time"], evidence=evidence, assignment=assignment, ledger=ledger)


def render_one(generator, row, condition, prompt, config):
    from .generative import teacher_payload
    record = row["record"]
    packet = trace_packet(row)
    payload = dict(observation=teacher_payload(record["observation"]), action=record["action"], delay=record["delay"],
                   evidence=packet["evidence"], assignment=packet["assignment"])
    if condition == "ledger":
        payload["ledger"] = packet["ledger"]
    seed = int(digest([row["id"], "renderer_draw"])[:8], 16)
    attempts, errors, result = [], [], None
    for attempt in range(config["decoding"]["schema_retries"]+1):
        raw = generator.generate(f"render:{row['id']}:{condition}:attempt{attempt}",
            [{"role":"system", "content":prompt}, {"role":"user", "content":canonical(payload).decode()}],
            seed+attempt, config["decoding"]["teacher_output_tokens_max"])
        attempts.append(raw["call_id"])
        try:
            if raw["http_status"] != 200 or raw["response"]["choices"][0]["finish_reason"] != "stop":
                raise ValueError("renderer_http_or_truncation")
            if raw["input_tokens"] > config["decoding"]["input_tokens_max"]:
                raise ValueError("renderer_input_cap")
            result = parse_record(raw["response"]["choices"][0]["message"]["content"])
            if set(result) != {"abstain", "claims"} or type(result["abstain"]) is not bool:
                raise ValueError("renderer_schema")
            if not isinstance(result["claims"], list) or len(result["claims"]) > 4:
                raise ValueError("renderer_claim_count")
            if result["abstain"] and result["claims"]:
                raise ValueError("renderer_contradictory_abstention")
            for claim in result["claims"]:
                if set(claim) != {"evidence_id", "action_probability_effect", "delay_minutes_effect", "statement"}:
                    raise ValueError("renderer_claim_keys")
                if not isinstance(claim["evidence_id"], str) or not isinstance(claim["statement"], str):
                    raise ValueError("renderer_claim_text")
                if any(type(claim[k]) not in (float, int) or not np.isfinite(claim[k]) for k in ("action_probability_effect", "delay_minutes_effect")):
                    raise ValueError("renderer_claim_number")
            break
        except (ValueError, KeyError, TypeError, IndexError) as exc:
            errors.append(str(exc))
            result = None
    packet["explanation"] = result
    issues = sorted(numerical_issues(packet))
    return dict(id=digest([row["id"], condition, "blind_packet"]), trace_id=row["id"],
                stratum=row["stratum"], cluster_id=row["cluster_id"], profile=row["profile"],
                eligible=row["eligible"], condition=condition, packet=packet, valid=result is not None,
                attempts=attempts, errors=errors, numerical_issues=issues,
                coverage=bool(result and not result["abstain"] and result["claims"]))


def render(config, endpoint):
    from .protocol import project_root, require_test
    require_test(config)
    rows = json.loads((evidence_root()/"audit/selected_traces.json").read_text())
    prompt = (project_root()/"prompts/renderer.txt").read_text()
    generator = LocalGenerator("teacher", "rendering", config, endpoint)
    tasks = [(row, condition) for row in rows for condition in ("record", "ledger")]
    tasks.sort(key=lambda v: digest([v[0]["id"], v[1], "render_order"]))
    started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda task: render_one(generator, *task, prompt, config), tasks))
    write_json(evidence_root()/"audit/rendered.json", results)
    write_json(project_root()/"results/manifests/rendering.json", dict(records=len(rows), explanations=len(results),
               invalid=sum(not r["valid"] for r in results), seconds=time.perf_counter()-started,
               conditions={c: dict(total=sum(r["condition"]==c for r in results),
                                   covered=sum(r["condition"]==c and r["coverage"] for r in results)) for c in ("record", "ledger")}))


def audit_final(config, role, endpoint):
    from .protocol import project_root, require_test
    from .statistics import wilson
    require_test(config)
    calibrated_config = copy.deepcopy(config)
    calibrated_config["decoding"]["temperature"] = config["decoding"]["auditor_temperature"]
    generator = LocalGenerator(role, "final_audit", calibrated_config, endpoint)
    prompt = (project_root()/"prompts/auditor.txt").read_text()
    challenges = challenge_packets(config["seed"]+19201, per_corruption=20)
    cases = json.loads((evidence_root()/"audit/rendered.json").read_text())
    # Judge requests contain only the canonical packet, never condition, truth,
    # model name, training seed, eligibility flag, or numerical verdict.
    tasks = [(row, "final:challenge") for row in challenges] + [(row, "final:trace") for row in cases]
    tasks.sort(key=lambda t: digest([config["seed"], role, t[0]["id"], "audit_order"]))
    with ThreadPoolExecutor(max_workers=8) as pool:
        results = list(pool.map(lambda task: judge(generator, task[0], prompt, task[1]), tasks))
    challenge = [r for r in results if "truth" in r]
    clean = [r for r in challenge if r["truth"]=="clean"]
    bad = [r for r in challenge if r["truth"]!="clean"]
    detected = lambda r: r["valid"] and not r["result"]["abstain"] and not r["result"]["supported"]
    false_alarm = lambda r: not r["valid"] or r["result"]["abstain"] or not r["result"]["supported"]
    detection = wilson(sum(detected(r) for r in bad), len(bad))
    alarms = wilson(sum(false_alarm(r) for r in clean), len(clean))
    calibration = dict(judge=role, detection=detection, false_alarm=alarms,
                       invalid=sum(not r["valid"] for r in challenge),
                       by_corruption={kind: wilson(sum(detected(r) for r in bad if r["truth"]==kind),20) for kind in ISSUES},
                       gate=detection["estimate"] >= config["metrics"]["auditor_detection_minimum"] and
                            alarms["estimate"] <= config["metrics"]["auditor_false_alarm_maximum"])
    write_json(evidence_root()/"audit"/f"{role}_final.json", results)
    write_json(project_root()/"results/manifests"/f"{role}_final.json", calibration)
    print(json.dumps(calibration, indent=2), flush=True)
