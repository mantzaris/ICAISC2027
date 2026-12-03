"""Archive a small presentation revision without duplicating scientific evidence."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import sqlite3
import tarfile
import tempfile

from operator_models.common import evidence_root, file_hash, now, require_runpod, write_json
from study import paths, require_lock


parser = argparse.ArgumentParser()
parser.add_argument("--source-commit", required=True)
parser.add_argument("--source-snapshot", required=True, type=Path)
parser.add_argument("--label", choices=("storyboard","self-contained-paper"), default="storyboard")
args = parser.parse_args()
require_runpod()
lock = require_lock()
root, results = paths()
verification = json.loads((results/"verification.json").read_text())
if not verification["passed"]: raise RuntimeError("Delivery verification failed")
review_path = results/"presentation_storyboard_auditor_1.json"
review = json.loads(review_path.read_text())
if not any(r["id"]=="application_storyboard" for r in review["reviews"]):
    raise RuntimeError("The storyboard has no retained generative figure review")
with tarfile.open(args.source_snapshot) as source:
    for filename, expected in lock["source_files"].items():
        if hashlib.sha256(source.extractfile("configurable_operator_models/"+filename).read()).hexdigest()!=expected:
            raise RuntimeError(f"Source snapshot violates the scientific lock: {filename}")
base = json.loads((results/"artifacts.json").read_text())
dependencies = [dict(file=base["file"],sha256=base["sha256"],durable_path=base["durable_path"]),
    base["required_prior_archive"]]
evidence = evidence_root()
directory = Path("/workspace/operator_models_archives")
stem = f"capability-{args.label}-{args.source_commit[:12]}"
archive = directory/f"{stem}.tar.gz"
if archive.exists(): raise RuntimeError("Presentation archive names are immutable")
folders = [root/"delivery", root/"servers", root/"sources", evidence/"generations/extension_presentation"]
files = {p for folder in folders for p in folder.rglob("*") if p.is_file()}
files.update(root.glob("server_*_presentation_*.log"))
files.update(root.glob("presentation_*.json"))
inventory = []
with tempfile.TemporaryDirectory(prefix="storyboard-archive-",dir=directory) as temporary:
    database = Path(temporary)/"calls.sqlite"
    with sqlite3.connect(evidence/"generations/calls.sqlite") as source, sqlite3.connect(database) as destination:
        source.backup(destination)
    with tarfile.open(archive,"w:gz",compresslevel=6) as tar:
        def add(name, content):
            info=tarfile.TarInfo(name)
            info.size=len(content)
            tar.addfile(info,io.BytesIO(content))
            inventory.append(dict(path=name,bytes=len(content),sha256=hashlib.sha256(content).hexdigest()))
        for path in sorted(files): add(str(path.relative_to(evidence)),path.read_bytes())
        add("generations/calls.sqlite",database.read_bytes())
        add(f"source/capability-{args.label}-{args.source_commit}.tar",args.source_snapshot.read_bytes())
        contents=dict(timestamp=now(),source_commit=args.source_commit,protocol_hash=lock["protocol_hash"],
            required_prior_archives=dependencies,files=inventory,
            restoration="Restore study-complete-v1, then the base capability archive, then this supplement. Extract the latest tracked source tar into a fresh source directory, not over superseded paper sources. The delivery ZIPs are independently self-contained.")
        payload=json.dumps(contents,indent=2).encode()
        info=tarfile.TarInfo("ARCHIVE_MANIFEST.json")
        info.size=len(payload)
        tar.addfile(info,io.BytesIO(payload))
with tarfile.open(archive,"r:gz") as tar:
    contents=json.load(tar.extractfile("ARCHIVE_MANIFEST.json"))
    for item in contents["files"]:
        payload=tar.extractfile(item["path"]).read()
        if len(payload)!=item["bytes"] or hashlib.sha256(payload).hexdigest()!=item["sha256"]:
            raise RuntimeError(f"Archive entry mismatch: {item['path']}")
durable=Path("/home/resort/Documents/ICAISC2027-operator-evidence")
packages=json.loads((results/"paper_build.json").read_text())["files"]
for name, item in packages.items():item["durable_path"]=str(durable/f"presentation-{args.source_commit[:12]}"/name)
record=dict(timestamp=now(),source_commit=args.source_commit,protocol_hash=lock["protocol_hash"],
    file=archive.name,bytes=archive.stat().st_size,sha256=file_hash(archive),entries=len(inventory),
    all_entries_verified=True,working_path=str(archive),durable_path=str(durable/archive.name),
    required_prior_archives=dependencies,packages=packages,backup_verification="pending durable transfer",
    scope=f"{args.label} presentation supplement; original scientific records and decisions are unchanged.")
write_json(results/("paper_layout_artifacts.json" if args.label=="self-contained-paper" else "presentation_artifacts.json"),record)
write_json(directory/f"{stem}.json",record)
print(json.dumps(record,indent=2),flush=True)
