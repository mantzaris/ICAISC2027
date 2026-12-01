"""Exercise real pilot files/threads while replacing external service dependencies.

All model and telemetry records here are explicitly synthetic test fixtures.
These checks never load weights or contact a server.
"""
from copy import deepcopy
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gprme.telemetry import GPUTelemetry
from gprme.schema import DEFAULT_GENOME

script=Path(__file__).resolve().parents[1]/'scripts/run_local_pilot.py'
spec=importlib.util.spec_from_file_location('pilot_runner_under_test',script)
pilot=importlib.util.module_from_spec(spec); spec.loader.exec_module(pilot)


class ReachedModelInitialization(Exception): pass


class SyntheticReader:
    origin='synthetic_test_fixture'
    def __init__(self,uuid): self.uuid=uuid
    def read(self):
        return {'origin':self.origin,'gpu_uuid':self.uuid,'gpu_name':'SYNTHETIC_FIXTURE',
                'memory_used_bytes':1,'memory_total_bytes':2,'power_mw':None,'total_energy_mj':None}
    def close(self): pass


class FatalBackend:
    closed=False
    def __init__(self,*args,**kwargs): self.tokenizer=None; self.raw_records=[]; self.lifecycle_records=[]
    def _generate(self,context,rid,start):
        self.raw_records.append({'request_id':rid,'server_request':False,'origin':'synthetic_test_fixture',
                                 'status':'request_failed','failure_type':'AssertionError'})
        raise AssertionError('synthetic worker invariant failure')
    def close(self): self.closed=True


class PilotRunnerTests(unittest.TestCase):
    def setUp(self):
        temporary=tempfile.TemporaryDirectory(); self.addCleanup(temporary.cleanup)
        self.root=Path(temporary.name); self.episode=self.root/'episode'; self.out=self.root/'out'
        self.episode.mkdir(); (self.root/'configs').mkdir(); (self.root/'data/manifests').mkdir(parents=True)
        self.installation={'model':'SYNTHETIC_MODEL','model_revision':'a'*40,'tokenizer_revision':'b'*40,
                           'model_path':str(self.root/'synthetic-model'),'gpu_uuid':'GPU-synthetic-test-fixture'}
        self.write(self.root/'data/manifests/local_installation.json',self.installation)
        self.write(self.root/'data/manifests/local_model.json',{'status':'synthetic_test_fixture'})
        self.write(self.root/'configs/local_pilot.json',{'namespace':'SYNTHETIC_TEST_ONLY','mixture_per_ten':['runtime']*10})
        self.raw=self.episode/'model_raw.stream.jsonl'
        self.raw.write_text(json.dumps({'status':'completed','origin':'synthetic_test_fixture','context':{}})+'\n')
        genome_path=self.episode/'genome.json'; self.write(genome_path,DEFAULT_GENOME)
        self.metrics={'status':'completed','evidence_class':'live_development','physics_steps':1800,'model_requests':1}
        self.manifest={'status':'completed','model_revision_verified':True,
                       'genome_sha256':hashlib.sha256(genome_path.read_bytes()).hexdigest(),
                       'arguments':{'backend':'vllm','model':'SYNTHETIC_MODEL','model_revision':'a'*40,'tokenizer_revision':'b'*40},
                       'artifact_sha256':{self.raw.name:hashlib.sha256(self.raw.read_bytes()).hexdigest()}}
        self.save_episode()

    @staticmethod
    def write(path,value): path.write_text(json.dumps(value)+'\n')

    def save_episode(self):
        metrics_path=self.episode/'metrics.json'; self.write(metrics_path,self.metrics)
        self.manifest['artifact_sha256']['metrics.json']=hashlib.sha256(metrics_path.read_bytes()).hexdigest()
        self.write(self.episode/'manifest.json',self.manifest)

    def invoke(self,backend):
        with patch.object(pilot,'PROJECT',self.root), patch.object(pilot,'VLLMBackend',backend), \
             patch('gprme.installation.verify_installation',return_value={'status':'synthetic_test_fixture'}), \
             patch('sys.argv',[str(script),'--episode',str(self.episode),'--out',str(self.out),'--count','10']):
            return pilot.main()

    def test_prerequisite_admits_intact_evidence_to_model_initialization(self):
        def reached(*args,**kwargs): raise ReachedModelInitialization()
        with self.assertRaises(ReachedModelInitialization): self.invoke(reached)
        manifest=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'setup_failed')
        self.assertEqual(manifest['failure']['type'],'ReachedModelInitialization')

    def test_prerequisite_rejects_modified_raw_evidence_before_model_initialization(self):
        self.raw.write_text(self.raw.read_text()+'{}\n')
        def forbidden(*args,**kwargs): self.fail('model initialization must follow provenance validation')
        with self.assertRaisesRegex(ValueError,'provenance'): self.invoke(forbidden)

    def test_prerequisite_rejects_incomplete_or_mismatched_real_episode(self):
        original=deepcopy(self.manifest)
        cases=[('status','running'),('model_revision_verified',False),('backend','classical'),('model_revision','c'*40),
               ('model','WRONG_MODEL'),('tokenizer_revision','c'*40)]
        for field,value in cases:
            with self.subTest(field=field):
                self.manifest=deepcopy(original)
                destination=self.manifest['arguments'] if field in ('backend','model_revision','model','tokenizer_revision') else self.manifest
                destination[field]=value; self.save_episode()
                def forbidden(*args,**kwargs): self.fail('model initialization must not occur')
                with self.assertRaisesRegex(ValueError,'provenance'): self.invoke(forbidden)
                # Failed preflight output directory remains an immutable attempt;
                # use a new output path for the next synthetic case.
                self.out=self.root/('out-'+field)

    def test_prerequisite_detects_altered_metrics_and_exact_genome(self):
        for name in ('metrics.json','genome.json'):
            with self.subTest(name=name):
                path=self.episode/name; original=path.read_text()
                path.write_text(original+' ')  # Even innocuous byte changes need a new manifest.
                def forbidden(*args,**kwargs): self.fail('model initialization must not occur')
                with self.assertRaisesRegex(ValueError,'checksum'): self.invoke(forbidden)
                path.write_text(original)
                self.out=self.root/('out-'+name)

    def test_prerequisite_rejects_noncomplete_metrics_or_zero_model_requests(self):
        for field,value in [('status','policy_failed'),('model_requests',0),('physics_steps',1799)]:
            with self.subTest(field=field):
                original=deepcopy(self.metrics); self.metrics[field]=value; self.save_episode()
                def forbidden(*args,**kwargs): self.fail('model initialization must not occur')
                with self.assertRaisesRegex(ValueError,'provenance'): self.invoke(forbidden)
                self.metrics=original
                self.out=self.root/('out-'+field)

    def test_fatal_worker_error_is_retained_and_stops_further_submission(self):
        instances=[]
        def backend(*args,**kwargs):
            instance=FatalBackend(); instances.append(instance); return instance
        def telemetry(uuid,**kwargs): return GPUTelemetry(uuid,reader_factory=SyntheticReader,**kwargs)
        with patch.object(pilot,'GPUTelemetry',telemetry):
            with self.assertRaisesRegex(AssertionError,'synthetic worker invariant'):
                self.invoke(backend)
        manifest=json.loads((self.out/'manifest.json').read_text())
        self.assertEqual(manifest['status'],'failed')
        self.assertEqual(manifest['failure']['type'],'AssertionError')
        records=[json.loads(line) for line in (self.out/'requests.jsonl').read_text().splitlines()]
        self.assertGreaterEqual(len(records),1)
        self.assertLessEqual(len(records),2)
        self.assertTrue(all(r['error_type']=='AssertionError' for r in records))
        self.assertTrue(all(r['server_request'] is False for r in records))
        runtime=[json.loads(line) for line in (self.out/'runtime_terminal.jsonl').read_text().splitlines()]
        self.assertEqual(len(runtime),len(records))
        self.assertTrue(instances[0].closed)
        self.assertTrue(instances[0].raw_records.stream.closed)
        self.assertTrue(instances[0].lifecycle_records.stream.closed)
        for name,digest in manifest['artifact_sha256'].items():
            self.assertEqual(hashlib.sha256((self.out/name).read_bytes()).hexdigest(),digest)


if __name__=='__main__': unittest.main()
