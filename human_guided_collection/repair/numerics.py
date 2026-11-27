"""Exact finite-state acquisition/review planning, entirely on CUDA float64.

Four snapshot channels and two potentially abstaining report interpretations.
The four graph structures encode alias and polarity bits for channel B.
"""
from functools import lru_cache
import torch
from study.common import tensor

HORIZON = 4
SENSOR_BUDGET = 3
REPORT_TRUTH = .90


@lru_cache(None)
def grids():
    bits = torch.cartesian_prod(*[torch.arange(2, device="cuda") for _ in range(4)])
    models = torch.cartesian_prod(*[torch.arange(2, device="cuda") for _ in range(2)])
    outcomes = torch.cartesian_prod(*[torch.arange(2, device="cuda") for _ in range(4)],
                                   *[torch.arange(3, device="cuda") for _ in range(2)])
    states = torch.cartesian_prod(*[torch.arange(3, device="cuda") for _ in range(4)],
                                 *[torch.arange(4, device="cuda") for _ in range(2)])
    weights = tensor([432, 144, 48, 16, 4, 1], dtype=torch.long)
    evidence = ((states[:, None, :] == 0) | (states[:, None, :] - 1 == outcomes[None, :, :])).all(-1).double()
    children = []
    for action in range(6):
        variants = []
        for result in range(3):
            changed = states.clone(); changed[:, action] = result + 1 if action >= 4 or result < 2 else 1
            variants.append((changed * weights).sum(-1))
        children.append(torch.stack(variants, -1))
    children = torch.stack(children, 1)
    used = (states != 0).sum(-1)
    sensors = (states[:, :4] != 0).sum(-1)
    available = (states == 0) & (used[:, None] < HORIZON)
    available[:, :4] &= sensors[:, None] < SENSOR_BUDGET
    mapped = bits[None, :, :].expand(4, -1, -1).clone()
    mapped[:, :, 1] = torch.where(models[:, 0, None].bool(), bits[None, :, 0], bits[None, :, 1]) ^ models[:, 1, None]
    destination = (mapped * tensor([8, 4, 2, 1], dtype=torch.long)).sum(-1)
    return dict(bits=bits, models=models, outcomes=outcomes, states=states, weights=weights,
                evidence=evidence, children=children, used=used, sensors=sensors,
                available=available, destination=destination)


def base_distribution(prior, accuracy):
    """Independent sensor errors conditional on a binary target, before edits."""
    g = grids(); bits = g["bits"]
    prior = tensor(prior).reshape(-1)
    accuracy = tensor(accuracy).reshape(-1, 4)
    probability = torch.where(bits[None, None, :, :] == tensor([0, 1], dtype=torch.long)[None, :, None, None],
                              accuracy[:, None, None, :], 1 - accuracy[:, None, None, :]).prod(-1)
    return probability * torch.stack((1 - prior, prior), -1)[:, :, None]


def graph_distributions(base):
    """Push-forward of base mass through executable alias/polarity graph edits."""
    base = tensor(base).reshape(-1, 2, 16)
    destination = grids()["destination"]
    return torch.zeros((len(base), 4, 2, 16), device="cuda", dtype=torch.float64).scatter_add_(
        -1, destination[None, :, None, :].expand(len(base), -1, 2, -1), base[:, None, :, :].expand(-1, 4, -1, -1))


def default_confusion():
    # Topic x stated document bit x emitted bit/abstention. Development may fit it.
    return tensor([[[.97, .01, .02], [.01, .97, .02]]] * 2)


def make_joint(base, confusion=None, model_prior=None, independent=False):
    """Joint distribution over structure, target, sensors and parsed reports.

    The report channel composes noisy document truth with interpreter confusion.
    All methods receive the same model; selectors never observe unqueried text.
    """
    g = grids(); confusion = default_confusion() if confusion is None else tensor(confusion)
    prior = tensor([.25] * 4) if model_prior is None else tensor(model_prior)
    documents = torch.where(g["models"].T[:, :, None] == tensor([0, 1], dtype=torch.long)[None, None, :],
                            tensor(REPORT_TRUTH), tensor(1 - REPORT_TRUTH))
    channel = torch.einsum("tmd,tdr->tmr", documents, confusion)
    x = g["outcomes"]
    sensor_index = (x[:, :4] * tensor([8, 4, 2, 1], dtype=torch.long)).sum(-1)
    structural = graph_distributions(base)
    if independent:
        # Matched ablation: retain each target-conditional marginal while
        # discarding dependence, including the dependence introduced by aliasing.
        target_mass = structural.sum(-1)
        ones = torch.einsum("bmzk,kd->bmzd", structural, g["bits"].double()) / target_mass[..., None].clamp_min(1e-30)
        structural = torch.where(g["bits"][None, None, None, :, :].bool(),
            ones[..., None, :], 1 - ones[..., None, :]).prod(-1) * target_mass[..., None]
    joint = structural[..., sensor_index] * prior[None, :, None, None]
    joint = joint * channel[0, :, x[:, 4]][None, :, None, :] * channel[1, :, x[:, 5]][None, :, None, :]
    return joint


def tables(base, confusion=None, model_prior=None, independent=False):
    joint = make_joint(base, confusion, model_prior, independent)
    g = grids()
    numerators = torch.einsum("bmzk,sk->bsmz", joint, g["evidence"])
    mass = numerators.sum((-1, -2))
    probability = numerators[..., 1].sum(-1) / mass.clamp_min(1e-30)
    probability = torch.where(mass > 1e-30, probability, tensor(.5))
    branches = mass[:, g["children"]] / mass[:, :, None, None].clamp_min(1e-30)
    branches[:, :, :4, 2] = 0
    return dict(probability=probability, risk=probability * (1 - probability), mass=mass,
                branches=branches, model_posterior=numerators.sum(-1) / mass[:, :, None].clamp_min(1e-30))


def solve(table, review_cost=0., allow_review=True):
    """Bellman recursion for the declared joint model, not a robustness theorem."""
    g = grids(); value = table["risk"].clone()
    action = torch.full_like(value, -1, dtype=torch.long)
    feasible = g["available"].clone()
    if not allow_review: feasible[:, 4:] = False
    costs = tensor([0.] * 4 + [review_cost] * 2)
    for count in range(HORIZON - 1, -1, -1):
        q = (table["branches"] * value[:, g["children"]]).sum(-1) + costs[None, None, :]
        q = torch.where(feasible[None, :, :], q, tensor(float("inf")))
        best, chosen = q.min(-1)
        improve = (best < table["risk"] - 1e-12) & (g["used"][None, :] == count)
        value = torch.where(improve, best, value)
        action = torch.where(improve, chosen, action)
    return dict(value=value, action=action)


def state_index(values):
    return int((tensor(values, dtype=torch.long) * grids()["weights"]).sum())


def condition_trace(table, policy, row, state):
    index = state_index(state)
    g = grids()
    q = (table["branches"][row, index] * policy["value"][row, g["children"][index]]).sum(-1)
    return dict(state=list(state), state_index=index, probability=float(table["probability"][row, index]),
                model_posterior=table["model_posterior"][row, index].tolist(),
                feasible=g["available"][index].tolist(), continuation_loss_without_query_price=q.tolist(),
                bayes_risk=float(table["risk"][row, index]), planned_loss=float(policy["value"][row, index]),
                planned_action=int(policy["action"][row, index]))
