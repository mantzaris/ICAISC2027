"""Own one local inference server, await readiness, execute stages, stop it.

This is infrastructure orchestration; scientific inventory and gates live in
the study CLI. The dedicated download cache contains no experimental evidence.
"""
import argparse
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import time

import requests

from operator_models.common import digest, evidence_root, now, require_runpod, write_json

require_runpod()
parser = argparse.ArgumentParser()
parser.add_argument("role", choices=["teacher", "auditor_1", "auditor_2"])
parser.add_argument("stage", choices=["labels", "reference", "render", "audit", "sensitivity", "presentation", "runtime-check", "judge-stack"])
parser.add_argument("--clear-cache", action="store_true")
args = parser.parse_args()
project = Path(__file__).resolve().parents[1]
root = evidence_root()
try:
    existing = requests.get("http://127.0.0.1:8000/health", timeout=2)
except requests.RequestException:
    existing = None
if existing is not None:
    raise SystemExit("Port 8000 has another owner; do not start or kill an unidentified server")
if args.clear_cache:
    shutil.rmtree("/workspace/operator_models_cache", ignore_errors=True)
runtime = "/workspace/operator_models_runtime/bin/python"
env = dict(os.environ, OMP_NUM_THREADS="4", OPENBLAS_NUM_THREADS="4", MKL_NUM_THREADS="4")
log = (root / f"server_{args.role}_{args.stage}.log").open("a")
started = time.monotonic()
record = dict(role=args.role, stage=args.stage, started=now(), status="running")
process = subprocess.Popen(["/workspace/operator_inference_runtime/bin/python", str(project / "scripts/serve.py"), args.role],
                           cwd=project, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
try:
    ready = False
    for _ in range(600):
        if process.poll() is not None:
            raise RuntimeError(f"Server exited {process.returncode}; inspect {log.name}")
        try:
            response = requests.get("http://127.0.0.1:8000/v1/models", timeout=2)
            if response.ok and args.role in [m["id"] for m in response.json()["data"]]:
                ready = True
                break
        except (requests.RequestException, ValueError, KeyError):
            pass
        time.sleep(2)
    if not ready:
        raise RuntimeError("Server readiness exceeded 20 minutes")
    record["load_seconds"] = time.monotonic() - started
    print(json.dumps({"ready": args.role, **record}), flush=True)
    if args.stage == "runtime-check":
        subprocess.run([runtime, "scripts/check_presentation.py"], cwd=project, env=env, check=True)
        commands = []
    elif args.stage == "labels":
        commands = [["label", "--split", split, "--resume"] for split in ("train", "development")]
    elif args.stage == "judge-stack":
        if args.role not in ("auditor_1", "auditor_2"):
            raise RuntimeError("Judge stack requires an independent auditor role")
        commands = ([["sensitivity"]] if args.role == "auditor_1" else []) + [["audit", "--role", args.role]]
    elif args.stage in ("audit", "presentation"):
        commands = [[args.stage, "--role", args.role]]
    else:
        commands = [[args.stage]]
    for command in commands:
        subprocess.run([runtime, "-m", "operator_models.cli", *command], cwd=project, env=env, check=True)
    if args.stage == "presentation" and args.role == "auditor_1":
        subprocess.run([runtime, "scripts/audit_figure_context.py"], cwd=project, env=env, check=True)
    record["status"] = "complete"
except BaseException as exc:
    record.update(status="failed", error=repr(exc))
    raise
finally:
    if process.poll() is None:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=30)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait(timeout=10)
    log.close()
    record.update(finished=now(), server_wall_seconds=time.monotonic() - started)
    destination=root / f"stage_{args.role}_{args.stage}.json"
    if destination.exists():
        previous=json.loads(destination.read_text())
        write_json(root / "stage_history" / f"{args.role}_{args.stage}_{digest(previous)[:16]}.json", previous)
    write_json(destination, record)
