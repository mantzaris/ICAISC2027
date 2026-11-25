import json
import math

import pytest
import torch

from src.acquisition import information, monitor, choose
from src.config import Scenario
from src.memory import parse_belief, prompt_messages
from src.simulator import Episode, Observation, World


@pytest.fixture(scope="session", autouse=True)
def gpu_required():
    assert torch.cuda.is_available(), "Scientific checks must run on CUDA"


def test_information_chain_rule_and_aleatoric_noise():
    b = torch.full((2, 7), 1 / 14, device="cuda")
    likelihood = torch.full((4, 2, 7, 2), 0.5, device="cuda")
    info = information(b, likelihood)
    assert torch.allclose(info["joint"], torch.zeros(4, device="cuda"), atol=1e-6)
    likelihood[:, 0, :, 0] = 1
    likelihood[:, 0, :, 1] = 0
    likelihood[:, 1, :, 0] = 0
    likelihood[:, 1, :, 1] = 1
    info = information(b, likelihood)
    assert torch.allclose(info["world"], torch.full((4,), math.log(2), device="cuda"), atol=1e-6)
    assert torch.allclose(info["diagnostic"], torch.zeros(4, device="cuda"), atol=1e-6)
    assert torch.allclose(info["joint"], info["world"] + info["diagnostic"], atol=1e-6)


def test_conditional_diagnostic_information():
    b = torch.zeros((2, 7), device="cuda")
    b[0, :2] = 0.5
    likelihood = torch.full((4, 2, 7, 2), 0.5, device="cuda")
    likelihood[:, 0, 0] = torch.tensor([1.0, 0.0], device="cuda")
    likelihood[:, 0, 1] = torch.tensor([0.0, 1.0], device="cuda")
    info = information(b, likelihood)
    assert torch.allclose(info["world"], torch.zeros(4, device="cuda"), atol=1e-6)
    assert torch.allclose(info["diagnostic"], torch.full((4,), math.log(2), device="cuda"), atol=1e-6)


def test_potential_worlds_are_paired_and_immutable():
    a, b = World(101, "drift", Scenario()), World(101, "drift", Scenario())
    assert torch.equal(a.values, b.values)
    before = a.values.clone()
    ea, eb = Episode(a, "raw"), Episode(b, "proposed")
    ea.request(0, 0.5, "forecast-a")
    eb.request(3, 0.5, "forecast-b")
    assert torch.equal(a.values, before)
    assert torch.equal(a.values, b.values)


def test_future_intervention_is_not_visible():
    a = Episode(World(102, "stable", Scenario()), "attributed")
    b = Episode(World(102, "false_reports", Scenario()), "attributed")
    assert a.policy_view() == b.policy_view()
    assert prompt_messages(a) == prompt_messages(b)
    forbidden = {"true_state", "event_epoch", "fault_source", "regime", "seed"}
    assert not forbidden.intersection(a.policy_view())


def test_observation_arrival_and_forecast_commitment():
    e = Episode(World(103, "world_change", Scenario()), "raw")
    e.request(3, 0.23, "forecast-before-reading")
    assert not e.observations
    assert "value" not in e.pending[0]
    e.epoch = 1
    e.receive()
    assert not e.observations
    e.epoch = 2
    e.receive()
    assert len(e.observations) == 1
    assert e.observations[0].forecast == 0.23
    assert e.observations[0].forecast_id == "forecast-before-reading"


def test_duplicate_samples_and_separate_resource_caps():
    e = Episode(World(104, "stable", Scenario()), "raw")
    e.request(2, 0.5, "f")
    assert not bool(e.feasible()[2].item())
    e.epoch = 9
    assert not bool(e.feasible()[2].item())
    e.epoch = 10
    assert bool(e.feasible()[2].item())
    e.resources[2] = 0
    assert not bool(e.feasible()[3].item())
    assert bool(e.feasible()[0].item())


def test_monitor_noise_centering_and_age_decay():
    e = Episode(World(105, "stable", Scenario()), "proposed")
    e.observations = [Observation("A:0", 0, 0, 0, 1, 1, 0.5, "f")]
    e.epoch = 1
    residual, gate = monitor(e)
    assert float(residual.max().item()) == 0
    assert float(gate.item()) == pytest.approx(0.1)
    e.observations[0].forecast = 0.1
    residual1, _ = monitor(e)
    e.epoch = 17
    residual2, _ = monitor(e)
    assert float(residual1[0].item()) > float(residual2[0].item()) > 0


def test_exhausted_budget_waits():
    e = Episode(World(106, "stable", Scenario(energy=0, bandwidth=0, active=0)), "proposed")
    likelihood = torch.full((4, 2, 7, 2), 0.5, device="cuda")
    action, trace = choose(e, e.previous_belief, likelihood)
    assert action == -1
    assert not any(trace["feasible"])


def test_generated_evidence_must_exist():
    e = Episode(World(107, "stable", Scenario()), "raw")
    valid = {"weights": [1] * 14, "revision": "No observations; uncertain.", "evidence": []}
    belief, _, _ = parse_belief(json.dumps(valid), e)
    assert float(belief[1].sum().item()) == pytest.approx(0.5)
    valid["evidence"] = ["invented-reading"]
    with pytest.raises(ValueError, match="received data"):
        parse_belief(json.dumps(valid), e)


def test_every_summary_observation_is_in_raw_window():
    e = Episode(World(108, "stable", Scenario(history_limit=2, per_source_memory=2)), "attributed")
    e.observations = [Observation(f"{s}:{t}", s, t, t, t+1, t % 2, 0.5, f"f{t}")
                      for t, s in enumerate([2, 2, 0, 0, 0, 1, 1, 3, 3])]
    exposed = {o["id"] for o in e.policy_view()["observations"]}
    for s in range(4):
        assert {o.observation_id for o in [x for x in e.observations if x.source == s][-2:]} <= exposed
