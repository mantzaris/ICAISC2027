"""Pin a public GPU entailment model for development validation."""
import json
from huggingface_hub import HfApi, snapshot_download
from study.common import ROOT, now, write_json

if __name__ == "__main__":
    name = "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"
    manifest_path = ROOT / "followup/nli_manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text())
        if manifest["model_id"] != name: raise ValueError("Unexpected pinned entailment model")
        revision = manifest["revision"]
    else:
        revision = HfApi().model_info(name).sha
        manifest = dict(model_id=name, revision=revision, dtype="float32", device="cuda",
                        purpose="Independent semantic entailment gate", downloaded_utc=now())
    path = snapshot_download(name, revision=revision,
        allow_patterns=["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spm.model", "*.safetensors"])
    (ROOT / ".runtime/nli_model_path.txt").write_text(path + "\n")
    if not manifest_path.exists(): write_json(manifest_path, manifest)
    print(json.dumps(dict(model_id=name, revision=revision, local_path=path)), flush=True)
