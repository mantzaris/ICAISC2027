import numpy as np
import torch

from operator_models.common import require_runpod
from operator_models.training import pool_indices, shuffle_targets


def test_main_and_synthetic_controls_share_exact_label_budgets():
    require_runpod()
    pairs = [{"pair_id": f"{pool}:{i}", "pool": pool} for pool in ("S_common", "S_extra", "H_train") for i in range(400)]
    ordinary = pool_indices(pairs, "D")
    for method in ("C", "K", "BT", "P", "shuffle"):
        assert pool_indices(pairs, method) == ordinary
    synthetic = pool_indices(pairs, "P_syn")
    assert len(synthetic) == len(ordinary) == 800
    assert len(set(synthetic) & set(ordinary)) == 400


def test_shuffle_preserves_source_and_endpoint_exposure():
    require_runpod()
    obs = {"candidates": [{"id": "wait", "kind": "wait"}, {"id": "update", "kind": "update"}]}
    pairs = [{"source": source, "observations": [obs, obs]} for source in ("S", "S", "H", "H")]
    q = torch.zeros((4, 2, 8, 4))
    for i in range(4):
        q[i, 0, 0, 0] = 1
        q[i, 1, 0, 0] = 1 - 0.1 * i
        q[i, 1, 1, 0] = 0.1 * i
    original = q.clone()
    target, fraction = shuffle_targets(pairs, q, 9)
    assert fraction == 1
    torch.testing.assert_close(q, original)
    # The synthetic deltas (.0,.1) and historical deltas (.2,.3) cannot mix.
    assert torch.all(target[:2, 1] < 0.2)
    assert torch.all(target[2:, 1] >= 0.2)
