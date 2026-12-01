#!/usr/bin/env python3
"""Run finite abstraction exploration and independent temporal-path checks.

The abstraction has two hosts, at most four distinguishable credits, and a
per-host cap of four. It explores all reachable per-credit state/live/host tuples.
It omits unbounded identifiers, journal I/O, real process scheduling and consensus;
those are separate implementation tests, not exhaustively verified by this model.
"""
from collections import Counter, deque
import argparse
import hashlib
import json
from pathlib import Path
import time

from gprme.temporal import tiny_cases, reachable_sensors, exhaustive_reachable_sensors


def successors(state, faulty=False):
    for i, (status, host, live) in enumerate(state):
        choices = []
        if status == "F":
            for target in range(2):
                if sum(s != "F" and h == target for s, h, _ in state) < 4:
                    choices.append(("reserve", ("P", target, live)))
        else:
            choices.append(("restart", (status, host, live)))
            choices.append(("lost_ack", (status, host, live)))
            choices.append(("timeout", ("F", -1, live) if faulty else ("Q", host, live)))
            choices.append(("fenced_release", ("F", -1, False)))
            if live:
                choices.extend([("acknowledge", ("A", host, True)),
                                ("duplicate_launch", (status, host, True)),
                                ("acknowledged_termination", ("F", -1, False))])
            elif status == "P":
                choices.extend([("launch_intent", ("P", host, True)),
                                ("transfer", ("P", 1 - host, False)),
                                ("duplicate_transfer", ("P", host, False))])
        for label, replacement in choices:
            changed = list(state)
            changed[i] = replacement
            yield f"credit{i}:{label}", tuple(changed)


def invariant(state):
    charged = sum(s != "F" for s, _, _ in state)
    live = sum(l for _, _, l in state)
    return live <= charged <= len(state) and all(not l or s != "F" for s, _, l in state)


def explore(credits, faulty=False):
    initial = tuple(("F", -1, False) for _ in range(credits))
    queue, parents, transitions = deque([initial]), {initial: None}, Counter()
    violation = None
    while queue:
        state = queue.popleft()
        for label, child in successors(state, faulty):
            transitions[label.split(":")[1]] += 1
            if child not in parents:
                parents[child] = (state, label)
                if not invariant(child):
                    violation = child
                    queue.clear()
                    break
                queue.append(child)
        if violation is not None:
            break
    trace = []
    cursor = violation
    while cursor is not None and parents[cursor] is not None:
        prior, action = parents[cursor]
        trace.append({"action": action, "state": cursor})
        cursor = prior
    trace.reverse()
    return {"credits": credits, "hosts": 2, "states": len(parents),
            "transitions": dict(sorted(transitions.items())), "violations": int(violation is not None),
            "counterexample": trace, "complete_reachable_state_space": violation is None}


def run_checks():
    started = time.monotonic()
    correct = [explore(n) for n in range(1, 5)]
    mutant = explore(1, faulty=True)
    cases = []
    for name, task, opportunities, contacts in tiny_cases():
        optimized = reachable_sensors(task, opportunities, contacts)
        oracle = exhaustive_reachable_sensors(task, opportunities, contacts)
        if optimized != oracle:
            raise AssertionError(name)
        cases.append({"case": name, "reachable_sensors": sorted(optimized),
                      "required_sources": task.required_sources,
                      "possible": len(optimized) >= task.required_sources, "oracle_matches": True})
    assert all(r["violations"] == 0 for r in correct)
    assert mutant["violations"] == 1
    project = Path(__file__).resolve().parents[1]
    paths = ["analysis/theory_checks.py", "src/gprme/ledger.py", "src/gprme/temporal.py"]
    return {"status": "bounded_correctness_checks_only", "credit_explorer": correct,
        "timeout_refund_mutant": mutant, "temporal_cases": cases,
        "runtime_cpu_wall_seconds": time.monotonic() - started,
        "source_sha256": {p: hashlib.sha256((project / p).read_bytes()).hexdigest() for p in paths},
        "limits": ["Finite centralized authorization abstraction, not a distributed consensus proof",
                   "No real OS crash/fencing or journal storage fault exploration",
                   "Twelve synthetic tiny temporal graphs; full fixed-mobility suite not executed",
                   "No performance or field-validation evidence"]}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = run_checks()
    encoded = json.dumps(result, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded)
    else:
        print(encoded)
