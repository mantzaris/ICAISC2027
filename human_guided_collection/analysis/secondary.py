"""Descriptive registered controls; never changes the frozen primary analysis."""
import argparse
import json
from study.common import ROOT, tensor, write_json, now, digest
from analysis.statistics import cluster_interval, paired


def describe(rows):
    output = {}
    for condition in sorted({r["condition"] for r in rows}) + ["all"]:
        selected = [r for r in rows if condition == "all" or r["condition"] == condition]
        output[condition] = {}
        for method in sorted({r["method"] for r in selected}):
            cases = [r for r in selected if r["method"] == method]
            estimate = cluster_interval([r["brier"] for r in cases], [r["group"] for r in cases])
            estimate.update(
                positives=sum(r["truth"] for r in cases),
                mean_probability=float(tensor([r["probability"] for r in cases]).mean()),
                spent_mean=tensor([r["spent"] for r in cases]).mean(0).tolist(),
                actions_mean=float(tensor([r["actions"] for r in cases]).mean()),
                invalid=sum(r["invalid"] for r in cases),
                reviews=sum(r["reviews"] for r in cases),
                annotations=sum(r["annotations"] for r in cases),
                logical_output_tokens=sum(r["output_tokens"] for r in cases),
                fresh_output_tokens=sum(r["fresh_output_tokens"] for r in cases),
                cached_reviews=sum(r["cached_reviews"] for r in cases),
            )
            by_outcome = {}
            for outcome in (0, 1):
                subset = [r for r in cases if r["truth"] == outcome]
                if subset:
                    by_outcome[str(outcome)] = {
                        "n": len(subset),
                        "mean_brier": float(tensor([r["brier"] for r in subset]).mean()),
                        "mean_probability": float(tensor([r["probability"] for r in subset]).mean()),
                    }
            estimate["outcome_strata_descriptive"] = by_outcome
            output[condition][method] = estimate
    return output


def cross_run(rows, baseline, method):
    """Pair the nested registered cohort, without inflating independent N."""
    current = [dict(r, method="registered_control") for r in rows if r["method"] == method]
    ids = {r["id"] for r in current}
    reference = [dict(r, method="main_setting") for r in baseline
                 if r["method"] == method and r["id"] in ids]
    combined = current + reference
    result = {}
    for condition in sorted({r["condition"] for r in current}) + [None]:
        result[condition or "all"] = paired(combined, "registered_control", "main_setting",
                                              condition=condition)
    return result


def main(completed_only=False):
    protocol = json.loads((ROOT / "protocol.json").read_text())
    data = {}
    missing = []
    for tag, arguments in protocol["registered_runs"].items():
        folder = ROOT / "runs" / tag
        if not (folder / "complete.json").exists():
            missing.append(tag)
            continue
        configuration = json.loads((folder / "configuration.json").read_text())
        if configuration["args"] != arguments:
            raise ValueError("Configuration differs from registry: " + tag)
        data[tag] = json.loads((folder / "summary.json").read_text())
    if missing and not completed_only:
        raise ValueError("Registered runs remain incomplete: " + ", ".join(missing))
    runs = {}
    for tag, rows in data.items():
        args = protocol["registered_runs"][tag]
        role = protocol["run_roles"][tag]
        methods = sorted({r["method"] for r in rows})
        result = {"role": role, "domain": args["domain"], "tables": describe(rows)}
        result["within_run_full_minus_reference"] = {}
        if "full" in methods:
            for reference in ("automatic", "agentic", "eig", "autonomous"):
                if reference in methods:
                    result["within_run_full_minus_reference"][reference] = {
                        condition or "all": paired(rows, "full", reference, condition=condition)
                        for condition in sorted({r["condition"] for r in rows}) + [None]
                    }
        # Stress changes the data or opportunity set; compare policies within
        # that run. Other controls change one registered component/backbone.
        if role not in ("primary", "synthetic_stress", "semi_synthetic_real_stress", "oracle_diagnostic"):
            baseline = data.get(protocol["primary_runs"][args["domain"]])
            if baseline is not None:
                result["control_minus_main_same_method"] = {
                    method: cross_run(rows, baseline, method) for method in methods
                }
        runs[tag] = result
    output = {
        "analyzed_utc": now(), "protocol_sha256": digest(protocol),
        "complete": not missing, "missing_runs": missing,
        "interpretation": "Descriptive registered controls with unadjusted intervals. No new confirmatory success declarations. Nested decoding repeats retain their original world clusters.",
        "completed_episodes": sum(len(rows) for rows in data.values()), "runs": runs,
    }
    write_json(ROOT / "results/secondary_analysis.json", output)
    print(json.dumps({k: v for k, v in output.items() if k != "runs"}, indent=2))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--completed-only", action="store_true")
    main(parser.parse_args().completed_only)
