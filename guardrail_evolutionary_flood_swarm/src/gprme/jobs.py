"""Append-only attempt records and atomic results for resumable experiments.

The directory is a persistent evidence location, not a Git artifact directory.
fcntl locks protect local concurrent workers; a shared filesystem must support
POSIX advisory locks. Infrastructure failures are explicit, never inferred from
an expired wall-clock lease or a poor policy outcome.
"""
from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, asdict
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import time
import uuid

from .search import canonical_hash
from .protocol import require_frozen


@dataclass(frozen=True)
class JobSpec:
    method: str
    suite: str
    block: str
    realization: int
    policy_seed: int
    generation_seed: int
    engine: str
    timing_mode: str
    genome_hash: str
    protocol_hash: str
    model_revision: str
    tokenizer_revision: str
    source_commit: str

    @property
    def key(self):
        return canonical_hash(asdict(self))


def _bytes(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False) + "\n").encode()


def _sync_dir(path):
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _atomic(path, value):
    temporary = path.with_name(path.name + ".tmp-" + uuid.uuid4().hex)
    with temporary.open("xb") as stream:
        stream.write(_bytes(value))
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, path)
    _sync_dir(path.parent)


class JobStore:
    def __init__(self, root):
        self.root = Path(root)
        self.root.mkdir(parents=True, exist_ok=True)

    @contextmanager
    def _locked(self, key):
        directory = self.root / key
        directory.mkdir(exist_ok=True)
        with (directory / "lock").open("a+b") as lock:
            fcntl.flock(lock.fileno(), fcntl.LOCK_EX)
            try:
                yield directory
            finally:
                fcntl.flock(lock.fileno(), fcntl.LOCK_UN)

    def _events(self, directory):
        path = directory / "attempts.jsonl"
        if not path.exists():
            return []
        # A damaged/truncated journal fails closed; never silently drop a line.
        return [json.loads(line) for line in path.read_text().splitlines()]

    def _append(self, directory, event):
        event = dict(event, wall_time_ns=time.time_ns())
        with (directory / "attempts.jsonl").open("ab") as stream:
            stream.write(_bytes(event))
            stream.flush()
            os.fsync(stream.fileno())
        _sync_dir(directory)

    def begin(self, spec, *, protocol=None, retry_infrastructure=False):
        """Claim once; return None for a verified completed job.

        Only PILOT/TRAIN/DEVELOPMENT_TUNING/VALIDATION/FIXTURE suites bypass confirmatory freeze.
        Explicit infra-failure status is required before any retry.
        """
        if spec.suite.startswith("COMPACT_"):
            from .compact_scope import require_job_freeze
            require_job_freeze(protocol,spec)
        elif spec.suite not in {"PILOT", "TRAIN", "DEVELOPMENT_TUNING", "VALIDATION", "FIXTURE"}:
            if protocol is None or require_frozen(protocol) != spec.protocol_hash:
                raise ValueError("confirmatory job must bind the frozen protocol")
        with self._locked(spec.key) as directory:
            spec_path = directory / "spec.json"
            if spec_path.exists():
                if json.loads(spec_path.read_text()) != asdict(spec):
                    raise ValueError("immutable job spec mismatch")
            else:
                _atomic(spec_path, asdict(spec))
            if (directory / "complete.json").exists():
                self._read_result(directory)
                return None
            # Recover a result persisted immediately before a process crash.
            if (directory / "result.json").exists():
                result = json.loads((directory / "result.json").read_text())
                if result["job_key"] != spec.key:
                    raise ValueError("orphan result belongs to another job")
                self._mark_complete(directory, result)
                return None
            events = self._events(directory)
            if events:
                previous = events[-1]
                if previous["event"] != "infrastructure_failure":
                    raise RuntimeError("job already claimed or unresolved; inspect worker before resuming")
                if not retry_infrastructure:
                    raise RuntimeError("explicit registered infrastructure retry required")
            attempt = uuid.uuid4().hex
            self._append(directory, {"event": "started", "attempt": attempt, "job_key": spec.key})
            return attempt

    def _active(self, directory, attempt):
        events = self._events(directory)
        if not events or events[-1]["event"] != "started" or events[-1]["attempt"] != attempt:
            raise RuntimeError("attempt does not own active claim")

    def finish(self, spec, attempt, metrics, costs, *, policy_failure=None):
        """Policy failure is a completed measured outcome, never a retry reason."""
        self._validate_costs(costs)
        with self._locked(spec.key) as directory:
            self._active(directory, attempt)
            result = {"job_key": spec.key, "attempt": attempt, "metrics": metrics,
                      "costs": costs, "policy_failure": policy_failure,
                      "outcome": "policy_failure" if policy_failure else "completed"}
            _atomic(directory / "result.json", result)
            self._append(directory, {"event": "completed", "attempt": attempt,
                                     "policy_failure": policy_failure, "costs": costs})
            self._mark_complete(directory, result)

    def _mark_complete(self, directory, result):
        sha = hashlib.sha256((directory / "result.json").read_bytes()).hexdigest()
        _atomic(directory / "complete.json", {"job_key": result["job_key"], "result_sha256": sha})

    def infrastructure_failure(self, spec, attempt, reason, costs):
        if not reason:
            raise ValueError("infrastructure failure requires a retained explanation")
        self._validate_costs(costs)
        with self._locked(spec.key) as directory:
            self._active(directory, attempt)
            if (directory / "result.json").exists():
                raise RuntimeError("result already persisted; recover rather than retry")
            self._append(directory, {"event": "infrastructure_failure", "attempt": attempt,
                                     "reason": reason, "costs": costs})

    def execution_failure(self, spec, attempt, reason, costs, *, classification):
        """Retain nonretryable correctness/implementation failure and its costs.

        This is neither a numeric policy result nor infrastructure retry access.
        A new scientific attempt requires a new prospective job/source identity.
        """
        if classification not in {"correctness_failed", "execution_failed"} or not reason:
            raise ValueError("explicit nonretryable execution classification required")
        self._validate_costs(costs)
        with self._locked(spec.key) as directory:
            self._active(directory, attempt)
            if (directory / "result.json").exists():
                raise RuntimeError("result already persisted; recover rather than fail")
            self._append(directory, {"event": "execution_failure", "attempt": attempt,
                                     "classification": classification, "reason": reason, "costs": costs})

    @staticmethod
    def _validate_costs(costs):
        required = {"gpu_seconds", "requests", "input_tokens", "output_tokens"}
        if not required <= set(costs):
            raise ValueError("all compute counters required, including zeros")
        if any(not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in costs.values()):
            raise ValueError("nonnegative finite costs required")

    def _read_result(self, directory):
        marker = json.loads((directory / "complete.json").read_text())
        raw = (directory / "result.json").read_bytes()
        if hashlib.sha256(raw).hexdigest() != marker["result_sha256"]:
            raise ValueError("result checksum mismatch")
        result = json.loads(raw)
        if result["job_key"] != marker["job_key"]:
            raise ValueError("result key mismatch")
        return result

    def result(self, spec):
        with self._locked(spec.key) as directory:
            return self._read_result(directory)

    def cost_totals(self, spec):
        """Sum each charged attempt once, including failed infrastructure."""
        with self._locked(spec.key) as directory:
            totals = {}
            billed = set()
            for event in self._events(directory):
                if "costs" not in event:
                    continue
                if event["attempt"] in billed:
                    raise ValueError("duplicate cost event")
                billed.add(event["attempt"])
                for key, value in event["costs"].items():
                    totals[key] = totals.get(key, 0) + value
            # Crash recovery can persist a result before appending its cost event.
            if (directory / "result.json").exists():
                result = json.loads((directory / "result.json").read_text())
                if result["attempt"] not in billed:
                    for key, value in result["costs"].items():
                        totals[key] = totals.get(key, 0) + value
            return totals
