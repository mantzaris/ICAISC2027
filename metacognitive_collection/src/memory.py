import json

import torch

from .acquisition import monitor
from .config import CAUSES, SOURCES

SYSTEM = """You are a generative scientific collection agent for synthetic environmental monitoring.
Infer the CURRENT binary environmental state (0 normal, 1 anomalous) and competing explanations.
Treat received measurements as fallible and asynchronous. A surprise can be a real world change OR a source fault.
Use acquisition times and response lags; an old healthy report can disagree with a new healthy report.
Sources: A updates every 1 native tick, nominal accuracy 0.88, no response lag;
B updates every 10 ticks, nominal accuracy 0.85, response lag 10 ticks;
C updates every 100 ticks, nominal accuracy 0.95, no response lag;
D is an independent but noisy on-request check, nominal accuracy 0.94, delivered 2 decision epochs later.
One decision epoch is 10 ticks. A, B, C requests usually arrive one epoch later. Missing readings are not negative readings.
Only the listed observations have been received. Forecasts are your own previous predictions, not measurements.
Before any observations, state 0 and state 1 are equally likely. There is no guaranteed initial normal state.
The previous revision may be wrong. Revise it from evidence. There is no known event time or guaranteed faulty source.
Return 14 nonnegative integer belief weights (sum should be 100) in this EXACT order:
[Z0_nominal,Z0_world_change,Z0_fault_A,Z0_fault_B,Z0_fault_C,Z0_fault_D,Z0_unresolved,
 Z1_nominal,Z1_world_change,Z1_fault_A,Z1_fault_B,Z1_fault_C,Z1_fault_D,Z1_unresolved].
Nominal: stable state and nominal source behavior. World_change: real environmental change; sources remain healthy.
Fault_s: that source became biased toward the opposite state while the environment remained stable.
Unresolved: the observations need an explanation outside these simple alternatives.
Uncertainty is appropriate when readings cannot distinguish causes. Keep meaningful alternative explanations.
Also GENERATE a brief revised explanation under 120 characters and cite up to three received observation IDs.
Use exactly the keys weights (the 14-element array), revision (a short string), and evidence (an array of IDs).
Return only that JSON. Do not invent observations or claim access to true labels."""

SCHEMA = {
    "type": "object",
    "properties": {
        "weights": {"type": "array", "items": {"type": "integer"}},
        "revision": {"type": "string"},
        "evidence": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["weights", "revision", "evidence"], "additionalProperties": False,
}


def memory_record(episode):
    device = episode.world.device
    stats = []
    for s in range(4):
        rows = [o for o in episode.observations if o.source == s and o.value is not None][-episode.config.per_source_memory:]
        if rows:
            y = torch.tensor([o.value for o in rows], dtype=torch.float32, device=device)
            q = torch.tensor([o.forecast for o in rows], device=device)
            stats.append({"source": SOURCES[s], "n": len(rows),
                          "mean_error": round(float((y - q).mean().item()), 3),
                          "brier": round(float((y - q).square().mean().item()), 3),
                          "last_acquisition_epoch": rows[-1].acquisition_tick / episode.config.tick_scale})
    method = episode.method
    if method in ("raw", "fixed", "bed", "bed_cost", "bed_soft"):
        return {"explicit_error_summary": "not supplied"}
    if method == "aggregate":
        rows = [o for s in range(4) for o in [x for x in episode.observations if x.source == s and x.value is not None][-episode.config.per_source_memory:]]
        if not rows:
            return {"n": 0, "pooled_error": None, "pooled_brier": None}
        y = torch.tensor([o.value for o in rows], dtype=torch.float32, device=device)
        q = torch.tensor([o.forecast for o in rows], device=device)
        return {"n": len(rows), "pooled_error": round(float((y-q).mean().item()), 3),
                "pooled_brier": round(float((y-q).square().mean().item()), 3)}
    if method == "shuffled":
        shift = 1 + episode.world.seed % 3
        stats = [dict(row, source=SOURCES[(SOURCES.index(row["source"]) + shift) % 4]) for row in stats]
    if method == "prose":
        return {"error_memory": " ".join(f"Source {r['source']} has {r['n']} scored forecasts: mean signed error {r['mean_error']}, mean Brier error {r['brier']}; latest acquisition at epoch {r['last_acquisition_epoch']}." for r in stats)}
    return {"source_error_memory": stats}


def prompt_messages(episode):
    view = episode.policy_view()
    # Compact lossless serialization keeps the shared raw evidence window affordable.
    history = [[o["id"], o["source"], o["acquired_tick"] / episode.config.tick_scale,
                o["arrived_epoch"], o["reading"], o["forecast_probability_one"]] for o in view["observations"]]
    payload = {"epoch": view["epoch"], "horizon": view["horizon"], "remaining_E_B_active": view["remaining"],
               "history_columns": ["id", "source", "acquired_epoch", "arrived_epoch", "reading", "forecast_one"],
               "received_history": history, "pending": view["pending"],
               "memory": memory_record(episode), "previous_revision": episode.previous_note}
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": json.dumps(payload, separators=(",", ":"))}]


def parse_belief(text, episode):
    raw = json.loads(text)
    weights = raw["weights"]
    if len(weights) != 14 or any(type(v) is not int or not 0 <= v <= 100 for v in weights):
        raise ValueError("Invalid weight vector")
    w = torch.tensor(weights, dtype=torch.float32, device=episode.world.device).reshape(2, 7)
    if not bool(torch.isfinite(w).all().item()) or float(w.sum().item()) <= 0:
        raise ValueError("Non-finite or empty probability mass")
    w = w / w.sum()
    known_ids = {o.observation_id for o in episode.observations}
    evidence = raw.get("evidence", [])
    if len(evidence) > 3 or any(e not in known_ids for e in evidence):
        raise ValueError("Generated evidence ID does not refer to received data")
    revision = str(raw["revision"])
    if len(revision) > 180:
        raise ValueError("Revision exceeded declared length")
    return w, revision, evidence
