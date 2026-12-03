"""Resume the locked post-simulation stages without reloading completed models."""
import argparse
import json
import subprocess
import time

from operator_models.common import digest,now,require_runpod,write_json
from study import PROJECT,paths,require_lock

parser=argparse.ArgumentParser();parser.add_argument("--await-simulation",action="store_true");args=parser.parse_args()
require_runpod();require_lock();root,results=paths()
execution=results/"confirmation_execution.json"
if args.await_simulation:
    deadline=time.monotonic()+2400
    while not execution.exists() and time.monotonic()<deadline:time.sleep(5)
if not execution.exists() or json.loads(execution.read_text())["status"]!="complete":
    raise RuntimeError("Complete locked simulation inventory is required")
stages=[]
if not (results/"confirmation_reference.json").exists() or not (results/"confirmation_rendering.json").exists():
    stages.append(["server.py","teacher","confirmation","--clear-cache"])
for role in ("auditor_1","auditor_2"):
    if not (results/f"confirmation_{role}.json").exists():stages.append(["server.py",role,"confirmation","--clear-cache"])
stages.extend([["analysis.py","confirmation"],["report_figures.py"],["report_storyboard.py"],["report_prepare.py"],["report_build.py"],["report_verify.py"]])
folder=root/"completion_logs";folder.mkdir(exist_ok=True)
for stage in stages:
    run_id=digest([stage,now()])[:16]
    log=folder/f"{stage[0]}_{run_id}.log"
    print(json.dumps(dict(stage=stage,status="started",timestamp=now(),log=str(log))),flush=True)
    with log.open("w") as stream:
        result=subprocess.run(["/workspace/operator_models_runtime/bin/python",f"extension_v2/{stage[0]}",*stage[1:]],
            cwd=PROJECT,stdout=stream,stderr=subprocess.STDOUT)
    record=dict(stage=stage,status="complete" if result.returncode==0 else "failed",exit_code=result.returncode,timestamp=now(),log=str(log))
    write_json(folder/f"{run_id}.json",record)
    print(json.dumps(record),flush=True)
    if result.returncode:raise RuntimeError(f"Stage failed; inspect {log}")
