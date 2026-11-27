"""Compact CUDA summaries and multiplicity-aware prospective follow-up inference."""
import argparse
import gzip
import json
from collections import Counter, defaultdict
import torch
from study.common import ROOT, tensor, now, write_json, digest
from analysis.statistics import paired, randomization_p, holm


def interval(differences, groups, alpha=.05, seed=60821, draws=20000):
    x = tensor(differences); names = sorted(set(groups)); mapping = {g: i for i, g in enumerate(names)}
    indices = tensor([mapping[g] for g in groups], dtype=torch.long)
    sums = torch.zeros(len(names), device="cuda", dtype=torch.float64).scatter_add_(0, indices, x)
    counts = torch.bincount(indices, minlength=len(names)).double()
    generator = torch.Generator(device="cuda").manual_seed(seed)
    sampled = torch.randint(len(names), (draws, len(names)), device="cuda", generator=generator)
    means = sums[sampled].sum(-1) / counts[sampled].sum(-1)
    lo, hi = torch.quantile(means, tensor([alpha / 2, 1 - alpha / 2])).tolist()
    return dict(mean=float(x.mean()), lower=lo, upper=hi, confidence=1 - alpha,
                n_episodes=len(x), n_clusters=len(names), draws=draws, seed=seed)


def comparison(rows, left, right, conditions=None, alpha=.05, block28=False):
    a = {r["id"]: r for r in rows if r["method"] == left and (conditions is None or r["condition"] in conditions)}
    b = {r["id"]: r for r in rows if r["method"] == right}
    if not a or set(a) - set(b): raise ValueError("Missing paired cases")
    ids = sorted(a)
    if any((a[k]["truth"], a[k]["group"]) != (b[k]["truth"], b[k]["group"]) for k in ids): raise ValueError("Unpaired worlds")
    groups = [a[k]["group"] for k in ids]
    if block28: groups = ["block28_" + str(int(g.split("_")[-1]) // 2) for g in groups]
    delta = [a[k]["brier"] - b[k]["brier"] for k in ids]
    result = interval(delta, groups, alpha)
    result.update(method=left, reference=right, mean_method=float(tensor([a[k]["brier"] for k in ids]).mean()),
                  mean_reference=float(tensor([b[k]["brier"] for k in ids]).mean()), conditions=conditions,
                  one_sided_sign_p=randomization_p(delta, groups, seed=60822, draws=20000))
    return result


def scan(tag):
    directory = ROOT / "runs" / tag
    rows = json.loads((directory / "summary.json").read_text())
    by_method = defaultdict(list)
    for row in rows: by_method[row["method"]].append(row)
    means = {}
    for method, subset in sorted(by_method.items()):
        means[method] = {condition: float(tensor([r["brier"] for r in subset if condition == "all" or r["condition"] == condition]).mean())
                         for condition in ["all"] + sorted({r["condition"] for r in subset})}
        means[method].update(episodes=len(subset), positive=sum(r["truth"] for r in subset),
            actions=sum(r["actions"] for r in subset), post_review_actions=sum(r["post_review_actions"] for r in subset),
            equation_changes=sum(r["changed_by_equation"] for r in subset),
            immediate_annotation_changes=sum(r["changed_by_annotation"] for r in subset),
            accepted=sum(r["accepted"] for r in subset))
    annotation_counts = defaultdict(Counter); patterns = defaultdict(Counter); traces = {}
    for path in sorted(directory.glob("*.json.gz")):
        with gzip.open(path, "rt") as stream: record = json.load(stream)
        method = record["summary"]["method"]; key = record["summary"]["id"]
        traces[(key, method)] = [r["action"] for r in record["records"]]
        reports = {r["id"]: r for r in record["world"]["reports"]}
        interventions = {r["epoch"]: r["intervention"] for r in record["records"]}
        for item in record["annotations"]:
            count = annotation_counts[method]; count["reviews"] += 1; count["status_" + item["status"]] += 1
            proposal = item.get("proposal")
            if proposal is None: continue
            if "verifier" in item:
                count["verifier_" + item["verifier"]["finish_reason"]] += 1
            if "entailment" in item:
                count["nli_supported"] += item["entailment"]["accepted"]
                count["generative_supported"] += item["generative_supported"]
            count["proposed"] += 1
            accepted = bool((interventions[item["review_epoch"]] or {}).get("accepted"))
            count["accepted"] += accepted; count["verified"] += bool(item["verified"])
            passage = proposal["passage_record"]; patterns[method][proposal["predicate"]] += 1
            if record["world"]["domain"] == "synthetic":
                label = reports[passage["report_id"]]["semantic_label"]
                correct = label is not None and label["predicate"] == proposal["predicate"] and label["onset"] == proposal["onset"]
                count["semantically_supported_proposals"] += bool(correct)
                count["unsupported_proposals"] += not correct
                count["unsupported_accepted"] += accepted and not correct
                count["supported_accepted"] += accepted and correct
    paths = {}
    for method in sorted(by_method):
        pairs = [(actions, traces[(key, "auto_eig")]) for (key, m), actions in traces.items() if m == method and (key, "auto_eig") in traces]
        if pairs:
            paths[method] = dict(paired=len(pairs), different=sum(a != b for a, b in pairs),
                                different_after_review=sum(a[4:] != b[4:] for a, b in pairs))
    result = dict(tag=tag, updated_utc=now(), episodes=len(rows), means=means,
                  annotation_counts={k: dict(v) for k, v in annotation_counts.items()},
                  predicates={k: dict(v) for k, v in patterns.items()}, paths_vs_eig=paths,
                  summary_sha256=digest((directory / "summary.json").read_bytes()))
    write_json(ROOT / "followup/results" / (tag + ".json"), result)
    return result, rows


def final(tags):
    protocol = json.loads((ROOT / "followup/protocol.json").read_text())
    if protocol["resource_hashes"]["followup/analyze.py"] != digest((ROOT / "followup/analyze.py").read_bytes()):
        raise RuntimeError("Primary analysis implementation changed after freeze")
    all_rows = {}; inventories = []
    for tag in tags:
        summary, rows = scan(tag); inventories.append(summary)
        all_rows[tag] = rows
    primary = []
    for claim in protocol["primary_comparisons"]:
        result = comparison(all_rows[claim["tag"]], claim["method"], claim["reference"],
                            claim["conditions"], alpha=.05 / len(protocol["primary_comparisons"]))
        margin = claim["margin"]
        result.update(claim=claim["id"], margin=margin, tag=claim["tag"],
                      status="supported" if result["upper"] < -margin else
                             "margin_ruled_out" if result["lower"] > -margin else "inconclusive")
        primary.append(result)
    secondary = []
    for tag, rows in all_rows.items():
        methods = sorted({r["method"] for r in rows})
        if "gold_ipv" in methods:
            item = comparison(rows, "gold_ipv", "gold_eig", ["useful", "misleading"])
            item.update(tag=tag, control="Exact report interpretation; report truth remains unknown")
            secondary.append(item)
        for method in ("auto_ipv", "review_ipv"):
            if method not in methods: continue
            for reference in methods:
                if reference == method: continue
                item = comparison(rows, method, reference)
                item.update(tag=tag); secondary.append(item)
    adjusted = holm([r["one_sided_sign_p"] for r in secondary])
    for item, p in zip(secondary, adjusted): item["holm_p"] = p
    native_sensitivity = []
    for claim in protocol["primary_comparisons"]:
        rows = all_rows[claim["tag"]]
        if rows[0]["domain"] == "real":
            item = comparison(rows, claim["method"], claim["reference"], claim["conditions"], alpha=.0125, block28=True)
            item.update(claim=claim["id"]); native_sensitivity.append(item)
    result = dict(completed_utc=now(), protocol_sha256=digest(protocol), primary=primary,
                  secondary=secondary, native_28day=native_sensitivity,
                  sign_test_assumption="Symmetric independent cluster contrasts; secondary only.",
                  bootstrap_assumption="Independent calendar blocks or synthetic latent worlds; nominal Bonferroni family coverage.")
    write_json(ROOT / "followup/results/final.json", result)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("tags", nargs="+"); p.add_argument("--final", action="store_true")
    args = p.parse_args()
    if args.final:
        out = final(args.tags); print(json.dumps(out["primary"], indent=2))
    else:
        for tag in args.tags:
            out, _ = scan(tag)
            print(json.dumps({k: out[k] for k in ("tag", "means", "annotation_counts", "paths_vs_eig")}, indent=2))
