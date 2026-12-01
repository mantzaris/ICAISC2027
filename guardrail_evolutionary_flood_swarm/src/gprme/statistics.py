"""Registered crossed bootstrap with explicit optional shared search factors."""
from __future__ import annotations

import math
import random
from statistics import fmean
from .search import quantile


def crossed_effect(records, method, comparator, suite, expected_blocks,
                   expected_seeds, realizations=(0, 1), resamples=10000, seed=7719, matched_policy_seeds=None):
    """Return paired-world effect after averaging nested realizations.

    Explicit matched_policy_seeds pairs jointly resample registered searched
    panel-draw units. Without that contract, methods remain independent; equal
    numeric seed IDs never create implicit pairing.

    Every row needs method/suite/block/seed/realization/completion. Explicit
    expected keys prevent silent complete-case deletion or pseudo-replication.
    Invalid plans, policy failures, and budget exhaustion remain numeric rows;
    infrastructure failures must first complete their registered retry.
    """
    records = tuple(records)
    blocks = tuple(expected_blocks)
    realizations = tuple(realizations)
    if not realizations or len(set(realizations)) != len(realizations):
        raise ValueError("distinct nonempty registered realizations required")
    if len(set(blocks)) != len(blocks) or not blocks:
        raise ValueError("distinct nonempty registered blocks required")
    if method == comparator or type(resamples) is not int or resamples < 1 or type(seed) is not int:
        raise ValueError("distinct methods and positive resamples required")
    methods = (method, comparator)
    cube = {}
    for name in methods:
        seeds = tuple(expected_seeds[name])
        if not seeds or len(set(seeds)) != len(seeds):
            raise ValueError("distinct nonempty registered seeds required")
        if name == "CLASSICAL" and len(seeds) != 1:
            raise ValueError("deterministic conventional baseline has one configuration, not replicated policy seeds")
        wanted = {(b, s, r) for b in blocks for s in seeds for r in realizations}
        values = {}
        for row in records:
            if row["method"] != name or row["suite"] != suite:
                continue
            key = row["block"], row["seed"], row["realization"]
            if key not in wanted or key in values:
                raise ValueError("unexpected or duplicate evaluation row")
            score = row["completion"]
            if type(score) not in (int, float) or not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError("completion must be a finite fraction, including failed-policy rows")
            values[key] = score
        if set(values) != wanted:
            raise ValueError(f"incomplete required matrix for {name}: {len(wanted - set(values))} missing")
        cube[name] = {(b, s): fmean(values[b, s, r] for r in realizations) for b in blocks for s in seeds}
    pairs = None
    if matched_policy_seeds is not None:
        if "CLASSICAL" in methods or not isinstance(matched_policy_seeds, (list, tuple)):
            raise ValueError("matched search pairs require two stochastic cohorts")
        if any(not isinstance(pair, (list, tuple)) or len(pair) != 2 for pair in matched_policy_seeds):
            raise ValueError("complete unique explicit matched-policy pairs required")
        pairs = tuple(tuple(pair) for pair in matched_policy_seeds)
        if (not pairs or any(len(pair) != 2 for pair in pairs) or
                len(pairs) != len(expected_seeds[method]) or len(pairs) != len(expected_seeds[comparator]) or
                len({pair[0] for pair in pairs}) != len(pairs) or len({pair[1] for pair in pairs}) != len(pairs) or
                {pair[0] for pair in pairs} != set(expected_seeds[method]) or
                {pair[1] for pair in pairs} != set(expected_seeds[comparator])):
            raise ValueError("complete unique explicit matched-policy pairs required")
    means = {name: fmean(cube[name].values()) for name in methods}
    rng = random.Random(seed)
    effects = []
    for _ in range(resamples):
        sampled_blocks = rng.choices(blocks, k=len(blocks))
        if pairs is None:
            sampled_seeds = {name: rng.choices(tuple(expected_seeds[name]), k=len(expected_seeds[name])) for name in methods}
        else:
            sampled_pairs = rng.choices(pairs, k=len(pairs))
            sampled_seeds = {method: [pair[0] for pair in sampled_pairs], comparator: [pair[1] for pair in sampled_pairs]}
        boot_means = {name: fmean(cube[name][b, s] for b in sampled_blocks for s in sampled_seeds[name]) for name in methods}
        effects.append(boot_means[method] - boot_means[comparator])
    return {"suite": suite, "method": method, "comparator": comparator,
            "effect": means[method] - means[comparator],
            "ci95": [quantile(effects, .025), quantile(effects, .975)],
            "one_sided_97_5_lower": quantile(effects, .025),
            "blocks": len(blocks), "policy_seeds": {m: len(expected_seeds[m]) for m in methods},
            "realizations_per_block_seed": len(realizations), "resamples": resamples,
            "bootstrap_seed": seed, "seed_resampling": "matched_registered_search_panel" if pairs is not None else "independent_between_methods",
            "method_means": means}


# Numerical equality only: eight binary64 ULPs at the unit fraction scale.
# This changes neither registered margins nor the percentile interval method.
MARGIN_TIE_ATOL = 8 * math.ulp(1.0)


def margin_decision(effect, margin):
    """Treat sub-roundoff endpoint/margin differences as arithmetic ties.

    The fixed 8-ULP band is an explicit comparison convention for fraction
    effects, not a statistical uncertainty allowance or practical margin.
    """
    low, high = effect["ci95"]
    if (any(type(v) not in (int,float) or not math.isfinite(v) for v in (low,high,margin))
            or not -1 <= low <= high <= 1):
        raise ValueError("finite ordered fraction-effect interval and margin required")
    if low - margin > MARGIN_TIE_ATOL:
        return "supported"
    if margin - high > MARGIN_TIE_ATOL:
        return "target_ruled_out"
    return "inconclusive"


def conjunction(effects, structural_violations, completed_runs, required_runs):
    margins = {"H1": .05, "H2": .02, "H3": .03, "G1": -.02}
    if (type(completed_runs) is not int or type(required_runs) is not int or
            set(effects) != set(margins) or completed_runs != required_runs or required_runs < 1):
        raise ValueError("all registered hypotheses and all required runs must be complete")
    if type(structural_violations) is not int or structural_violations < 0:
        raise ValueError("nonnegative integer violation count required")
    decisions = {h: margin_decision(effects[h], margin) for h, margin in margins.items()}
    decisions["G2"] = "supported" if structural_violations == 0 else "failed"
    return {"decisions": decisions, "conjunction_supported": all(v == "supported" for v in decisions.values())}


def select_comparators(validation_summary):
    """Input is already averaged over registered validation worlds/seeds.

    Root runner must validate underlying rows before supplying summaries.
    Deterministic ties: lower measured cost, then method ID.
    """
    eligible = {"ORDINARY_QD", "SCALAR_EVOLUTION", "FIXED_LLM", "MAPPO", "CLASSICAL"}
    if set(validation_summary) != eligible:
        raise ValueError("all five comparator methods required")
    for row in validation_summary.values():
        if row.get("suite") != "VALIDATION_STRESS":
            raise ValueError("comparator selection is development-only")
        if not 0 <= row["completion"] <= 1 or not math.isfinite(row["gpu_seconds"]) or row["gpu_seconds"] < 0:
            raise ValueError("invalid comparator metrics")
    key = lambda name: (-validation_summary[name]["completion"], validation_summary[name]["gpu_seconds"], name)
    return {"H1": min(eligible, key=key), "H3": min({"CLASSICAL", "MAPPO"}, key=key)}


def practical_metrics(rows):
    """Pooled descriptive counts with prospective R-type7 conditional quantiles.

    This pooled ratio is distinct from the primary equal-block/seed mean.
    Recorded historical engine quantiles are never overwritten.
    """
    rows=tuple(rows)
    if not rows:
        raise ValueError("nonempty completed episodes required")
    for r in rows:
        for key in ('issued_tasks','valid_tasks','radio_bytes','structural_violations'):
            if type(r[key]) is not int or r[key]<0:
                raise ValueError('nonnegative integer '+key+' required')
        for key in ('issued_weight','valid_weight','runtime_gpu_seconds'):
            if type(r[key]) not in (int,float) or not math.isfinite(r[key]) or r[key]<0:
                raise ValueError('finite nonnegative '+key+' required')
        if r['issued_tasks']<=0 or r['issued_weight']<=0:
            raise ValueError('every episode needs positive task denominators')
        if not 0 <= r['valid_tasks'] <= r['issued_tasks'] or not 0 <= r['valid_weight'] <= r['issued_weight']:
            raise ValueError('inconsistent service counts')
        if (r['valid_tasks']==0 and r['valid_weight']!=0) or (r['valid_tasks']==r['issued_tasks'] and r['valid_weight']!=r['issued_weight']):
            raise ValueError('raw and weighted complete/empty outcomes disagree')
        if len(r['valid_latencies']) != r['valid_tasks']:
            raise ValueError('latency list must include every valid report')
        if any(type(v) not in (int,float) or not math.isfinite(v) or v<0 for v in r['valid_latencies']):
            raise ValueError('finite nonnegative valid report latencies required')
    issued=sum(r['issued_tasks'] for r in rows);valid=sum(r['valid_tasks'] for r in rows)
    weight=sum(r['issued_weight'] for r in rows)
    latencies=[value for r in rows for value in r['valid_latencies']]
    return {'episodes':len(rows),'raw_valid_per_100':100*valid/issued,
            'weighted_completion_pooled':sum(r['valid_weight'] for r in rows)/weight,
            'p95_valid_report_latency':quantile(latencies,.95) if valid else None,
            'quantile_rule':'R_type7; pooled valid reports; descriptive conditional endpoint',
            'primary_estimand_warning':'pooled task-weight ratio differs from equal-block/seed primary mean',
            'radio_kib_per_valid_report':sum(r['radio_bytes'] for r in rows)/1024/valid if valid else None,
            'runtime_gpu_seconds_per_episode':sum(r['runtime_gpu_seconds'] for r in rows)/len(rows),
            'structural_violations':sum(r['structural_violations'] for r in rows)}


def representative_recovery(rows, regime='partition_relay_loss'):
    """Predeclared paired effect nearest median; stable scenario-hash ties.

    Each row is one pre-aggregated scenario with a paired FULL/ORDINARY effect.
    Returns all eligible IDs for selection audit; no matching case stays None.
    """
    eligible = [row for row in rows if row.get('regime') == regime]
    if not eligible:
        return {'selected': None, 'eligible_ids': [], 'reason': 'no eligible scenario'}
    if len({r['scenario_hash'] for r in eligible}) != len(eligible):
        raise ValueError('aggregate each scenario before representative selection')
    effects = [r['paired_effect'] for r in eligible]
    if any(not math.isfinite(value) for value in effects):
        raise ValueError('finite paired effects required')
    median = quantile(effects, .5)
    selected = min(eligible, key=lambda r: (abs(r['paired_effect'] - median), r['scenario_hash']))
    return {'selected': selected, 'eligible_ids': sorted(r['scenario_hash'] for r in eligible),
            'median_effect': median, 'rule': 'nearest median paired effect, stable scenario hash tie'}


def representative_failure(rows):
    """Boolean failure eligibility must come from the frozen failure definition."""
    eligible = [r for r in rows if r.get('registered_failure') is True]
    if len({r['scenario_hash'] for r in eligible}) != len(eligible):
        raise ValueError('duplicate eligible failure scenario')
    return {'selected': min(eligible, key=lambda r: r['scenario_hash']) if eligible else None,
            'eligible_ids': sorted(r['scenario_hash'] for r in eligible),
            'rule': 'first stable scenario hash meeting registered failure definition'}
