"""Behavioral checks of structural dependence, lookahead and information access."""
import unittest
import torch
from study.common import tensor, ROOT, now, write_json
from .numerics import *
from .data import synthetic, native_snapshots, cases
from .actors import public_view, messages, parse
from .engine import evaluate


class RepairChecks(unittest.TestCase):
    def setUp(self):
        self.base = base_distribution([.5], [[.8, .9, .7, .6]])

    def test_joint_and_reachable_branches_normalized(self):
        t = tables(self.base)
        self.assertTrue(torch.allclose(make_joint(self.base).sum((1, 2, 3)), tensor([1.])))
        valid = grids()["available"] & (t["mass"][0, :, None] > 1e-20)
        self.assertLess(float((t["branches"][0].sum(-1)[valid] - 1).abs().max()), 1e-12)

    def test_alias_is_shared_observation_not_independent_evidence(self):
        t = tables(self.base, model_prior=[0., 0., 1., 0.])
        a = state_index([2, 0, 0, 0, 0, 0]); ab = state_index([2, 2, 0, 0, 0, 0])
        self.assertAlmostEqual(float(t["probability"][0, a]), float(t["probability"][0, ab]))
        self.assertEqual(float(t["mass"][0, state_index([2, 1, 0, 0, 0, 0])]), 0.)

    def test_polarity_pushforward_reverses_observation(self):
        plain = tables(self.base, model_prior=[1., 0., 0., 0.])
        flip = tables(self.base, model_prior=[0., 1., 0., 0.])
        self.assertAlmostEqual(float(plain["probability"][0, state_index([0, 2, 0, 0, 0, 0])]),
                               float(flip["probability"][0, state_index([0, 1, 0, 0, 0, 0])]))

    def test_independence_ablation_double_counts_alias(self):
        correct = tables(self.base, model_prior=[0., 0., 1., 0.])
        wrong = tables(self.base, model_prior=[0., 0., 1., 0.], independent=True)
        i = state_index([2, 2, 0, 0, 0, 0])
        self.assertAlmostEqual(float(correct["probability"][0, i]), .8)
        self.assertAlmostEqual(float(wrong["probability"][0, i]), 16 / 17)

    def test_zero_current_information_positive_future_value(self):
        t = tables(base_distribution([.5], [[.5, 1., .5, .5]]),
            confusion=[[[1., 0., 0.], [0., 1., 0.]]] * 2, model_prior=[.5, .5, 0., 0.])
        expected = (t["branches"][0, 0, 5] * t["risk"][0, grids()["children"][0, 5]]).sum()
        self.assertAlmostEqual(float(expected), .25)
        self.assertAlmostEqual(float(solve(t, allow_review=False)["value"][0, 0]), .25)
        self.assertAlmostEqual(float(solve(t)["value"][0, 0]), .09)

    def test_cost_monotonicity_and_stop(self):
        t = tables(self.base)
        self.assertLessEqual(float(solve(t, 0)["value"][0, 0]), float(solve(t, .1)["value"][0, 0]) + 1e-12)
        high = solve(t, 10)
        self.assertAlmostEqual(float(high["value"][0, 0]), float(solve(t, allow_review=False)["value"][0, 0]))

    def test_editor_no_outcome_or_hidden_structure(self):
        c = cases(synthetic("development", 1))[0]; view = public_view(c, 0)
        import json
        blob = json.dumps(view)
        for name in ("faithful_to_structure", "declared_bit", "truth", c.key): self.assertNotIn(name, blob)
        wrong = {"finish_reason": "stop", "text": '{"passage":"r1:full","operation":"copy_A"}'}
        self.assertIsNone(parse(wrong, view, 0)[0])

    def test_acquisition_budget_and_no_repeat(self):
        cs = cases(synthetic("development", 4)); outputs = {c.key: [r["declared_bit"] for r in c.reports] for c in cs}
        rows = evaluate(cs, outputs, default_confusion(), .001)
        for r in rows:
            self.assertLessEqual(r["ticks"], 4); self.assertLessEqual(r["sensors"], 3)
            actions = [h["action"] for h in r["history"] if h["action"] >= 0]
            self.assertEqual(len(actions), len(set(actions)))
            self.assertEqual(r["reviews"], sum(a >= 4 for a in actions))

    def test_cluster_interval_preserves_episode_weighting(self):
        from .analyze import interval
        result = interval([0., 2., 4.], ["a", "a", "b"], draws=2000)
        self.assertEqual(result["clusters"], 2)
        self.assertAlmostEqual(result["mean"], 2.)
        self.assertAlmostEqual(result["lower"], 1.)
        self.assertAlmostEqual(result["upper"], 4.)

    def test_report_seeds_do_not_depend_on_dataset_concatenation(self):
        a=synthetic("development",4);b=native_snapshots("development")[:2]
        separated=cases(a)+cases(b);combined=cases(a+b)
        self.assertEqual([c.key for c in separated],[c.key for c in combined])
        for x,y in zip(separated,combined):self.assertEqual(x.reports,y.reports)


if __name__ == "__main__":
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(RepairChecks)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    write_json(ROOT / "repair/unit_checks.json", dict(completed_utc=now(), tests=result.testsRun,
        failures=len(result.failures), errors=len(result.errors), device="cuda", passed=result.wasSuccessful()))
    if not result.wasSuccessful(): raise SystemExit(1)
