"""Frozen held-out inventories, complete episodes, exact replay, and trace selection."""
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict
import copy
import gzip
import json
from pathlib import Path
import pickle
import time

import numpy as np
import torch

from .common import Shard, canonical, digest, evidence_root, file_hash, keyed_rng, write_json
from .data import acquire, historical_world, registry
from .design import calibrated_world, world_pairs
from .generative import LocalGenerator
from .labeling import label_pairs, load_labels
from .models import (ConditionalModel, JointStudent, action_order, intervention_ledger,
                     rule_probabilities, sample_distribution)
from .pilot import AXES
from .protocol import project_root, require_test
from .simulator import Profile, SKILLS, rollout
from .training import METHODS, predict_neural

ALL_METHODS = ("R", "C", "D", "K", "BT", "P", "P_syn", "shuffle")


def write_gzip(path, value):
    path = Path(path)
    temporary = path.with_suffix(".tmp")
    with gzip.open(temporary, "wb", compresslevel=6) as stream:
        stream.write(canonical(value))
    temporary.replace(path)


def read_gzip(path):
    with gzip.open(path, "rb") as stream:
        return json.load(stream)


def definitions():
    root = project_root()
    return (json.loads((root / "configs/calibration.json").read_text()),
            json.loads((root / "configs/profiles.json").read_text()))


def test_worlds(config, data_config):
    calibration, _ = definitions()
    synthetic = [calibrated_world(config["seed"], f"test:S:{i}", calibration,
                                  ("drainage", "tree", "mixed")[i % 3]) for i in range(50)]
    historical = [historical_world(day, "test", data_config) for day in registry(data_config)["splits"]["test"]]
    return synthetic, historical


def synthetic_test_pairs(worlds, profiles, seed, adapter):
    """All 50 worlds contribute; 30 numeric pairs/axis and 15/secondary kind."""
    result, primary_cursor = [], 0
    for i, world in enumerate(worlds):
        secondary = int(i < 30)
        rows = world_pairs(world, profiles, "test", 3, seed, adapter, secondary, primary_cursor)
        primary_cursor += 3 - secondary
        if secondary:
            row = rows[-1]
            first = copy.deepcopy(row["observations"][0])
            second = copy.deepcopy(first)
            if i % 2:
                row["axis"] = "policy"
                first["profile"]["policy"] = "standard"
                second["profile"]["policy"] = "verify_stale"
            else:
                row["axis"] = "information"
                for r in second["requests"]:
                    r["urgency"] = None
                for e in second["evidence"]:
                    e.update(value=None, missing=True, intervention="secondary_mask_all_urgency")
            row["observations"] = [first, second]
        result.extend(rows)
    counts = {axis: sum(p["axis"] == axis for p in result) for axis in (*AXES, "information", "policy")}
    if counts != {**{a: 30 for a in AXES}, "information": 15, "policy": 15}:
        raise RuntimeError(f"Unbalanced prospective test inventory: {counts}")
    return result


def closed_profiles():
    # The plan specifies compound scenarios: these are not single-factor effects.
    return [Profile("nominal", information_loss=0.1),
            Profile("distracted", distraction=1.0, information_loss=0.1),
            Profile("novice_slow", proficiency=0.0, latency=1.0, information_loss=0.1),
            Profile("reduced_information_priority", priority=1.0, information_loss=0.3)]


def episode_tasks(worlds, historical, seed):
    rows = []
    for stratum, adapter, values in (("S_A", "A", worlds[:30]), ("S_B", "B", worlds[:30]), ("H_A", "A", historical)):
        for i, world in enumerate(values):
            for profile in closed_profiles():
                for replicate in range(2):
                    # Fifteen registered batch-one episodes, five per stratum.
                    single = i < 5 and profile.profile_id == "nominal" and replicate == 0
                    block = i if single else int(digest([seed, stratum, world.world_id, profile.profile_id, replicate, "timing_block"])[:8], 16) % 5
                    rows.append(dict(stratum=stratum, adapter=adapter, world=world, profile=profile,
                                     replicate=replicate, block=block, mode="batch1" if single else "batch4"))
    return rows


def predictor(method, seed, device="cuda"):
    selection = json.loads((evidence_root() / "training/selection.json").read_text())
    if method == "R":
        return lambda obs: np.asarray([rule_probabilities(o) for o in obs]), dict(method=method, checkpoint_sha256=None)
    entry = next(e for e in selection["methods"][method]["final"] if e["seed"] == seed)
    if file_hash(entry["checkpoint"]) != entry["checkpoint_sha256"]:
        raise RuntimeError("Frozen checkpoint changed")
    if method == "BT":
        with open(entry["checkpoint"], "rb") as stream:
            model = pickle.load(stream)
        return model.predict, entry
    model = (ConditionalModel() if method == "C" else JointStudent()).to(device)
    saved = torch.load(entry["checkpoint"], map_location=device, weights_only=False)
    model.load_state_dict(saved["state_dict"])
    model.eval()
    return lambda obs: predict_neural(model, obs), entry


def episode_id(task, method, seed):
    return digest([task["stratum"], task["world"].world_id, task["profile"].profile_id, task["replicate"], method, seed])[:24]


def execute_episode(task, method, seed, predict=None, model_info=None, generator=None):
    eid = episode_id(task, method, seed)
    root = evidence_root() / "episodes" / method
    shard = Shard(root, eid, dict(world_hash=digest(asdict(task["world"])), profile=asdict(task["profile"]),
                  replicate=task["replicate"], adapter=task["adapter"], method=method, seed=seed,
                  model_hash=(model_info or {}).get("checkpoint_sha256")))
    if not shard.start():
        return json.loads((shard.directory / "summary.json").read_text())
    components = dict(prediction_seconds=0.0, ledger_seconds=0.0)
    def operator(obs, rng):
        t0 = time.perf_counter()
        if generator is not None:
            action, delay, extras = generator.decision(obs, f"closed:T:{eid}:{obs['time']}",
                                int(digest([eid, obs["time"], "reference_decision"])[:8], 16))
        else:
            p = predict([obs])[0]
            # Numerical roundoff is normalized, with no change to the mask.
            p = np.asarray(p, dtype=np.float64)
            p /= p.sum()
            action, delay, extras = sample_distribution(obs, p, rng)
            extras.update(model_hash=(model_info or {}).get("checkpoint_sha256"), seed=seed,
                          rule_version="dispatch-v1", prompt_hash=digest((project_root() / "prompts/teacher.txt").read_bytes()))
        components["prediction_seconds"] += time.perf_counter() - t0
        if method == "P":
            t1 = time.perf_counter()
            extras["ledger"] = intervention_ledger(obs, action, predict)
            components["ledger_seconds"] += time.perf_counter() - t1
        return action, delay, extras
    start = time.perf_counter()
    trajectory = rollout(task["world"], task["profile"], operator, task["adapter"], task["replicate"])
    elapsed = time.perf_counter() - start
    replay_start = time.perf_counter()
    replay = rollout(task["world"], task["profile"], None, task["adapter"], task["replicate"], saved=trajectory["records"])
    replay_ok = digest(replay["events"]) == digest(trajectory["events"]) and replay["outcomes"] == trajectory["outcomes"]
    if not replay_ok:
        write_gzip(shard.directory / "failed_replay.json.gz", replay)
        raise AssertionError("Exact saved-decision replay failed; preserve and diagnose")
    summary = dict(episode_id=eid, stratum=task["stratum"], world_id=task["world"].world_id,
                   cluster_id=task["world"].cluster_id, adapter=task["adapter"], method=method, seed=seed,
                   profile=task["profile"].profile_id, replicate=task["replicate"], block=task["block"], mode=task["mode"],
                   decisions=len(trajectory["records"]), seconds=elapsed, replay_seconds=time.perf_counter()-replay_start,
                   replay_ok=replay_ok, **components, **trajectory["outcomes"],
                   mean_visible_queue=float(np.mean([len(r["observation"]["requests"]) for r in trajectory["records"]])),
                   invalid_decisions=sum(not r["extras"].get("valid", True) for r in trajectory["records"]))
    write_gzip(shard.directory / "trajectory.json.gz", trajectory)
    write_json(shard.directory / "summary.json", summary)
    shard.finish(["trajectory.json.gz", "summary.json"], decisions=summary["decisions"], exact_replay=replay_ok)
    return summary


def run_episode_inventory(tasks, method, seed, config, predict=None, info=None, generator=None):
    results, blocks = [], []
    for mode in ("batch1", "batch4"):
        for block in range(5):
            cohort = [t for t in tasks if t["mode"] == mode and t["block"] == block]
            # Persisted per-episode elapsed times remain valid after restart;
            # aggregate wall time is measured only for a wholly fresh block.
            fresh = all(not (evidence_root()/"episodes"/method/episode_id(t, method, seed)/"manifest.json").exists() for t in cohort)
            torch.cuda.synchronize()
            start = time.perf_counter()
            cpu_start = time.process_time()
            call = lambda task: execute_episode(task, method, seed, predict, info, generator)
            if mode == "batch1":
                rows = [call(t) for t in cohort]
            else:
                with ThreadPoolExecutor(max_workers=4) as pool:
                    rows = list(pool.map(call, cohort))
            torch.cuda.synchronize()
            elapsed = time.perf_counter() - start
            # Scientific online timings exclude replay, archival I/O, and
            # orchestration; these are reported separately. Batch throughput is
            # additionally measured with the full integrity pipeline included.
            result = dict(method=method, seed=seed, mode=mode, block=block, episodes=len(rows),
                          full_pipeline_seconds=elapsed, timing_valid=fresh,
                          process_cpu_seconds=time.process_time()-cpu_start,
                          episode_seconds=sum(r["seconds"] for r in rows),
                          ledger_seconds=sum(r["ledger_seconds"] for r in rows),
                          prediction_seconds=sum(r["prediction_seconds"] for r in rows),
                          episode_ids=[r["episode_id"] for r in rows])
            path = evidence_root()/"timing"/f"{method}_{seed}_{mode}_{block}.json"
            if not path.exists():
                write_json(path, result)
            else:
                previous = json.loads(path.read_text())
                if previous["episode_ids"] != result["episode_ids"]:
                    raise RuntimeError("Timing cohort changed")
                result = previous
            results.extend(rows)
            blocks.append(result)
            measured_cpu = sum(json.loads(p.read_text()).get("process_cpu_seconds",0)
                               for p in (evidence_root()/"timing").glob("*.json"))
            if measured_cpu > config["resources"]["simulation_cpu_core_hours_max"]*3600:
                raise RuntimeError("Measured episode/replay CPU budget exhausted; retain partial inventory")
            print(json.dumps({"episodes_complete": method, "seed": seed, "mode": mode, "block": block, "count": len(rows), "seconds": elapsed}), flush=True)
    return results, blocks


def warmup(config, predict=None, generator=None):
    calibration, _ = definitions()
    world = calibrated_world(config["seed"], "development:timing_warmup", calibration)
    def operator(obs, rng):
        if generator is not None:
            return generator.decision(obs, f"warmup:T:{obs['time']}", int(digest([config["seed"], obs["time"], "warmup"])[:8], 16))
        p = np.asarray(predict([obs])[0], dtype=float)
        return sample_distribution(obs, p / p.sum(), rng)
    rollout(world, Profile("warmup"), operator)


def reference(config, data_config, endpoint):
    require_test(config)
    acquire(data_config, "test", project_root()/"results/manifests")
    worlds, historical = test_worlds(config, data_config)
    _, profiles = definitions()
    for adapter in ("A", "B"):
        pairs = synthetic_test_pairs(worlds, profiles, config["seed"], adapter)
        label_pairs(pairs, 16, config, f"test_{adapter}", endpoint)
    pairs = [p for w in historical for p in world_pairs(w, profiles, "test", 4, config["seed"])]
    label_pairs(pairs, 16, config, "test_H", endpoint)
    tasks = episode_tasks(worlds, historical, config["seed"])
    generator = LocalGenerator("teacher", "closed_reference", config, endpoint)
    warmup(config, generator=generator)
    rows, timings = run_episode_inventory(tasks, "T", 0, config, generator=generator)
    write_json(evidence_root()/"evaluation/reference.json", dict(episodes=rows, timing=timings))
    write_json(project_root()/"results/manifests/reference.json", dict(status="complete", episodes=len(rows),
               test_probe_pairs=380, reference_samples=12160, exact_replay=all(r["replay_ok"] for r in rows)))


def compact(config, data_config):
    require_test(config)
    worlds, historical = test_worlds(config, data_config)
    tasks = episode_tasks(worlds, historical, config["seed"])
    rows = []
    for method in ALL_METHODS:
        for seed in (config["student_seeds"][:1] if method in ("R", "BT") else config["student_seeds"]):
            predict, info = predictor(method, seed)
            warmup(config, predict=predict)
            result, _ = run_episode_inventory(tasks, method, seed, config, predict=predict, info=info)
            rows.extend(result)
            del predict
            torch.cuda.empty_cache()
    write_json(evidence_root()/"evaluation/compact.json", dict(episodes=rows))
    for stage in ("test_A", "test_B", "test_H"):
        pairs, q, samples = load_labels(stage)
        observations = [o for p in pairs for o in p["observations"]]
        predictions = []
        for method in ALL_METHODS:
            values = []
            for seed in (config["student_seeds"][:1] if method in ("R", "BT") else config["student_seeds"]):
                predict, _ = predictor(method, seed)
                values.append(predict(observations).reshape(-1, 2, 8, 4))
                del predict
            predictions.append(values * 3 if len(values) == 1 else values)
        path = evidence_root()/"evaluation"/f"{stage}_predictions.npz"
        np.savez_compressed(path, predictions=np.array(predictions), q=q, samples=samples)
        write_json(path.with_suffix(".json"), dict(methods=ALL_METHODS, pairs=pairs, sha256=file_hash(path)))
    select_traces(config)
    write_json(project_root()/"results/manifests/compact.json", dict(status="complete", episodes=len(rows),
               exact_replay=all(r["replay_ok"] for r in rows), student_seeds=config["student_seeds"]))


def select_traces(config):
    root = evidence_root()
    summary = json.loads((root/"evaluation/compact.json").read_text())["episodes"]
    rows = [r for r in summary if r["method"] == "P" and r["seed"] == config["student_seeds"][0]]
    selected = []
    for stratum, count in config["inventory"]["explanation_records"].items():
        groups = defaultdict(list)
        for row in rows:
            if row["stratum"] != stratum:
                continue
            trajectory = read_gzip(root/"episodes/P"/row["episode_id"]/"trajectory.json.gz")
            for i, record in enumerate(trajectory["records"]):
                rid = digest([row["episode_id"], i, "trace_selection"])
                groups[(row["cluster_id"], row["profile"])].append(dict(id=rid, stratum=stratum,
                    cluster_id=row["cluster_id"], profile=row["profile"], episode_id=row["episode_id"], record=record))
        for group in groups.values():
            group.sort(key=lambda r: r["id"])
        order = sorted(groups, key=lambda key: digest([config["seed"], stratum, key, "trace_group"]))
        picked = []
        for rank in range(max(map(len, groups.values()))):
            for key in order:
                if rank < len(groups[key]) and len(picked) < count:
                    picked.append(groups[key][rank])
            if len(picked) == count:
                break
        if len(picked) != count:
            raise RuntimeError("Insufficient prescheduled trace records; do not replace by quality")
        selected.extend(picked)
    predict, info = predictor("P", config["student_seeds"][0])
    for row in selected:
        record = row["record"]
        recalculated = intervention_ledger(record["observation"], record["action"], predict)
        old = record["extras"]["ledger"]
        if [x["evidence_id"] for x in old] != [x["evidence_id"] for x in recalculated]:
            raise AssertionError("Ledger identities changed on replay")
        errors = [abs(a[k]-b[k]) for a,b in zip(old, recalculated) for k in ("action_probability_effect", "delay_minutes_effect")]
        row["ledger_replay_max_error"] = max(errors, default=0.0)
        probabilities = predict([record["observation"]])[0]
        row["prediction_replay_max_error"] = float(np.max(np.abs(probabilities-np.array(record["extras"]["probabilities"]))))
        row["eligible"] = any(abs(e["action_probability_effect"]) >= config["metrics"]["H2_probability_eligibility"] or
                              abs(e["delay_minutes_effect"]) >= config["metrics"]["H2_delay_minutes_eligibility"] for e in old)
    write_json(root/"audit/selected_traces.json", selected)
    write_json(project_root()/"results/manifests/trace_selection.json", dict(total=len(selected),
               eligible=sum(r["eligible"] for r in selected), selection_hash=digest([r["id"] for r in selected]),
               max_ledger_replay_error=max(r["ledger_replay_max_error"] for r in selected),
               max_prediction_replay_error=max(r["prediction_replay_max_error"] for r in selected),
               strata={s: dict(total=sum(r["stratum"]==s for r in selected),
                               eligible=sum(r["stratum"]==s and r["eligible"] for r in selected))
                       for s in config["inventory"]["explanation_records"]}))


def sensitivity(config, endpoint):
    require_test(config)
    pairs, _, _ = load_labels("test_A")
    label_pairs(pairs, 8, config, "sensitivity", endpoint, model="auditor_1")
    write_json(project_root()/"results/manifests/sensitivity.json", dict(pairs=150, samples=2400, model="auditor_1"))
