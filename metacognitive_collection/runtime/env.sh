#!/usr/bin/env bash
STUDY_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PYTHONPATH="$STUDY_ROOT${PYTHONPATH:+:$PYTHONPATH}"
export TMPDIR="$STUDY_ROOT/.runtime/tmp"
export HF_HOME="$STUDY_ROOT/.cache/huggingface"
export HF_XET_CACHE="$STUDY_ROOT/.cache/xet"
export XDG_CACHE_HOME="$STUDY_ROOT/.cache"
export VLLM_CACHE_ROOT="$STUDY_ROOT/.cache/vllm"
export VLLM_CONFIG_ROOT="$STUDY_ROOT/.cache/vllm_config"
export TORCHINDUCTOR_CACHE_DIR="$STUDY_ROOT/.cache/torchinductor"
export TRITON_CACHE_DIR="$STUDY_ROOT/.cache/triton"
export MPLCONFIGDIR="$STUDY_ROOT/.cache/matplotlib"
export VLLM_WORKER_MULTIPROC_METHOD=spawn
export VLLM_NO_USAGE_STATS=1
export DO_NOT_TRACK=1
export TOKENIZERS_PARALLELISM=false
export PYTHONHASHSEED=0
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
mkdir -p "$TMPDIR" "$VLLM_CACHE_ROOT" "$VLLM_CONFIG_ROOT" "$MPLCONFIGDIR"
