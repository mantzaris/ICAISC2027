"""Own one extension inference server, retaining logs and process provenance."""
import argparse
import json
import os
import shutil
import signal
import subprocess
import time

import requests

from operator_models.common import digest, now, require_runpod, write_json
from study import PROJECT, configuration, paths

require_runpod()
parser=argparse.ArgumentParser()
parser.add_argument("role",choices=["teacher","auditor_1","auditor_2"])
parser.add_argument("phase",choices=["development","confirmation","presentation"])
parser.add_argument("--clear-cache",action="store_true")
args=parser.parse_args()
root,results=paths()
try:
    response=requests.get("http://127.0.0.1:8000/health",timeout=2)
except requests.RequestException:
    response=None
if response is not None: raise RuntimeError("Port already owned; no existing process will be killed")
previous=list((root/"servers").glob("*.json")) if (root/"servers").exists() else []
used=sum(json.loads(p.read_text()).get("wall_seconds",0) for p in previous)
if used >= configuration()["additional_server_hours_max"]*3600:
    raise RuntimeError("Extension server budget exhausted")
if args.clear_cache:
    shutil.rmtree("/workspace/operator_models_cache",ignore_errors=True)
item=json.loads((PROJECT/"results/manifests/preflight.json").read_text())["models"][args.role]
metadata=requests.get(f"https://huggingface.co/api/models/{item['id']}/revision/{item['revision']}",timeout=60)
metadata.raise_for_status()
write_json(root/"sources"/f"{args.role}_availability.json",dict(timestamp=now(),id=item["id"],revision=item["revision"],http_status=metadata.status_code,sha=metadata.json().get("sha")))
env=dict(os.environ,HF_HOME="/workspace/operator_models_cache",OMP_NUM_THREADS="4",OPENBLAS_NUM_THREADS="4",MKL_NUM_THREADS="4",VLLM_NO_USAGE_STATS="1",DO_NOT_TRACK="1")
command=["/workspace/operator_inference_runtime/bin/vllm","serve",item["id"],"--revision",item["revision"],
    "--tokenizer-revision",item["revision"],"--served-model-name",args.role,"--host","127.0.0.1","--port","8000",
    "--max-model-len","4096","--max-num-seqs","16","--gpu-memory-utilization","0.90" if args.role=="auditor_1" else "0.82",
    "--enable-prefix-caching","--enable-chunked-prefill"]
if args.role=="teacher":command += ["--dtype","bfloat16","--language-model-only","--reasoning-parser","qwen3"]
record=dict(role=args.role,phase=args.phase,started=now(),model=item,command=command,status="running")
run_id=digest(record)[:16]
log_path=root/f"server_{args.role}_{args.phase}_{run_id}.log"
start=time.monotonic()
with log_path.open("w") as log:
    process=subprocess.Popen(command,cwd=PROJECT,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
    try:
        ready=False
        for _ in range(600):
            if process.poll() is not None: raise RuntimeError(f"Inference server exited {process.returncode}; {log_path}")
            try:
                response=requests.get("http://127.0.0.1:8000/v1/models",timeout=2)
                if response.ok and args.role in [m["id"] for m in response.json()["data"]]:
                    ready=True
                    break
            except (requests.RequestException,ValueError,KeyError):pass
            time.sleep(2)
        if not ready:raise RuntimeError("Readiness timeout")
        record["load_seconds"]=time.monotonic()-start
        print(json.dumps({"server_ready":args.role,"phase":args.phase,"load_seconds":record["load_seconds"]}),flush=True)
        if args.phase=="presentation":
            commands=[["report_audit.py",args.role]]
        elif args.role=="teacher":
            commands=([["audit.py","reference",args.phase]] if args.phase=="confirmation" else [])+[["audit.py","render",args.phase]]
        else:commands=[["audit.py","audit",args.phase,"--role",args.role]]
        for script,*arguments in commands:
            remaining=configuration()["additional_server_hours_max"]*3600-used-(time.monotonic()-start)
            subprocess.run(["/workspace/operator_models_runtime/bin/python",f"extension_v2/{script}",*arguments],
                cwd=PROJECT,env=env,check=True,timeout=max(1,remaining))
        record["status"]="complete"
    except BaseException as exc:
        record.update(status="failed",error=repr(exc))
        raise
    finally:
        if process.poll() is None:
            os.killpg(process.pid,signal.SIGTERM)
            try:process.wait(timeout=30)
            except subprocess.TimeoutExpired:
                os.killpg(process.pid,signal.SIGKILL)
                process.wait(timeout=10)
        record.update(finished=now(),wall_seconds=time.monotonic()-start)
        write_json(root/"servers"/f"{run_id}.json",record)
