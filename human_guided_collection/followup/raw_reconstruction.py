"""Rebuild native evaluation from pinned raw bytes without using its saved cache."""
import json
from pathlib import Path
import torch
from study.common import ROOT, digest, now, write_json
from .data import prepare_native


def verify():
    inventory_path = ROOT / "followup/native_evaluation_inventory.json"
    original_inventory_bytes = inventory_path.read_bytes()
    inventory = json.loads(original_inventory_bytes)
    cache = ROOT / inventory["cache_path"]
    original_sha = digest(cache.read_bytes())
    if original_sha != inventory["cache_sha256"]: raise AssertionError("Recorded evaluation cache changed")
    saved = torch.load(cache, map_location="cuda", weights_only=False)
    backup = cache.with_suffix(".audit_original.pt")
    if backup.exists(): raise RuntimeError("A prior raw reconstruction needs recovery")
    cache.rename(backup)
    try:
        rebuilt = prepare_native("evaluation")
        if [w.key for w in saved] != [w.key for w in rebuilt]: raise AssertionError("Native eligibility changed on raw rebuild")
        numeric_checks = 0; metadata_checks = 0
        for old, new in zip(saved, rebuilt):
            if set(vars(old)) != set(vars(new)): raise AssertionError("World fields differ")
            for name, value in vars(old).items():
                other = getattr(new, name)
                if isinstance(value, torch.Tensor):
                    if value.shape != other.shape or not torch.equal(value, other):
                        raise AssertionError("Raw reconstruction changed numerical world field: " + name)
                    numeric_checks += 1
                else:
                    if value != other: raise AssertionError("Raw reconstruction changed metadata: " + name)
                    metadata_checks += 1
        output = dict(completed_utc=now(), cases=len(saved), numeric_tensor_checks=numeric_checks,
                      metadata_checks=metadata_checks, original_cache_sha256=original_sha,
                      raw_readers_sha256=digest((ROOT / "followup/data.py").read_bytes()),
                      description="All native evaluation/calibration tensors, reports and metadata rebuilt from pinned raw public data; no saved processed cache used.",
                      **{"pass": True})
        write_json(ROOT / "followup/results/raw_reconstruction.json", output)
        print(json.dumps(output, indent=2))
    finally:
        # Preserve the exact original cache and manifest used by the run.
        if cache.exists(): cache.unlink()
        backup.rename(cache)
        inventory_path.write_bytes(original_inventory_bytes)


if __name__ == "__main__": verify()
