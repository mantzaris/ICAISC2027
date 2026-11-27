"""Choose each equation's coefficient using development, never evaluation."""
import argparse
import json
from study.common import ROOT, tensor, write_json, now, digest
from .run import source_hashes


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("synthetic_tag"); parser.add_argument("native_tag")
    args = parser.parse_args()
    if (ROOT / "followup/protocol.json").exists(): raise RuntimeError("Selection is frozen")
    datasets = []
    for tag in (args.synthetic_tag, args.native_tag):
        path = ROOT / "runs" / tag
        config = json.loads((path / "configuration.json").read_text())
        if config["args"]["split"] != "development" or not (path / "complete.json").exists(): raise ValueError("Incomplete/non-development selection input")
        if config["source_hashes"] != source_hashes(): raise ValueError("Selection source differs from the development run")
        if not config["args"]["grid"] or config["args"]["model"] != "primary" or config["args"]["limit"]:
            raise ValueError("Selection requires the complete primary-model development grid")
        if config["args"]["domain"] == "synthetic" and config["args"]["per_regime"] != 32:
            raise ValueError("Selection sample differs from the declared development size")
        datasets.append((config, json.loads((path / "summary.json").read_text())))
    selected = {}; grids = {}
    for rule in ("ipv", "committee", "contraction"):
        candidates = [s for s in datasets[0][0]["variants"] if s["rule"] == rule]
        values = []
        for spec in candidates:
            means = [float(tensor([r["brier"] for r in rows if r["method"] == spec["name"]]).mean()) for _, rows in datasets]
            objective = float(tensor(means).mean())
            values.append(dict(coefficient=spec["coefficient"], objective=objective, domain_means=means))
        winner = min(values, key=lambda x: (x["objective"], x["coefficient"]))
        selected[rule] = winner["coefficient"]; grids[rule] = values
    write_json(ROOT / "followup/selection.json", selected)
    write_json(ROOT / "followup/selection_details.json", dict(selected_utc=now(), coefficients=selected,
        objective="Equal-domain mean Brier; all three synthetic report conditions; smallest coefficient breaks exact ties.",
        inputs=[dict(tag=tag, summary_sha256=digest((ROOT / "runs" / tag / "summary.json").read_bytes()))
                for tag in (args.synthetic_tag, args.native_tag)], grids=grids))
    print(json.dumps(selected), flush=True)
