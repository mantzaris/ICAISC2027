"""Declared synthetic controls and executable traces; no human validity claim."""
from __future__ import annotations

import copy
import json
import math

import numpy as np

from operator_models.common import digest
from operator_models.models import action_order
from operator_models.simulator import DELAYS, validate_observation


def canonical_observation(observation):
    result = copy.deepcopy(observation)
    result["candidates"] = action_order(result)
    return result


def validate_wire(observation):
    required = {"schema_version", "time", "profile", "requests", "crews", "evidence", "candidates", "history", "workload"}
    if not required.issubset(observation) or observation["schema_version"] != 1:
        raise ValueError("unsupported or incomplete observation schema")
    validate_observation(observation)
    for name in ("proficiency", "distraction", "latency", "priority", "information_loss"):
        value = observation["profile"].get(name)
        if not isinstance(value, (int, float)) or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("invalid profile control")
    if observation["profile"].get("policy") not in ("standard", "verify_stale"):
        raise ValueError("unknown policy")
    return observation


def wire_roundtrip(observation):
    # A JSON boundary emulates a separate-process client without sharing objects.
    return validate_wire(json.loads(json.dumps(observation, allow_nan=False)))


def targets(observation):
    profile = observation["profile"]
    return {"delay_mean": 1.0 + 6.0 * profile["latency"],
            "stale_budget": 0.5 * (1.0 - profile["proficiency"]) if profile["policy"] == "verify_stale" else 1.0}


def stale_mask(observation):
    requests = {r["id"]: r for r in observation["requests"]}
    mask = np.zeros(8, bool)
    for i, action in enumerate(action_order(observation)):
        if action["kind"] == "assign":
            request = requests[action["request_id"]]
            elapsed = request["age"] if request["verified_at"] is None else observation["time"] - request["verified_at"]
            mask[i] = elapsed > 12.0
    return mask


def project_policy(probabilities, mask, budget):
    p = np.asarray(probabilities, float).copy()
    mass = p[mask].sum()
    if mass > budget:
        p[mask] *= budget / mass
        p[~mask] *= (1 - budget) / (1 - mass)
    return p / p.sum()


def project_delay(probabilities, target):
    """Minimum KL(q||p) with fixed action marginals and a delay expectation.

    q(a,d)=p(a) p(d|a) exp(lambda*d)/Z_a(lambda). A one-dimensional
    dual root retains conditional uncertainty rather than making timing fixed.
    """
    p = np.asarray(probabilities, float)
    mass = p.sum(1)
    active = mass > 0
    conditional = p[active] / mass[active, None]
    # Softmax students and rule distributions are positive on valid actions.
    if np.any(conditional <= 0):
        raise ValueError("Control projection requires full delay support")
    delays = np.asarray(DELAYS, float)
    if target < 1 or target > 8:
        raise ValueError("Infeasible delay target")
    result = np.zeros_like(p)
    if target in (1, 8):
        result[active, 0 if target == 1 else 3] = mass[active]
        return result
    logs = np.log(conditional)
    low, high = -64.0, 64.0
    def tilted(value):
        logits = logs + value * delays
        weights = np.exp(logits - logits.max(1, keepdims=True))
        return weights / weights.sum(1, keepdims=True)
    for _ in range(42):
        midpoint = (low + high) / 2
        distribution = tilted(midpoint)
        mean = float((mass[active, None] * distribution * delays).sum())
        if mean < target:
            low = midpoint
        else:
            high = midpoint
    result[active] = mass[active, None] * tilted((low + high) / 2)
    return result / result.sum()


def adjacent_delay(probabilities, target):
    """Strong transparent replacement baseline: exactly attain requested mean."""
    delays = np.asarray(DELAYS, float)
    delay = np.zeros(4)
    upper = int(np.searchsorted(delays, target, side="left"))
    if upper == 0:
        delay[0] = 1
    else:
        fraction = (target - delays[upper - 1]) / (delays[upper] - delays[upper - 1])
        delay[upper - 1], delay[upper] = 1 - fraction, fraction
    return np.asarray(probabilities).sum(1)[:, None] * delay


def controlled(observation, p, variant="project"):
    target = targets(observation)
    p = np.asarray(p, float)
    p = p / p.sum()
    if variant not in ("delay_only", "canonical"):
        p = project_policy(p, stale_mask(observation), target["stale_budget"])
    if variant in ("project", "delay_only"):
        p = project_delay(p, target["delay_mean"])
    elif variant == "override":
        p = adjacent_delay(p, target["delay_mean"])
    return p


def wrap(predict, variant):
    def call(observations):
        normalized = [canonical_observation(wire_roundtrip(o)) for o in observations]
        values = predict(normalized)
        return np.asarray([controlled(o, p, variant) for o, p in zip(normalized, values)])
    return call


def distribution_metrics(observation, p, reference):
    p, reference = np.asarray(p, float), np.asarray(reference, float)
    p, reference = p/p.sum(), reference/reference.sum()
    target = targets(observation)
    delay = float(p.sum(0) @ np.asarray(DELAYS))
    stale = float(p[stale_mask(observation)].sum())
    positive = p > 0
    return dict(delay_mean=delay, delay_target=target["delay_mean"],
                delay_error=abs(delay-target["delay_mean"]), stale_mass=stale,
                stale_budget=target["stale_budget"], stale_exceedance=max(0, stale-target["stale_budget"]),
                policy_applicable=observation["profile"]["policy"] == "verify_stale" and bool(stale_mask(observation).any()),
                entropy=float(-(p[positive]*np.log(p[positive])).sum()),
                kl_to_native=float((p[positive]*np.log(p[positive]/np.maximum(reference[positive], 1e-12))).sum()),
                action_change=float(np.abs(p.sum(1)-reference.sum(1)).sum()/2),
                wait_probability=float(p[0].sum()))


def cards(row, limit=4):
    record = row["record"]
    ledger = record["extras"]["ledger"][:limit]
    output = []
    for item in ledger:
        probability, delay = item["action_probability_effect"], item["delay_minutes_effect"]
        statement = (
            f"For selected action {record['action']}, replacing the reported urgency value "
            f"{item['evidence_id']} with unknown gives a base-minus-intervened action "
            f"probability difference of {probability:+.6f} and an expected decision-delay "
            f"difference of {delay:+.6f} simulated minutes. These are model-output contrasts."
        )
        output.append(dict(evidence_id=item["evidence_id"], action_probability_effect=probability,
                           delay_minutes_effect=delay, statement=statement))
    return dict(abstain=not bool(output), claims=output)


def guarded_cards(row, generated):
    allowed = {c["evidence_id"]: c for c in cards(row)["claims"]}
    if not allowed and generated == {"evidence_ids": []}:
        return cards(row), False
    if (isinstance(generated, dict) and set(generated) == {"evidence_ids"}
        and isinstance(generated["evidence_ids"], list)
        and 1 <= len(generated["evidence_ids"]) <= min(4, len(allowed))
        and all(isinstance(key,str) and key in allowed for key in generated["evidence_ids"])
        and len(set(generated["evidence_ids"])) == len(generated["evidence_ids"])):
        return dict(abstain=False, claims=[allowed[k] for k in generated["evidence_ids"]]), False
    return cards(row), True


def unbiased_response_error(student_delta, samples0, samples1, weights):
    """Unbiased quadratic error for independent categorical feature draws.

    Rows in each sample are named response features. No clipping of negative
    estimates. Independent world resampling carries sampling noise once.
    """
    first, second = np.asarray(samples0), np.asarray(samples1)
    if len(first) < 2 or len(second) < 2:
        raise ValueError("Two independent draws per endpoint are required")
    observed_delta = second.mean(0)-first.mean(0)
    variance = first.var(0, ddof=1)/len(first) + second.var(0, ddof=1)/len(second)
    return float(np.sum(np.asarray(weights)*((np.asarray(student_delta)-observed_delta)**2-variance)))
