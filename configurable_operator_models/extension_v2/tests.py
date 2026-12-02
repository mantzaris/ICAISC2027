"""Independent contract, optimality, boundary and replay checks on RunPod."""
import copy
import json
import time
import unittest

import numpy as np
from scipy.optimize import minimize
import torch

from operator_models.common import digest, require_runpod, write_json
from operator_models.models import rule_probabilities, sample_distribution
from operator_models.simulator import Profile, synthetic_world, rollout
from methods import (adjacent_delay, canonical_observation, guarded_cards, project_delay,
                     project_policy, unbiased_response_error, wire_roundtrip, wrap)
from study import paths
from audit import challenges
from operator_models.audit import numerical_issues


class CapabilityTests(unittest.TestCase):
    def setUp(self):
        self.p=np.zeros((8,4))
        self.p[:2]=[[.05,.10,.15,.20],[.20,.15,.10,.05]]
        world=synthetic_world(17,"extension_unit",n_requests=8)
        trace=rollout(world,Profile(),lambda o,r:sample_distribution(o,rule_probabilities(o),r))
        self.obs=next(r["observation"] for r in trace["records"] if r["observation"]["requests"])

    def test_projection_matches_independent_constrained_optimizer(self):
        q=project_delay(self.p,3.2)[:2].flatten()
        p=self.p[:2].flatten()
        d=np.tile([1,2,4,8],2)
        result=minimize(lambda x:np.sum(x*np.log(np.maximum(x,1e-20)/p)),
            adjacent_delay(self.p,3.2)[:2].flatten()*.999+p*.001,
            method="SLSQP",bounds=[(1e-12,1)]*8,
            constraints=[{"type":"eq","fun":lambda x:x[:4].sum()-.5},
                         {"type":"eq","fun":lambda x:x[4:].sum()-.5},
                         {"type":"eq","fun":lambda x:x@d-3.2}],options={"ftol":1e-12,"maxiter":400})
        self.assertTrue(result.success,result.message)
        np.testing.assert_allclose(q,result.x,atol=2e-6)

    def test_control_preserves_action_marginals(self):
        for target in (1,1.1,3.2,7.9,8):
            q=project_delay(self.p,target)
            np.testing.assert_allclose(q.sum(1),self.p.sum(1),atol=1e-10)
            self.assertAlmostEqual(float(q.sum(0)@np.array([1,2,4,8])),target,places=8)
            self.assertEqual(float(q[2:].sum()),0)

    def test_projection_disturbs_less_than_adjacent_replacement(self):
        q=project_delay(self.p,3.2)
        b=adjacent_delay(self.p,3.2)
        kl=lambda a:np.sum(a[a>0]*np.log(a[a>0]/self.p[a>0]))
        self.assertLess(kl(q),kl(b))

    def test_policy_budget_and_within_group_odds(self):
        mask=np.array([True,False]+[False]*6)
        q=project_policy(self.p,mask,.1)
        self.assertAlmostEqual(q[0].sum(),.1)
        self.assertAlmostEqual(q[0,0]/q[0,1],self.p[0,0]/self.p[0,1])
        self.assertAlmostEqual(q[1].sum(),.9)

    def test_wire_rejects_hidden_outcome(self):
        self.obs["hidden"]={"future_arrivals":[1]}
        with self.assertRaises(ValueError):wire_roundtrip(self.obs)

    def test_wire_rejects_future_time(self):
        self.obs["crews"][0]["time"]=self.obs["time"]+1
        with self.assertRaises(ValueError):wire_roundtrip(self.obs)

    def test_wire_rejects_nan_control(self):
        self.obs["profile"]["proficiency"]=float("nan")
        with self.assertRaises(ValueError):wire_roundtrip(self.obs)

    def test_wire_copy_and_identity(self):
        copied=wire_roundtrip(self.obs)
        self.assertEqual(digest(copied),digest(self.obs))
        copied["profile"]["latency"]=.123
        self.assertNotEqual(copied["profile"],self.obs["profile"])

    def test_canonical_menu_ignores_order(self):
        other=copy.deepcopy(self.obs)
        other["candidates"].reverse()
        self.assertEqual(digest(canonical_observation(other)),digest(canonical_observation(self.obs)))

    def test_invalid_selection_uses_declared_fallback(self):
        row={"record":{"action":"wait","extras":{"ledger":[dict(evidence_id="e1",action_probability_effect=.1,delay_minutes_effect=-.2)]}}}
        for proposed in ({"evidence_ids":["unknown"]},{"evidence_ids":[{}]},None):
            output,fallback=guarded_cards(row,proposed)
            self.assertTrue(fallback)
            self.assertEqual(output["claims"][0]["evidence_id"],"e1")

    def test_unbiased_error_can_be_negative(self):
        # Exactly cancelling sample means are not evidence of zero latent error.
        samples=np.array([[0.],[1.]])
        value=unbiased_response_error(np.array([0.]),samples,samples,np.array([1.]))
        self.assertAlmostEqual(value,-.5)

    def test_fresh_semantic_challenges_cannot_all_be_solved_numerically(self):
        rows=challenges("confirmation")
        self.assertEqual(len(rows),192)
        clean=[r for r in rows if r["truth"]=="clean"]
        self.assertTrue(all(not numerical_issues(r["packet"]) for r in clean))
        reverse=[r for r in rows if r["truth"]=="reversed_effect"]
        self.assertEqual(sum(not numerical_issues(r["packet"]) for r in reverse),6)
        semantic=[r for r in rows if r["truth"] in ("causal_subject","wrong_units","zero_decisive")]
        self.assertTrue(all(not numerical_issues(r["packet"]) for r in semantic))

    def test_controller_episode_exact_replay(self):
        world=synthetic_world(18,"extension_replay",n_requests=12)
        predict=wrap(lambda rows:np.array([rule_probabilities(o) for o in rows]),"project")
        trace=rollout(world,Profile("careful",latency=.8,policy="verify_stale"),
            lambda o,r:sample_distribution(o,predict([o])[0],r),"B")
        replay=rollout(world,Profile("careful",latency=.8,policy="verify_stale"),None,"B",saved=trace["records"])
        self.assertEqual(trace,replay)


if __name__=="__main__":
    require_runpod()
    torch.set_num_threads(1)
    start=time.perf_counter()
    result=unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(CapabilityTests))
    record=dict(passed=result.wasSuccessful(),tests=result.testsRun,failures=len(result.failures),errors=len(result.errors),seconds=time.perf_counter()-start)
    write_json(paths()[1]/"tests.json",record)
    print(json.dumps(record))
    raise SystemExit(0 if result.wasSuccessful() else 1)
