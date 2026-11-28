"""Hand-derived examples, separate from the completed experimental outcomes."""
import unittest
import torch
from study.common import tensor
from repair.numerics import grids, tables, base_distribution, default_confusion
from .metrics import sequence_metrics, deletion_metrics


class MetricChecks(unittest.TestCase):
    def test_stop_padding_and_report_exposure(self):
        out = sequence_metrics([[4, 0, 5, -1], [0, 1, -1, -1]],
            [[2, 1, 0, -1], [1, 1, -1, -1]],
            [[.5, .5, .7, .8], [.5, .7, .9, .9]],
            [[.5, .7, .8, .8], [.7, .9, .9, .9]],
            [[11, 17], [11, 17]], [[False, True], [False, False]],
            [[2, 0, 0, 0, 3, 1], [2, 2, 0, 0, 0, 0]], [0, 2])
        expected = dict(reviews=[2, 0], report_words=[28, 0], mode_changes=[2, 0],
            rejected_reviews=[1, 0], misleading_reviews=[1, 0],
            duplicate_sources=[0, 1], operations=[3, 2])
        for key, value in expected.items():
            self.assertEqual(out[key].tolist(), value, key)
        self.assertTrue(torch.allclose(out["review_forecast_movement"], tensor([.1, 0]), atol=1e-14, rtol=0))

    def test_contiguous_reviews_have_one_mode_change(self):
        out = sequence_metrics([[4, 5, 1, 2]], [[0, 1, 1, 0]],
            [[.5] * 4], [[.5] * 4], [[10, 20]], [[True, True]],
            [[0, 2, 1, 0, 1, 2]], [0])
        self.assertEqual(float(out["mode_changes"][0]), 1)
        self.assertEqual(float(out["report_words"][0]), 30)

    def test_deletion_sign_and_unread_mask(self):
        weights = grids()["weights"]
        # State [A=1, lineage=0, polarity=1] has index 432+4+2=438.
        # Current p=.9; deleting lineage -> .6, polarity -> .95.
        p = torch.full((1, 1296), .5, device="cuda", dtype=torch.float64)
        p[0, 438], p[0, 434], p[0, 436] = .9, .6, .95
        out, actual = deletion_metrics(p, [0, 0, 0],
            [[1, 0, 0, 0, 1, 2], [1, 0, 0, 0, 1, 2], [1, 0, 0, 0, 0, 0]],
            [0, 1, 0], weights)
        self.assertEqual(out["adverse_reports"].tolist(), [1, 1, 0])
        self.assertTrue(torch.allclose(out["adverse_loss_mass"], tensor([.45, .0075, 0]), atol=1e-14, rtol=0))
        self.assertEqual(actual.tolist(), [.9, .9, .5])

    def test_actual_joint_posterior_against_enumeration(self):
        from repair.numerics import make_joint
        base = base_distribution(.4, [.8, .9, .7, .6])
        confusion = default_confusion()
        joint = make_joint(base, confusion)
        t = tables(base, confusion)
        state = [2, 1, 0, 0, 2, 1]
        out, p = deletion_metrics(t["probability"], [0], [state], [1], grids()["weights"])
        # Independent direct conditioning over explicit outcomes, without table indices.
        values = grids()["outcomes"]
        probabilities = []
        for omitted in (None, 4, 5):
            mask = torch.ones(len(values), dtype=torch.bool, device="cuda")
            for action, observed in enumerate(state):
                if observed and action != omitted:
                    mask &= values[:, action] == observed - 1
            mass = joint[0, :, :, mask].sum(-1)
            probabilities.append(mass[:, 1].sum() / mass.sum())
        self.assertAlmostEqual(float(p[0]), float(probabilities[0]), places=13)
        delta = (probabilities[0]-1).square() - torch.stack(probabilities[1:]).sub(1).square()
        self.assertEqual(float(out["adverse_reports"][0]), int((delta > 1e-12).sum()))
        self.assertAlmostEqual(float(out["adverse_loss_mass"][0]), float(delta.clamp_min(0).sum()), places=13)


if __name__ == "__main__":
    unittest.main()
