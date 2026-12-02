"""Snapshot evidence on RunPod; verify the resulting archive separately after transfer."""
import argparse
import io
import json
from pathlib import Path
import sqlite3
import tarfile
import tempfile

from operator_models.common import evidence_root, file_hash, now, require_runpod, write_json

require_runpod()
parser = argparse.ArgumentParser()
parser.add_argument("name")
args = parser.parse_args()
if not args.name.replace("_", "").replace("-", "").isalnum():
    raise SystemExit("Use a simple archive name")
root = evidence_root()
output = Path("/workspace/operator_models_archives")
output.mkdir(exist_ok=True)
archive = output / f"{args.name}.tar.gz"
if archive.exists():
    raise SystemExit("Archive names are immutable; choose a new milestone name")
inventory = []
with tempfile.TemporaryDirectory(dir=output) as temporary:
    snapshot = Path(temporary) / "calls.sqlite"
    db_path = root / "generations/calls.sqlite"
    if db_path.exists():
        with sqlite3.connect(db_path) as source, sqlite3.connect(snapshot) as target:
            source.backup(target)
    with tarfile.open(archive, "w:gz", compresslevel=6) as tar:
        for path in sorted(root.rglob("*")):
            if not path.is_file() or path.name.endswith((".tmp", ".sqlite", ".sqlite-wal", ".sqlite-shm")):
                continue
            relative = str(path.relative_to(root))
            # Copy bytes once so a growing infrastructure log is a consistent prefix.
            content = path.read_bytes()
            import hashlib
            entry = dict(path=relative, bytes=len(content), sha256=hashlib.sha256(content).hexdigest())
            inventory.append(entry)
            info = tarfile.TarInfo(relative)
            info.size = len(content)
            tar.addfile(info, io.BytesIO(content))
        if snapshot.exists():
            tar.add(snapshot, arcname="generations/calls.sqlite")
            inventory.append(dict(path="generations/calls.sqlite", bytes=snapshot.stat().st_size, sha256=file_hash(snapshot)))
        content = json.dumps(dict(timestamp=now(), scope="point-in-time evidence snapshot; server logs may be prefixes", files=inventory), indent=2).encode()
        info = tarfile.TarInfo("ARCHIVE_MANIFEST.json")
        info.size = len(content)
        tar.addfile(info, io.BytesIO(content))
record = dict(file=archive.name, bytes=archive.stat().st_size, sha256=file_hash(archive),
              entries=len(inventory), timestamp=now(), working_path=str(archive),
              durable_path=f"/home/resort/Documents/ICAISC2027-operator-evidence/{archive.name}",
              backup_verification="pending transfer")
write_json(output / f"{args.name}.json", record)
print(json.dumps(record, indent=2))
