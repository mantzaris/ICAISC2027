"""Read-only evidence checks; no CUDA, inference or policy reruns required."""
import gzip
import hashlib
import json
from pathlib import Path
from runtime.publication_tables import publication_hash
from .freeze import verify

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def completed_fatigue_evidence():
    protocol = verify()
    canonical = hashlib.sha256(json.dumps(protocol, sort_keys=True,
        separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    results = ROOT / "fatigue_model/results"
    final = json.loads((results / "final.json").read_text())
    checkpoint = json.loads((results / "checkpoint.json").read_text())
    if (final["protocol_sha256"] != canonical or checkpoint["phase"] != "complete"
            or checkpoint["final_sha256"] != sha(results / "final.json")):
        raise ValueError("Results do not match the completed locked analysis")
    expected = {(d, s, r) for d in ("synthetic", "semi_native")
        for s in ("unit_linear", "unit_convex", "high_rejection", "operations_only")
        for r in ("all_review", "fixed_one", "entropy_review")}
    actual = {(c["domain"], c["scenario"], c["reference"]) for c in final["contrasts"]}
    if (actual != expected or len(final["contrasts"]) != 24
            or final["comparison_family"] != 24 or len(final["native_28day"]) != 12
            or final["grid_settings_per_domain"] != 12915):
        raise ValueError("Incomplete scenario family or sensitivity grid")
    if any(abs(value) > 1e-12 for value in final["checks"].values()):
        raise ValueError("Numerical consistency check failed")
    units = json.loads((ROOT / "fatigue_model/unit_checks.json").read_text())
    if not units["passed"] or units["tests"] != 5:
        raise ValueError("Missing hand-derived model checks")
    total = 0
    for entry in final["inputs"]:
        path = ROOT / entry["path"]
        if sha(path) != entry["sha256"]:
            raise ValueError("Input records changed: " + entry["path"])
        with gzip.open(path, "rt") as stream:
            rows = [json.loads(line) for line in stream]
        if len(rows) != entry["rows"] or len({(r["id"], r["method"]) for r in rows}) != len(rows):
            raise ValueError("Input coverage or unique pairing failed")
        total += len(rows)
    if len(final["inputs"]) != 4 or total != 172944:
        raise ValueError("Incomplete input coverage")
    grid = final["grid_artifact"]
    if sha(ROOT / grid["path"]) != grid["sha256"] or (ROOT / grid["path"]).stat().st_size != grid["bytes"]:
        raise ValueError("Full GPU sensitivity artifact changed")
    publication = json.loads((results / "publication.json").read_text())
    if sha(ROOT / "fatigue_model/present.py") != publication["script_sha256"]:
        raise ValueError("Figure renderer changed")
    for name, checksum in {**publication["source_hashes"], **publication["artifacts"]}.items():
        if publication_hash(ROOT, name) != checksum:
            raise ValueError("Publication input or artifact changed: " + name)
    return dict(status=protocol["status"], protocol_sha256=canonical,
        rollouts=total, contrasts=24, grid_settings_per_domain=12915,
        raw_results_sha256=sha(results / "final.json"),
        publication_sha256=sha(results / "publication.json"),
        human_fatigue_measured=False, human_parameters_fitted=False,
        original_forecasts_preserved=True, all_checks_passed=True)


if __name__ == "__main__":
    print(json.dumps(completed_fatigue_evidence(), indent=2))
