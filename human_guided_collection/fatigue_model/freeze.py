"""Separate post-hoc model lock; never replaces a completed protocol."""
import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PATH=ROOT/"fatigue_model/protocol.json"


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    p=json.loads(PATH.read_text())
    for name,h in {**p["source_hashes"],**p["input_hashes"]}.items():
        if sha(ROOT/name)!=h:raise ValueError("Fatigue scenario lock changed: "+name)
    return p


def main():
    if PATH.exists():raise RuntimeError("Already locked; never overwrite")
    sources=["fatigue_model/"+n for n in ("__init__.py","design.md","model.py","analyze.py","test_model.py","freeze.py")]
    sources += ["study/common.py","analysis/statistics.py"]
    inputs=["attention_metrics/results/final.json","attention_metrics/protocol.json","fatigue_model/unit_checks.json"]
    inputs += ["attention_metrics/results/"+tag+"_extraction.json" for tag in
        ("repair_primary","repair_secondary","repair_exact_text","repair_deception_stress")]
    units=json.loads((ROOT/"fatigue_model/unit_checks.json").read_text())
    if not units["passed"] or units["tests"]!=5:raise ValueError("Incomplete model checks")
    p=dict(status="posthoc_conditional_model_not_human_validation",locked_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        known_prior_results=True,new_user_request=True,original_deadline_reset=False,
        original_deadline_utc="2026-11-27T22:13:07Z",human_parameters_fitted=False,
        scenarios=4,comparisons=24,grid_settings=12915,draws=20000,bootstrap_seed=96217,randomization_seed=96218,
        source_hashes={n:sha(ROOT/n) for n in sources},input_hashes={n:sha(ROOT/n) for n in inputs})
    PATH.write_text(json.dumps(p,indent=2)+"\n")
    print(json.dumps(dict(locked_utc=p["locked_utc"],sha256=sha(PATH))))


if __name__=="__main__":main()
