"""R/C/D/K/BT/P share observed facts, stable action identity, and physical masks."""
from __future__ import annotations

import copy
import numpy as np
import torch
from torch import nn
from torch.nn import functional as F

from .common import digest
from .simulator import DELAYS, REGIONS

MAX_ACTIONS = 8
CANDIDATE_DIM, GLOBAL_DIM, HISTORY_DIM = 24, 16, 8


def action_order(observation):
    return sorted(observation["candidates"], key=lambda a: (a["id"] != "wait", a["id"] != "update", a["id"]))


def encode(observation):
    """Canonical identity slots plus visible display rank; no hidden world input."""
    candidates = action_order(observation)
    request_map = {r["id"]: r for r in observation["requests"]}
    crew_map = {c["id"]: c for c in observation["crews"]}
    display_rank = {a["id"]: i for i, a in enumerate(observation["candidates"])}
    x = np.zeros((8, CANDIDATE_DIM), dtype=np.float32)
    mask = np.zeros(8, dtype=bool)
    for i, action in enumerate(candidates):
        mask[i] = True
        x[i, 23] = display_rank[action["id"]] / max(1, len(candidates) - 1)
        x[i, ("wait", "update", "assign").index(action["kind"])] = 1
        if action["kind"] != "assign":
            continue
        r, c = request_map[action["request_id"]], crew_map[action["crew"]]
        x[i, 3] = r["age"] / 128
        x[i, 4] = r["urgency"] if r["urgency"] is not None else 0
        x[i, 5] = r["urgency"] is None
        x[i, 6] = (observation["time"] - c["time"]) / 32
        x[i, 7] = r["verified_at"] is None
        x[i, 8] = 0 if r["verified_at"] is None else (observation["time"] - r["verified_at"]) / 128
        x[i, 9 + ("drainage", "clearance", "debris").index(r["task"])] = 1
        x[i, 12 + REGIONS.index(r["region"])] = 1
        x[i, 18 + int(c["id"][1:])] = 1
        x[i, 21] = c["region"] == r["region"]
        x[i, 22] = action["stage"]
    profile = observation["profile"]
    g = np.array([observation["time"] / 128, len(observation["requests"]) / 64,
                  observation["workload"], profile["proficiency"], profile["distraction"],
                  profile["latency"], profile["priority"], profile["information_loss"],
                  profile["policy"] == "verify_stale", sum(c["free"] for c in observation["crews"]) / 3,
                  len(candidates) / 8, sum(r["urgency"] is None for r in observation["requests"]) / 64,
                  sum(r["family"] == "tree" for r in observation["requests"]) / 64,
                  sum(r["family"] == "drainage" for r in observation["requests"]) / 64,
                  sum(r["age"] for r in observation["requests"]) / (64 * 128), 1], dtype=np.float32)
    history = np.zeros((4, HISTORY_DIM), dtype=np.float32)
    for i, record in enumerate(observation["history"][-4:]):
        history[i, :4] = [record["time"] / 128, record["visible_queue"] / 64, record["delay"] / 8, record["workload"]]
        history[i, 4 + ("wait", "update", "assign", "invalid").index(record["action_kind"])] = 1
    return x, g, history, mask


def tensor_batch(observations, device="cpu"):
    rows = [encode(o) for o in observations]
    return tuple(torch.as_tensor(np.stack([r[i] for r in rows]), device=device) for i in range(4))


def response_features(probabilities):
    action = probabilities.sum(-1)
    delay_cdf = probabilities.sum(-2).cumsum(-1)[..., :3]
    return torch.cat([action, delay_cdf], -1)


def response_weights(device=None, dtype=torch.float32):
    # Fixed eight-slot block, including padded zeros, independent of menu length.
    return torch.tensor([0.5 / 8] * 8 + [0.5 / 3] * 3, device=device, dtype=dtype)


def response_error(p, q):
    difference = (response_features(p[:, 1]) - response_features(p[:, 0]) -
                  response_features(q[:, 1]) + response_features(q[:, 0]))
    return (difference.square() * response_weights(p.device, p.dtype)).sum(-1)


def joint_ce(p, q):
    return -(q * p.clamp_min(1e-8).log()).sum((-1, -2))


def relational_loss(p, q):
    """RKD-D adaptation: mean-normalized distances, Huber loss, no angle term.

    Distances use the registered pairs rather than every cross-world pair.
    Norm zero is preserved; empty positive sets use denominator one.
    """
    weights = response_weights(p.device, p.dtype).sqrt()
    def distances(value):
        delta = (response_features(value[:, 1]) - response_features(value[:, 0])) * weights
        d = torch.linalg.vector_norm(delta, dim=-1)
        denominator = d[d > 1e-8].mean() if bool((d > 1e-8).any()) else d.new_tensor(1.0)
        return d / denominator.clamp_min(1e-8)
    return F.smooth_l1_loss(distances(p), distances(q), reduction="none")


def objective(p, q, coefficient=0.0, method="P", sources=None, shuffled_target=None):
    ce = joint_ce(p, q).mean(-1)  # Both endpoints, always.
    if method == "K":
        penalty = relational_loss(p, q)
    elif method == "shuffle":
        if shuffled_target is None:
            raise ValueError("Shuffle requires a registered compatible-source target permutation")
        delta = response_features(p[:, 1]) - response_features(p[:, 0])
        penalty = ((delta - shuffled_target).square() * response_weights(p.device, p.dtype)).sum(-1)
    else:
        penalty = response_error(p, q)
    loss = ce + coefficient * penalty
    if sources is None:
        return loss.mean()
    # Explicit source balancing prevents an unequal batch from changing w_S=w_H.
    unique = torch.unique(sources)
    return torch.stack([loss[sources == s].mean() for s in unique]).mean()


class JointStudent(nn.Module):
    def __init__(self):
        super().__init__()
        self.candidate = nn.Sequential(nn.Linear(CANDIDATE_DIM, 192), nn.SiLU(), nn.Linear(192, 192), nn.SiLU())
        self.history = nn.GRU(HISTORY_DIM, 128, batch_first=True)
        self.context = nn.Sequential(nn.Linear(GLOBAL_DIM + 128 + 192, 256), nn.SiLU(), nn.Linear(256, 256), nn.SiLU())
        self.head = nn.Sequential(nn.Linear(192 + 256, 576), nn.SiLU(), nn.Linear(576, 4))

    def forward(self, candidates, global_features, history, mask):
        c = self.candidate(candidates)
        _, h = self.history(history)
        pooled = (c * mask[..., None]).sum(1) / mask.sum(1).clamp_min(1)[:, None]
        context = self.context(torch.cat([global_features, h[-1], pooled], -1))
        logits = self.head(torch.cat([c, context[:, None].expand(-1, 8, -1)], -1))
        logits = logits.masked_fill(~mask[..., None], -torch.inf)
        return logits.flatten(1).softmax(-1).reshape(-1, 8, 4)


class ConditionalModel(nn.Module):
    """Conventional linear multinomial action and delay models (factorized)."""
    def __init__(self):
        super().__init__()
        # Main effects alone would cancel the global-control term in a softmax.
        # Explicit candidate/control products make this a genuinely conditional
        # multinomial comparator while retaining a conventional linear model.
        self.action = nn.Linear(CANDIDATE_DIM * 8 + GLOBAL_DIM + 4 * HISTORY_DIM, 1)
        self.delay = nn.Linear(GLOBAL_DIM + 4 * HISTORY_DIM, 4)

    def forward(self, candidates, global_features, history, mask):
        context = torch.cat([global_features, history.flatten(1)], -1)
        interactions = (candidates[..., None] * global_features[:, None, None, 2:9]).flatten(-2)
        scores = self.action(torch.cat([candidates, interactions, context[:, None].expand(-1, 8, -1)], -1)).squeeze(-1)
        actions = scores.masked_fill(~mask, -torch.inf).softmax(-1)
        delays = self.delay(context).softmax(-1)
        return actions[..., None] * delays[:, None]


class ProbabilisticTree:
    def __init__(self, max_depth=8, min_samples_leaf=8, smoothing=0.01, random_state=0):
        from sklearn.tree import DecisionTreeClassifier
        self.tree = DecisionTreeClassifier(max_depth=max_depth, min_samples_leaf=min_samples_leaf, random_state=random_state)
        self.smoothing = smoothing

    @staticmethod
    def features(observations):
        return np.stack([np.concatenate([a.flatten() for a in encode(o)]) for o in observations])

    def fit(self, observations, q):
        x = self.features(observations)
        rows, labels = np.nonzero(q.reshape(len(q), 32) > 0)
        self.tree.fit(x[rows], labels, sample_weight=q.reshape(len(q), 32)[rows, labels])
        return self

    def predict(self, observations):
        p = np.zeros((len(observations), 32), dtype=np.float64)
        p[:, self.tree.classes_.astype(int)] = self.tree.predict_proba(self.features(observations))
        p += self.smoothing / 32
        p = p.reshape(-1, 8, 4)
        for i, o in enumerate(observations):
            p[i, len(action_order(o)):] = 0
        return p / p.sum((1, 2), keepdims=True)


def rule_probabilities(observation):
    profile = observation["profile"]
    requests = {r["id"]: r for r in observation["requests"]}
    scores = []
    for action in action_order(observation):
        if action["kind"] == "wait":
            value = -0.8 + observation["workload"] * (1 - profile["proficiency"])
        elif action["kind"] == "update":
            value = -1 + 1.2 * profile["proficiency"]
        else:
            r = requests[action["request_id"]]
            urgency = 0.5 if r["urgency"] is None else r["urgency"]
            value = 1 + 2 * profile["priority"] * urgency + 2 * (1 - profile["priority"]) * r["age"] / 128
            if profile["policy"] == "verify_stale" and r["age"] > 12 and r["verified_at"] is None:
                value -= 3 * profile["proficiency"]
        scores.append(value)
    scores = np.asarray(scores) / (1.3 - 0.8 * profile["proficiency"] + 0.4 * observation["workload"])
    actions = np.exp(scores - scores.max())
    actions /= actions.sum()
    center = 3 * profile["latency"] + 0.5 * observation["workload"]
    ds = np.exp(-0.5 * (np.arange(4) - center) ** 2)
    ds /= ds.sum()
    p = np.zeros((8, 4))
    p[:len(actions)] = actions[:, None] * ds[None]
    return p


def sample_distribution(observation, p, rng):
    index = int(rng.choice(32, p=np.asarray(p).reshape(-1)))
    actions = action_order(observation)
    return actions[index // 4]["id"], DELAYS[index % 4], {"probabilities": np.asarray(p).tolist()}


def rule_operator(observation, rng):
    return sample_distribution(observation, rule_probabilities(observation), rng)


def intervene(observation, evidence_id):
    altered = copy.deepcopy(observation)
    item = next(e for e in altered["evidence"] if e["id"] == evidence_id)
    if item["field"] != "urgency":
        raise ValueError("Unregistered evidence intervention")
    item.update(value=None, missing=True, intervention="replace_with_unknown")
    next(r for r in altered["requests"] if r["id"] == item["request_id"])["urgency"] = None
    return altered


def intervention_ledger(observation, action_id, predict):
    base = np.asarray(predict([observation])[0])
    index = next(i for i, a in enumerate(action_order(observation)) if a["id"] == action_id)
    # Only candidate-referenced evidence, sorted and bounded prospectively.
    ids = {a.get("request_id") for a in observation["candidates"]}
    eligible = sorted(e["id"] for e in observation["evidence"] if e["request_id"] in ids and not e["missing"])[:4]
    altered = [intervene(observation, eid) for eid in eligible]
    predictions = predict(altered) if altered else []
    ledger = []
    for eid, obs, p in zip(eligible, altered, predictions):
        p = np.asarray(p)
        ledger.append(dict(evidence_id=eid, definition="value→unknown; timestamp and identity preserved",
                           intervention_input_hash=digest(obs), base=base.tolist(), intervened=p.tolist(),
                           action_probability_effect=float(base[index].sum() - p[index].sum()),
                           delay_minutes_effect=float((base.sum(0) - p.sum(0)) @ np.array(DELAYS))))
    return ledger
