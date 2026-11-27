"""Pin a public GPU entailment model for development validation."""
import json
from huggingface_hub import HfApi, snapshot_download
from study.common import ROOT, now, write_json

if __name__ == "__main__":
    name = "MoritzLaurer/DeBERTa-v3-base-mnli-fever-anli"
    info = HfApi().model_info(name)
    path = snapshot_download(name, revision=info.sha,
        allow_patterns=["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spm.model", "*.safetensors"])
    (ROOT / ".runtime/nli_model_path.txt").write_text(path + "\n")
    write_json(ROOT / "followup/nli_manifest.json", dict(model_id=name, revision=info.sha,
        dtype="float32", device="cuda", purpose="Independent semantic entailment gate", downloaded_utc=now()))
    print(json.dumps(dict(model_id=name, revision=info.sha, local_path=path)), flush=True)
