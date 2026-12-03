"""Launch a revision-pinned local inference service on the existing authorized Pod."""
import argparse
import json
import os
from pathlib import Path
import subprocess

parser = argparse.ArgumentParser()
parser.add_argument("role", choices=["teacher", "auditor_1", "auditor_2"])
parser.add_argument("--port", type=int, default=8000)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
preflight = json.loads((root / "results/manifests/preflight.json").read_text())
item = preflight["models"][args.role]
if not item.get("revision") or item["http_status"] != 200:
    raise SystemExit("Model revision has not passed preflight")
env = dict(os.environ, HF_HOME="/workspace/operator_models_cache", OMP_NUM_THREADS="8",
           VLLM_NO_USAGE_STATS="1", DO_NOT_TRACK="1")
command = ["/workspace/operator_inference_runtime/bin/vllm", "serve", item["id"],
           "--revision", item["revision"], "--tokenizer-revision", item["revision"],
           "--served-model-name", args.role, "--host", "127.0.0.1", "--port", str(args.port),
           "--max-model-len", "2304", "--max-num-seqs", "32", "--gpu-memory-utilization", "0.82",
           "--enable-prefix-caching", "--enable-chunked-prefill"]
if args.role == "teacher":
    command += ["--dtype", "bfloat16", "--language-model-only", "--reasoning-parser", "qwen3"]
print(json.dumps({"role": args.role, "id": item["id"], "revision": item["revision"], "command": command}), flush=True)
subprocess.run(command, env=env, check=True)
