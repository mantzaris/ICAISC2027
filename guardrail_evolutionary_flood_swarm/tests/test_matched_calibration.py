"""Deterministic arithmetic fixtures only; no Monte Carlo dataset generation."""
import importlib.util,json,unittest,subprocess,sys,os
from pathlib import Path
from historical_source import historical_root
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('matched_calibration',ROOT/'analysis/calibrate_matched_bootstrap.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)
class MatchedCalibrationTests(unittest.TestCase):
    def test_explicit_pair_weights_match_production_with_distinct_policy_ids(self):
        a=np.arange(4*3*2,dtype=float).reshape(4,3,2)/100+.4
        b=np.arange(4*3*2,dtype=float).reshape(4,3,2)/200+.3
        w=m.weights(4,3,317,7719);p,ci=m.optimized(a[None],b[None],w)
        expected=m.production(a,b,317,7719)
        self.assertEqual(expected['seed_resampling'],'matched_registered_search_panel')
        self.assertAlmostEqual(p[0],expected['effect'],places=14)
        np.testing.assert_allclose(ci[0],expected['ci95'],atol=1e-14,rtol=0)
        np.testing.assert_allclose(w.sum(1),1,atol=1e-15)
    def test_shared_pair_effect_cancels_after_nested_averaging(self):
        a=np.arange(3*5*2,dtype=float).reshape(1,3,5,2)/100+.3;b=a.copy()
        a[:,:,:,0]+=.06;a[:,:,:,1]-=.06
        p,ci=m.optimized(a,b,m.weights(3,5,113,7))
        np.testing.assert_allclose(p,0,atol=1e-15);np.testing.assert_allclose(ci,0,atol=1e-15)
    def test_boundary_uses_production_eight_ulp_rule_not_float_translation(self):
        point=np.array([.55-.5-.05]);ci=np.array([[point[0],point[0]]])
        row=m.summarize(point,ci,.05,0)
        self.assertEqual(row['inconclusive'],1);self.assertEqual(row['supported'],0)
        self.assertEqual(m.summarize(point,ci,.05,1e-12)['supported'],1)
    def test_declared_scenarios_bounded_analytically_without_random_draws(self):
        spec=json.loads((ROOT/'analysis/bootstrap_matched_calibration_v1.json').read_text())
        # This is a completed source-pinned calibration, not a new run under
        # the compact search implementation. Preserve its original SHA checks.
        archived=historical_root()
        self.assertEqual(m.sha(archived/'analysis/calibrate_matched_bootstrap.py'),m.sha(ROOT/'analysis/calibrate_matched_bootstrap.py'))
        code="import importlib.util,json,pathlib,sys;root=pathlib.Path(sys.argv[1]);s=importlib.util.spec_from_file_location('closed_matched',root/'analysis/calibrate_matched_bootstrap.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m);m.validate(json.loads((root/'analysis/bootstrap_matched_calibration_v1.json').read_text()))"
        subprocess.run([sys.executable,'-c',code,str(archived)],check=True,capture_output=True,
            env=dict(os.environ,PYTHONPATH=str(archived/'src'),PYTHONDONTWRITEBYTECODE='1'))
        if any(m.sha(ROOT/name)!=value for name,value in spec['source_sha256'].items()):
            with self.assertRaisesRegex(ValueError,'declared source changed'):m.validate(spec)
        for row in spec['scenarios']:
            h=row['halfwidths']
            for loading in (1,abs(row['comparator_shared_loading'])):
                bound=h['shared_block']+h['shared_nested']+loading*(h['shared_panel']+h['shared_panel_block'])+h['independent_policy']+h['method_block']+h['independent_policy_block']+h['residual']
                self.assertLessEqual(.5+bound+.08,1);self.assertGreaterEqual(.5-bound-.02,0)
if __name__=='__main__':unittest.main()
