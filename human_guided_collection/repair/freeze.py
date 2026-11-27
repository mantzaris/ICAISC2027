"""Hash-locked local prospective protocol; evaluation is inaccessible beforehand."""
import json
from study.common import ROOT, now, digest, write_json
from .engine import METHODS


def verify():
    p = json.loads((ROOT / "repair/protocol.json").read_text())
    for path, checksum in {**p["source_hashes"], **p["resource_hashes"]}.items():
        if digest((ROOT/path).read_bytes()) != checksum: raise ValueError("Frozen file changed: " + path)
    return p


def main():
    path = ROOT / "repair/protocol.json"
    if path.exists(): raise RuntimeError("Protocol already frozen; never silently replace")
    acquisition = json.loads((ROOT/"repair/acquisition_complete.json").read_text())
    if acquisition["files"] != 36: raise ValueError("Incomplete acquisition")
    units = json.loads((ROOT/"repair/unit_checks.json").read_text())
    if not units["passed"]: raise ValueError("Unit checks failed")
    selection = json.loads((ROOT/"repair/selection.json").read_text())
    if any(x["expected_oracle_advantage"] <= 0 for x in selection["headroom"].values()):
        raise ValueError("No structural headroom")
    source_names = ["repair/"+n for n in ("__init__.py", "numerics.py", "data.py", "actors.py", "engine.py", "generate.py",
        "run.py", "analyze.py", "freeze.py", "test_repair.py", "develop.py", "analysis_plan.md", "derivation.md")]
    source_names += ["study/common.py", "study/model.py", "study/real.py", "followup/entailment.py", "analysis/statistics.py"]
    resources = ["repair/selection.json", "repair/unit_checks.json", "repair/development_history.json",
        "repair/editor_development_primary_summary.json", "repair/editor_development_secondary_summary.json",
        "runtime/model_manifest.json", "runtime/model_manifest_secondary.json", "followup/nli_manifest.json"]
    primary = []
    for domain in ("synthetic", "semi_native"):
        primary.append(dict(id=domain+"_quality", domain=domain, reference="all_review", metric="brier", threshold=.005, direction="less"))
        primary.append(dict(id=domain+"_review_reduction", domain=domain, reference="all_review", metric="review_reduction", threshold=.30, direction="greater"))
    primary.append(dict(id="synthetic_changed_benefit", domain="synthetic", reference="sensor_mixture", metric="brier",
        changed_only=True, threshold=-.005, direction="less"))
    core = ["sensor_mixture", "all_review", "selective_value"]
    protocol = dict(stage="selective_structural_review", frozen_utc=now(), original_deadline_utc="2026-11-27T22:13:07Z",
        status="prospective_local_protocol", original_protocol_sha256=digest((ROOT/"protocol.json").read_bytes()),
        followup_protocol_sha256=digest((ROOT/"followup/protocol.json").read_bytes()),
        source_hashes={n:digest((ROOT/n).read_bytes()) for n in source_names},
        resource_hashes={n:digest((ROOT/n).read_bytes()) for n in resources},
        raw_sources=json.loads((ROOT/"repair/data_manifest.json").read_text()),
        synthetic_evaluation_contexts=2048, synthetic_structure_crossing=4,
        native_calibration_years=[2021,2022], native_development_year=2023, native_evaluation_years=[2024,2025,2026],
        inclusion="All eligible fixed-grid dates from three new catchments; finite features/current and future discharge, positive current discharge. No outcome/usefulness filter.",
        primary_comparisons=primary, primary_inference="Five two-sided 99% percentile intervals, 20000 CUDA cluster bootstrap draws; Bonferroni familywise nominal 95%. Strict threshold crossing; all five required for joint claim.",
        secondary_references=[m for m in METHODS if m!="selective_value"],
        secondary_inference="28 one-sided paired cluster sign randomizations, 20000 draws, one Holm family; approximate symmetry assumption. 95% descriptive cluster intervals.",
        runs={
            "repair_primary":dict(editor="generative",model="primary",actual_report_truth=.90,methods=list(METHODS)+["structural_oracle"]),
            "repair_secondary":dict(editor="generative",model="secondary",actual_report_truth=.90,methods=list(METHODS)),
            "repair_exact_text":dict(editor="exact_text",model="primary",actual_report_truth=.90,methods=core),
            "repair_deception_stress":dict(editor="exact_text",model="primary",actual_report_truth=.55,methods=core)},
        sensitivity="28-day native clusters; fixed structural and source-utility strata; exact-text channel with same calibrated planner; actual report reliability .55 while planner retains .90 (stress, no retuning).",
        claim_limits="Report templates and faults are controlled, including on native sensor trajectories. Review-call count is a surrogate cost, not measured human workload. Finite candidate edits, not open-world graph discovery. Oracle is privileged; no claim of arbitrary deception robustness or human visual-comprehension benefit.")
    write_json(path, protocol); print(json.dumps(dict(frozen_utc=protocol["frozen_utc"], protocol_sha256=digest(protocol))), flush=True)


if __name__ == "__main__": main()
