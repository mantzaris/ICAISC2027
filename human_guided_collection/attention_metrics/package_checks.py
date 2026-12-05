"""Lightweight integrity checks for the added analysis, usable without CUDA."""
import gzip
import hashlib
import json
from pathlib import Path
from runtime.publication_tables import publication_hash
from .freeze import verify

ROOT = Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def completed_attention_evidence(check_records=True):
    p = verify()
    results = ROOT / "attention_metrics/results"
    final = json.loads((results / "final.json").read_text())
    canonical = hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",", ":"),allow_nan=False).encode()).hexdigest()
    if final["analysis_protocol_sha256"] != canonical:
        raise ValueError("Results do not match the locked exploratory protocol")
    metrics = {"reviews","report_words","mode_changes","rejected_reviews","misleading_reviews",
        "duplicate_sources","adverse_reports","review_forecast_movement","operations"}
    expected = {(d,m,k) for d in ("synthetic","semi_native") for m in ("all_review","fixed_one","entropy_review") for k in metrics}
    actual = {(c["domain"],c["reference"],c["metric"]) for c in final["contrasts"]}
    if actual != expected or len(final["contrasts"]) != 54 or len(final["native_28day"]) != 27:
        raise ValueError("Incomplete exploratory contrast family")
    checks = final["checks"]
    if checks["original_brier_maximum_error"] > 1e-12 or checks["phi_metric_maximum_difference"] or checks["repeated_actions"]:
        raise ValueError("Trace consistency check failed")
    if checks["phi_pairs"] != 57648:
        raise ValueError("Incorrect paired coverage")
    total=0
    for entry in final["extractions"]:
        if entry["maximum_probability_error"] > 1e-12 or entry["input_chunks"] != 76:
            raise ValueError("Incorrect extraction coverage")
        source=ROOT/"repair/results"/(entry["tag"]+"_manifest.json")
        if sha(source) != entry["input_manifest_sha256"]:
            raise ValueError("Input manifest changed")
        if check_records:
            path=ROOT/entry["output"]
            if sha(path) != entry["output_sha256"] or path.stat().st_size != entry["output_bytes"]:
                raise ValueError("Per-episode metric archive changed")
            with gzip.open(path,"rt") as stream:
                rows=[json.loads(line) for line in stream]
            if len(rows) != entry["rows"] or len({(r["id"],r["method"]) for r in rows}) != len(rows):
                raise ValueError("Per-episode records incomplete")
        total+=entry["rows"]
    if total != 172944: raise ValueError("Incorrect total coverage")
    publication=json.loads((results/"publication.json").read_text())
    if sha(ROOT/"attention_metrics/present.py") != publication["script_sha256"] or sha(results/"final.json") != publication["raw_results_sha256"]:
        raise ValueError("Publication source changed")
    for name,checksum in publication["artifacts"].items():
        if publication_hash(ROOT, name) != checksum:raise ValueError("Publication artifact changed: "+name)
    reporting=json.loads((results/"reporting.json").read_text())
    if reporting["raw_results_sha256"] != sha(results/"final.json") or len(reporting["contrasts"]) != 54:
        raise ValueError("Reporting layer is incomplete")
    return dict(status=p["status"],protocol_sha256=canonical,rollouts=total,contrasts=54,
        raw_results_sha256=sha(results/"final.json"),publication_sha256=sha(results/"publication.json"),
        per_episode_archives_checked=check_records,original_forecasts_preserved=True,
        human_fatigue_measured=False,all_checks_passed=True)


if __name__ == "__main__":
    print(json.dumps(completed_attention_evidence(),indent=2))
