"""Outcome-independent profiles, synthetic calibration, paired snapshots and inventories."""
from __future__ import annotations

import copy
from dataclasses import asdict, replace
import itertools
import json
from pathlib import Path

import numpy as np

from .common import digest, evidence_root, keyed_rng, write_json
from .data import classify, historical_world, registry
from .models import action_order
from .pilot import AXES, exploration_operator
from .simulator import Profile, REGIONS, Request, World, rollout


def profile_registry(seed):
    # Eight test and eight development numeric combinations with within-set
    # one-axis edges. Every axis level is represented among training profiles.
    test = [(0.5,) * 4]
    development = [(1.0,) * 4]
    for axis in range(4):
        t, d = [0.5] * 4, [1.0] * 4
        t[axis], d[axis] = 1.0, 0.5
        test.append(tuple(t))
        development.append(tuple(d))
    for axis in range(3):
        t, d = [0.5] * 4, [1.0] * 4
        t[axis], d[axis] = 0.0, 0.0
        test.append(tuple(t))
        development.append(tuple(d))
    remaining = [p for p in itertools.product((0.0, 0.5, 1.0), repeat=4) if p not in test + development]
    training = sorted(remaining, key=lambda p: digest([seed, "training_profile", p]))[:24]
    result = {"train": training, "development": development, "test": test}
    edges = {}
    for split, profiles in result.items():
        edges[split] = {}
        for axis in range(4):
            edges[split][AXES[axis]] = [(a, b) for a in profiles for b in profiles if a[axis] < b[axis]
                and all(a[j] == b[j] for j in range(4) if j != axis)]
            if not edges[split][AXES[axis]]:
                raise ValueError(f"No profile edge for {split}/{AXES[axis]}; revise before any labels")
    return {"combinations": result, "edges": edges,
            "definition": "numeric combination registry; information/policy interventions are separate registered secondary variants"}


def calibrate(data_config):
    root = evidence_root()
    days = registry(data_config)["splits"]["train"]
    counts, hours, families, regions = [], np.zeros(24), np.zeros(3), np.zeros(6)
    for day in days:
        folder = root / "data/train" / day
        summary = json.loads((folder / "summary.json").read_text())
        if not summary["eligible"]:
            raise RuntimeError("Training day eligibility failed; prospective amendment needed")
        rows = json.loads((folder / "records.json").read_text())
        counts.append(min(64, len(rows)))
        for row in rows:
            hours[int(row["created_date"][11:13])] += 1
            families[("drainage", "tree", "debris").index(classify(row, data_config))] += 1
            regions[REGIONS.index(row.get("borough")) if row.get("borough") in REGIONS else 5] += 1
    return dict(source="April–June training days only", source_days=days, data_config_hash=digest(data_config),
                counts_mean=float(np.mean(counts)), counts_sd=float(max(5, np.std(counts))),
                hour_probabilities=(hours / hours.sum()).tolist(), family_probabilities=(families / families.sum()).tolist(),
                region_probabilities=(regions / regions.sum()).tolist(), burst_fraction=0.5, burst_sd=12.0,
                limitation="Time/category calibration uses the bounded extract; capped days are temporally sampled.")


def calibrated_world(seed, world_id, calibration, situation="mixed"):
    rng = keyed_rng(seed, world_id, "arrivals")
    n = int(np.clip(round(rng.normal(calibration["counts_mean"], calibration["counts_sd"])), 12, 64))
    ordinary = n // 2
    hours = rng.choice(24, ordinary, p=calibration["hour_probabilities"])
    ordinary_times = (hours + rng.random(ordinary)) / 24 * 100
    center = (int(rng.choice(24, p=calibration["hour_probabilities"])) + 0.5) / 24 * 100
    arrivals = np.sort(np.r_[ordinary_times, np.clip(rng.normal(center, calibration["burst_sd"], n - ordinary), 0, 100)])
    rows = []
    for i, arrival in enumerate(arrivals):
        family = ("drainage" if situation == "drainage" else "tree" if situation == "tree" else
                  str(rng.choice(["drainage", "tree", "debris"], p=calibration["family_probabilities"])))
        region = str(rng.choice(REGIONS, p=calibration["region_probabilities"]))
        urgency = float(keyed_rng(seed, world_id, i, "urgency").uniform(0.2, 1))
        services = tuple(float(x) for x in keyed_rng(seed, world_id, i, "service").uniform(6, 24, 2 if family == "tree" else 1))
        rows.append(Request(f"r{i:03d}", float(arrival), family, region, urgency,
                            float(arrival + 20 + 40 * (1 - urgency)), services))
    return World(world_id, seed, "S", world_id, tuple(rows), situation=situation)


def world_pairs(world, profile_design, split, count, seed, adapter="A", secondary=0, axis_offset=0):
    context_index = int(digest([seed, world.world_id, "information_policy_context"])[:8], 16)
    profile = Profile(profile_id="exploration", information_loss=(0.0, 0.1, 0.3)[context_index % 3],
                      policy="verify_stale" if context_index % 2 else "standard")
    trajectory = rollout(world, profile, exploration_operator, adapter)
    # Choose independently of model predictions and outcomes, including idle cases.
    records = trajectory["records"]
    ranking = sorted(range(len(records)), key=lambda i: digest([seed, world.world_id, adapter, i, "snapshot"]))
    pairs = []
    for i in range(count):
        base = records[ranking[i % len(ranking)]]["observation"]
        first, second = copy.deepcopy(base), copy.deepcopy(base)
        axis = AXES[(i + axis_offset) % 4]
        edges = profile_design["edges"][split][axis]
        edge = edges[int(digest([seed, world.world_id, i, "edge"])[:8], 16) % len(edges)]
        for obs, values in zip((first, second), edge):
            for key, value in zip(AXES, values):
                obs["profile"][key] = value
            obs["profile"]["profile_id"] = digest([split, values])[:12]
            obs["workload"] = min(1, len(obs["requests"]) / 12 + obs["profile"]["distraction"] / 2)
        is_secondary = i >= count - secondary
        if is_secondary:
            # Stable-action information occlusion and a documented binary policy
            # feature, not a claim of understanding arbitrary unseen rule text.
            second = copy.deepcopy(first)
            if (context_index + i) % 2:
                axis = "policy"
                first["profile"]["policy"] = "standard"
                second["profile"]["policy"] = "verify_stale"
            else:
                axis = "information"
                for r in second["requests"]:
                    r["urgency"] = None
                for e in second["evidence"]:
                    e.update(value=None, missing=True, intervention="secondary_mask_all_urgency")
        if [a["id"] for a in action_order(first)] != [a["id"] for a in action_order(second)]:
            raise AssertionError("Unaligned paired action identities")
        pairs.append(dict(pair_id=f"{adapter}:{world.world_id}:{i}", world_id=world.world_id,
                          cluster_id=world.cluster_id, source=world.source, adapter=adapter,
                          situation=world.situation, axis=axis, primary=not is_secondary,
                          observations=[first, second]))
    return pairs


def create_pairs(split, config, data_config, calibration, profiles):
    seed = config["seed"]
    pairs = []
    if split == "train":
        for pool in ("S_common", "S_extra"):
            for i in range(50):
                world = calibrated_world(seed, f"train:{pool}:{i}", calibration, ("drainage", "tree", "mixed")[i % 3])
                rows = world_pairs(world, profiles, "train", 8, seed)
                for row in rows:
                    row["pool"] = pool
                pairs.extend(rows)
        for day in registry(data_config)["splits"]["train"]:
            rows = world_pairs(historical_world(day, "train", data_config), profiles, "train", 8, seed)
            for row in rows:
                row["pool"] = "H_train"
            pairs.extend(rows)
    elif split == "development":
        for i in range(25):
            world = calibrated_world(seed, f"development:S:{i}", calibration, ("drainage", "tree", "mixed")[i % 3])
            pairs.extend(world_pairs(world, profiles, "development", 4, seed))
        for day in registry(data_config)["splits"]["development"]:
            pairs.extend(world_pairs(historical_world(day, "development", data_config), profiles, "development", 4, seed))
    else:
        raise ValueError("Test pair generation is a separate locked evaluation stage")
    return pairs
