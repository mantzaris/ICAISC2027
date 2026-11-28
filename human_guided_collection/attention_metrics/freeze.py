"""Audit lock for a post-hoc analysis; never changes original protocols."""
import datetime as dt
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "attention_metrics/protocol.json"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify():
    p = json.loads(PATH.read_text())
    for name, checksum in {**p["source_hashes"], **p["input_hashes"]}.items():
        if sha(ROOT / name) != checksum:
            raise ValueError("Attention analysis locked file changed: " + name)
    return p


def main():
    if PATH.exists():
        raise RuntimeError("Already locked; do not replace the post-hoc analysis plan")
    sources = ["attention_metrics/" + n for n in
        ("__init__.py", "design.md", "metrics.py", "test_metrics.py", "freeze.py", "analyze.py")]
    inputs = ["repair/protocol.json", "repair/results/final.json", "attention_metrics/unit_checks.json"]
    inputs += ["repair/results/" + n + "_manifest.json" for n in
        ("repair_primary", "repair_secondary", "repair_exact_text", "repair_deception_stress")]
    units = json.loads((ROOT / "attention_metrics/unit_checks.json").read_text())
    if not units["passed"] or units["tests"] != 4:
        raise ValueError("Metric checks incomplete")
    p = dict(status="posthoc_exploratory_saved_trace_analysis", locked_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        authorization="New user request for additional cognitive-fatigue-oriented metrics after the completed study.",
        original_deadline_utc="2026-11-27T22:13:07Z", original_deadline_reset=False,
        known_prior_results=True, new_generations=False, new_rollouts=False, human_measurements=False,
        family_size=54, metrics=9, references=3, domains=2, draws=20000,
        bootstrap_seed=87411, randomization_seed=87412,
        source_hashes={n:sha(ROOT/n) for n in sources}, input_hashes={n:sha(ROOT/n) for n in inputs})
    PATH.write_text(json.dumps(p, indent=2) + "\n")
    print(json.dumps(dict(locked_utc=p["locked_utc"], sha256=sha(PATH))))


if __name__ == "__main__":
    main()
