import json
from pathlib import Path
import tempfile
import unittest
from gprme.evaluation import PanelEvaluator
from gprme.serving import FixtureBackend
from gprme.schema import plan,DEFAULT_GENOME

PROJECT=Path(__file__).resolve().parents[1]
class PanelEvaluationTests(unittest.TestCase):
    def test_real_four_worlds_four_forks_and_verified_resume(self):
        configuration=json.loads((PROJECT/'configs/integration_development.json').read_text())
        def factory(genome,seed):
            backend=FixtureBackend(lambda c:plan(c['time'],('wait',[]),ttl=2))
            backend.name='INTEGRATION_TEST_FIXTURE'
            return backend
        with tempfile.TemporaryDirectory(dir=PROJECT/'work') as d:
            evaluator=PanelEvaluator(d,configuration,factory,method='FULL',policy_seed=1,source_commit='fixture')
            result=evaluator(DEFAULT_GENOME,configuration['panel'])
            self.assertEqual(len(result.episodes),4);self.assertEqual(len(result.probes),4)
            values=result.descriptors(configuration['panel'])
            self.assertEqual(values['quality'],0);self.assertEqual(values['recovery'],0)
            self.assertEqual(evaluator.calls[0]['costs']['requests'],0)
            self.assertEqual(evaluator.calls[0]['costs']['gpu_seconds'],0)
            self.assertGreater(evaluator.calls[0]['costs']['cpu_seconds'],0)
            for role,at in [('partition',60),('mixed',120)]:
                selected=[p for p in result.probes if p.snapshot_seconds==at]
                self.assertEqual(len({p.snapshot_hash for p in selected}),1)
                self.assertTrue(all(p.task_weight==8 for p in selected))
            # Completed JobStore result must be checked and reused without any
            # backend construction. An unresolved active claim is never retried.
            second=PanelEvaluator(d,configuration,lambda *_:self.fail('unexpected backend resubmission'),method='FULL',policy_seed=1,source_commit='fixture')
            self.assertEqual(result,second(DEFAULT_GENOME,configuration['panel']))
    def test_panel_mapping_rejected_before_work(self):
        c=json.loads((PROJECT/'configs/integration_development.json').read_text())
        c['worlds'][c['panel']['fault']]['regime']='healthy'
        with tempfile.TemporaryDirectory(dir=PROJECT/'work') as d:
            with self.assertRaises(ValueError):PanelEvaluator(d,c,None,method='FULL',policy_seed=1,source_commit='fixture')
if __name__=='__main__':unittest.main()
