"""Atomic world-level teacher shards and one shared immutable label inventory."""
from __future__ import annotations

from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import time

import numpy as np

from .common import Shard, digest, evidence_root, file_hash, write_json
from .design import create_pairs
from .generative import LocalGenerator
from .models import action_order
from .protocol import project_root, require_design
from .simulator import DELAYS


def label_pairs(pairs, samples_per_member, config, stage, endpoint, model="teacher"):
    generator = LocalGenerator(model, stage, config, endpoint)
    root = evidence_root() / "labels" / stage
    root.mkdir(parents=True, exist_ok=True)
    groups = defaultdict(list)
    for pair in pairs:
        groups[(pair["adapter"], pair["world_id"])].append(pair)
    for world_key, world_pairs in groups.items():
        shard = Shard(root, digest(world_key)[:20], dict(pairs=world_pairs, n=samples_per_member,
                                                       config_hash=digest(config), role=model))
        if not shard.start():
            continue
        tasks = [(pair, member, sample) for pair in world_pairs for member in range(2) for sample in range(samples_per_member)]
        def call(task):
            pair, member, sample = task
            call_id = f"{stage}:{model}:{pair['pair_id']}:{member}:{sample}"
            seed = int(digest([config["seed"], call_id, "independent_reference_draw"])[:8], 16)
            action, delay, extras = generator.decision(pair["observations"][member], call_id, seed)
            return dict(pair_id=pair["pair_id"], member=member, sample=sample, action=action, delay=delay, extras=extras)
        started = time.perf_counter()
        with ThreadPoolExecutor(max_workers=16) as pool:
            rows = list(pool.map(call, tasks))
        write_json(shard.directory / "samples.json", rows)
        write_json(shard.directory / "pairs.json", world_pairs)
        shard.finish(["pairs.json", "samples.json"], expected=len(tasks), completed=len(rows),
                     invalid=sum(not row["extras"]["valid"] for row in rows), seconds=time.perf_counter() - started)
        print(json.dumps({"stage": stage, "world": world_key, "samples": len(rows), "seconds": time.perf_counter() - started}), flush=True)
    return load_labels(stage, pairs, samples_per_member)


def load_labels(stage, pairs=None, samples_per_member=None):
    root = evidence_root() / "labels" / stage
    all_pairs, samples = [], []
    for directory in sorted(p for p in root.iterdir() if p.is_dir()):
        manifest = json.loads((directory / "manifest.json").read_text())
        if manifest["status"] != "complete":
            raise RuntimeError("Incomplete label shard")
        for item in manifest["outputs"]:
            if file_hash(directory / item["name"]) != item["sha256"]:
                raise RuntimeError("Label evidence changed")
        all_pairs.extend(json.loads((directory / "pairs.json").read_text()))
        samples.extend(json.loads((directory / "samples.json").read_text()))
    if pairs is None:
        pairs = sorted(all_pairs, key=lambda p: p["pair_id"])
    if {p["pair_id"] for p in pairs} != {p["pair_id"] for p in all_pairs}:
        raise RuntimeError("Teacher label inventory mismatch")
    index = {pair["pair_id"]: i for i, pair in enumerate(pairs)}
    q = np.zeros((len(pairs), 2, 8, 4), dtype=np.float32)
    counts = np.zeros((len(pairs), 2), dtype=np.int64)
    categorical = defaultdict(list)
    for row in samples:
        i, member = index[row["pair_id"]], row["member"]
        a = next(j for j, a in enumerate(action_order(pairs[i]["observations"][member])) if a["id"] == row["action"])
        d = DELAYS.index(row["delay"])
        q[i, member, a, d] += 1
        counts[i, member] += 1
        categorical[(i, member)].append((row["sample"], a * 4 + d))
    if (counts == 0).any() or (samples_per_member is not None and not np.all(counts == samples_per_member)):
        raise RuntimeError("Reference sampling counts do not match registered inventory")
    q /= counts[..., None, None]
    # Complete ordered sample IDs are needed for reference-resampling uncertainty.
    sample_array = np.array([[list(v for _, v in sorted(categorical[i, member])) for member in range(2)] for i in range(len(pairs))])
    return pairs, q, sample_array


def label_split(config, data_config, split, endpoint):
    require_design(config)
    root = project_root()
    calibration = json.loads((root / "configs/calibration.json").read_text())
    profiles = json.loads((root / "configs/profiles.json").read_text())
    pairs = create_pairs(split, config, data_config, calibration, profiles)
    n = config["inventory"]["training_samples_per_member" if split == "train" else "development_samples_per_member"]
    result = label_pairs(pairs, n, config, split, endpoint)
    write_json(root / "results/manifests" / f"labels_{split}.json",
               dict(pairs=len(pairs), samples=len(pairs) * 2 * n, pair_ids_hash=digest([p["pair_id"] for p in pairs]),
                    config_hash=digest(config), test_accessed=False))
    return result
