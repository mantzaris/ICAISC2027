#!/usr/bin/env bash
# Read-only local inventory. Run from repository root; never starts GPU jobs.
set -euo pipefail
project=guardrail_evolutionary_flood_swarm
[[ -d "$project" ]] || { echo 'Run from the ICAISC2027 repository root.' >&2; exit 2; }
command -v nvidia-smi >/dev/null || { echo 'nvidia-smi unavailable in this execution environment.' >&2; exit 3; }
if ! nvidia-smi --query-gpu=index,name,uuid,memory.total,memory.used,utilization.gpu,driver_version --format=csv; then
  echo 'GPU query failed in this environment. Check permitted host access before diagnosing a driver fault.' >&2
  exit 3
fi
echo 'Select only the RTX 5000 Ada UUID via CUDA_VISIBLE_DEVICES; exclude the Quadro T2000.'
nvidia-smi --query-compute-apps=gpu_uuid,pid,process_name,used_memory --format=csv || true
lscpu
free -h
df -hT "$project"
ps -eo pid,user,comm,pcpu,pmem --sort=-pcpu | sed -n '1,25p'
command -v python3 || true
command -v vllm || true
command -v gz || true
python3 - <<'PY'
from importlib.metadata import version, PackageNotFoundError
import platform
print('Python:', platform.python_version())
for name in ['torch', 'vllm', 'transformers', 'vmas', 'numpy', 'gymnasium']:
    try:
        print(name, version(name))
    except PackageNotFoundError:
        print(name, 'not installed in this interpreter')
PY
