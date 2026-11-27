#!/usr/bin/env bash
set -euo pipefail
STUDY_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
REMOTE_STUDY='root@195.26.233.54:/workspace/ICAISC2027/human_guided_collection'
TRANSFER_SSH='ssh -p 40636 -o BatchMode=yes -o UserKnownHostsFile=/tmp/icaisc2027_runpod_known_hosts'
# Copy compact evidence only. Bulk data, models and episode files remain remote.
# --update preserves a newer locally produced browser-validation record.
rsync -azu --include='*.json' --include='*.md' --exclude='*' \
  -e "$TRANSFER_SSH" "$REMOTE_STUDY/results/" "$STUDY_ROOT/results/"
rsync -azu --include='*.pdf' --include='*.gexf' --exclude='*' \
  -e "$TRANSFER_SSH" "$REMOTE_STUDY/figures/" "$STUDY_ROOT/figures/"
rsync -azu --include='*_checkpoint.json' --include='*_complete.json' \
  --include='artifact_inventory.json' --include='source_inventory_supplement.json' --exclude='*' \
  -e "$TRANSFER_SSH" "$REMOTE_STUDY/runtime/" "$STUDY_ROOT/runtime/"
rsync -azu --include='*_table.tex' --exclude='*' \
  -e "$TRANSFER_SSH" "$REMOTE_STUDY/paper/" "$STUDY_ROOT/paper/"
if [[ -f "$STUDY_ROOT/followup/protocol.json" ]]; then
  rsync -azu --include='*.json' --include='*.md' --exclude='*' \
    -e "$TRANSFER_SSH" "$REMOTE_STUDY/followup/results/" "$STUDY_ROOT/followup/results/"
  rsync -azu --include='queue*.json' --include='postprocess*.json' \
    --include='native_evaluation_inventory.json' --include='artifact_inventory.json' --exclude='*' \
    -e "$TRANSFER_SSH" "$REMOTE_STUDY/followup/" "$STUDY_ROOT/followup/"
fi
if [[ -d "$STUDY_ROOT/repair" ]]; then
  mkdir -p "$STUDY_ROOT/repair/results"
  rsync -azu --include='*.json' --include='*.md' --exclude='*' \
    -e "$TRANSFER_SSH" "$REMOTE_STUDY/repair/" "$STUDY_ROOT/repair/"
  rsync -azu --include='*.json' --include='*.md' --exclude='*' \
    -e "$TRANSFER_SSH" "$REMOTE_STUDY/repair/results/" "$STUDY_ROOT/repair/results/"
  mkdir -p "$STUDY_ROOT/repair/amendments"
  rsync -azu --include='*.json' --exclude='*' \
    -e "$TRANSFER_SSH" "$REMOTE_STUDY/repair/amendments/" "$STUDY_ROOT/repair/amendments/"
fi
