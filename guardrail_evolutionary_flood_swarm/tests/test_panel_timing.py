"""Actual engine/fork integration with explicitly synthetic transports, no GPU."""
import json,tempfile,unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
from gprme.evaluation import PanelEvaluator
from gprme.jobs import JobSpec
from gprme.schema import DEFAULT_GENOME,digest
from test_timing import adapter
PROJECT=Path(__file__).resolve().parents[1]
class SyntheticTelemetry:
    def __init__(self,*a,**kw):pass
    def start(self):pass
    def stop(self):pass
    def summary(self):return {'allocated_gpu_seconds':0.,'evidence_class':'synthetic_test_fixture'}
class PanelTimingTests(unittest.TestCase):
    def config(self):return json.loads((PROJECT/'configs/integration_development.json').read_text())
    def test_historical_default_train_key_is_unchanged_and_pilot_is_disjoint(self):
        with tempfile.TemporaryDirectory() as folder:
            cfg=self.config();e=PanelEvaluator(folder,cfg,None,method='FULL',policy_seed=7,source_commit='fixture',gpu_uuid='GPU-fixture')
            old=JobSpec('FULL','TRAIN','candidate-3',0,7,7,'cpu_reference_v1','measured_wall_clock',digest(DEFAULT_GENOME),digest(cfg),cfg['model_revision'],cfg['tokenizer_revision'],'fixture')
            self.assertEqual(e.specification(DEFAULT_GENOME,3),old)
            p=PanelEvaluator(folder,cfg,None,method='FULL',policy_seed=7,source_commit='fixture',gpu_uuid='GPU-fixture',job_suite='PILOT')
            self.assertNotEqual(p.specification(DEFAULT_GENOME,3).key,old.key)
    def test_read_only_record_views_and_virtual_forks_retain_same_causal_clock(self):
        cfg=self.config();created=[]
        def factory(*args):
            result=adapter(samples=(.25,));created.append(result);return result
        with tempfile.TemporaryDirectory(dir=PROJECT/'work') as folder:
            e=PanelEvaluator(folder,cfg,factory,method='FULL',policy_seed=1,source_commit='fixture',gpu_uuid='GPU-SYNTHETIC',timing_mode='calibrated',job_suite='PILOT')
            # This integration checks timing/record identity, not filesystem durability.
            with patch('gprme.evaluation.GPUTelemetry',SyntheticTelemetry),patch('gprme.evidence.os.fsync'):result=e(DEFAULT_GENOME,cfg['panel'])
            self.assertEqual((len(result.episodes),len(result.probes)),(4,4));self.assertEqual(len(created),8)
            candidate=Path(e.calls[0]['directory'])
            for path in candidate.rglob('settlement.json'):
                value=json.loads(path.read_text());self.assertEqual(value['costs']['requests'],0)
                self.assertEqual(value['pending_inference']['inherited_clock'],'causal_availability')
            for path in candidate.rglob('metrics.json'):
                value=json.loads(path.read_text());self.assertEqual(value['ordinary_metrics']['timing_mode'],'calibrated')
            self.assertEqual(len(list(candidate.rglob('model_lifecycle.jsonl'))),8)
            self.assertTrue(all(len(raw.backend.lifecycle_records)>0 for raw in created if raw.backend.calls))
    def test_virtual_backend_cannot_silently_use_default_wall_clock(self):
        with tempfile.TemporaryDirectory() as folder:
            e=PanelEvaluator(folder,self.config(),None,method='FULL',policy_seed=1,source_commit='fixture',gpu_uuid='GPU-fixture')
            raw=adapter()
            with self.assertRaisesRegex(ValueError,'explicit calibrated'):e._engine_timing(raw)
            raw.close()
if __name__=='__main__':unittest.main()

class PanelExecutionContractTests(unittest.TestCase):
    def test_actual_scheduler_kernel_installation_and_transport_are_bound_before_dispatch(self):
        from types import SimpleNamespace
        from copy import deepcopy
        transport={'revision':'private_plan_v4','model':'fixture','model_revision':'model-sha','tokenizer_revision':'tok-sha','endpoint':'http://127.0.0.1:8000','concurrency':2,'context_tokens':4096,'output_cap':192,'temperature':.7,'top_p':.8,'top_k':20,'enable_thinking':False}
        contract={'gpu_uuid':'GPU-fixture','timing_mode':'calibrated','kernel_sha256':'k'*64,'installation_sha256':'i'*64,'transport':transport}
        actual={'adapter':'virtual_inference_v1','timing_mode':'calibrated','kernel_sha256':'k'*64,'installation_sha256':'i'*64,'seed':77,'dt':.1,'transport':dict(transport,seed=77,genome_sha256=digest(DEFAULT_GENOME))}
        cfg=json.loads((PROJECT/'configs/integration_development.json').read_text());cfg['execution_contract']=contract
        with tempfile.TemporaryDirectory() as folder:
            e=PanelEvaluator(folder,cfg,None,method='FULL',policy_seed=1,source_commit='fixture',gpu_uuid='GPU-fixture',timing_mode='calibrated')
            backend=SimpleNamespace(snapshot_contract=lambda:actual)
            e._validate_backend(backend,DEFAULT_GENOME,77)
            for key,value in [('kernel_sha256','other'),('installation_sha256','other'),('seed',78),('dt',.2)]:
                bad=deepcopy(actual);bad[key]=value
                with self.assertRaisesRegex(ValueError,'actual calibrated scheduler'):e._validate_backend(SimpleNamespace(snapshot_contract=lambda:bad),DEFAULT_GENOME,77)
            bad=deepcopy(actual);bad['transport']['model_revision']='other'
            with self.assertRaisesRegex(ValueError,'actual model transport'):e._validate_backend(SimpleNamespace(snapshot_contract=lambda:bad),DEFAULT_GENOME,77)
            contract['gpu_uuid']='GPU-other'
            with self.assertRaisesRegex(ValueError,'telemetry GPU'):e._validate_backend(backend,DEFAULT_GENOME,77)
            cfg.pop('execution_contract')
            with self.assertRaisesRegex(ValueError,'requires execution contract'):e._validate_backend(backend,DEFAULT_GENOME,77)
