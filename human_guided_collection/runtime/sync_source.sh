#!/usr/bin/env bash
set -euo pipefail
STUDY_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
rsync -az --exclude-from="$STUDY_ROOT/.gitignore" \
  --exclude='.git' \
  --exclude='results/' --exclude='figures/' \
  --exclude='runtime/*_checkpoint.json' --exclude='runtime/*_complete.json' \
  --exclude='runtime/artifact_inventory.json' --exclude='runtime/source_inventory_supplement.json' \
  --exclude='followup/queue*.json' --exclude='followup/postprocess*.json' \
  --exclude='followup/native_evaluation_inventory.json' --exclude='followup/artifact_inventory.json' \
  --exclude='repair/*_checkpoint.json' --exclude='repair/*_complete.json' \
  --exclude='repair/native_evaluation_inventory.json' --exclude='repair/artifact_inventory.json' \
  --exclude='paper/*_table.tex' \
  -e 'ssh -p 40636 -o BatchMode=yes -o UserKnownHostsFile=/tmp/icaisc2027_runpod_known_hosts' \
  "$STUDY_ROOT/" root@195.26.233.54:/workspace/ICAISC2027/human_guided_collection/
