"""Checkpointed CUDA experiments; agent and evaluator records are separated."""
import argparse
import gzip
import hashlib
import json
import os
import platform
import shutil
import random
import time
from dataclasses import replace
from pathlib import Path

import torch

from .acquisition import choose, decision_belief
from .baseline import filtered_belief
from .baseline_recent import tempered_belief, FEEDBACK_METHODS
from .config import ALL_METHODS, METHODS, REGIMES, Scenario
from .metrics import sustained_recovery
from .memory import memory_record, parse_belief, prompt_messages
from .model import GenerativeModel
from .simulator import Episode, World
from .telemetry import Telemetry


def source_hash(root):
    h = hashlib.sha256()
    for path in sorted((root / "src").glob("*.py")):
        h.update(path.name.encode())
        h.update(path.read_bytes())
    return h.hexdigest()


def parse_seeds(text):
    if ":" in text:
        start, stop = map(int, text.split(":"))
        return list(range(start, stop))
    return [int(x) for x in text.split(",")]


def summarize(episode, predictions, errors, invalid, runtime):
    p = torch.stack(predictions)
    loss = torch.stack(errors)
    t = torch.arange(len(loss), device="cuda")
    onset = episode.world.onset
    post = (t >= onset) & (t < onset + 24)
    recovery,censor = sustained_recovery(loss,onset)
    draws = [r["action"] for r in episode.records]
    diagnostic_times = [i for i, action in enumerate(draws) if action == 3]
    result = {"method": episode.method, "regime": episode.world.regime, "world_seed": episode.world.seed,
              "horizon": len(loss), "event_epoch": onset, "fault_source": episode.world.fault_source,
              "mean_brier": float(loss.mean().item()), "post_brier": float(loss[post].mean().item()) if bool(post.any().item()) else None,
              "pre_brier": float(loss[t < onset].mean().item()), "recovery_time": recovery,
              "recovered": recovery is not None, "recovery_censor": censor,
              "resources_spent": (episode.initial_resources - episode.resources).tolist(),
              "diagnostic_count": len(diagnostic_times),
              "first_diagnostic_epoch": diagnostic_times[0] if diagnostic_times else None,
              "first_post_diagnostic_delay": next((t-onset for t in diagnostic_times if t >= onset), None),
              "invalid_outputs": invalid, "allocated_batch_seconds": runtime,
              "source_counts": [draws.count(s) for s in range(4)],
              "wait_count": draws.count(-1), "config": episode.config.to_dict()}
    return result


def run_batch(model, specs, config, run_dir, max_epochs, decode_offset, bed_threshold):
    episodes, files, predictions, errors, invalid, elapsed = [], [], [], [], [], []
    for seed, regime, method in specs:
        episode_config = config
        if method == "no_age":
            episode_config = replace(config, remove_age_decay=True)
        if method == "no_centering":
            episode_config = replace(config, remove_noise_centering=True)
        e = Episode(World(seed, regime, episode_config), method)
        label = f"{regime}_{seed}_{method}"
        folder = run_dir / label
        folder.mkdir(parents=True, exist_ok=True)
        if (folder / "summary.json").exists():
            continue
        # Rerun incomplete episodes under the declared seed, preserving old attempts.
        for name in ("agent.jsonl.gz", "evaluation.jsonl.gz"):
            path = folder / name
            if path.exists():
                path.rename(folder / (name + f".interrupted_{time.time_ns()}"))
        files.append((folder, gzip.open(folder / "agent.jsonl.gz", "wt"), gzip.open(folder / "evaluation.jsonl.gz", "wt")))
        episodes.append(e)
        predictions.append([])
        errors.append([])
        invalid.append(0)
        elapsed.append(0.0)
    if not episodes:
        return
    try:
        for epoch in range(min(max_epochs or config.horizon, config.horizon)):
            for e in episodes:
                e.epoch = epoch
                e.receive()
            refresh = epoch % config.belief_period == 0
            outputs = model.generate_beliefs(episodes, decode_offset=decode_offset) if refresh else [
                {"text": None, "finish_reason": "reused_belief", "prompt_tokens": 0, "output_tokens": 0,
                 "batch_seconds": 0.0, "batch_size": len(episodes), "belief_generated_epoch": epoch - epoch % config.belief_period}
                for _ in episodes]
            for j, (e, output) in enumerate(zip(episodes, outputs)):
                old_note = e.previous_note
                view, memory = e.policy_view(), memory_record(e)
                parse_error = None
                try:
                    if refresh:
                        belief, revision, evidence = parse_belief(output["text"], e)
                    else:
                        belief, revision, evidence = e.previous_belief, old_note, []
                    if output["finish_reason"] == "length":
                        raise ValueError("Output hit the generation limit")
                except (ValueError, KeyError, TypeError, json.JSONDecodeError) as exc:
                    belief, revision, evidence = e.previous_belief, old_note, []
                    parse_error = str(exc)
                    invalid[j] += 1
                filter_record = None
                if e.method in ("bed_recent",)+FEEDBACK_METHODS and parse_error is None:
                    belief, filter_record = tempered_belief(belief,e,model,half_life=e.config.bed_half_life)
                elif e.method in ("bed", "bed_cost", "bed_soft") and parse_error is None:
                    belief, filter_record = filtered_belief(belief, e, model, threshold=bed_threshold,
                                                            soft=e.method == "bed_soft")
                base_belief = belief
                # A shared fixed support floor prevents exact LLM point masses
                # from making every future acquisition score identically zero.
                belief, reopening = decision_belief(e, base_belief)
                action, trace = choose(e, belief, model.likelihoods(e))
                if parse_error is not None:
                    action = -1
                    trace["selection_rule"] = "invalid_output_wait"
                state_probability = belief[1].sum()
                truth = e.world.evaluator(epoch)
                loss = (state_probability - truth["true_state"]).square()
                forecast_id = f"{e.world.seed}:{e.method}:{epoch}"
                record = {"epoch": epoch, "forecast_id": forecast_id, "view": view, "memory": memory,
                          "generation": output, "parse_error": parse_error,
                          "belief": belief.tolist(), "base_belief": base_belief.tolist(),
                          "reopening": reopening, "revision": revision, "evidence": evidence,
                          "baseline_filter": filter_record, "trace": trace, "action": action}
                e.records.append({"action": action})
                if action >= 0:
                    e.request(action, trace["forecast_one"][action], forecast_id)
                e.previous_belief, e.previous_note = base_belief, revision
                predictions[j].append(state_probability)
                errors[j].append(loss)
                elapsed[j] += output["batch_seconds"] / output["batch_size"]
                files[j][1].write(json.dumps(record, separators=(",", ":")) + "\n")
                files[j][2].write(json.dumps({"epoch": epoch, **truth, "probability_one": float(state_probability.item()),
                                             "brier": float(loss.item())}, separators=(",", ":")) + "\n")
            if epoch % 8 == 0:
                for _, agent, evaluator in files:
                    agent.flush()
                    evaluator.flush()
                print(json.dumps({"event": "progress", "epoch": epoch, "episodes": len(episodes),
                                  "batch_seconds": outputs[0]["batch_seconds"],
                                  "invalid": sum(invalid)}), flush=True)
        for j, e in enumerate(episodes):
            summary = summarize(e, predictions[j], errors[j], invalid[j], elapsed[j])
            files[j][0].joinpath("summary.json").write_text(json.dumps(summary, indent=2) + "\n")
            print(json.dumps({"event": "episode_complete", **{k: summary[k] for k in ("method", "regime", "world_seed", "post_brier", "invalid_outputs", "resources_spent")}}), flush=True)
    finally:
        for _, agent, evaluator in files:
            agent.close()
            evaluator.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--run-id", required=True)
    parser.add_argument("--phase", choices=["development", "evaluation", "stress"], default="development")
    parser.add_argument("--seeds", default="12000:12002")
    parser.add_argument("--regimes", default=",".join(REGIMES))
    parser.add_argument("--methods", default="aggregate,attributed,proposed,bed_cost")
    parser.add_argument("--config")
    parser.add_argument("--batch-episodes", type=int, default=16)
    parser.add_argument("--max-epochs", type=int)
    parser.add_argument("--likelihood-mode", choices=["logits", "numeric"], default="logits")
    parser.add_argument("--decode-offset", type=int, default=0)
    parser.add_argument("--bed-threshold", type=float, default=0.02)
    parser.add_argument("--compiled", action="store_true")
    parser.add_argument("--reference-smoke", action="store_true")
    args = parser.parse_args()
    if set(args.methods.split(','))-set(ALL_METHODS): raise ValueError('Unknown method')
    root = Path(__file__).resolve().parents[1]
    config = Scenario(**json.loads(Path(args.config).read_text())) if args.config else Scenario()
    if args.phase != "development" and not (root / "preregistration.md").exists():
        raise RuntimeError("Evaluation is locked until the protocol is preregistered")
    run_dir = root / "runs" / args.run_id
    run_dir.mkdir(parents=True, exist_ok=True)
    manifest = {"arguments": vars(args), "source_sha256": source_hash(root), "config": config.to_dict(),
                "python": platform.python_version(), "torch": torch.__version__, "started_unix": time.time()}
    old_path = run_dir / "manifest.json"
    if old_path.exists():
        old = json.loads(old_path.read_text())
        if old["source_sha256"] != manifest["source_sha256"] or old["arguments"] != manifest["arguments"]:
            raise RuntimeError("Cannot mix changed code or arguments in an existing run")
    snapshot = run_dir / "source_snapshot"
    snapshot.mkdir(exist_ok=True)
    for source_file in (root / "src").glob("*.py"):
        shutil.copy2(source_file, snapshot / source_file.name)
    telemetry = Telemetry(run_dir / "telemetry.jsonl").start()
    model = GenerativeModel(root, max_sequences=args.batch_episodes, eager=not args.compiled)
    model.build_likelihood_table(args.likelihood_mode)
    if args.reference_smoke:
        from runtime.reference_checks import run_checks
        run_checks(model)
    manifest.update({"model": model.manifest, "likelihood": model.table_manifest})
    old_path.write_text(json.dumps(manifest, indent=2) + "\n")
    specs = []
    for seed in parse_seeds(args.seeds):
        for regime in args.regimes.split(","):
            actual_seed = seed + REGIMES.index(regime) * 100000
            for method in args.methods.split(","):
                specs.append((actual_seed, regime, method))
    random.Random(6841).shuffle(specs)
    for start in range(0, len(specs), args.batch_episodes):
        run_batch(model, specs[start:start+args.batch_episodes], config, run_dir, args.max_epochs,
                  args.decode_offset, args.bed_threshold)
    telemetry.close()
    print(json.dumps({"event": "run_complete", "run_id": args.run_id, "episodes": len(specs)}), flush=True)


if __name__ == "__main__":
    main()
