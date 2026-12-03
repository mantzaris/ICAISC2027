"""Disjoint development-only feasibility pilot; never exports confirmatory results."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import copy
import json
from pathlib import Path
import sqlite3
import subprocess
import time

import numpy as np
import torch

from .common import digest, evidence_root, keyed_rng, now, write_json
from .generative import LocalGenerator, teacher_payload
from .models import JointStudent, action_order, objective, rule_operator, tensor_batch
from .simulator import DELAYS, Profile, rollout, synthetic_world

AXES = ("proficiency", "distraction", "latency", "priority")


def exploration_operator(observation, rng):
    if rng.random() < 0.5:
        return rule_operator(observation, rng)
    actions = action_order(observation)
    action = actions[int(rng.integers(len(actions)))]["id"]
    return action, DELAYS[int(rng.integers(4))], {"exploration": "uniform_feasible"}


def development_pairs(seed):
    pairs = []
    for w in range(16):
        world = synthetic_world(seed, f"pilot:S:{w}", ("drainage", "tree", "mixed")[w % 3])
        trajectory = rollout(world, Profile(profile_id=f"pilot:{w}"), exploration_operator)
        records = [r for r in trajectory["records"] if len(r["observation"]["candidates"]) > 2]
        if not records:
            raise RuntimeError("Pilot world has no assignable decision")
        order = sorted(range(len(records)), key=lambda k: digest([seed, w, k, "pilot_snapshot"]))
        for j in range(2):
            observation = records[order[j % len(order)]]["observation"]
            first, second = copy.deepcopy(observation), copy.deepcopy(observation)
            axis = AXES[(2 * w + j) % 4]
            first["profile"][axis], second["profile"][axis] = 0.0, 1.0
            # Dynamic workload is recomputed from the current prefix and assigned distraction.
            if axis == "distraction":
                first["workload"] = min(1, len(first["requests"]) / 12)
                second["workload"] = min(1, len(second["requests"]) / 12 + 0.5)
            pairs.append(dict(pair_id=f"pilot:{w}:{j}", world_id=world.world_id, source="S", axis=axis,
                              observations=[first, second]))
    return pairs


def run(config, output, endpoint):
    root = evidence_root() / "pilot"
    root.mkdir(exist_ok=True)
    started = time.perf_counter()
    generator = LocalGenerator("teacher", "pilot", config, endpoint)
    pairs = development_pairs(config["seed"])
    write_json(root / "pairs.json", pairs)
    tasks = [(i, endpoint_index, sample) for i in range(len(pairs)) for endpoint_index in range(2) for sample in range(4)]
    q = np.zeros((len(pairs), 2, 8, 4), dtype=np.float32)
    samples = []
    def sample(task):
        if time.perf_counter() - started > config["resources"]["pilot_gpu_seconds_max"]:
            raise RuntimeError("Pilot elapsed-time ceiling reached")
        i, member, replicate = task
        pair = pairs[i]
        observation = pair["observations"][member]
        seed = int(digest([config["seed"], pair["pair_id"], member, replicate])[:8], 16)
        action, delay, extras = generator.decision(observation, f"{pair['pair_id']}:{member}:{replicate}", seed)
        return dict(pair=i, member=member, replicate=replicate, action=action, delay=delay, extras=extras)
    labels_started = time.perf_counter()
    with ThreadPoolExecutor(max_workers=16) as pool:
        for n, row in enumerate(pool.map(sample, tasks), 1):
            observation = pairs[row["pair"]]["observations"][row["member"]]
            action = next(i for i, a in enumerate(action_order(observation)) if a["id"] == row["action"])
            q[row["pair"], row["member"], action, DELAYS.index(row["delay"])] += 0.25
            samples.append(row)
            if n % 32 == 0:
                write_json(root / "sample_progress.json", samples)
                print(json.dumps({"pilot_samples": n, "seconds": time.perf_counter() - labels_started}), flush=True)
    labeling_seconds = time.perf_counter() - labels_started
    write_json(root / "samples.json", samples)
    write_json(root / "distributions.json", q.tolist())
    # Identical small fitting workload is a feasibility measurement, not a hypothesis test.
    device = "cuda"
    torch.manual_seed(config["seed"])
    torch.cuda.reset_peak_memory_stats()
    model = JointStudent().to(device)
    batch = tensor_batch([o for p in pairs for o in p["observations"]], device)
    target = torch.as_tensor(q, device=device)
    optimizer = torch.optim.AdamW(model.parameters(), lr=0.001)
    torch.cuda.synchronize()
    fit_started = time.perf_counter()
    for _ in range(100):
        optimizer.zero_grad(set_to_none=True)
        p = model(*batch).reshape(-1, 2, 8, 4)
        loss = objective(p, target, 0.3)
        loss.backward()
        optimizer.step()
    torch.cuda.synchronize()
    fitting_seconds = time.perf_counter() - fit_started
    torch.save({"state_dict": model.state_dict(), "optimizer": optimizer.state_dict(),
                "purpose": "pilot_only_not_a_final_student"}, root / "pilot_student.pt")
    # Closed-loop teacher on two additional disjoint worlds, plus matched cheap CPU timings.
    episodes = []
    for w in range(2):
        world = synthetic_world(config["seed"], f"pilot:closed:{w}")
        def actor(observation, rng):
            return generator.decision(observation, f"pilot:closed:{w}:{observation['decision_id']}", int(rng.integers(2**31 - 1)))
        t0 = time.perf_counter()
        result = rollout(world, Profile(profile_id="pilot_closed"), actor)
        episodes.append({"world_id": world.world_id, "seconds": time.perf_counter() - t0,
                         "decisions": len(result["records"]), "outcomes": result["outcomes"]})
        write_json(root / f"closed_{w}.json", result)
    timings = []
    for adapter in ("A", "B"):
        t0, cpu0 = time.perf_counter(), time.process_time()
        for w in range(16):
            rollout(synthetic_world(config["seed"], f"pilot:timing:{w}"), Profile(), rule_operator, adapter)
        timings.append(dict(adapter=adapter, episodes=16, seconds=time.perf_counter() - t0, cpu_seconds=time.process_time() - cpu0))
    with sqlite3.connect(generator.db) as db:
        usage = db.execute("SELECT count(*),sum(input_tokens),sum(output_tokens),sum(seconds) FROM calls WHERE stage='pilot'").fetchone()
    invalid = sum(not r["extras"]["valid"] for r in samples)
    report = dict(schema_version=1, status="pilot_complete", timestamp=now(), test_accessed=False,
                  config_hash=digest(config), prompt_hash=digest(generator.prompt.encode()),
                  pairs=len(pairs), reference_samples=len(samples), calls=usage[0], input_tokens=usage[1], output_tokens=usage[2],
                  invalid_samples=invalid, repaired_samples=sum(len(r["extras"]["calls"]) > 1 for r in samples),
                  labeling_seconds=labeling_seconds, sampling_rate=len(samples) / labeling_seconds,
                  forecast_51240_call_hours=51240 / (len(samples) / labeling_seconds) / 3600,
                  forecast_scope="parallel prompt sampling only; sequential rollouts/model loading/auditors must be added",
                  student_parameters=sum(p.numel() for p in model.parameters()), student_fit_steps=100,
                  student_fit_seconds=fitting_seconds, student_peak_vram_bytes=torch.cuda.max_memory_allocated(),
                  closed_loop_teacher=episodes, simulation_timings=timings,
                  elapsed_seconds=time.perf_counter() - started,
                  source_partitions="pilot:S:* and pilot:closed:*; disjoint from planned train/development/test worlds")
    write_json(root / "summary.json", report)
    write_json(output, report)
    print(json.dumps(report, indent=2), flush=True)
