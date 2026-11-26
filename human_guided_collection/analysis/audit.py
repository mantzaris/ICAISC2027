"""Independent record-level causal, budget, citation and completeness audit."""
from collections import Counter
import copy
from dataclasses import asdict, replace
import gzip
import json
import torch
from study.common import ROOT, digest, tensor, write_json, now
from study.engine import Options


VISIBLE_FIELDS = {
    "episode", "domain", "epoch", "deadline", "source_descriptions", "remaining",
    "observations", "reports", "knowledge", "current_target_probability",
    "feasible_action_ids", "pending_requests", "previous_decision", "options",
    "episode_start_utc", "relationship_note", "node_table", "relation_table",
    "window", "window_scores", "layout_device", "graph",
}


def source_worlds(args):
    """Reconstruct the registered cohort from frozen generators/data, not records."""
    if args["domain"] == "synthetic":
        from study.synthetic import make_worlds
        worlds = make_worlds(args["split"], args["per_regime"], stress=args["stress"])
    else:
        from study.real import worlds as real_worlds
        worlds = real_worlds(args["split"])
        if args["limit_worlds"]:
            worlds = worlds[:args["limit_worlds"]]
        if args["stress"] == "report_delay":
            for world in worlds:
                world.reports = copy.deepcopy(world.reports)
                for report in world.reports:
                    report["arrival"] += 4
    result = {}
    for world in worlds:
        raw = {key: getattr(world, key) for key in (
            "key", "split", "group", "domain", "regime", "condition", "truth",
            "reports", "source_names", "start_time", "initial_probability", "oracle_predicate")}
        raw["values"] = world.values.tolist()
        expected = {"normal": digest(raw)}
        if "oracle" in args["methods"].split(","):
            raw = copy.deepcopy(raw)
            text = "Evaluator-only correct mechanism: " + world.oracle_predicate
            raw["reports"].append({"id": "r3", "arrival": 3, "expires": 10, "text": text,
                                   "group": "oracle", "sha256": digest(text.encode()), "issue_time": 3})
            expected["oracle"] = digest(raw)
        result[world.key] = expected
    return result


def registered_options(args):
    options = Options(coefficient=args["coefficient"], cap=args["cap"],
                      adaptive_reliability=not args["constant_reliability"],
                      expiry=not args["no_expiry"], provenance_grouping=not args["no_grouping"],
                      fixed_window=args["fixed_window"])
    if args["domain"] == "real":
        options = replace(options, budget=(5., 4., 1.), periods=(1, 1, 4, 1))
    if args["stress"] == "tight_budget":
        options = replace(options, budget=tuple(v * .5 for v in options.budget))
    if args["stress"] == "source_denial":
        options = replace(options, allowed_sources=(True, True, True, False))
    return digest(asdict(options))


def audit_run(tag, args, protocol):
    folder = ROOT / "runs" / tag
    configuration = json.loads((folder / "configuration.json").read_text())
    marker = json.loads((folder / "complete.json").read_text())
    assert configuration["args"] == args
    assert configuration["source_hashes"] == protocol["source_hashes"]
    assert marker["source_hashes"] == protocol["source_hashes"]
    assert configuration["started_utc"] >= protocol["frozen_utc"]
    origins = source_worlds(args)
    option_digest = registered_options(args)
    assert configuration["world_ids"] == list(origins)
    assert configuration["methods"] == args["methods"].split(",")
    summaries = json.loads((folder / "summary.json").read_text())
    expected = {(key, method) for key in configuration["world_ids"] for method in configuration["methods"]}
    assert len(expected) == len(summaries) == marker["episodes"]
    indexed = {(r["id"], r["method"]): r for r in summaries}
    assert set(indexed) == expected
    observed = set()
    counts = Counter()
    finishes = Counter()
    outcomes = Counter()
    delayed_updates = {}
    token_records = {}
    calibration = []
    numeric = []
    for path in sorted(folder.glob("*.json.gz")):
        with gzip.open(path, "rt") as stream:
            data = json.load(stream)
        summary, world, options = data["summary"], data["world"], data["options"]
        assert summary["id"] == world["key"]
        assert summary["truth"] == world["truth"] and summary["group"] == world["group"]
        assert digest(world) == origins[world["key"]]["oracle" if summary["method"] == "oracle" else "normal"]
        assert digest(options) == option_digest
        counts["world_origins_matched"] += 1
        key = (summary["id"], summary["method"])
        method_tokens = token_records.setdefault(summary["method"], [])
        for generation in data["generations"]:
            cached = bool(generation.get("served_from_cache", False))
            submitted = not cached and generation["finish_reason"] in ("stop", "length")
            method_tokens.append([generation["prompt_tokens"], generation["output_tokens"],
                generation["prompt_tokens"] if submitted else 0,
                generation["output_tokens"] if submitted else 0,
                int(cached), int(generation["finish_reason"] == "context_limit")])
        assert key not in observed
        observed.add(key)
        assert digest(summary) == digest(indexed[key])
        assert world["split"] == args["split"]
        assert len(data["records"]) == options["horizon"] == 12
        report_index = {r["id"]: r for r in world["reports"]}
        requests = {}
        reviews = iter(data["generations"])
        previous_budget = options["budget"]
        previous_knowledge = {}
        for epoch, record in enumerate(data["records"]):
            assert epoch == record["epoch"]
            assert record["budget_before"] == previous_budget
            previous_budget = record["budget_after"]
            assert record["human_override"] is None
            for packet in record["observations"]:
                assert packet["id"] in requests
                assert packet["acquired"] <= packet["requested"] < packet["arrival"] <= epoch
                assert requests[packet["id"]] == (packet["source"], packet["acquired"], packet["arrival"])
                value = world["values"][packet["acquired"]][packet["source"]]
                assert packet["value"] == (None if value < 0 else value)
                if (packet["arrival"] == epoch and packet["value"] is not None
                        and options["adaptive_reliability"]):
                    method_counts = delayed_updates.setdefault(summary["method"], Counter())
                    committed = data["records"][packet["requested"]]["knowledge"]
                    for group in packet["group_forecasts"]:
                        assert group in committed
                        current = previous_knowledge.get(group)
                        if current is None:
                            method_counts["group_removed_before_return"] += 1
                        elif options["expiry"] and current["expires"] <= epoch:
                            method_counts["update_discarded_by_same_epoch_expiry"] += 1
                        else:
                            method_counts["retained_group_packet_updates"] += 1
                            if current["predicate"] != committed[group]["predicate"]:
                                method_counts["different_predicate_from_request"] += 1
            history = [{k: p[k] for k in ("id", "source", "acquired", "arrival", "value")}
                       for p in record["observations"]]
            assert digest(history) == record["history_sha256"]
            for group, claim in record["knowledge"].items():
                report = report_index[claim["report_id"]]
                assert report["arrival"] <= claim["accepted_epoch"] <= epoch
                assert claim["document_sha256"] == report["sha256"]
                begin, end = claim["passage_offsets"]
                assert report["text"][begin:end] == claim["quote"]
                assert 0 < end - begin <= 180
                assert group == (report["group"] if options["provenance_grouping"] else report["id"])
                if options["expiry"]:
                    assert claim["expires"] > epoch
            if record["intervention"] is not None:
                generation = next(reviews)
                finishes[generation["finish_reason"]] += 1
                outcomes[record["intervention"]["reason"]] += 1
                # Rule/oracle messages also serialize the same visible view.
                view = json.loads(generation["messages"][-1]["content"])
                assert set(view) <= VISIBLE_FIELDS
                assert view["epoch"] == epoch
                assert view["episode"] == digest(world["key"])[:12]
                assert view["observations"] == history
                assert view["remaining"] == record["budget_before"]
                available = [r for r in world["reports"] if r["arrival"] <= epoch][-2:]
                assert [r["id"] for r in view["reports"]] == [r["id"] for r in available]
                for report in view["reports"]:
                    assert report["text"] == report_index[report["id"]]["text"]
                if summary["method"] != "oracle":
                    assert all(r["group"] != "oracle" for r in view["reports"])
                counts["visible_views"] += 1
            action = record["action"]
            cost = [0, 0, 0] if action < 0 else [[1, 1, 0], [2, 1, 0], [3, 2, 0], [4, 2, 1]][action]
            numeric.append((record["budget_before"], record["budget_after"], cost))
            if action >= 0:
                assert record["numeric"]["feasible"][action]
                tick = epoch // options["periods"][action] * options["periods"][action]
                packet_id = "ABCD"[action] + ":" + str(tick)
                assert packet_id not in requests
                assert options["allowed_sources"][action]
                arrival = epoch + options["delays"][action]
                assert arrival < options["horizon"]
                if world["domain"] == "real":
                    assert all(p[0] != action for p in requests.values())
                requests[packet_id] = (action, tick, arrival)
                counts["collections"] += 1
            counts["decisions"] += 1
            previous_knowledge = record["knowledge"]
        assert next(reviews, None) is None
        assert summary["probability"] == data["records"][-1]["numeric"]["target_probability"]
        calibration.append((summary["probability"], summary["truth"], summary["brier"], world["initial_probability"]))
        counts["episodes"] += 1
    assert observed == expected
    budgets = tensor(numeric)
    budget_error = float((budgets[:, 0] - budgets[:, 2] - budgets[:, 1]).abs().max())
    assert budget_error < 1e-10 and bool((budgets[:, 1] >= -1e-10).all())
    scores = tensor(calibration)
    score_error = float(((scores[:, 0] - scores[:, 1]).square() - scores[:, 2]).abs().max())
    assert score_error < 1e-12 and bool(((scores[:, 0] >= 0) & (scores[:, 0] <= 1)).all())
    token_summary = {}
    fields = ("logical_input_tokens", "logical_output_tokens", "uncached_request_input_tokens",
              "uncached_request_output_tokens", "cached_reviews", "context_limit_reviews")
    for method, records in token_records.items():
        totals = tensor(records).sum(0).tolist() if records else [0] * len(fields)
        token_summary[method] = {key: int(value) for key, value in zip(fields, totals)}
        token_summary[method]["reviews"] = len(records)
        token_summary[method]["input_tokens_p95"] = (
            float(torch.quantile(tensor(records)[:, 0], .95)) if records else 0.)
    return {**counts, "pass": True, "auditor_sha256": digest((ROOT / "analysis/audit.py").read_bytes()),
            "max_budget_error": budget_error,
            "max_brier_error": score_error, "generation_finish_reasons": dict(finishes),
            "intervention_outcomes": dict(outcomes), "generation_resources_by_method": token_summary,
            "delayed_group_update_counts_by_method": delayed_updates,
            "delayed_group_update_interpretation": "Structural exposure counts, not an effect estimate. Forecasts are keyed by provenance group, so an old predicate's precommitted comparison can adjust a replacement predicate when its packet returns. Same-epoch expiry discards that update before scoring.",
            "token_accounting": "Logical inputs include context-limit requests; uncached-request tokens exclude those failures. Internal vLLM prefix reuse is not measured. These are token counts, not per-arm GPU time.",
            "calibration_prevalence_forecast_brier": float((scores[:, 3] - scores[:, 1]).square().mean())}


def main():
    protocol = json.loads((ROOT / "protocol.json").read_text())
    from study.run import source_hashes, resource_hashes
    assert source_hashes() == protocol["source_hashes"]
    assert resource_hashes() == protocol["resource_hashes"]
    runs = {}
    for tag, args in protocol["registered_runs"].items():
        runs[tag] = audit_run(tag, args, protocol)
        print(tag, runs[tag]["episodes"], "PASS", flush=True)
    result = {"checked_utc": now(), "protocol_sha256": digest(protocol),
              "auditor_sha256": digest((ROOT / "analysis/audit.py").read_bytes()), "pass": True,
              "runs": runs, "scope": "All saved evaluation episodes; record audit complements numerical replay. Exact citation is not semantic entailment."}
    for key in ("episodes", "decisions", "collections", "visible_views", "world_origins_matched"):
        result[key] = sum(r[key] for r in runs.values())
    write_json(ROOT / "results/record_audit.json", result)


if __name__ == "__main__":
    main()
