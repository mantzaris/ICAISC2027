#!/usr/bin/env bash
set -euo pipefail
STUDY_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
rsync -az --exclude-from="$STUDY_ROOT/.gitignore" \
  --exclude='.git' \
  -e 'ssh -p 40636 -o BatchMode=yes -o UserKnownHostsFile=/tmp/icaisc2027_runpod_known_hosts' \
  "$STUDY_ROOT/" root@195.26.233.54:/workspace/ICAISC2027/human_guided_collection/
