#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
STUDY_ROOT="$PWD"
mkdir -p .runtime/tmp .cache runtime
export TMPDIR="$STUDY_ROOT/.runtime/tmp"
export PIP_CACHE_DIR="$STUDY_ROOT/.cache/pip"
export HF_HOME="$STUDY_ROOT/.cache/huggingface"
export HF_XET_CACHE="$STUDY_ROOT/.cache/xet"
export XDG_CACHE_HOME="$STUDY_ROOT/.cache"
python3 -m venv --system-site-packages .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install 'vllm==0.11.0' 'transformers==4.55.2' 'huggingface_hub==0.36.0' 'openai==1.109.1' 'pydantic==2.12.3' 'fastapi==0.119.1' 'pandas>=2.2,<3' 'matplotlib>=3.9,<4' 'scipy>=1.14,<2' pytest pyarrow requests 'nvidia-ml-py==13.615.71'
.venv/bin/python -m pip freeze > runtime/requirements.lock.txt
.venv/bin/python runtime/download_model.py
