"""Create a lean extension evidence archive with an explicit v1 dependency."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tarfile
import tempfile

from operator_models.common import evidence_root,file_hash,now,require_runpod,write_json
from study import PROJECT,paths,require_lock

parser=argparse.ArgumentParser()
parser.add_argument("--delivery-commit",required=True)
parser.add_argument("--scientific-snapshot",required=True,type=Path)
parser.add_argument("--delivery-snapshot",required=True,type=Path)
args=parser.parse_args()
require_runpod();lock=require_lock();root,results=paths()
if not json.loads((results/"verification.json").read_text())["passed"]:raise RuntimeError("Delivery checks failed")
for role in ("auditor_1","auditor_2"):
    if not (results/f"presentation_{role}.json").exists():raise RuntimeError("Missing independent presentation review")
# Bind the preconfirmation scientific lock to the actual Git source snapshot.
with tarfile.open(args.scientific_snapshot) as source:
    for filename,expected in lock["source_files"].items():
        content=source.extractfile("configurable_operator_models/"+filename).read()
        if hashlib.sha256(content).hexdigest()!=expected:raise RuntimeError(f"Source snapshot differs at {filename}")
directory=Path("/workspace/operator_models_archives");directory.mkdir(exist_ok=True)
name=f"capability-extension-v2-{args.delivery_commit[:12]}"
archive=directory/f"{name}.tar.gz"
if archive.exists():raise RuntimeError("Evidence archive names are immutable")
dependency=dict(file="study-complete-v1.tar.gz",sha256="a9f2a3d2e6faf1a955e2bdeabff062427b5eb901d1296a79e5a3eb0cba8e6773",
    durable_path="/home/resort/Documents/ICAISC2027-operator-evidence/study-complete-v1.tar.gz",
    purpose="Frozen student checkpoints, training/development records, original source dependencies and all preserved first-study evidence. Restore this before overlaying the extension archive.")
evidence=evidence_root()
include=[root,evidence/"data/extension_confirm"]+sorted((evidence/"generations").glob("extension_*"))
inventory=[]
with tempfile.TemporaryDirectory(prefix="extension-archive-",dir=directory) as temporary:
    snapshot=Path(temporary)/"calls.sqlite"
    with sqlite3.connect(evidence/"generations/calls.sqlite") as source, sqlite3.connect(snapshot) as destination:source.backup(destination)
    with tarfile.open(archive,"w:gz",compresslevel=6) as tar:
        def add_bytes(name,content):
            info=tarfile.TarInfo(name);info.size=len(content);tar.addfile(info,io.BytesIO(content))
            inventory.append(dict(path=name,bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
        for folder in include:
            for path in sorted(folder.rglob("*")):
                if path.is_file() and not path.name.endswith((".tmp",".sqlite-wal",".sqlite-shm")):
                    add_bytes(str(path.relative_to(evidence)),path.read_bytes())
        add_bytes("generations/calls.sqlite",snapshot.read_bytes())
        add_bytes(f"source/capability-scientific-{lock['source_commit']}.tar",args.scientific_snapshot.read_bytes())
        add_bytes(f"source/capability-delivery-{args.delivery_commit}.tar",args.delivery_snapshot.read_bytes())
        manifest=dict(timestamp=now(),protocol_hash=lock["protocol_hash"],scientific_source_commit=lock["source_commit"],
            delivery_source_commit=args.delivery_commit,required_prior_archive=dependency,files=inventory)
        content=json.dumps(manifest,indent=2).encode()
        info=tarfile.TarInfo("ARCHIVE_MANIFEST.json");info.size=len(content);tar.addfile(info,io.BytesIO(content))
# Read every entry back and verify the stored inventory, not just container bytes.
with tarfile.open(archive,"r:gz") as tar:
    check=json.load(tar.extractfile("ARCHIVE_MANIFEST.json"))
    for entry in check["files"]:
        content=tar.extractfile(entry["path"]).read()
        if len(content)!=entry["bytes"] or hashlib.sha256(content).hexdigest()!=entry["sha256"]:
            raise RuntimeError(f"Archive entry mismatch: {entry['path']}")
record=dict(timestamp=now(),protocol_hash=lock["protocol_hash"],scientific_source_commit=lock["source_commit"],
    delivery_source_commit=args.delivery_commit,file=archive.name,bytes=archive.stat().st_size,sha256=file_hash(archive),
    entries=len(inventory),all_entries_verified=True,working_path=str(archive),
    durable_path=f"/home/resort/Documents/ICAISC2027-operator-evidence/{archive.name}",
    required_prior_archive=dependency,backup_verification="pending durable transfer",
    packages=json.loads((results/"paper_build.json").read_text())["files"])
write_json(directory/f"{name}.json",record)
write_json(results/"artifacts.json",record)
print(json.dumps(record,indent=2),flush=True)
