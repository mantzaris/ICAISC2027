"""Consequential fixtures; execute on RunPod, never on the editing workstation."""
from dataclasses import replace
import copy
import json

import numpy as np
import pytest
import torch

from operator_models.common import Shard, digest, require_runpod, write_json
from operator_models.models import (JointStudent, action_order, encode, intervention_ledger,
                                    joint_ce, objective, relational_loss, response_error,
                                    rule_operator, rule_probabilities, sample_distribution, tensor_batch)
from operator_models.simulator import (DispatchAdapter, Profile, RegionalAdapter, Request,
                                       World, rollout, synthetic_world, validate_observation)


@pytest.fixture(autouse=True, scope="session")
def execution_boundary():
    require_runpod()


def fixture_world():
    return World("fixture", 10, "S", "fixture", (
        Request("drain", 0, "drainage", "BRONX", 0.8, 10, (4,)),
        Request("tree", 0, "tree", "QUEENS", 0.7, 30, (4, 4)),
        Request("later", 80, "drainage", "BRONX", 0.5, 150, (20,)),
    ))


def test_future_and_hidden_fields_do_not_change_observation():
    world = fixture_world()
    changed = replace(world, requests=tuple(replace(r, services=(71, 72) if r.family == "tree" else (71,), deadline=999)
                                            for r in world.requests) + (Request("secret", 100, "tree", "QUEENS", 1, 110, (1, 1)),))
    first = DispatchAdapter().reset(10, world).observe()
    second = DispatchAdapter().reset(10, changed).observe()
    assert first == second
    bad = copy.deepcopy(first)
    bad["evidence"][0]["delivered_at"] = 1
    with pytest.raises(ValueError, match="Future"):
        validate_observation(bad)


def test_pending_execution_completion_and_parent_denominator():
    env = DispatchAdapter().reset(10, fixture_world())
    env.apply("assign:c0:drain:0", 8)
    env.advance(4)
    assert env.pending is not None
    with pytest.raises(RuntimeError, match="pending"):
        env.apply("wait", 1)
    env.advance(8)
    assert env.pending is None and env.crews[0]["busy"]
    env.advance(12)
    assert env.state["drain"]["completed"] == 12
    env.advance(128)
    assert env.outcomes()["due_parents"] == 2
    assert env.outcomes()["missed_parents"] == 2  # Drain finished after its deadline.
    assert env.outcomes()["beyond_horizon"] == 1


def test_two_stage_parent_count_and_tied_event_order():
    world = World("two", 10, "S", "two", (Request("r", 0, "tree", "BROOKLYN", 1, 12, (4, 4)),))
    env = DispatchAdapter().reset(10, world)
    env.apply("assign:c1:r:0", 1)
    env.advance(5)
    assert env.state["r"]["stage"] == 1
    assert env.state["r"]["completed"] is None
    env.apply("assign:c2:r:1", 1)
    env.advance(128)
    assert env.outcomes()["due_parents"] == 1
    assert env.outcomes()["missed_parents"] == 0
    env = DispatchAdapter().reset(10, fixture_world())
    env.apply("assign:c0:drain:0", 4)
    env.advance(4)
    env.apply("wait", 4)
    env.advance(8)
    tied = [e["kind"] for e in env.events if e["time"] == 8]
    assert tied[:2] == ["completion", "execution"]


def test_execution_revalidates_stale_report_and_keeps_raw_proposal():
    env = DispatchAdapter().reset(10, fixture_world())
    env.apply("assign:c0:drain:0", 1)
    env.crews[0]["busy"] = True  # An independent physical event after the proposal.
    env.advance(1)
    event = env.events[-1]
    assert event["proposed"] == "assign:c0:drain:0"
    assert event["executed"] == "wait" and event["fallback"] == "crew_busy"


@pytest.mark.parametrize("adapter", ["A", "B"])
def test_saved_decision_replay(adapter):
    world = synthetic_world(17, "replay")
    a = rollout(world, Profile(), rule_operator, adapter)
    b = rollout(world, Profile(), None, adapter, saved=a["records"])
    assert a["events"] == b["events"]
    assert a["outcomes"] == b["outcomes"]
    assert len(a["records"]) <= 32


def test_display_permutation_preserves_action_identity():
    observation = DispatchAdapter().reset(10, fixture_world()).observe()
    shuffled = copy.deepcopy(observation)
    shuffled["candidates"].reverse()
    assert action_order(observation) == action_order(shuffled)
    first, second = encode(observation), encode(shuffled)
    np.testing.assert_array_equal(first[0][:, :23], second[0][:, :23])
    for a, b in zip(first[1:], second[1:]):
        np.testing.assert_array_equal(a, b)
    # Display rank is a visible nuisance feature shared with the teacher. Its
    # effect may change probabilities, but canonical outputs must never alias IDs.
    point_mass = np.zeros((8, 4))
    point_mass[2, 1] = 1
    assert sample_distribution(observation, point_mass, np.random.default_rng(1))[:2] == ("assign:c0:drain:0", 2)
    assert sample_distribution(shuffled, point_mass, np.random.default_rng(1))[:2] == ("assign:c0:drain:0", 2)
    model = JointStudent().eval()
    with torch.no_grad():
        p = model(*tensor_batch([observation, shuffled]))
    torch.testing.assert_close(p.sum((1, 2)), torch.ones(2), atol=1e-7, rtol=1e-7)
    assert 500000 <= sum(v.numel() for v in model.parameters()) <= 3000000


def test_pair_loss_analytic_value_and_zero_coefficient():
    q = torch.zeros((1, 2, 8, 4), dtype=torch.float64)
    q[:, 0, 0, 0] = 1
    q[:, 1, 1, 3] = 1
    p = torch.zeros_like(q)
    p[:, :, 0, 0] = 1
    # Target delta: two action coordinates +/-1, three CDF coordinates -1.
    # 2 * .5/8 + 3 * .5/3 = .625, while student delta is zero.
    assert response_error(p, q).item() == pytest.approx(0.625)
    assert objective(p, q, 0).item() == joint_ce(p, q).mean().item()
    assert objective(q, q, 1).item() == 0


def test_rkd_normalizes_distances_not_direction():
    q = torch.zeros((2, 2, 8, 4))
    q[:, 0, 0, 0] = 1
    q[:, 1, 1, 0] = 1
    p = q.flip(1)
    assert relational_loss(p, q).max().item() == 0
    assert response_error(p, q).min().item() > 0
    assert torch.isfinite(relational_loss(q[:, :1].expand(-1, 2, -1, -1), q)).all()


def test_equation_two_separate_units_and_mask_timestamp():
    observation = DispatchAdapter().reset(10, fixture_world()).observe()
    selected = action_order(observation)[2]["id"]
    def predictor(observations):
        rows = []
        for o in observations:
            p = np.zeros((8, 4))
            unknown = any(e["missing"] for e in o["evidence"])
            p[2, 0], p[0, 3] = (0.2, 0.8) if unknown else (0.6, 0.4)
            rows.append(p)
        return rows
    ledger = intervention_ledger(observation, selected, predictor)
    assert len(ledger) == 2
    for item in ledger:
        assert item["action_probability_effect"] == pytest.approx(0.4)
        assert item["delay_minutes_effect"] == pytest.approx(-2.8)


def test_interrupted_shard_and_completed_hash_verification(tmp_path):
    shard = Shard(tmp_path, "tiny", {"seed": 3})
    assert shard.start()
    assert not shard.complete()
    write_json(shard.directory / "records.json", [1, 2])
    shard.finish(["records.json"], expected=2, completed=2)
    assert shard.complete()
    assert not shard.start()
    with pytest.raises(RuntimeError, match="input changed"):
        Shard(tmp_path, "tiny", {"seed": 4}).complete()
    write_json(shard.directory / "records.json", [1])
    with pytest.raises(RuntimeError, match="checksum"):
        shard.complete()
