"""Prospectively specified cluster inference; all resampling is CUDA float64."""
import json
import re
import torch
from study.common import ROOT, tensor, digest, now, write_json
from analysis.statistics import randomization_p, holm
from .freeze import verify
from .run import load_rows


def interval(values, groups, alpha=.01, seed=8421, draws=20000):
    x = tensor(values); names = sorted(set(groups)); mapping = {n:i for i,n in enumerate(names)}
    if len(names) < 2: raise ValueError("Too few clusters")
    index = tensor([mapping[n] for n in groups], dtype=torch.long)
    sums = torch.zeros(len(names), device="cuda", dtype=torch.float64).scatter_add_(0, index, x)
    counts = torch.bincount(index, minlength=len(names)).double()
    generator = torch.Generator(device="cuda").manual_seed(seed)
    draws_out = []
    for start in range(0, draws, 1000):
        samples = torch.randint(len(names), (min(1000, draws-start), len(names)), device="cuda", generator=generator)
        draws_out.append(sums[samples].sum(-1) / counts[samples].sum(-1))
    bounds = torch.quantile(torch.cat(draws_out), tensor([alpha/2, 1-alpha/2]))
    return dict(mean=float(x.mean()), lower=float(bounds[0]), upper=float(bounds[1]),
                confidence=1-alpha, episodes=len(values), clusters=len(names), draws=draws, seed=seed)


def paired(rows, method, reference, domain, metric="brier", changed_only=False, block28=False):
    a = {r["id"]:r for r in rows if r["method"] == method and r["domain"] == domain
         and (not changed_only or r["structure"] != 0)}
    b = {r["id"]:r for r in rows if r["method"] == reference and r["domain"] == domain}
    if not a or set(a)-set(b): raise ValueError("Unmatched or empty comparison")
    differences = []; groups = []
    for key in sorted(a):
        x,y = a[key],b[key]
        if (x["truth"],x["group"]) != (y["truth"],y["group"]): raise ValueError("Unpaired worlds")
        differences.append((y["reviews"]-x["reviews"])/y["reviews"] if metric == "review_reduction" else x[metric]-y[metric])
        group = x["group"]
        if block28:
            if domain != "semi_native": raise ValueError("Native-only block sensitivity")
            group = "block28_" + str(int(group.split("_")[1])//2)
        groups.append(group)
    return differences, groups


def aggregate(rows):
    result = {}
    for domain in sorted({r["domain"] for r in rows}):
        result[domain] = {}
        for method in sorted({r["method"] for r in rows}):
            selected = [r for r in rows if r["domain"] == domain and r["method"] == method]
            result[domain][method] = dict(episodes=len(selected), clusters=len({r["group"] for r in selected}),
                **{k:float(tensor([r[k] for r in selected]).mean()) for k in ("brier", "reviews", "sensors", "ticks", "emissions")})
    return result


def classify(ci, threshold, direction="less"):
    if direction == "less":
        return "supported" if ci["upper"] < threshold else "target_ruled_out" if ci["lower"] > threshold else "inconclusive"
    return "supported" if ci["lower"] > threshold else "target_ruled_out" if ci["upper"] < threshold else "inconclusive"


def main():
    protocol = verify(); all_rows = {tag:load_rows(tag) for tag in protocol["runs"]}
    primary = []
    for c in protocol["primary_comparisons"]:
        values, groups = paired(all_rows["repair_primary"], "selective_value", c["reference"], c["domain"],
            c["metric"], c.get("changed_only", False))
        ci = interval(values, groups)
        primary.append(dict(**c, interval=ci, classification=classify(ci,c["threshold"],c["direction"])))
    secondary = []
    for tag in ("repair_primary", "repair_secondary"):
        for domain in ("synthetic", "semi_native"):
            for reference in protocol["secondary_references"]:
                values, groups = paired(all_rows[tag], "selective_value", reference, domain)
                ci = interval(values, groups, alpha=.05)
                secondary.append(dict(tag=tag, domain=domain, reference=reference, interval=ci,
                    p_one_sided=randomization_p(values, groups, seed=8021, draws=20000)))
    for item, p in zip(secondary, holm([s["p_one_sided"] for s in secondary])):
        item.update(p_holm=p, significant=p<.05 and item["interval"]["mean"]<0)
    sensitivity = []
    for c in protocol["primary_comparisons"]:
        if c["domain"] != "semi_native": continue
        values, groups = paired(all_rows["repair_primary"], "selective_value", c["reference"], c["domain"], c["metric"], block28=True)
        ci = interval(values, groups)
        sensitivity.append(dict(id=c["id"], interval=ci, classification=classify(ci,c["threshold"],c["direction"])))
    subgroups = {}
    for tag in protocol["runs"]:
        rows = all_rows[tag]; subgroups[tag] = {}
        for m in range(4):
            subgroups[tag]["structure_"+str(m)] = aggregate([r for r in rows if r["structure"] == m])
        for regime in ("specialist", "redundant", "already_certain"):
            selected = [r for r in rows if r["domain"] == "synthetic" and
                ("specialist", "specialist", "redundant", "already_certain")[int(re.search(r"synthetic_(\d+)_g", r["id"])[1])%4] == regime]
            subgroups[tag][regime] = aggregate(selected)
    equivalence = []
    reference = {(r["id"],r["method"]):r for r in all_rows["repair_primary"]}
    for tag in ("repair_secondary", "repair_exact_text"):
        for domain in ("synthetic", "semi_native"):
            rows = [r for r in all_rows[tag] if r["domain"] == domain]; path_same=0; probability_same=0
            for r in rows:
                b = reference[(r["id"],r["method"])]
                path_same += [h["action"] for h in r["history"]] == [h["action"] for h in b["history"]]
                probability_same += abs(r["probability"]-b["probability"]) < 1e-12
            equivalence.append(dict(tag=tag, domain=domain, pairs=len(rows), same_path=path_same, same_prediction=probability_same))
    result = dict(completed_utc=now(), protocol_sha256=digest(protocol),
        primary=primary, joint_primary_supported=all(c["classification"] == "supported" for c in primary),
        secondary=secondary, secondary_family_size=len(secondary), native_28day=sensitivity,
        summary={tag:aggregate(rows) for tag,rows in all_rows.items()}, subgroups=subgroups, equivalence=equivalence,
        limitations="Approximate cluster-bootstrap coverage; controlled generated notices; no human performance inference; finite known edit ontology and snapshot horizon.")
    write_json(ROOT / "repair/results/final.json", result)
    print(json.dumps(dict(primary=primary, joint=result["joint_primary_supported"])), flush=True)


if __name__ == "__main__": main()
