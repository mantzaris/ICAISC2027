"""CUDA acquisition rules for the separate, prospective follow-up."""
import torch
from study.numerics import acquisition, entropy, js, target_distribution


def scores(posterior, likelihood, target, weights, coefficient, rule):
    base = acquisition(posterior, likelihood, target, weights, coefficient)
    prediction = (posterior[:, None, :] * likelihood[None, :, :]).sum(-1)
    distributions = torch.stack((1 - prediction, prediction), dim=-1)
    delta = base["branch_target_probability"][0] - base["branch_target_probability"][1:]
    discrimination = js(distributions[:1], distributions[1:]).clamp_min(0)
    denominator = weights.sum().clamp_min(1)
    ipv = (weights[:, None] * delta[:, None].square() * discrimination).sum(0) / denominator
    committee = (weights[:, None] * discrimination).sum(0) / denominator
    # Expected reduction of binary Brier Bayes risk: Var(E[Z | Y]).
    joint = posterior[0][None, :] * likelihood
    q1 = joint.sum(-1)
    z1 = (joint * target[None, :]).sum(-1) / q1.clamp_min(1e-15)
    joint0 = posterior[0][None, :] * (1 - likelihood)
    z0 = (joint0 * target[None, :]).sum(-1) / (1 - q1).clamp_min(1e-15)
    p = base["target_probability"]
    brier_gain = (q1 * (z1 - p).square() + (1 - q1) * (z0 - p).square()).clamp_min(0)
    latent_gain = entropy(distributions[0]) - (posterior[0][None, :] * entropy(
        torch.stack((1 - likelihood, likelihood), dim=-1))).sum(-1)
    additions = {"eig": 0 * ipv, "ipv": ipv, "committee": committee,
                 "contraction": base["verification"]}
    if rule == "brier":
        score = brier_gain
    elif rule == "latent":
        score = latent_gain
    elif rule in additions:
        score = base["gain"] + coefficient * additions[rule]
    else:
        raise ValueError("Unknown acquisition rule: " + rule)
    base.update(score=score, ipv=ipv, committee=committee, brier_gain=brier_gain,
                latent_gain=latent_gain, predictive_discrimination=discrimination,
                target_influence=delta, branch_forecast=prediction)
    return base


def native_conditional(features, epoch, observations, residual=.15, correlation_epochs=4.):
    """A proper binary Markov error kernel around each calibration trajectory.

    Conditional residual probability is e+(old_error-e)*exp(-lag/tau).
    Thus repeated readings are correlated conditional on a trajectory. Missing
    prototype entries contribute an uninformative, independent Bernoulli(.5).
    The most recent returned observation of each source suffices for this model.
    """
    current = features[epoch].T  # action, hypothesis
    error = torch.full_like(current, residual, dtype=torch.float64)
    latest = {}
    for observation in observations:
        if observation["value"] is not None:
            latest[observation["source"]] = observation
    for source, old in latest.items():
        previous = features[old["acquired"], :, source]
        old_error = (previous != old["value"]).to(torch.float64)
        rho = torch.exp(torch.as_tensor(-(epoch - old["acquired"]) / correlation_epochs,
                                       device="cuda", dtype=torch.float64))
        conditional = residual + (old_error - residual) * rho
        error[source] = torch.where(previous < 0, error[source], conditional)
    probability = torch.where(current.bool(), 1 - error, error)
    return torch.where(current < 0, torch.full_like(probability, .5), probability)
