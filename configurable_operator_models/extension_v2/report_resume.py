"""Infrastructure-only retry of the unchanged frozen confirmation command."""
import json
from pathlib import Path
import shutil
import subprocess
import time

from operator_models.common import digest, evidence_root, now, require_runpod, write_json
from study import PROJECT, paths, require_lock

require_runpod();require_lock()
root,results=paths()
history=root/"infrastructure";history.mkdir(exist_ok=True)
write_json(history/"initial_october_503.json",dict(recorded_at=now(),
    observed_error="HTTP 503 Service Unavailable on the locked 2026-10-29 record query, before any confirmation episode.",
    command="python extension_v2/study.py confirmation",recovery="Repeat unchanged source, configuration, dates and query; do not replace days."))
for attempt in range(3):
    run_id=digest([now(),attempt])[:16]
    for path in (evidence_root()/"data/extension_confirm").glob("*/manifest.json"):
        if json.loads(path.read_text())["status"]!="complete":
            shutil.copyfile(path,history/f"{run_id}_{path.parent.name}_interrupted_manifest.json")
    log=history/f"confirmation_{run_id}.log"
    with log.open("w") as stream:
        process=subprocess.run(["/workspace/operator_models_runtime/bin/python","extension_v2/study.py","confirmation"],
            cwd=PROJECT,stdout=stream,stderr=subprocess.STDOUT)
    text=log.read_text()
    record=dict(timestamp=now(),attempt=attempt,exit_code=process.returncode,log=str(log),
        protocol_hash=require_lock()["protocol_hash"],scientific_source_changed=False)
    write_json(history/f"confirmation_{run_id}.json",record)
    print(json.dumps(record),flush=True)
    if process.returncode==0:break
    if not any(token in text for token in ("503 Server Error","502 Server Error","504 Server Error","429 Client Error")):
        raise RuntimeError(f"Nontransient failure; inspect {log}")
    time.sleep(10)
else:raise RuntimeError("Three unchanged infrastructure retries failed; partial evidence retained")
