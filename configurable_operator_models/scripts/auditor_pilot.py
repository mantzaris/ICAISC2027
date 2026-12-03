"""Sequential readiness-checked auditor pilot; always stop only the server it owns."""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

import requests

from operator_models.common import evidence_root, require_runpod

require_runpod()
parser = argparse.ArgumentParser()
parser.add_argument("role", choices=["auditor_1", "auditor_2"])
parser.add_argument("--revision", default="v2")
parser.add_argument("--clear-cache", action="store_true")
args = parser.parse_args()
project = Path(__file__).resolve().parents[1]
root = evidence_root()
try:
    response = requests.get("http://127.0.0.1:8000/health", timeout=2)
except requests.RequestException:
    response = None
if response is not None:
    raise SystemExit("Port 8000 already serves a process; stop its known owner before starting this stage")
if args.clear_cache:
    shutil.rmtree("/workspace/operator_models_cache", ignore_errors=True)
log = (root / f"{args.role}_managed_{args.revision}.log").open("w")
process = subprocess.Popen(["/workspace/operator_inference_runtime/bin/python", str(project / "scripts/serve.py"), args.role],
                           cwd=project, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
try:
    deadline = time.monotonic() + 1200
    ready = False
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError(f"Inference server exited {process.returncode}; inspect {log.name}")
        try:
            response = requests.get("http://127.0.0.1:8000/v1/models", timeout=2)
            if response.ok and args.role in [m["id"] for m in response.json()["data"]]:
                ready = True
                break
        except (requests.RequestException, ValueError, KeyError):
            pass
        time.sleep(2)
    if not ready:
        raise RuntimeError("Bounded server-readiness wait expired")
    print(json.dumps({"server_ready": args.role, "pid": process.pid}), flush=True)
    subprocess.run(["/workspace/operator_models_runtime/bin/python", "-m", "operator_models.cli", "pilot-auditor",
                    "--role", args.role, "--revision", args.revision,
                    "--output", f"results/manifests/pilot_{args.role}.json"], cwd=project, check=True, timeout=300)
finally:
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
    log.close()
