"""Independent reconstruction of actor inputs, claims, scores and all actions."""
import argparse
import gzip
import json
import torch
from study.common import ROOT, digest, now, tensor, write_json, check_deadline
from .run import parser as run_parser, load_worlds, source_hashes
from .engine import Episode
from . import actors


def difference(a, b):
    if isinstance(a, dict):
        if not isinstance(b, dict) or set(a) != set(b): raise AssertionError("Record keys differ")
        return max([difference(a[k], b[k]) for k in a] + [0.])
    if isinstance(a, list):
        if not isinstance(b, list) or len(a) != len(b): raise AssertionError("Array lengths differ")
        if a and all(isinstance(v, (int, float, bool)) for v in a):
            return float((tensor(a) - tensor(b)).abs().max())
        return max([difference(x, y) for x, y in zip(a, b)] + [0.])
    if isinstance(a, (float, int)) and not isinstance(a, bool): return float((tensor(a) - tensor(b)).abs())
    if a != b: raise AssertionError(f"Non-numerical replay mismatch: {a!r} versus {b!r}")
    return 0.


def replay(tag):
    directory = ROOT / "runs" / tag
    configuration = json.loads((directory / "configuration.json").read_text())
    if configuration["source_hashes"] != source_hashes(): raise RuntimeError("Different scientific source")
    args = argparse.Namespace(**configuration["args"])
    worlds = {w.key: w for w in load_worlds(args)}
    expected = {(key, spec["name"]) for key in worlds for spec in configuration["variants"]}
    observed = set(); maximum = 0.; decisions = 0; actor_inputs = 0; citations = 0
    origins = 0; common = {}; paths = {}; summaries = []
    for index, path in enumerate(sorted(directory.glob("*.json.gz"))):
        if index % 200 == 0: check_deadline(reserve_minutes=35)
        with gzip.open(path, "rt") as stream: saved = json.load(stream)
        key = saved["summary"]["id"]; method = saved["summary"]["method"]
        pair = (key, method)
        if pair in observed or pair not in expected: raise AssertionError("Duplicate or unregistered rollout")
        observed.add(pair); world = worlds[key]
        actual_world = dict(key=world.key, values=world.values.tolist(), truth=world.truth, reports=world.reports,
                            split=world.split, group=world.group, domain=world.domain, context=world.context,
                            source_names=world.source_names, start_time=world.start_time)
        if actual_world != saved["world"]: raise AssertionError("World does not match its registered data origin")
        origins += 1
        episode = Episode(world, **saved["spec"])
        annotations = {a["review_epoch"]: a for a in saved["annotations"]}
        if len(annotations) != len(saved["annotations"]): raise AssertionError("Duplicate review")
        for epoch in range(12):
            episode.receive(); item = annotations.get(epoch)
            if item is not None:
                mode = episode.interaction
                interactive = mode in ("review", "list")
                view = episode.public_view(interactive, "list" if mode == "list" else "graph")
                if "view_sha256" in item and item["view_sha256"] != digest(view): raise AssertionError("Actor view mismatch")
                if "generation" in item:
                    if item["generation"]["messages"] != actors.messages(view, interactive): raise AssertionError("Actor messages mismatch")
                    if item["generation"]["seed"] != actors.seed(key, epoch): raise AssertionError("Actor seed mismatch")
                    proposed, status = actors.parse(item["generation"], view)
                    if proposed != item["proposal"] or status != item["status"]: raise AssertionError("Proposal parse mismatch")
                    actor_inputs += 1
                    if "verifier" in item:
                        if item["verifier"]["messages"] != actors.verification_messages(proposed, view): raise AssertionError("Verifier messages mismatch")
                        from .entailment import pair as entailment_pair
                        nli = item["entailment"]; inputs = entailment_pair(proposed, view)
                        if nli["pair_sha256"] != digest(inputs) or [nli["premise"], nli["hypothesis"]] != inputs:
                            raise AssertionError("NLI inputs mismatch")
                        if nli["threshold"] != .70 or nli["accepted"] != (nli["probabilities"]["entailment"] >= .70):
                            raise AssertionError("NLI decision mismatch")
                        expected_verdict = actors.verified(item["verifier"]) and nli["accepted"]
                        if item["verified"] != expected_verdict: raise AssertionError("Semantic verdict mismatch")
                        actor_inputs += 1
                elif mode == "rules":
                    if item["proposal"] != actors.rule_proposal(view): raise AssertionError("Rule proposal mismatch")
                elif mode == "gold":
                    if item["proposal"] != actors.gold_proposal(view, {r["id"]: r["semantic_label"] for r in world.reports}):
                        raise AssertionError("Exact report-semantic control mismatch")
                elif item["status"] == "no_available_passages":
                    if view["passages"]: raise AssertionError("Available reports were hidden")
                if mode == "automatic":
                    signature = digest({k: item[k] for k in ("proposal", "status", "verified", "review_epoch")})
                    common_key = (key, epoch)
                    if common_key in common and common[common_key] != signature: raise AssertionError("Equation arms did not receive identical annotations")
                    common[common_key] = signature
            regenerated = episode.step(item)
            maximum = max(maximum, difference(saved["records"][epoch], regenerated))
            if maximum > 1e-10: raise AssertionError("Numerical replay tolerance exceeded")
            if min(regenerated["budget_after"]) < 0: raise AssertionError("Resource overspend")
            if regenerated["action"] >= 0 and epoch not in (0, 2, 4, 6, 8, 10): raise AssertionError("Action outside access window")
            if any(o["arrival"] > epoch for o in regenerated["observations"]): raise AssertionError("Future measurement exposed")
            for claim in regenerated["knowledge"].values():
                report = next(r for r in world.reports if r["id"] == claim["report_id"])
                if report["arrival"] > epoch: raise AssertionError("Future report exposed")
                a, b = claim["passage_offsets"]
                if report["text"][a:b] != claim["quote"]: raise AssertionError("Citation mismatch")
                citations += 1
            decisions += 1
        maximum = max(maximum, difference(saved["summary"], episode.result()))
        summaries.append(episode.result())
        paths[pair] = [r["action"] for r in episode.records]
        if (index + 1) % 200 == 0:
            checkpoint = dict(updated_utc=now(), tag=tag, completed=index + 1, total=len(expected), maximum_error=maximum)
            write_json(ROOT / "followup/results" / (tag + "_replay_checkpoint.json"), checkpoint)
            print(json.dumps(checkpoint), flush=True)
    if observed != expected: raise AssertionError("Incomplete replay coverage")
    stored = {(r["id"], r["method"]): r for r in json.loads((directory / "summary.json").read_text())}
    if len(stored) != len(summaries): raise AssertionError("Summary coverage mismatch")
    for row in summaries: maximum = max(maximum, difference(stored[(row["id"], row["method"])], row))
    # With shared annotations, identical paths must yield identical predictions.
    identity_checks = 0
    automatic = [s["name"] for s in configuration["variants"] if s["interaction"] == "automatic" and s.get("gate", True)]
    if "auto_eig" in automatic:
        for key in worlds:
            for method in automatic:
                if paths[(key, method)] == paths[(key, "auto_eig")]:
                    if stored[(key, method)]["probability"] != stored[(key, "auto_eig")]["probability"]:
                        raise AssertionError("Same-path shared-extraction inference differs")
                    identity_checks += 1
    result = dict(pass_=maximum <= 1e-10, completed_utc=now(), tag=tag, rollouts=len(observed), decisions=decisions,
                  actor_inputs=actor_inputs, citation_checks=citations, origins=origins, maximum_error=maximum,
                  same_path_inference_checks=identity_checks, common_annotation_states=len(common),
                  source_hashes=source_hashes(), summary_sha256=digest((directory / "summary.json").read_bytes()))
    result["pass"] = result.pop("pass_")
    write_json(ROOT / "followup/results" / (tag + "_replay.json"), result)
    print(json.dumps({k: v for k, v in result.items() if k != "source_hashes"}), flush=True)
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(); p.add_argument("tags", nargs="+"); args = p.parse_args()
    results = [replay(tag) for tag in args.tags]
    if len(results) > 1:
        write_json(ROOT / "followup/results/replay_all.json", dict(completed_utc=now(), runs=results,
            **{"pass": all(r["pass"] for r in results)}, rollouts=sum(r["rollouts"] for r in results),
            decisions=sum(r["decisions"] for r in results), actor_inputs=sum(r["actor_inputs"] for r in results),
            maximum_error=max(r["maximum_error"] for r in results)))
