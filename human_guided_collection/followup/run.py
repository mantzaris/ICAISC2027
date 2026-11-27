"""Checkpointed follow-up runs with shared and interactive annotation controls."""
import argparse
import gzip
import json
import time
from pathlib import Path
from study.common import ROOT, digest, now, write_json, check_deadline
from study.model import Generator
from .data import synthetic, prepare_native
from .engine import Episode
from . import actors

SCIENCE_FILES = ["followup/data.py", "followup/numerics.py", "followup/actors.py", "followup/engine.py", "followup/run.py", "followup/entailment.py"]


def source_hashes():
    paths = SCIENCE_FILES + [str(p.relative_to(ROOT)) for p in sorted((ROOT / "study").glob("*.py"))]
    return {p: digest((ROOT / p).read_bytes()) for p in paths}


def annotations(generator, views, keys, epochs, interactive=False):
    proposals = generator.generate([actors.messages(v, interactive) for v in views],
        [actors.seed(k, e) for k, e in zip(keys, epochs)], schemas=[actors.schema(v) for v in views], max_tokens=384)
    result = []; check_messages = []; check_seeds = []; indices = []
    for index, (record, view, key, epoch) in enumerate(zip(proposals, views, keys, epochs)):
        proposal, status = actors.parse(record, view)
        item = dict(proposal=proposal, status=status, verified=False, generation=record,
                    view_sha256=digest(view), review_epoch=epoch)
        result.append(item)
        if proposal is not None:
            check_messages.append(actors.verification_messages(proposal, view))
            check_seeds.append(actors.seed(key, epoch, 1)); indices.append(index)
    if check_messages:
        checked = generator.generate(check_messages, check_seeds, schema=actors.VERIFY_SCHEMA, max_tokens=160)
        from .entailment import Entailment, pair
        if not hasattr(generator, "content_checker"):
            generator.content_checker = Entailment()
        supported = generator.content_checker.score([pair(result[index]["proposal"], views[index]) for index in indices])
        for index, record, nli in zip(indices, checked, supported):
            result[index].update(verified=actors.verified(record) and nli["accepted"], verifier=record,
                                 generative_supported=actors.verified(record), entailment=nli)
    return result


def shared_annotations(worlds, args, generator_holder):
    directory = ROOT / "runs" / "followup_shared" / args.model
    directory.mkdir(parents=True, exist_ok=True)
    pending = []; result = {}
    model_manifest = "runtime/model_manifest" + ("_secondary" if args.model == "secondary" else "") + ".json"
    signature = digest({p: digest((ROOT / p).read_bytes()) for p in ("followup/actors.py", "followup/data.py", "followup/engine.py",
                        "followup/entailment.py", "followup/nli_manifest.json", model_manifest)})
    for world in worlds:
        episode = Episode(world, "extract")
        for epoch in (0, 4, 8):
            episode.epoch = epoch; view = episode.public_view()
            key = digest([world.key, view, signature, args.model, actors.seed(world.key, epoch)])
            path = directory / (key + ".json.gz")
            if path.exists():
                with gzip.open(path, "rt") as stream: item = json.load(stream)
                if item["view_sha256"] != digest(view): raise RuntimeError("Shared annotation cache mismatch")
                result[(world.key, epoch)] = item
            elif not view["passages"]:
                item = dict(proposal=None, status="no_available_passages", verified=False,
                            view_sha256=digest(view), review_epoch=epoch)
                result[(world.key, epoch)] = item
            else:
                pending.append((world.key, epoch, view, path))
    for start in range(0, len(pending), args.batch):
        check_deadline()
        batch = pending[start:start + args.batch]
        if generator_holder[0] is None: generator_holder[0] = Generator(max_sequences=args.batch, label=args.model)
        produced = annotations(generator_holder[0], [b[2] for b in batch], [b[0] for b in batch], [b[1] for b in batch])
        for (key, epoch, view, path), item in zip(batch, produced):
            with gzip.open(path, "wt") as stream: json.dump(item, stream, allow_nan=False)
            result[(key, epoch)] = item
        print(json.dumps(dict(phase="shared_annotations", completed=min(start + args.batch, len(pending)), total=len(pending), utc=now())), flush=True)
    return result


def variants(args):
    if args.grid:
        specs = [dict(name="sensor_eig", rule="eig", coefficient=0., interaction="none"),
                 dict(name="auto_eig", rule="eig", coefficient=0., interaction="automatic"),
                 dict(name="auto_brier", rule="brier", coefficient=0., interaction="automatic"),
                 dict(name="auto_latent", rule="latent", coefficient=0., interaction="automatic")]
        for rule in ("ipv", "committee", "contraction"):
            grid = (1., 4., 16., 64.) if rule != "contraction" else (.25, 1., 4.)
            for coefficient in grid:
                specs.append(dict(name=f"auto_{rule}_{coefficient:g}", rule=rule, coefficient=coefficient, interaction="automatic"))
        return specs
    coefficient_path = ROOT / "followup/selection.json"
    selected = json.loads(coefficient_path.read_text()) if coefficient_path.exists() else dict(ipv=4., committee=1., contraction=1.)
    all_specs = [dict(name="sensor_eig", rule="eig", coefficient=0., interaction="none"),
        dict(name="rules_eig", rule="eig", coefficient=0., interaction="rules"),
        dict(name="auto_eig", rule="eig", coefficient=0., interaction="automatic"),
        dict(name="auto_brier", rule="brier", coefficient=0., interaction="automatic"),
        dict(name="auto_latent", rule="latent", coefficient=0., interaction="automatic"),
        dict(name="auto_contraction", rule="contraction", coefficient=selected["contraction"], interaction="automatic"),
        dict(name="auto_committee", rule="committee", coefficient=selected["committee"], interaction="automatic"),
        dict(name="auto_ipv", rule="ipv", coefficient=selected["ipv"], interaction="automatic"),
        dict(name="review_ipv", rule="ipv", coefficient=selected["ipv"], interaction="review"),
        dict(name="review_eig", rule="eig", coefficient=0., interaction="review"),
        dict(name="review_list_ipv", rule="ipv", coefficient=selected["ipv"], interaction="list"),
        dict(name="premission_ipv", rule="ipv", coefficient=selected["ipv"], interaction="premission"),
        dict(name="ungated_ipv", rule="ipv", coefficient=selected["ipv"], interaction="automatic", gate=False),
        dict(name="gold_eig", rule="eig", coefficient=0., interaction="gold"),
        dict(name="gold_ipv", rule="ipv", coefficient=selected["ipv"], interaction="gold")]
    names = args.methods.split(",") if args.methods else [s["name"] for s in all_specs if s["interaction"] != "gold"]
    if set(names) - {s["name"] for s in all_specs}: raise ValueError("Unknown method")
    return [s for s in all_specs if s["name"] in names]


def load_worlds(args):
    worlds = synthetic(args.split, args.per_regime) if args.domain == "synthetic" else prepare_native(args.split)
    if args.limit: worlds = worlds[:args.limit]
    return worlds


def run(args):
    check_deadline()
    specs = variants(args)
    if args.domain != "synthetic" and any(s["interaction"] == "gold" for s in specs):
        raise ValueError("Exact semantic labels exist only for synthetic controls")
    if args.split == "evaluation":
        protocol = json.loads((ROOT / "followup/protocol.json").read_text())
        if protocol["source_hashes"] != source_hashes(): raise RuntimeError("Follow-up source changed after freeze")
        for name, expected in protocol["resource_hashes"].items():
            if digest((ROOT / name).read_bytes()) != expected: raise RuntimeError("Frozen resource changed: " + name)
        for name, expected in protocol["raw_sources"].items():
            if digest((ROOT / name).read_bytes()) != expected: raise RuntimeError("Frozen original data changed: " + name)
        if protocol["runs"].get(args.tag) != vars(args): raise RuntimeError("Unregistered follow-up evaluation")
        if protocol["selection"] != json.loads((ROOT / "followup/selection.json").read_text()): raise RuntimeError("Changed selection")
    worlds = load_worlds(args)
    directory = ROOT / "runs" / args.tag; directory.mkdir(parents=True, exist_ok=True)
    config = dict(args=vars(args), variants=specs, source_hashes=source_hashes(), world_ids=[w.key for w in worlds])
    path = directory / "configuration.json"
    if path.exists() and json.loads(path.read_text()) != config: raise RuntimeError("Refusing to mix configurations")
    write_json(path, config)
    holder = [None]
    shared = shared_annotations(worlds, args, holder) if any(s["interaction"] in ("automatic", "premission") for s in specs) else {}
    pending = []; summaries = []
    for world in worlds:
        for spec in specs:
            path = directory / (digest([world.key, spec["name"]])[:24] + ".json.gz")
            if path.exists():
                with gzip.open(path, "rt") as stream: summaries.append(json.load(stream)["summary"])
            else: pending.append((world, spec, path))
    for start in range(0, len(pending), args.batch):
        check_deadline(); started = time.monotonic()
        batch = pending[start:start + args.batch]
        episodes = [Episode(world, **spec) for world, spec, _ in batch]
        for epoch in range(12):
            requests = []; keys = []; indices = []; chosen = {}
            for index, episode in enumerate(episodes):
                episode.receive()
                if epoch not in (0, 4, 8): continue
                mode = episode.interaction
                if mode == "automatic" or (mode == "premission" and epoch == 0):
                    chosen[index] = shared[(episode.world.key, epoch)]
                elif mode == "rules":
                    proposal = actors.rule_proposal(episode.public_view())
                    chosen[index] = dict(proposal=proposal, status="lexical" if proposal else "abstained", verified=True, review_epoch=epoch)
                elif mode == "gold":
                    labels = {r["id"]: r["semantic_label"] for r in episode.world.reports}
                    proposal = actors.gold_proposal(episode.public_view(), labels)
                    chosen[index] = dict(proposal=proposal, status="exact_text_semantics" if proposal else "abstained",
                                         verified=True, review_epoch=epoch)
                elif mode in ("review", "list"):
                    view = episode.public_view(True, "list" if mode == "list" else "graph")
                    if view["passages"]:
                        requests.append(view); keys.append(episode.world.key); indices.append(index)
                    else:
                        chosen[index] = dict(proposal=None, status="no_available_passages", verified=False, review_epoch=epoch)
            if requests:
                if holder[0] is None: holder[0] = Generator(max_sequences=args.batch, label=args.model)
                responses = annotations(holder[0], requests, keys, [epoch] * len(requests), True)
                chosen.update(zip(indices, responses))
            for index, episode in enumerate(episodes): episode.step(chosen.get(index))
        for (world, spec, path), episode in zip(batch, episodes):
            summary = episode.result()
            record = dict(summary=summary, spec=spec, world=dict(key=world.key, values=world.values.tolist(), truth=world.truth,
                          reports=world.reports, split=world.split, group=world.group, domain=world.domain, context=world.context,
                          source_names=world.source_names, start_time=world.start_time),
                          records=episode.records, annotations=episode.annotations)
            temporary = path.with_suffix(".partial")
            with gzip.open(temporary, "wt") as stream: json.dump(record, stream, allow_nan=False)
            temporary.replace(path); summaries.append(summary)
        write_json(directory / "summary.json", summaries)
        checkpoint = dict(updated_utc=now(), completed=len(summaries), total=len(worlds) * len(specs),
                          last_batch_seconds=time.monotonic() - started,
                          fresh_generations=holder[0].fresh_calls if holder[0] else 0,
                          fresh_tokens=holder[0].fresh_tokens if holder[0] else 0)
        write_json(directory / "checkpoint.json", checkpoint); print(json.dumps(checkpoint), flush=True)
    write_json(directory / "summary.json", summaries)
    write_json(directory / "complete.json", dict(completed_utc=now(), episodes=len(summaries), source_hashes=source_hashes()))
    print("COMPLETE", args.tag, len(summaries), flush=True)


def parser():
    p = argparse.ArgumentParser(); p.add_argument("--tag", required=True)
    p.add_argument("--split", choices=["development", "evaluation"], default="development")
    p.add_argument("--domain", choices=["synthetic", "real"], default="synthetic")
    p.add_argument("--per-regime", type=int, default=8); p.add_argument("--limit", type=int, default=0)
    p.add_argument("--batch", type=int, default=48); p.add_argument("--grid", action="store_true")
    p.add_argument("--model", choices=["primary", "secondary"], default="primary")
    p.add_argument("--methods", default="")
    return p


if __name__ == "__main__": run(parser().parse_args())
