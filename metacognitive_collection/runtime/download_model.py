"""Pin and download the public model into the study's private cache."""
import json
import platform
from pathlib import Path

import torch
from huggingface_hub import HfApi, snapshot_download

root = Path(__file__).resolve().parents[1]
assert torch.cuda.is_available(), "CUDA is mandatory for the study"
model_id = "Qwen/Qwen3-8B"
info = HfApi().model_info(model_id)
record = {
    "model_id": model_id,
    "revision": info.sha,
    "python": platform.python_version(),
    "torch": torch.__version__,
    "cuda": torch.version.cuda,
    "gpu": torch.cuda.get_device_name(),
    "compute_capability": torch.cuda.get_device_capability(),
}
(root / "runtime" / "model_manifest.json").write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record), flush=True)
snapshot = snapshot_download(
    model_id,
    revision=info.sha,
    allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "README.md", "LICENSE"],
)
(root / ".runtime" / "model_path.txt").write_text(snapshot + "\n")
print("MODEL_READY " + snapshot, flush=True)
