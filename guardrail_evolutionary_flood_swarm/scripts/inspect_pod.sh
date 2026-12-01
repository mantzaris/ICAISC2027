#!/usr/bin/env bash
# Read-only. Run from repository root, store output under project/work.
set -euo pipefail
identity=${GPRME_SSH_IDENTITY:-$HOME/.ssh/id_ed25519}
[[ -r "$identity" ]] || { echo "Requested SSH identity is unavailable: $identity" >&2; exit 2; }
ssh -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 \
  -i "$identity" -p 32147 root@195.26.233.15 'bash -s' <<'REMOTE'
set -eu
hostname
uname -a
nvidia-smi --query-gpu=name,uuid,memory.total,memory.used,utilization.gpu,driver_version --format=csv
nvidia-smi --query-compute-apps=pid,process_name,used_memory --format=csv
lscpu
free -h
df -hT
findmnt -o TARGET,SOURCE,FSTYPE,OPTIONS
ps -eo pid,user,comm,pcpu,pmem --sort=-pcpu | head -25
command -v python3 || true
command -v vllm || true
command -v gz || true
python3 - <<'PY'
from importlib.metadata import version, PackageNotFoundError
import platform
print('Python:',platform.python_version())
for name in ['torch','vllm','transformers','vmas','numpy','gymnasium']:
    try: print(name,version(name))
    except PackageNotFoundError: print(name,'not installed')
PY
# Mount path alone does NOT identify network-volume lifetime. Verify Pod storage
# type in its existing control-plane record before calling it termination-safe.
for directory in /workspace /runpod-volume /mnt; do
  if [ -d "$directory" ]; then ls -ld "$directory"; fi
done
REMOTE
