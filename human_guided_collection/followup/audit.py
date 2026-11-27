"""Independent integrity audit and fresh CUDA entailment re-execution.

Does not change predictions or acceptance decisions. The full engine replay is a
separate check; this audit directly reads records without calling Episode.
"""
import argparse
from collections import Counter
import gzip
import json
import torch
from study.common import ROOT, digest, now, tensor, write_json, check_deadline


def hidden_keys(value):
    if isinstance(value, dict):
        return set(value).intersection({"truth", "semantic_label", "true_mechanism", "regime",
                                       "condition", "world_id", "world_key", "split"}) | set().union(
            *(hidden_keys(v) for v in value.values()))
    if isinstance(value, list): return set().union(*(hidden_keys(v) for v in value))
    return set()


def audit():
    protocol = json.loads((ROOT / "followup/protocol.json").read_text())
    original_bytes = (ROOT / "protocol.json").read_bytes()
    if digest(original_bytes) != protocol["original_protocol_sha256"]:
        raise AssertionError("Referenced first-stage protocol changed")
    # The shared statistical helper is transitively pinned by that protocol.
    for name, expected in json.loads(original_bytes)["analysis_hashes"].items():
        if digest((ROOT / name).read_bytes()) != expected:
            raise AssertionError("Original statistical helper changed: " + name)
    for name, expected in {**protocol["source_hashes"], **protocol["resource_hashes"], **protocol["raw_sources"]}.items():
        if digest((ROOT / name).read_bytes()) != expected: raise AssertionError("Frozen bytes changed: " + name)
    costs = tensor([[1, 1, 0], [1, 1, 0], [1, 1, 0], [3, 2, 1]])
    runs = {}; unique_nli = {}; nli_records = 0
    summary_indices = {}; control_paths = {}; resources = {}; score_diagnostics = {}
    for tag, args in protocol["runs"].items():
        folder = ROOT / "runs" / tag
        config = json.loads((folder / "configuration.json").read_text())
        if (config["args"] != args or config["source_hashes"] != protocol["source_hashes"]
                or not (folder / "complete.json").exists()): raise AssertionError("Incomplete or changed run")
        specs = {s["name"]: s for s in config["variants"]}
        expected = {(key, method) for key in config["world_ids"] for method in specs}
        summaries = json.loads((folder / "summary.json").read_text())
        index = {(r["id"], r["method"]): r for r in summaries}
        if len(index) != len(summaries) or set(index) != expected: raise AssertionError("Summary coverage mismatch")
        summary_indices[tag] = index
        resources[tag] = {}
        for method in specs:
            subset = [r for r in summaries if r["method"] == method]
            resources[tag][method] = dict(episodes=len(subset),
                mean_spent_energy_bandwidth_emissions=tensor([r["spent"] for r in subset]).mean(0).tolist(),
                mean_requests=float(tensor([r["actions"] for r in subset]).mean()),
                mean_post_review_requests=float(tensor([r["post_review_actions"] for r in subset]).mean()))
        seen = set(); counts = Counter(); maximum_brier_error = 0.
        ipv_candidates = []; ipv_epochs = Counter()
        for path in sorted(folder.glob("*.json.gz")):
            if len(seen) % 1000 == 0: check_deadline(reserve_minutes=35)
            with gzip.open(path, "rt") as stream: data = json.load(stream)
            row = data["summary"]; key = (row["id"], row["method"])
            if key in seen or key not in expected: raise AssertionError("Duplicate or unregistered record")
            seen.add(key)
            if tag in ("followup_eval_synthetic", "followup_eval_semantic_control") and row["method"] in (
                    "auto_eig", "auto_ipv", "gold_eig", "gold_ipv"):
                control_paths[(tag, *key)] = tuple(r["action"] for r in data["records"])
            if data["spec"] != specs[row["method"]] or row != index[key]: raise AssertionError("Record specification/summary mismatch")
            if data["world"]["split"] != "evaluation": raise AssertionError("Non-evaluation case")
            if [r["epoch"] for r in data["records"]] != list(range(12)): raise AssertionError("Incomplete chronology")
            budget = tensor([3., 2., 1.]); spent = tensor([0., 0., 0.])
            requested = {}; reports = {r["id"]: r for r in data["world"]["reports"]}
            for r in data["records"]:
                epoch = r["epoch"]
                if epoch in (4, 8): budget = tensor([3., 2., 1.])
                action = r["action"]
                if r["human_override"] is not None: raise AssertionError("Human demo contaminated scientific runs")
                if action >= 0:
                    if action not in range(4) or epoch % 2: raise AssertionError("Invalid request")
                    if not bool((costs[action] <= budget).all()): raise AssertionError("Resource overspend")
                    if not r["numeric"]["feasible"][action] or not r["numeric"]["frontier"][action]: raise AssertionError("Infeasible selection")
                    budget -= costs[action]; spent += costs[action]
                    requested[f"{action}:{epoch}"] = (action, epoch)
                if not torch.equal(budget, tensor(r["budget_after"])): raise AssertionError("Budget ledger mismatch")
                for observation in r["observations"]:
                    identity = observation["id"]
                    if identity not in requested: raise AssertionError("Unrequested reading exposed")
                    source, acquired = requested[identity]
                    if (observation["source"], observation["acquired"], observation["arrival"]) != (source, acquired, acquired + 1):
                        raise AssertionError("Packet chronology mismatch")
                    if acquired + 1 > epoch: raise AssertionError("Future reading exposed")
                    value = data["world"]["values"][acquired][source]
                    if observation["value"] != (None if value < 0 else value): raise AssertionError("Returned value mismatch")
                    counts["observation_checks"] += 1
                for claim in r["knowledge"].values():
                    report = reports[claim["report_id"]]
                    a, b = claim["passage_offsets"]
                    if not report["arrival"] <= epoch < claim["expires"]: raise AssertionError("Unavailable claim")
                    if report["text"][a:b] != claim["quote"] or report["sha256"] != claim["document_sha256"]:
                        raise AssertionError("Citation mismatch")
                    if claim["group"] != report["group"] or report["group"] == "protocol": raise AssertionError("Provenance-role mismatch")
                    counts["citation_checks"] += 1
                for name in ("gain", "ipv", "brier_gain", "score", "target_probability", "branch_forecast"):
                    if not bool(torch.isfinite(tensor(r["numeric"][name])).all()): raise AssertionError("Non-finite numerical output")
                if float(tensor(r["numeric"]["ipv"]).min()) < -1e-12: raise AssertionError("Negative IPV term")
                if tag in ("followup_eval_synthetic", "followup_eval_real") and row["method"] == "auto_ipv":
                    available = tensor(r["numeric"]["feasible"]).bool()
                    if bool(available.any()):
                        bonus = tensor(r["numeric"]["ipv"])[available]
                        ipv_candidates.extend(bonus.tolist())
                        ipv_epochs["feasible_request_epochs"] += 1
                        ipv_epochs["epochs_with_active_claim"] += bool(r["knowledge"])
                        ipv_epochs["epochs_with_bonus_above_tolerance"] += bool((bonus > 1e-12).any())
                counts["decisions"] += 1
            if not torch.equal(spent, tensor(row["spent"])): raise AssertionError("Resource total mismatch")
            probability = data["records"][-1]["numeric"]["target_probability"]
            if probability != row["probability"] or not 0 <= probability <= 1: raise AssertionError("Forecast mismatch")
            error = float(((tensor(probability) - row["truth"]).square() - row["brier"]).abs())
            maximum_brier_error = max(maximum_brier_error, error)
            if error > 1e-12: raise AssertionError("Brier mismatch")
            for annotation in data["annotations"]:
                for name in ("generation", "verifier"):
                    if name not in annotation: continue
                    payload = json.loads(annotation[name]["messages"][1]["content"])
                    if hidden_keys(payload): raise AssertionError("Hidden evaluator fields in model context")
                    if any(data["world"]["key"] in message["content"] for message in annotation[name]["messages"]):
                        raise AssertionError("Evaluation identifier exposed in model context")
                    counts["model_contexts"] += 1
                if "entailment" in annotation:
                    nli = annotation["entailment"]; nli_records += 1
                    signature = nli["pair_sha256"]
                    if signature != digest([nli["premise"], nli["hypothesis"]]): raise AssertionError("Entailment pair hash mismatch")
                    if signature not in unique_nli: unique_nli[signature] = []
                    unique_nli[signature].append(nli)
            counts["rollouts"] += 1
        if seen != expected: raise AssertionError("Missing rollout")
        if ipv_candidates:
            values = tensor(ipv_candidates)
            positive = values[values > 1e-12]
            score_diagnostics[tag] = dict(ipv_epochs, method="auto_ipv", numerical_tolerance=1e-12,
                feasible_candidate_cells=len(ipv_candidates), cells_with_bonus_above_tolerance=int(positive.numel()),
                maximum_bonus=float(values.max()),
                positive_bonus_quantiles_25_50_75=(torch.quantile(positive, tensor([.25, .5, .75])).tolist()
                    if positive.numel() else []))
        runs[tag] = dict(counts, maximum_brier_error=maximum_brier_error, pass_=True)
        print(json.dumps(dict(tag=tag, **runs[tag])), flush=True)
    # Descriptive identity check only: this does not add a hypothesis test or
    # modify the frozen exact-text contrast and multiplicity family.
    exact_text_identity = {}
    primary_tag = "followup_eval_synthetic"; control_tag = "followup_eval_semantic_control"
    for primary_method, control_method in (("auto_eig", "gold_eig"), ("auto_ipv", "gold_ipv")):
        left = summary_indices[primary_tag]; right = summary_indices[control_tag]
        keys = sorted(k for k, m in left if m == primary_method)
        if set(keys) != {k for k, m in right if m == control_method}: raise AssertionError("Unmatched exact-text diagnostic")
        probability_error = (tensor([left[(k, primary_method)]["probability"] for k in keys])
                             - tensor([right[(k, control_method)]["probability"] for k in keys])).abs()
        exact_text_identity[primary_method] = dict(cases=len(keys), control=control_method,
            maximum_forecast_difference=float(probability_error.max()),
            differing_forecasts=int((probability_error != 0).sum()),
            differing_paths=sum(control_paths[(primary_tag, k, primary_method)] != control_paths[(control_tag, k, control_method)] for k in keys))
    # Re-run the independent classifier on every unique held-out premise/claim.
    from .entailment import Entailment
    checker = Entailment(); signatures = sorted(unique_nli); maximum_nli_error = 0.; nli_decision_checks = 0
    for start in range(0, len(signatures), 48):
        check_deadline(reserve_minutes=35)
        batch = signatures[start:start + 48]
        actual = checker.score([[unique_nli[k][0]["premise"], unique_nli[k][0]["hypothesis"]] for k in batch])
        for key, recomputed in zip(batch, actual):
            for saved in unique_nli[key]:
                if (saved["model"], saved["revision"]) != (recomputed["model"], recomputed["revision"]): raise AssertionError("NLI model changed")
                labels = ("entailment", "neutral", "contradiction")
                delta = (tensor([saved["probabilities"][k] for k in labels])
                         - tensor([recomputed["probabilities"][k] for k in labels])).abs().max()
                maximum_nli_error = max(maximum_nli_error, float(delta))
                if float(delta) > 1e-4 or saved["accepted"] != recomputed["accepted"]:
                    raise AssertionError("Fresh entailment execution differs beyond tolerance or changes a gate decision")
                nli_decision_checks += 1
    output = dict(completed_utc=now(), protocol_sha256=digest(protocol), runs=runs,
                  rollouts=sum(r["rollouts"] for r in runs.values()), decisions=sum(r["decisions"] for r in runs.values()),
                  raw_files=len(protocol["raw_sources"]), unique_nli_pairs=len(unique_nli), nli_records=nli_records,
                  nli_decision_checks=nli_decision_checks, maximum_nli_probability_error=maximum_nli_error,
                  nli_probability_tolerance=1e-4, resource_summaries=resources,
                  exact_text_identity=exact_text_identity, score_diagnostics=score_diagnostics,
                  diagnostic_scope="Resource means, cross-control identity and bonus magnitudes are post-analysis descriptive checks, not additional inferential tests or tuning criteria. Candidate cells/epochs are repeated within cases.",
                  **{"pass": True})
    write_json(ROOT / "followup/results/record_audit.json", output)
    print(json.dumps(output, indent=2))


if __name__ == "__main__": audit()
