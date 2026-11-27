"""Record development headroom and select costs without opening 2026 outcomes."""
import json
import torch
from study.common import ROOT, now, tensor, write_json
from .data import synthetic, native_snapshots, cases
from .numerics import tables, solve
from .engine import evaluate


def aggregate(rows):
    result = {}
    for domain in ("synthetic", "semi_native"):
        result[domain] = {}
        for method in sorted({r["method"] for r in rows}):
            selected = [r for r in rows if r["domain"] == domain and r["method"] == method]
            result[domain][method] = {k: float(tensor([r[k] for r in selected]).mean()) for k in ("brier", "reviews", "sensors", "ticks")}
    return result


def main():
    snapshots = synthetic("development", 64) + native_snapshots("development")
    cs = cases(snapshots)
    records = json.loads((ROOT / "runs/repair/editor_development_primary.json").read_text())
    interpretations = {c.key: [records[c.key + f":r{t}"]["output"] for t in range(2)] for c in cs}
    confusion = json.loads((ROOT / "repair/editor_development_primary_summary.json").read_text())["confusion"]
    headroom = {}
    for domain in ("synthetic", "semi_native"):
        base = torch.stack([s.base for s in snapshots if s.domain == domain]); baseline = solve(tables(base, confusion), allow_review=False)["value"][:, 0]
        values = []
        for m in range(4):
            prior = [0.] * 4; prior[m] = 1.
            values.append(solve(tables(base, confusion, prior), allow_review=False)["value"][:, 0])
        headroom[domain] = dict(sensor_expected_risk=float(baseline.mean()),
            correct_structure_expected_risk=float(torch.stack(values).mean()),
            expected_oracle_advantage=float((baseline - torch.stack(values).mean(0)).mean()),
            expected_free_review_advantage=float((baseline - solve(tables(base, confusion))["value"][:, 0]).mean()))
    grid = []
    for cost in (0., .0003, .001, .003, .01, .03):
        rows = evaluate(cs, interpretations, confusion, cost, trace=False,
            methods=("sensor_mixture", "all_review", "selective_value", "structural_oracle"))
        summary = aggregate(rows); eligible = all(summary[d]["selective_value"]["brier"] <= summary[d]["all_review"]["brier"] + .005
            and summary[d]["selective_value"]["reviews"] <= 1.4 for d in summary)
        nontrivial = summary["synthetic"]["selective_value"]["brier"] <= summary["synthetic"]["sensor_mixture"]["brier"] - .005
        grid.append(dict(review_cost=cost, summary=summary, eligible=eligible and nontrivial))
        write_json(ROOT / "repair/development_grid_checkpoint.json", grid)
    eligible = [r for r in grid if r["eligible"]]
    chosen = max(eligible, key=lambda r: r["review_cost"]) if eligible else grid[0]
    cost = chosen["review_cost"]; alternatives = []
    for threshold in (.05, .10, .15, .20, .24):
        for topic in (0, 1):
            rows = evaluate(cs, interpretations, confusion, cost, dict(fixed_topic=topic, entropy_threshold=threshold),
                methods=("fixed_one", "entropy_review"), trace=False)
            alternatives.append(dict(threshold=threshold, topic=topic, summary=aggregate(rows)))
    def score(item, method):
        return sum(item["summary"][d][method]["brier"] + cost * item["summary"][d][method]["reviews"] for d in ("synthetic", "semi_native")) / 2
    entropy = min(alternatives, key=lambda x: (score(x, "entropy_review"), -x["threshold"]))
    fixed = min(alternatives, key=lambda x: (score(x, "fixed_one"), x["topic"]))
    selection = dict(completed_utc=now(), development_only=True, review_cost=cost,
        fixed_topic=fixed["topic"], entropy_threshold=entropy["threshold"],
        rule="Largest cost in the fixed grid satisfying development noninferiority/call-reduction in both domains and .005 synthetic benefit over sensor mixture; fallback cost zero. Other baselines minimize equal-domain Brier plus query price.",
        fallback=not bool(eligible), headroom=headroom, grid=grid, baseline_grid=alternatives,
        cases=len(cs), outcome_target="No 2024-2026 fresh-catchment or fresh synthetic evaluation outcomes were opened.")
    write_json(ROOT / "repair/selection.json", selection)
    print(json.dumps({k:v for k,v in selection.items() if k not in ("grid", "baseline_grid")}), flush=True)


if __name__ == "__main__": main()
