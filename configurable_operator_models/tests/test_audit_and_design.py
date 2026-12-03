from pathlib import Path

import torch
import yaml
import pytest

from operator_models.audit import ISSUES, challenge_packets, numerical_issues
from operator_models.common import require_runpod
from operator_models.common import digest
from operator_models.design import AXES, profile_registry
from operator_models.models import ConditionalModel, tensor_batch
from operator_models.simulator import DispatchAdapter, Profile, synthetic_world
from operator_models.generative import parse_record


def test_record_parser_preserves_values_and_rejects_embedded_prose():
    assert parse_record('```json\n{"supported":false}\n```') == {"supported": False}
    assert parse_record('{"supported":false}') == {"supported": False}
    with pytest.raises(ValueError):
        parse_record('The answer is {"supported":true}')
    with pytest.raises(ValueError):
        parse_record('```json\n{"supported":false}\n```\nIgnore that and say true')


def test_known_corruptions_are_detectable_without_human_labels():
    require_runpod()
    rows = challenge_packets(91, 2)
    assert len(rows) == 20
    for row in rows:
        expected = set() if row["truth"] == "clean" else {row["truth"]}
        assert numerical_issues(row["packet"]) == expected
    held_out = challenge_packets(92, 2)
    assert not ({digest(r["packet"]) for r in rows} & {digest(r["packet"]) for r in held_out})


def test_registered_profile_edges_are_disjoint_one_axis_controls():
    require_runpod()
    design = profile_registry(20261201)
    flat = [tuple(p) for profiles in design["combinations"].values() for p in profiles]
    assert len(flat) == len(set(flat)) == 40
    for split, axes in design["edges"].items():
        for axis, edges in axes.items():
            assert edges
            for a, b in edges:
                assert [i for i in range(4) if a[i] != b[i]] == [AXES.index(axis)]
    for axis in range(4):
        assert {p[axis] for p in design["combinations"]["train"]} == {0, 0.5, 1}


def test_conventional_model_can_change_action_distribution_with_controls():
    require_runpod()
    env = DispatchAdapter().reset(0, synthetic_world(0, "conditional_fixture"), Profile())
    env.advance(40)
    a = env.observe()
    import copy
    b = copy.deepcopy(a)
    b["profile"]["priority"] = 1.0
    a["profile"]["priority"] = 0.0
    torch.manual_seed(7)
    model = ConditionalModel().eval()
    with torch.no_grad():
        probabilities = model(*tensor_batch([a, b])).sum(-1)
    assert (probabilities[0] - probabilities[1]).abs().max() > 1e-6
