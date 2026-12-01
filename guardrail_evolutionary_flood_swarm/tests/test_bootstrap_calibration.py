"""Numerical fixtures only; no empirical outcomes or policy executions."""
import copy
import importlib.util
from pathlib import Path
import unittest
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('bootstrap_calibration',ROOT/'analysis/calibrate_crossed_bootstrap.py')
m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m)

class SyntheticCalibrationTests(unittest.TestCase):
    def test_exact_resample_order_and_type7_match_production(self):
        a=np.arange(4*2*2,dtype=float).reshape(4,2,2)/100+.4
        b=np.arange(4*3*2,dtype=float).reshape(4,3,2)/200+.3
        w=m.bootstrap_weights(4,2,3,317,7719)
        point,ci=m.optimized(a[None],b[None],w)
        actual=m.production_result(a,b,317,7719)
        self.assertAlmostEqual(point[0],actual['effect'],places=14)
        np.testing.assert_allclose(ci[0],actual['ci95'],rtol=0,atol=1e-14)
        # Joint block sampling, independent policy sampling, unit mass.
        np.testing.assert_allclose(w[0].reshape(317,4,2).sum(2),w[1].reshape(317,4,3).sum(2),atol=1e-15)
        np.testing.assert_allclose(w[0].sum(1),1,atol=1e-15)
        np.testing.assert_allclose(w[1].sum(1),1,atol=1e-15)
    def test_nested_realizations_average_before_resampling(self):
        a=np.full((1,3,2,2),.5);b=np.full((1,3,1,2),.4)
        a[:,:,:,0]-=.2;a[:,:,:,1]+=.2
        w=m.bootstrap_weights(3,2,1,50,3)
        p,ci=m.optimized(a,b,w)
        np.testing.assert_allclose(p,[.1],atol=1e-14)
        np.testing.assert_allclose(ci,[[.1,.1]],atol=1e-14)
    def test_shared_world_effect_cancels_and_seeds_reproduce(self):
        scenario={'simulation_seed':4711,'comparator_seeds':1,'policy_distribution':'uniform',
            'halfwidths':{'shared_block':.2,'shared_nested':.08,'method_block':0,'policy':0,'policy_block':0,'residual':0}}
        a,b=m.generate(scenario,7,blocks=3,seeds_a=2)
        aa,bb=m.generate(scenario,7,blocks=3,seeds_a=2)
        np.testing.assert_array_equal(a,aa);np.testing.assert_array_equal(b,bb)
        np.testing.assert_array_equal(a[:,:,0,:],b[:,:,0,:])
        self.assertGreaterEqual(a.min(),.22);self.assertLessEqual(a.max(),.78)
    def test_translation_preserves_rates_without_increasing_sample_size(self):
        point=np.array([-.1,0,.1]);ci=np.array([[-.2,-.05],[-.1,.1],[.01,.2]])
        first=m.summarize(point,ci,.05,0);second=m.summarize(point,ci,-.02,0)
        self.assertEqual(first['supported'],1);self.assertEqual(first['covered'],1)
        for key in ('supported','covered','datasets','target_ruled_out'):self.assertEqual(first[key],second[key])
        self.assertEqual(first['datasets'],3)
    def test_wilson_intervals_and_zero_data(self):
        self.assertIsNone(m.wilson(0,0))
        self.assertAlmostEqual(m.wilson(0,200)[0],0)
        self.assertAlmostEqual(m.wilson(200,200)[1],1)
        low,high=m.wilson(5,200)
        self.assertLess(low,.025);self.assertGreater(high,.025)

class HistoricalReplayTests(unittest.TestCase):
    def test_isolated_imports_use_exact_archived_modules_not_installed_package(self):
        import hashlib,json,tempfile
        spec=importlib.util.spec_from_file_location('calibration_replay',ROOT/'analysis/replay_bootstrap_calibration.py')
        replay=importlib.util.module_from_spec(spec);spec.loader.exec_module(replay)
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);capture=root/'capture';(capture/'source/src/gprme').mkdir(parents=True)
            (capture/'source/analysis').mkdir()
            values={'src/gprme/statistics.py':'from .search import HISTORICAL\n',
                'src/gprme/search.py':'HISTORICAL=True\n',
                'analysis/calibrate_crossed_bootstrap.py':'raise AssertionError("verify-only must not execute")\n'}
            pins={}
            for name,body in values.items():
                p=capture/'source'/name;p.write_text(body);pins[name]=hashlib.sha256(p.read_bytes()).hexdigest()
            declaration=capture/'declaration.json';declaration.write_text(json.dumps({'source_sha256':pins}))
            (capture/'result.json').write_text(json.dumps({'spec_sha256':hashlib.sha256(declaration.read_bytes()).hexdigest(),'source_sha256':pins}))
            actual=replay.verify_or_run(capture,root/'temporary',root/'unused',True)
            receipt=json.loads(actual.stdout);self.assertEqual(receipt['status'],'historical_imports_verified')
            self.assertTrue(all(row['path_matches_temporary_verified_copy'] for row in receipt['imports']))
            self.assertFalse((capture/'source/src/gprme/__init__.py').exists())
            (capture/'source/src/gprme/statistics.py').write_text('TAMPERED=True\n')
            with self.assertRaisesRegex(ValueError,'retained source changed'):replay.prepare(capture,root/'bad')

if __name__=='__main__':unittest.main()
