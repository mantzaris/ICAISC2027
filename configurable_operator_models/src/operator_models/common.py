"""Canonical records, keyed random streams, atomic shards, and execution boundary."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import platform
from pathlib import Path
import tempfile

import numpy as np


def canonical(value) -> bytes:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value) -> str:
    return hashlib.sha256(value if isinstance(value, bytes) else canonical(value)).hexdigest()


def file_hash(path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="wb", dir=path.parent, delete=False) as stream:
        stream.write(canonical(value) + b"\n")
        stream.flush()
        os.fsync(stream.fileno())
        temporary = stream.name
    os.replace(temporary, path)


def keyed_rng(*keys):
    """No mutable cross-event random stream: policy changes cannot move exogenous draws."""
    return np.random.default_rng(int(digest(list(keys))[:16], 16))


def evidence_root() -> Path:
    path = Path(os.environ.get("OPERATOR_EVIDENCE", "/workspace/operator_models_evidence"))
    project = Path(__file__).resolve().parents[2]
    if path.resolve().is_relative_to(project):
        raise RuntimeError("Bulk evidence must be outside the source checkout")
    path.mkdir(parents=True, exist_ok=True)
    return path


def require_runpod():
    """Fail closed on scientific CLI commands outside the authorized execution host."""
    if os.environ.get("RUNPOD_POD_ID"):
        return
    # RunPod does not necessarily forward container environment variables to SSH.
    marker = Path("/workspace/operator_models_runtime/authorized_host.json")
    if marker.exists():
        record = json.loads(marker.read_text())
        if record.get("hostname") == platform.node() and record.get("service") == "runpod":
            return
    raise RuntimeError("Scientific computation requires a verified RunPod execution host")


class Shard:
    """A completed shard is immutable; interrupted work never masquerades as success."""

    def __init__(self, directory, shard_id, inputs):
        self.directory = Path(directory) / shard_id
        self.path = self.directory / "manifest.json"
        self.input_hash = digest(inputs)
        self.inputs = inputs

    def complete(self):
        if not self.path.exists():
            return False
        record = json.loads(self.path.read_text())
        if record["input_hash"] != self.input_hash:
            raise RuntimeError("Shard input changed; use a new protocol/shard ID")
        if record["status"] != "complete":
            return False
        for item in record["outputs"]:
            if file_hash(self.directory / item["name"]) != item["sha256"]:
                raise RuntimeError("Completed shard checksum mismatch")
        return True

    def start(self):
        if self.complete():
            return False
        write_json(self.path, dict(status="running", input_hash=self.input_hash,
                                  inputs=self.inputs, started_at=now()))
        return True

    def finish(self, filenames, **measurements):
        record = json.loads(self.path.read_text())
        record.update(status="complete", finished_at=now(), measurements=measurements,
                      outputs=[dict(name=str(f), sha256=file_hash(self.directory / f),
                                    bytes=(self.directory / f).stat().st_size) for f in filenames])
        write_json(self.path, record)
