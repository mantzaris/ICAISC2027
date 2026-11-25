"""All scoring, resource arithmetic, and monitor reductions execute on CUDA."""
import torch


def entropy(p, dim=-1):
    return -(p * p.clamp_min(1e-12).log()).sum(dim=dim)


def information(belief, likelihood):
    """belief: [2,7], likelihood: [actions,2,7,2 outcomes]."""
    if not belief.is_cuda or not likelihood.is_cuda:
        raise RuntimeError("CUDA tensors required")
    joint = likelihood * belief.unsqueeze(0).unsqueeze(-1)
    predictive = joint.sum(dim=(1, 2))
    joint_gain = entropy(predictive) - (belief.unsqueeze(0) * entropy(likelihood)).sum(dim=(1, 2))
    state_mass = belief.sum(dim=1)
    conditional_state = joint.sum(dim=2) / state_mass.clamp_min(1e-12)[None, :, None]
    state_gain = entropy(predictive) - (state_mass[None] * entropy(conditional_state)).sum(dim=1)
    conditional_gain = (joint_gain - state_gain).clamp_min(0)
    return {"predictive": predictive, "world": state_gain.clamp_min(0),
            "diagnostic": conditional_gain, "joint": joint_gain.clamp_min(0)}


def monitor(episode):
    cfg, device = episode.config, episode.world.device
    # Bounded record supports identical memory retention across all variants.
    rows = []
    for s in range(4):
        observed = [o for o in episode.observations if o.source == s and o.value is not None]
        rows.extend(observed[-cfg.per_source_memory:])
    residuals = torch.zeros(4, device=device)
    if rows:
        sources = torch.tensor([o.source for o in rows], device=device)
        q = torch.tensor([o.forecast for o in rows], device=device)
        y = torch.tensor([o.value for o in rows], device=device, dtype=torch.float32)
        age = episode.epoch - torch.tensor([o.acquisition_tick / cfg.tick_scale for o in rows], device=device)
        weights = torch.ones_like(age) if cfg.remove_age_decay else torch.exp2(-age / cfg.half_life)
        excess = (y - q).square()
        if not cfg.remove_noise_centering:
            excess = excess - q * (1 - q)
        numer = torch.zeros(4, device=device).scatter_add_(0, sources, weights * excess)
        denom = torch.full((4,), cfg.pseudocount, device=device).scatter_add_(0, sources, weights)
        residuals = (numer / denom).clamp_min(0)
    gate = cfg.diagnostic_floor + (1 - cfg.diagnostic_floor) * (
        (residuals.max() - cfg.gate_threshold) / (1 - cfg.gate_threshold)).clamp(0, 1)
    return residuals, gate


ADAPTIVE_METHODS = ("proposed", "no_diagnostic", "no_age", "no_centering", "no_reopen", "no_reserve", "fixed_alarm")


def control_gate(episode, measured):
    return torch.as_tensor(episode.config.fixed_gate,device=measured.device) if episode.method == "fixed_alarm" else measured


def decision_belief(episode, base):
    _, gate = monitor(episode)
    gate = control_gate(episode, gate)
    rho = torch.as_tensor(episode.config.support_floor, device=base.device)
    if episode.method in ADAPTIVE_METHODS and episode.method != "no_reopen":
        alarm = ((gate-episode.config.diagnostic_floor)/(1-episode.config.diagnostic_floor)).clamp(0,1)
        rho = rho + (1-rho)*episode.config.reopening_max*alarm
    return (1-rho)*base + rho/14, float(rho.item())


def cost_denominator(episode):
    remaining = episode.resources
    ratios = torch.where(remaining[None, :] > 0,
                         episode.world.costs / remaining.clamp_min(1e-12)[None, :],
                         torch.zeros_like(episode.world.costs))
    if episode.method in ADAPTIVE_METHODS and episode.method != "no_reserve":
        _, gate = monitor(episode)
        gate = control_gate(episode, gate)
        ratios[:,2] /= gate.clamp_min(1e-6)
    delay = torch.tensor([episode.world.delays[s] + episode.config.jitter / 2 for s in range(4)],
                         device=episode.world.device)
    return 1 + ratios.sum(dim=1) + delay / max(1, episode.config.horizon - episode.epoch)


def choose(episode, belief, likelihood):
    info = information(belief, likelihood)
    residuals, gate = monitor(episode)
    used_gate = control_gate(episode, gate)
    denom = cost_denominator(episode)
    method = episode.method
    if method in ADAPTIVE_METHODS or method == "gate_only":
        weight = 0.0 if method == "no_diagnostic" else episode.config.diagnostic_weight * used_gate
        score = (info["world"] + weight * info["diagnostic"]) / denom
    elif method == "bed":
        score = info["joint"]
    else:
        score = info["joint"] / denom
    feasible = episode.feasible()
    # Stable argsort implements lower energy/delay/source tie priorities.
    ranked = torch.argsort(score, descending=True, stable=True)
    candidates = ranked[feasible[ranked]]
    action = int(candidates[0].item()) if len(candidates) and float(score[candidates[0]].item()) > 1e-10 else -1
    selection_rule = "score" if action >= 0 else "wait_no_positive_feasible_gain"
    if method == "fixed":
        # Predeclared cycle, with expensive independent checks every 16 epochs.
        preferred = 3 if episode.epoch % 16 == 8 else (2 if episode.epoch % 10 == 0 else (1 if episode.epoch % 4 == 0 else 0))
        action = preferred if bool(feasible[preferred].item()) else (0 if bool(feasible[0].item()) else -1)
        selection_rule = "fixed_schedule"
    draw = episode.world.exploration_draw[episode.epoch]
    if episode.config.exploration > 0 and float(draw[0].item()) < episode.config.exploration:
        options = torch.nonzero(feasible).flatten()
        if len(options):
            action = int(options[min(int((draw[1] * len(options)).item()), len(options) - 1)].item())
            selection_rule = "uniform_exploration"
    objectives = torch.cat((-info["world"][:, None], -info["diagnostic"][:, None], episode.world.costs,
                            torch.tensor(episode.world.delays, device=belief.device)[:, None]), dim=1)
    dominates = (objectives[:, None, :] <= objectives[None, :, :]).all(-1) & (objectives[:, None, :] < objectives[None, :, :]).any(-1)
    nondominated = feasible & ~(dominates & feasible[:, None]).any(dim=0)
    return action, {"world_gain": info["world"].tolist(), "diagnostic_gain": info["diagnostic"].tolist(),
                    "joint_gain": info["joint"].tolist(), "forecast_one": info["predictive"][:, 1].tolist(),
                    "gate": float(gate.item()), "control_gate": float(used_gate.item()),
                    "selection_rule": selection_rule, "source_excess_error": residuals.tolist(),
                    "cost_denominator": denom.tolist(), "score": score.tolist(),
                    "feasible": feasible.tolist(), "nondominated": nondominated.tolist()}
