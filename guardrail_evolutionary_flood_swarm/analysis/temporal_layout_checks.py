#!/usr/bin/env python3
"""Additional development-only fixed-trace checks of the temporal evidence bound.

Twelve geometrically prescribed layouts, two link-delay realizations each, and
8/16/24 fixed physical sensors exercise larger graphs. No controller runs here:
this validates bound computation, not the registered FULL/ORDINARY_QD C versus U
suite. Historical twelve tiny graphs and their manifest remain unchanged.
"""
from collections import defaultdict, deque
import argparse
import hashlib
import json
import math
from pathlib import Path
import time

from gprme.schema import canonical
from gprme.temporal import Contact, Opportunity, TaskWindow, evidence_bound, reachable_sensors
from gprme.world import World, keyed_rng


def time_expanded_oracle(task, opportunities, contacts):
    """Independent per-sensor graph search with explicit wait/transmission edges.

    Unlike the production chronological bitset union, materialize each (host,
    event-time) vertex and enumerate reachable vertices with breadth-first search.
    Waiting is allowed indefinitely; freshness and capacity remain relaxed.
    """
    seeds = [o for o in opportunities if o.task_id == task.task_id and o.valid
             and task.release <= o.time <= task.deadline]
    contacts = [c for c in contacts if task.release <= c.departure < c.arrival <= task.deadline]
    times = defaultdict(set)
    adjacency = defaultdict(list)
    for o in seeds:
        times[o.node].add(o.time)
    for c in contacts:
        times[c.source].add(c.departure)
        times[c.target].add(c.arrival)
        adjacency[(c.source, c.departure)].append((c.target, c.arrival))
    for node, timestamps in times.items():
        ordered = sorted(timestamps)
        for left, right in zip(ordered, ordered[1:]):
            adjacency[(node, left)].append((node, right))
    reachable = set()
    for sensor in sorted({o.sensor_id for o in seeds}):
        starts = {(o.node, o.time) for o in seeds if o.sensor_id == sensor}
        queue, visited = deque(sorted(starts)), set(starts)
        while queue:
            node, when = queue.popleft()
            if node == task.gateway:
                reachable.add(sensor)
                break
            for neighbor in adjacency[(node, when)]:
                if neighbor not in visited:
                    visited.add(neighbor)
                    queue.append(neighbor)
    return reachable


def fixed_trace_case(layout, realization):
    """Public synthetic trajectories, independent of all candidate behavior."""
    count = (8, 16, 24)[layout % 3]
    columns = 4 if count in (8, 16) else 6
    rows = count // columns
    phase = layout * .31
    positions = {}
    for tick in range(61):
        points = {}
        for i in range(count):
            # Smooth lanes lie in the obstacle-free y=16..24 corridor. Maximum
            # prescribed speed is below 0.5 m/s; no movement policy is optimized.
            x = 4 + (i % columns) * (30/(columns-1)) + .7*math.sin(tick/12+phase+i)
            y = 17 + (i//columns)*(6/max(1, rows-1)) + .3*math.cos(tick/10+phase+i)
            points[f'h{i}'] = (round(x, 10), round(y, 10))
        positions[tick] = points
    world = World(layout, [], [])
    regimes = ('healthy', 'early_reconnection', 'late_reconnection', 'permanent_cut')
    regime = regimes[(layout//3) % 4]
    if regime != 'healthy':
        end = {'early_reconnection': 25., 'late_reconnection': 55., 'permanent_cut': 61.}[regime]
        world.partition = (10., end, 20.)
    for points in positions.values():
        assert all(world.free(*p) for p in points.values())
    contacts = []
    for tick, hosts in positions.items():
        nodes = dict(hosts, **world.gateways)
        for source in sorted(nodes):
            for target in sorted(nodes):
                if source != target and world.linked(nodes[source], nodes[target], tick):
                    rng = keyed_rng('TEMPORAL_LAYOUT_DEVELOPMENT_V1', layout, realization, tick, source, target)
                    delay = rng.choice((1., 2., 3.))
                    if tick+delay <= 60 and rng.random() >= .1:
                        contacts.append(Contact(source, target, float(tick), tick+delay))
    tasks, opportunities = [], []
    for task_index, host_index in enumerate((0, columns-1, count-columns, count-1)):
        tid = f't{task_index}'
        release = float(task_index*7)
        deadline = min(60., release+30)
        gateway = 'g0' if task_index % 2 == 0 else 'g1'
        task = TaskWindow(tid, release, deadline, gateway, 1+task_index % 2, 1.+2*(task_index % 2))
        tasks.append(task)
        location = positions[0][f'h{host_index}']
        for tick, points in positions.items():
            if tick % 2 == 0 and release <= tick <= deadline:
                for host, point in points.items():
                    if math.dist(point, location) <= 2:
                        opportunities.append(Opportunity(tid, 's'+host[1:], host, float(tick)))
    raw = {'positions': positions, 'tasks': [t.__dict__ for t in tasks],
           'opportunities': [o.__dict__ for o in opportunities],
           'contacts': [c.__dict__ for c in contacts]}
    return tasks, opportunities, contacts, {
        'layout': layout, 'realization': realization, 'regime': regime,
        'physical_sensors': count, 'prescribed_duration_seconds': 60,
        'contact_count': len(contacts), 'opportunity_count': len(opportunities),
        'input_sha256': hashlib.sha256(canonical(raw).encode()).hexdigest()}


def run_checks():
    started = time.monotonic()
    rows = []
    for layout in range(12):
        for realization in range(2):
            tasks, opportunities, contacts, metadata = fixed_trace_case(layout, realization)
            result = evidence_bound(tasks, opportunities, contacts)
            checks = []
            for task in tasks:
                actual = reachable_sensors(task, opportunities, contacts)
                oracle = time_expanded_oracle(task, opportunities, contacts)
                assert actual == oracle, (layout, realization, task.task_id)
                # Permutation and duplicate-message invariance prevent source
                # inflation or incidental chronological input-order dependence.
                transformed = reachable_sensors(task, list(reversed(opportunities))*2,
                                                  list(reversed(contacts))*2)
                assert transformed == actual
                reduced = reachable_sensors(task, opportunities, contacts[::2])
                assert reduced <= actual
                checks.append({'task_id': task.task_id, 'reachable_sensors': sorted(actual),
                               'oracle_matches': True, 'permutation_duplicate_invariant': True,
                               'contact_removal_monotone': True})
            rows.append(dict(metadata, upper_bound=result['upper_bound'], tasks=checks))
    project = Path(__file__).resolve().parents[1]
    sources = ['analysis/temporal_layout_checks.py', 'src/gprme/temporal.py',
               'src/gprme/world.py', 'src/gprme/schema.py']
    return {'status': 'additional_development_bound_correctness_only',
            'generator_namespace': 'TEMPORAL_LAYOUT_DEVELOPMENT_V1',
            'layouts': 12, 'realizations_per_layout': 2, 'task_checks': len(rows)*4,
            'all_oracle_comparisons_match': True, 'cases': rows,
            'runtime_cpu_wall_seconds': time.monotonic()-started,
            'source_sha256': {s: hashlib.sha256((project/s).read_bytes()).hexdigest() for s in sources},
            'limits': ['No method rollout, selected protocol, model request, or completion score C',
                       'Not the registered fixed-mobility FULL/ORDINARY_QD comparison',
                       'Synthetic prescribed geometry; no hydrodynamic or independent-engine validation',
                       'Optimistic bound relaxes bandwidth, energy, inference, and post-acquisition freshness',
                       'Original twelve tiny-graph oracle checks and historical manifest are separate']}


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    encoded = json.dumps(run_checks(), indent=2)+'\n'
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(encoded)
    else:
        print(encoded)
