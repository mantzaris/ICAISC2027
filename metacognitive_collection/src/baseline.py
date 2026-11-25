"""Finite-hypothesis adaptation of BED-LLM's compatibility-filtered EIG."""
import torch

from .model import AGE_BINS


def filtered_belief(generated, episode, model, threshold=0.02, soft=False):
    # Exhaustive typed support replaces sampling duplicates from a small ontology.
    candidates = generated > 0
    if not bool(candidates.any().item()):
        candidates = torch.ones_like(generated, dtype=torch.bool)
    received_ids = {o["id"] for o in episode.policy_view()["observations"]}
    rows = [o for o in episode.observations if o.observation_id in received_ids and o.value is not None]
    if not rows:
        result = candidates.float()
        return result / result.sum(), {"retained": int(result.sum().item()), "empty_filter": False}
    ages = torch.tensor([episode.epoch - o.acquisition_tick / episode.config.tick_scale for o in rows], device="cuda")
    bins = (ages[:, None] - torch.tensor(AGE_BINS, device="cuda")[None]).abs().argmin(1)
    sources = torch.tensor([o.source for o in rows], device="cuda")
    values = torch.tensor([o.value for o in rows], device="cuda")
    tables = model.table[bins, sources]
    observed_likelihood = tables.gather(-1, values[:, None, None, None].expand(-1, 2, 7, 1)).squeeze(-1)
    if soft:
        log_weight = observed_likelihood.clamp_min(1e-6).log().sum(0)
        log_weight = log_weight.masked_fill(~candidates, -torch.inf)
        result = log_weight.flatten().softmax(0).reshape(2, 7)
        return result, {"retained": int(candidates.sum().item()), "empty_filter": False, "soft": True}
    retained = candidates & (observed_likelihood >= threshold).all(0)
    empty = not bool(retained.any().item())
    if empty:
        # Explicit conservative failure handling, never a hidden simulator label.
        result = torch.zeros_like(generated)
        result[:, -1] = 0.5
    else:
        result = retained.float() / retained.sum()
    return result, {"retained": int(retained.sum().item()), "empty_filter": empty,
                    "threshold": threshold, "candidate_count": int(candidates.sum().item())}
