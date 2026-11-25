"""CUDA potential-outcome simulator. Policy inputs never contain hidden truth."""
from dataclasses import dataclass
from typing import Optional

import torch

from .config import Scenario, SOURCES


def require_cuda():
    if not torch.cuda.is_available():
        raise RuntimeError("This study requires CUDA; CPU numerical fallback is disabled")
    return torch.device("cuda")


@dataclass
class Observation:
    observation_id: str
    source: int
    acquisition_tick: int
    request_epoch: int
    arrival_epoch: int
    value: Optional[int]
    forecast: float
    forecast_id: str

    def public(self):
        return {
            "id": self.observation_id,
            "source": SOURCES[self.source],
            "acquired_tick": self.acquisition_tick,
            "requested_epoch": self.request_epoch,
            "arrived_epoch": self.arrival_epoch,
            "reading": self.value,
            "forecast_probability_one": round(self.forecast, 4),
            "forecast_id": self.forecast_id,
        }


class World:
    """One immutable world, shared by policies with the same seed/configuration."""

    def __init__(self, seed: int, regime: str, config: Scenario):
        self.seed, self.regime, self.config = seed, regime, config
        self.device = require_cuda()
        g = torch.Generator(device=self.device).manual_seed(seed)
        ticks = config.horizon * config.tick_scale + 1
        # Draw every potential disturbance in a fixed order, independent of policy.
        # Consume the original initialization draw to preserve disturbance streams,
        # then balance the hidden state by seed parity in the frozen benchmark.
        torch.randint(2, (), generator=g, device=self.device)
        self.initial_state = seed % 2
        self.onset = int(torch.randint(20, 29, (), generator=g, device=self.device).item())
        self.fault_source = seed % 3
        noise = torch.rand((ticks, 4), generator=g, device=self.device)
        corrupt = torch.rand((ticks, 4), generator=g, device=self.device)
        self.missing_draw = torch.rand((ticks, 4), generator=g, device=self.device)
        self.jitter_draw = torch.rand((ticks, 4), generator=g, device=self.device)
        common = torch.rand(ticks, generator=g, device=self.device)
        mixing = torch.rand(ticks, generator=g, device=self.device)
        self.exploration_draw = torch.rand((config.horizon, 2), generator=g, device=self.device)
        tick = torch.arange(ticks, device=self.device)
        epoch = tick / config.tick_scale
        self.state = torch.full((ticks,), self.initial_state, dtype=torch.long, device=self.device)
        if regime == "world_change":
            self.state[epoch >= self.onset] = 1 - self.initial_state
        affected = epoch >= self.onset
        self.exposure = torch.zeros(ticks, dtype=torch.long, device=self.device)
        if config.repeated:
            cycle = torch.div((epoch - self.onset).clamp_min(0), 40, rounding_mode="floor").long()
            phase = torch.remainder((epoch - self.onset).clamp_min(0), 40)
            affected = (epoch >= self.onset) & (phase < 24) & (cycle < 5)
            self.exposure = torch.where(epoch >= self.onset, cycle + 1, 0).clamp_max(5)
            if regime == "world_change":
                self.state = torch.where(affected, 1 - self.initial_state, self.initial_state)
        nominal_error = torch.tensor([0.12, 0.15, 0.05, 0.06], device=self.device)
        # B reports a response delayed by one decision epoch. C has a slow cadence.
        response_indices = (tick[:, None] - torch.tensor([0, 10, 0, 0], device=self.device)).clamp_min(0)
        self.values = self.state[response_indices].clone()
        self.values ^= (noise < nominal_error).long()
        severity = torch.zeros(ticks, device=self.device)
        if regime in ("drift", "false_reports"):
            if regime == "drift":
                elapsed = (epoch - self.onset).clamp_min(0)
                if config.repeated:
                    elapsed = torch.remainder(elapsed, 40)
                severity = (elapsed / 12).clamp(0, 1) * 0.85
            else:
                severity = torch.full((ticks,), 0.90, device=self.device)
            severity *= affected
            self.values[:, self.fault_source] ^= (corrupt[:, self.fault_source] < severity).long()
            if config.unrepresented:
                second = (self.fault_source + 1) % 3
                self.values[:, second] ^= (corrupt[:, second] < severity).long()
        if config.noise_only:
            self.values[:, self.fault_source] = (corrupt[:, self.fault_source] < 0.5).long()
        if config.diagnostic_dependence > 0:
            # Same latent corruption reaches D and the affected routine source.
            joint_flip = (corrupt[:, self.fault_source] < severity) & (mixing < config.diagnostic_dependence)
            self.values[:, 3] ^= joint_flip.long()
        self.periods = (1, 10, 100, 1)
        self.costs = torch.tensor([[1, 1, 0], [2, 2, 0], [4, 4, 0], [6, 4, 1]], dtype=torch.float32, device=self.device)
        self.delays = (1, 1, 1, 2)

    def sample_tick(self, source: int, epoch: int):
        now = epoch * self.config.tick_scale
        return (now // self.periods[source]) * self.periods[source]

    def arrival(self, source: int, epoch: int):
        acq = self.sample_tick(source, epoch)
        extra = int((self.jitter_draw[acq, source] * (self.config.jitter + 1)).floor().item())
        return epoch + self.delays[source] + extra

    def evaluator(self, epoch: int):
        tick = min(epoch * self.config.tick_scale, len(self.state) - 1)
        return {"true_state": int(self.state[tick].item()), "event_epoch": self.onset,
                "fault_source": self.fault_source if self.regime in ("drift", "false_reports") else None,
                "exposure": int(self.exposure[tick].item())}


class Episode:
    """Mutable collection record; only policy_view() is exposed to the LLM."""

    def __init__(self, world: World, method: str):
        self.world, self.config, self.method = world, world.config, method
        c = self.config
        self.resources = torch.tensor([c.energy * c.budget_scale, c.bandwidth * c.budget_scale, c.active], device=world.device)
        self.initial_resources = self.resources.clone()
        self.observations = []
        self.pending = []
        self.requested = set()
        self.epoch = 0
        self.previous_note = "No prior diagnosis."
        self.previous_belief = torch.full((2, 7), 1 / 14, device=world.device)
        self.records = []
        self.invalid_outputs = 0

    def receive(self):
        remaining = []
        for metadata in self.pending:
            if metadata["arrival"] <= self.epoch:
                source, acq = metadata["source"], metadata["acq"]
                missing = bool((self.world.missing_draw[acq, source] < self.config.missing).item())
                value = None if missing else int(self.world.values[acq, source].item())
                self.observations.append(Observation(
                    metadata["id"], source, acq, metadata["request"], metadata["arrival"],
                    value, metadata["forecast"], metadata["forecast_id"]))
            else:
                remaining.append(metadata)
        self.pending = remaining

    def feasible(self):
        resource_ok = (self.world.costs <= self.resources).all(dim=1)
        available = []
        for s in range(4):
            key = (s, self.world.sample_tick(s, self.epoch))
            available.append(key not in self.requested and self.epoch + self.world.delays[s] + self.config.jitter < self.config.horizon)
        return resource_ok & torch.tensor(available, device=self.world.device)

    def request(self, source: int, forecast: float, forecast_id: str):
        if source < 0:
            return
        if not bool(self.feasible()[source].item()):
            raise ValueError("Attempted infeasible request")
        acq = self.world.sample_tick(source, self.epoch)
        key = (source, acq)
        self.requested.add(key)
        self.resources -= self.world.costs[source]
        self.pending.append({"id": f"{SOURCES[source]}:{acq}", "source": source, "acq": acq,
                             "request": self.epoch, "arrival": self.world.arrival(source, self.epoch),
                             "forecast": float(forecast), "forecast_id": forecast_id})

    def policy_view(self):
        """Explicit allowlist; never serialize World or its evaluator fields."""
        selected = {o.observation_id: o for o in self.observations[-self.config.history_limit:]}
        for source in range(4):
            for observation in [o for o in self.observations if o.source == source and o.value is not None][-self.config.per_source_memory:]:
                selected[observation.observation_id] = observation
        observations = sorted(selected.values(), key=lambda o: (o.arrival_epoch, o.observation_id))
        return {"epoch": self.epoch, "horizon": self.config.horizon,
                "remaining": self.resources.tolist(),
                "observations": [o.public() for o in observations],
                "pending": [{"source": SOURCES[p["source"]], "acquired_tick": p["acq"],
                             "arrival_epoch": p["arrival"]} for p in self.pending],
                "candidate_acquisition_ticks": [self.world.sample_tick(s, self.epoch) for s in range(4)],
                "feasible": self.feasible().tolist(), "previous_revision": self.previous_note}
