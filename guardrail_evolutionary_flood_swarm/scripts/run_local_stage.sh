#!/usr/bin/env bash
# One named development stage. Existing output directories are never replaced.
set -euo pipefail
ROOT=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/../.." && pwd)
cd "$ROOT"
PROJECT="$ROOT/guardrail_evolutionary_flood_swarm"
STAGE=${1:?usage: run_local_stage.sh smoke|mixed|n8|n16|n24 [attempt-label]}
ATTEMPT=${2:-attempt0}
[[ "$ATTEMPT" =~ ^[A-Za-z0-9_-]+$ ]] || { echo 'invalid attempt label' >&2; exit 2; }
export CUDA_VISIBLE_DEVICES=GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf
export CUDA_DEVICE_ORDER=PCI_BUS_ID PYTHONDONTWRITEBYTECODE=1
export PYTHONPATH="$PROJECT/src" HF_HOME="$PROJECT/cache/huggingface"
export XDG_CACHE_HOME="$PROJECT/cache" TMPDIR="$PROJECT/cache/tmp"
export TOKENIZERS_PARALLELISM=false OMP_NUM_THREADS=2
REV=b968826d9c46dd6066d109eabc6255188de91218
PYTHON="$PROJECT/.venv/bin/python"
case "$STAGE" in
  smoke|mixed)
    COUNT=10; [[ "$STAGE" == mixed ]] && COUNT=1000
    exec "$PYTHON" "$PROJECT/scripts/run_local_pilot.py" \
      --episode "$PROJECT/work/local_pilot/episode-n8-healthy-seed100-attempt2" \
      --out "$PROJECT/work/local_pilot/mixed-$COUNT-$ATTEMPT" --count "$COUNT"
    ;;
  n8|n16|n24)
    BODIES=${STAGE#n}; SEED=100; REGIME=healthy
    [[ "$STAGE" == n16 ]] && SEED=101 && REGIME=mixed
    [[ "$STAGE" == n24 ]] && SEED=102 && REGIME=mixed
    exec "$PYTHON" -m gprme.cli episode --backend vllm --seed "$SEED" \
      --bodies "$BODIES" --regime "$REGIME" --genome "$PROJECT/configs/pilot_genome.json" \
      --model-revision "$REV" --tokenizer-revision "$REV" \
      --tokenizer-path "$PROJECT/models/Qwen3-8B-$REV" \
      --out "$PROJECT/work/local_pilot/episode-n$BODIES-$REGIME-seed$SEED-$ATTEMPT"
    ;;
  *) echo 'unknown stage; use smoke, mixed, n8, n16, or n24' >&2; exit 2 ;;
esac
