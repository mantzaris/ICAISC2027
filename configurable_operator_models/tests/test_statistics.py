import numpy as np

from operator_models.common import require_runpod
from operator_models.statistics import fidelity_contrasts, holm, nested_reference_bootstrap


def test_analytic_paired_reference_comparison_and_seed_denominator():
    require_runpod()
    # Two independent worlds, one exact deterministic control response each.
    labels = np.array([[[0] * 16, [7] * 16], [[0] * 16, [7] * 16]])
    perfect = np.zeros((2, 2, 8, 4))
    perfect[:, 0, 0, 0] = 1
    perfect[:, 1, 1, 3] = 1
    ordinary = np.zeros_like(perfect)
    ordinary[:, :, 0, 0] = 1
    predictions = np.stack([np.stack([ordinary] * 3), np.stack([perfect] * 3)])
    result = nested_reference_bootstrap(predictions, labels, ["world_1", "world_2"], replicates=100, batch_size=20)
    comparison = fidelity_contrasts(result, ["D", "P"])
    assert result["clusters"] == 2 and result["training_seeds"] == 3
    assert comparison["supported"]
    assert comparison["response_error"]["upper"] < 0
    identical = nested_reference_bootstrap(np.stack([np.stack([ordinary] * 3)] * 2), labels,
                                          ["world_1", "world_2"], replicates=100, batch_size=20)
    assert not fidelity_contrasts(identical, ["D", "P"])["supported"]


def test_secondary_family_uses_monotone_holm_adjustment():
    assert holm({"H2": 0.01, "H3": 0.03, "Hmix": 0.04}) == {"H2": 0.03, "H3": 0.06, "Hmix": 0.06}
