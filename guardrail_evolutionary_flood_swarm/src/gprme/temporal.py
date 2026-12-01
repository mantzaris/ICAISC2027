"""Exact-time optimistic evidence bound for prescribed physical trajectories.

All opportunities must be evaluator-certified *potential* valid measurements,
not only measurements chosen by a policy. Contacts encode every possible directed
transmission at its earliest arrival. Bandwidth, energy, inference, and freshness
after acquisition are relaxed. This bound is conditional on the supplied trace;
only common fixed traces permit comparison across movement policies.
"""
from __future__ import annotations
from collections import defaultdict
from dataclasses import dataclass
import math


@dataclass(frozen=True)
class TaskWindow:
    task_id: str
    release: float
    deadline: float
    gateway: str
    required_sources: int = 1
    weight: float = 1.0


@dataclass(frozen=True)
class Opportunity:
    task_id: str
    sensor_id: str
    node: str
    time: float
    valid: bool = True


@dataclass(frozen=True)
class Contact:
    source: str
    target: str
    departure: float
    arrival: float


def _validate(task, opportunities, contacts):
    if (not math.isfinite(task.release) or not math.isfinite(task.deadline)
            or task.deadline < task.release or task.required_sources < 1
            or not math.isfinite(task.weight) or task.weight <= 0):
        raise ValueError("invalid task window")
    for opportunity in opportunities:
        if not math.isfinite(opportunity.time):
            raise ValueError("nonfinite opportunity time")
    for contact in contacts:
        if (not math.isfinite(contact.departure) or not math.isfinite(contact.arrival)
                or contact.arrival <= contact.departure):
            raise ValueError("contacts require positive transport delay; no rounding is applied")


def reachable_sensors(task: TaskWindow, opportunities, contacts) -> set[str]:
    opportunities, contacts = list(opportunities), list(contacts)
    _validate(task, opportunities, contacts)
    eligible = [o for o in opportunities if o.task_id == task.task_id and o.valid
                and task.release <= o.time <= task.deadline]
    sensors = sorted({o.sensor_id for o in eligible})
    indices = {sensor: i for i, sensor in enumerate(sensors)}
    seeds, departures, arrivals = defaultdict(list), defaultdict(list), defaultdict(list)
    times = set()
    for opportunity in eligible:
        seeds[opportunity.time].append((opportunity.node, 1 << indices[opportunity.sensor_id]))
        times.add(opportunity.time)
    for contact in contacts:
        if task.release <= contact.departure and contact.arrival <= task.deadline:
            departures[contact.departure].append(contact)
            times.update((contact.departure, contact.arrival))
    memory = defaultdict(int)
    for time in sorted(times):
        # Arrival/sample at t can use contact departing at t: optimistic tie rule.
        for node, bits in seeds[time] + arrivals[time]:
            memory[node] |= bits
        for contact in departures[time]:
            arrivals[contact.arrival].append((contact.target, memory[contact.source]))
    result = memory[task.gateway]
    return {sensor for sensor, index in indices.items() if result & (1 << index)}


def exhaustive_reachable_sensors(task: TaskWindow, opportunities, contacts) -> set[str]:
    """Independent small-case oracle: enumerate every time-respecting path."""
    opportunities, contacts = list(opportunities), list(contacts)
    _validate(task, opportunities, contacts)
    result = set()
    def visit(node, time):
        if node == task.gateway:
            return True
        return any(visit(c.target, c.arrival) for c in contacts
                   if c.source == node and time <= c.departure and c.arrival <= task.deadline)
    for opportunity in opportunities:
        if (opportunity.task_id == task.task_id and opportunity.valid
                and task.release <= opportunity.time <= task.deadline
                and visit(opportunity.node, opportunity.time)):
            result.add(opportunity.sensor_id)
    return result


def evidence_bound(tasks, opportunities, contacts):
    tasks, opportunities, contacts = list(tasks), list(opportunities), list(contacts)
    if not tasks or len({t.task_id for t in tasks}) != len(tasks):
        raise ValueError("nonempty uniquely identified tasks required")
    rows, weighted = [], 0.0
    for task in tasks:
        sensors = reachable_sensors(task, opportunities, contacts)
        possible = len(sensors) >= task.required_sources
        weighted += task.weight * possible
        rows.append({"task_id": task.task_id, "reachable_sensors": sorted(sensors),
                     "required_sources": task.required_sources, "possible": possible,
                     "weight": task.weight})
    return {"upper_bound": weighted / sum(t.weight for t in tasks), "tasks": rows,
            "freshness_relaxed": True, "trace_conditional": True}


def tiny_cases():
    """Twelve named, deterministic pre-performance correctness fixtures."""
    task = TaskWindow("t", 0, 5, "G", 2)
    pair = [Opportunity("t", "s0", "A", 0), Opportunity("t", "s1", "B", 0)]
    cases = [
        ("permanent_cut", task, pair, []),
        ("early_reconnection", task, pair, [Contact("A", "G", 2, 3), Contact("B", "G", 2, 3)]),
        ("wrong_temporal_order", task, pair, [Contact("A", "B", 3, 4), Contact("B", "G", 1, 2)]),
        ("one_source_only", task, pair, [Contact("A", "G", 1, 2)]),
        ("bandwidth_relaxed", task, pair, [Contact("A", "B", 1, 2), Contact("B", "G", 2, 3)]),
        ("deadline_inclusive", task, pair, [Contact("A", "G", 4, 5), Contact("B", "G", 4, 5)]),
        ("late_arrival", task, pair, [Contact("A", "G", 5, 6)]),
        ("duplicate_sensor", task, [Opportunity("t", "s0", "A", 0), Opportunity("t", "s0", "B", 0)],
            [Contact("A", "G", 1, 2), Contact("B", "G", 1, 2)]),
        ("before_release", TaskWindow("t", 2, 5, "G", 1), pair, [Contact("A", "G", 3, 4)]),
        ("invalid_measurement", TaskWindow("t", 0, 5, "G", 1), [Opportunity("t", "s0", "A", 0, False)],
            [Contact("A", "G", 1, 2)]),
        ("freshness_optimistic", TaskWindow("t", 0, 100, "G", 1), [Opportunity("t", "s0", "A", 0)],
            [Contact("A", "G", 90, 100)]),
        ("cycle_and_ties", task, pair, [Contact("A", "B", 0, 1), Contact("B", "A", 1, 2),
            Contact("A", "G", 2, 3), Contact("B", "G", 2, 3)]),
    ]
    return cases
