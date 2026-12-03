"""Presentation utilities, independent of the RunPod-only research runtime."""
import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import platform
import tempfile

PROJECT = Path(__file__).resolve().parents[1]


def digest(value):
    data = value if isinstance(value, bytes) else json.dumps(
        value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
    return hashlib.sha256(data).hexdigest()


def file_hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", dir=path.parent, delete=False) as stream:
        json.dump(value, stream, sort_keys=True, separators=(",", ":"), allow_nan=False)
        stream.write("\n")
        temporary = stream.name
    os.replace(temporary, path)


def paths():
    default = Path.home() / "Documents/ICAISC2027-operator-evidence/local_presentation"
    root = Path(os.environ.get("OPERATOR_PRESENTATION_ROOT", default)).expanduser().resolve()
    if root == PROJECT or PROJECT in root.parents:
        raise RuntimeError("Presentation logs and delivery packages must stay outside the checkout")
    root.mkdir(parents=True, exist_ok=True)
    return root, PROJECT / "results/extension_v2"


def require_lock():
    """Check tracked scientific bytes; never execute research or load checkpoints."""
    results = PROJECT / "results"
    lock = json.loads((results / "extension_v2/confirmation_lock.json").read_text())
    original = json.loads((results / "manifests/protocol_freeze.json").read_text())
    expected = {**original["evaluation_source_files"], **lock["source_files"]}
    for name, sha in expected.items():
        # Generated installation metadata is archived but not repository source.
        if ".egg-info/" in name:
            continue
        if file_hash(PROJECT / name) != sha:
            raise RuntimeError(f"Frozen scientific source changed: {name}")
    if original["protocol_hash"] != lock["original_protocol_hash"]:
        raise RuntimeError("Original and extension protocol hashes do not agree")
    return lock


def execution():
    return dict(host=platform.node(), platform=platform.platform(),
        python=platform.python_version(), scope="Local presentation; completed research remains on RunPod")
