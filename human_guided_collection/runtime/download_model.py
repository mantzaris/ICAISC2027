"""Download a pinned public model on the Pod, outside tracked source."""
import json
import platform
from pathlib import Path
import torch
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
if not torch.cuda.is_available():
    raise RuntimeError("CUDA is required; CPU inference is not supported.")
record = {
    "model_id": "Qwen/Qwen3-8B",
    "revision": "b968826d9c46dd6066d109eabc6255188de91218",
    "python": platform.python_version(), "torch": torch.__version__,
    "cuda": torch.version.cuda, "gpu": torch.cuda.get_device_name(),
    "compute_capability": torch.cuda.get_device_capability(),
    "dtype": "bfloat16",
}
manifest=ROOT/"runtime/model_manifest.json"
(ROOT/".runtime").mkdir(exist_ok=True)
(ROOT/".runtime/current_hardware.json").write_text(json.dumps(record,indent=2)+"\n")
if manifest.exists():
    record=json.loads(manifest.read_text())
else:
    manifest.write_text(json.dumps(record, indent=2) + "\n")
print(json.dumps(record), flush=True)
snapshot = snapshot_download(
    record["model_id"], revision=record["revision"],
    allow_patterns=["*.json", "*.safetensors", "*.txt", "*.model", "README.md", "LICENSE"],
)
(ROOT / ".runtime/model_path.txt").write_text(snapshot + "\n")
print("MODEL_READY", snapshot, flush=True)
