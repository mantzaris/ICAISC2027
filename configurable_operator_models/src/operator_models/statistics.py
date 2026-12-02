"""Paired cluster inference with nested reference-draw resampling on RunPod."""
from __future__ import annotations

import numpy as np
import torch

from .models import response_weights


def interval(values):
    lower, upper = np.quantile(np.asarray(values), [0.025, 0.975])
    return {"lower": float(lower), "upper": float(upper)}


def lower_test(estimate, draws, threshold=0):
    """One-sided null-centered bootstrap, lower alternative; plus-one correction."""
    values = np.asarray(draws)
    centered = values - values.mean()
    p = (1 + np.sum(centered <= estimate - threshold)) / (len(values) + 1)
    ci = interval(values)
    return dict(estimate=float(estimate), threshold=float(threshold), p_value=float(p), **ci,
                decision="supported" if ci["upper"] < threshold else "ruled_out" if ci["lower"] > threshold else "inconclusive")


def holm(p_values):
    order = sorted(p_values, key=p_values.get)
    adjusted, previous = {}, 0.0
    for rank, key in enumerate(order):
        previous = max(previous, (len(order) - rank) * p_values[key])
        adjusted[key] = min(1.0, previous)
    return adjusted


def nested_reference_bootstrap(predictions, samples, clusters, replicates=5000, seed=271828, batch_size=100):
    """predictions: method×seed×pair×member×action×delay.

    Resample original worlds/days, retain all their pairs, and independently
    resample reference draws in each selected cluster copy. Average model-seed
    metrics within each pair. The denominator is the retained pair count,
    not a fabricated count of independent decisions or training seeds.
    """
    device = "cuda"
    p = torch.as_tensor(predictions, device=device, dtype=torch.float64).flatten(-2)
    sampled = torch.as_tensor(samples, device=device, dtype=torch.long)
    n_methods, n_seeds, n_pairs, n_members, n_classes = p.shape
    if n_members != 2 or n_classes != 32:
        raise ValueError("Unexpected response distribution shape")
    unique = sorted(set(clusters))
    groups = [[i for i, cluster in enumerate(clusters) if cluster == c] for c in unique]
    k = max(map(len, groups))
    index = torch.zeros((len(unique), k), dtype=torch.long, device=device)
    mask = torch.zeros((len(unique), k), dtype=torch.bool, device=device)
    for i, group in enumerate(groups):
        index[i, :len(group)] = torch.tensor(group, device=device)
        mask[i, :len(group)] = True
    n_draws = sampled.shape[-1]
    def features(probabilities):
        joint = probabilities.reshape(*probabilities.shape[:-1], 8, 4)
        return torch.cat([joint.sum(-1), joint.sum(-2).cumsum(-1)[..., :3]], -1)
    q = torch.zeros((n_pairs, 2, 32), dtype=torch.float64, device=device)
    q.scatter_add_(-1, sampled, torch.ones_like(sampled, dtype=torch.float64) / n_draws)
    target_delta = features(q)[:, 1] - features(q)[:, 0]
    student_delta = features(p)[:, :, :, 1] - features(p)[:, :, :, 0]
    w = response_weights(device, torch.float64)
    logs = p.clamp_min(1e-8).log()
    point_error = ((student_delta - target_delta).square() * w).sum(-1).mean(1).mean(-1)
    point_ce = -(logs * q).sum(-1).mean(-1).mean(1).mean(-1)
    generator = torch.Generator(device=device).manual_seed(seed)
    errors, ces = [], []
    for start in range(0, replicates, batch_size):
        b = min(batch_size, replicates - start)
        worlds = torch.randint(len(unique), (b, len(unique)), generator=generator, device=device)
        pair_ix, valid = index[worlds].flatten(1), mask[worlds].flatten(1)
        ref = sampled[pair_ix]
        within = torch.randint(n_draws, ref.shape, generator=generator, device=device)
        labels = ref.gather(-1, within)
        qb = torch.zeros((*labels.shape[:-1], 32), dtype=torch.float64, device=device)
        qb.scatter_add_(-1, labels, torch.ones_like(labels, dtype=torch.float64) / n_draws)
        delta = features(qb)[:, :, 1] - features(qb)[:, :, 0]
        e = ((student_delta[:, :, pair_ix] - delta).square() * w).sum(-1).mean(1)
        ce = -(logs[:, :, pair_ix] * qb).sum(-1).mean(-1).mean(1)
        denominator = valid.sum(-1)
        errors.append(((e * valid).sum(-1) / denominator).cpu().numpy())
        ces.append(((ce * valid).sum(-1) / denominator).cpu().numpy())
    return dict(point_error=point_error.cpu().numpy(), point_ce=point_ce.cpu().numpy(),
                error_draws=np.concatenate(errors, axis=1), ce_draws=np.concatenate(ces, axis=1),
                clusters=len(unique), pairs=n_pairs, reference_samples=n_draws, training_seeds=n_seeds)


def fidelity_contrasts(bootstrap, methods, comparator="D", ratio=0.85, ce_margin=0.05):
    p, b = methods.index("P"), methods.index(comparator)
    error = lower_test(bootstrap["point_error"][p] - ratio * bootstrap["point_error"][b],
                       bootstrap["error_draws"][p] - ratio * bootstrap["error_draws"][b])
    guard = lower_test(bootstrap["point_ce"][p] - bootstrap["point_ce"][b],
                       bootstrap["ce_draws"][p] - bootstrap["ce_draws"][b], ce_margin)
    return dict(comparator=comparator, error_ratio_target=ratio, response_error=error, fidelity_guard=guard,
                supported=error["decision"] == "supported" and guard["decision"] == "supported",
                conjunction_p=max(error["p_value"], guard["p_value"]))


def paired_cluster_bootstrap(rows, cluster_key, value_keys, seed, replicates=5000):
    """Compact scalar outcome analysis, paired by the same original worlds/days."""
    clusters = sorted(set(r[cluster_key] for r in rows))
    groups = [[r for r in rows if r[cluster_key] == c] for c in clusters]
    totals = np.array([[sum(float(r[k]) for r in group) for k in value_keys] for group in groups])
    sizes = np.array([len(g) for g in groups])
    rng = np.random.default_rng(seed)
    selected = rng.integers(len(clusters), size=(replicates, len(clusters)))
    draws = totals[selected].sum(1) / sizes[selected].sum(1)[:, None]
    return dict(point=totals.sum(0) / sizes.sum(), draws=draws, clusters=len(clusters))


def wilson(successes, trials):
    if trials == 0:
        return {"estimate": None, "lower": None, "upper": None, "n": 0}
    z = 1.959963984540054
    p = successes / trials
    den = 1 + z * z / trials
    center = (p + z * z / (2 * trials)) / den
    half = z / den * np.sqrt(p * (1 - p) / trials + z * z / (4 * trials * trials))
    return dict(estimate=p, lower=float(center - half), upper=float(center + half), n=trials)
