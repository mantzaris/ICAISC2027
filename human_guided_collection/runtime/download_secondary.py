"""Pin an independent operator-model family before evaluation."""
import json
from pathlib import Path
from huggingface_hub import HfApi,snapshot_download
ROOT=Path(__file__).resolve().parents[1]
model_id="microsoft/Phi-3.5-mini-instruct"
manifest_path=ROOT/"runtime/model_manifest_secondary.json"
if manifest_path.exists():
    record=json.loads(manifest_path.read_text())
else:
    info=HfApi().model_info(model_id)
    record={"model_id":model_id,"revision":info.sha,"dtype":"bfloat16",
            "role":"secondary analyst substitution; primary numerical forecast table held fixed"}
    manifest_path.write_text(json.dumps(record,indent=2)+"\n")
path=snapshot_download(model_id,revision=record["revision"],
    allow_patterns=["*.json","*.safetensors","*.txt","*.model","README.md","LICENSE"])
(ROOT/".runtime/model_path_secondary.txt").write_text(path+"\n")
print("SECONDARY_READY",json.dumps(record),flush=True)
