"""Synthetic CPU fixtures only: never evidence of GPU/model throughput."""
import copy
from concurrent.futures import Future
import hashlib
import json
from pathlib import Path
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

from gprme.engine import Engine
from gprme.inference_journal import CompletionJournal,JournaledBackend
from gprme.schema import Task,canonical,digest
from gprme.serving import Completion,FixtureBackend
from gprme.snapshot import behavioral_digest,restore
from gprme.timing import CalibratedBackend,EmpiricalLatencyKernel,LatencyCoverageError,fit_kernel
from gprme.world import Body,World


def wait_plan(context):
    return {'expires':context['time']+60,'requires':[],
            'steps':[{'op':'wait','args':[]}],'fallback':'wait'}


class Counter:
    contract_id='synthetic-known-prompt-counter-v1'
    def __call__(self,context):return context.get('known_tokens',500)


class WaitingFuture(Future):
    def __init__(self):super().__init__();self.waiting=threading.Event()
    def result(self,*args,**kwargs):
        if not self.done():self.waiting.set()
        return super().result(*args,**kwargs)


class SyntheticTransport:
    """Controlled future, explicitly NOT an HTTP client or a model."""
    name='SYNTHETIC_TIMING_TEST_ONLY';generative=True;timing_fixture=True;delay=0.
    context_token_counter=Counter()
    def __init__(self,immediate=True):
        self.calls=[];self.raw_records=[];self.lifecycle_records=[];self.immediate=immediate
    def snapshot_contract(self):return {'fixture':'synthetic-timing-v1','concurrency':2}
    def submit(self,context,request_id):
        future=WaitingFuture();self.calls.append((copy.deepcopy(context),request_id,future))
        if self.immediate:self.complete(len(self.calls)-1)
        return future
    def complete(self,index,error=None):
        context,rid,future=self.calls[index]
        if future.done():return
        self.raw_records.append({'request_id':rid,'server_request':False,
                                 'evidence_class':'synthetic_test_fixture'})
        if error:future.set_exception(error)
        else:future.set_result(Completion(canonical(wait_plan(context)),10,4,123.,'stop',True,time.monotonic()+999))
    def close(self):
        for i in range(len(self.calls)):self.complete(i)


def kernel(transport=None,samples=(.25,),lower=0,upper=3905):
    transport=transport or SyntheticTransport()
    return EmpiricalLatencyKernel(canonical({'schema':'empirical_runtime_service_v1',
        'evidence_class':'synthetic_test_fixture','servers':2,'serving_contract':transport.snapshot_contract(),
        'buckets':[{'id':'synthetic','lower':lower,'upper':upper,'service_seconds':list(samples)}],
        'sources':[],'validation':'synthetic calculation fixture, no model evidence'}))


def adapter(transport=None,mode='calibrated',samples=(.25,)):
    transport=transport or SyntheticTransport()
    return CalibratedBackend(transport,mode=mode,kernel=kernel(transport,samples) if mode=='calibrated' else None,
                             prompt_token_counter=Counter(),seed=123)


def world(bodies=2,horizon=3):
    return World(99,[Body('h'+str(i),5+3*i,20) for i in range(bodies)],
                 [Task('ordinary',0,horizon,5,20)],horizon=horizon,loss=0)


class TimingTests(unittest.TestCase):
    def test_two_server_raw_release_is_not_admission_quantization(self):
        backend=adapter()
        rows=[backend.prepare_submission({'time':.1},'r-'+str(i)) for i in range(1,5)]
        self.assertEqual([r['virtual_server'] for r in rows],[0,1,0,1])
        self.assertEqual([r['available_sim_time'] for r in rows],[.4,.4,.6,.6])
        self.assertEqual([r['raw_completion_sim_time'] for r in rows],[.35,.35,.6,.6])
        self.assertEqual([r['virtual_queue_seconds'] for r in rows],[0,0,.24999999999999997,.24999999999999997])
        self.assertFalse(backend.backend.calls) # Assignment precedes actual dispatch.
        state=backend.snapshot_state();other=adapter();other.restore_state(state)
        a=backend.prepare_submission({'time':.1},'r-5');b=other.prepare_submission({'time':.1},'r-5')
        self.assertEqual(a,b);self.assertEqual(a['available_sim_time'],.9)
        with self.assertRaisesRegex(ValueError,'context changed'):
            backend.prepare_submission({'time':.2},'r-1')
        backend.submit({'time':.1},'r-1')
        with self.assertRaisesRegex(ValueError,'cannot be reissued'):backend.submit({'time':.1},'r-1')
        backend.close();other.close()

    def test_kernel_draw_uses_known_bucket_seed_and_request_only(self):
        left=adapter(samples=(.11,.22,.33,.44));right=adapter(samples=(.11,.22,.33,.44))
        a=left.prepare_submission({'time':.1,'known_tokens':500,'observations':[]},'r-1')
        b=right.prepare_submission({'time':.1,'known_tokens':500,'observations':[{'id':'later-output-does-not-exist'}]},'r-1')
        for key in a:
            if key!='context_sha256':self.assertEqual(a[key],b[key])
        with self.assertRaises(LatencyCoverageError):kernel(lower=1024).draw(500,1,'r-1')
        with self.assertRaises(LatencyCoverageError):kernel().draw(3905,1,'r-1')
        doc=kernel().document();doc['buckets'][0]['service_seconds']=[0]
        with self.assertRaises(ValueError):EmpiricalLatencyKernel(canonical(doc)).validate()
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'synthetic.json';value=kernel();value.write(path)
            self.assertEqual(EmpiricalLatencyKernel.read(path,value.sha256),value)
            with self.assertRaisesRegex(ValueError,'checksum'):EmpiricalLatencyKernel.read(path,'0'*64)
        left.close();right.close()

    def test_explicit_mode_and_empirical_pin_gates(self):
        raw=SyntheticTransport()
        with self.assertRaisesRegex(ValueError,'live inference'):Engine(world(),raw)
        with self.assertRaisesRegex(ValueError,'matching explicit'):Engine(world(),raw,timing_mode='calibrated')
        with self.assertRaisesRegex(ValueError,'silently'):Engine(world(),adapter(),wall_clock=True)
        with self.assertRaisesRegex(ValueError,'wall_clock flag'):Engine(world(),adapter(),wall_clock=True,timing_mode='calibrated')
        bad=kernel().document();bad['serving_contract']={'different':'serving revision'}
        with self.assertRaisesRegex(ValueError,'contract mismatch'):
            CalibratedBackend(raw,mode='calibrated',kernel=EmpiricalLatencyKernel(canonical(bad)),prompt_token_counter=Counter())
        raw.timing_fixture=False
        with patch('gprme.timing.service_contract',return_value=raw.snapshot_contract()):
            with self.assertRaisesRegex(ValueError,'verified installation receipt|synthetic latency fixture'):
                CalibratedBackend(raw,mode='calibrated',kernel=kernel(raw),prompt_token_counter=Counter())
        self.assertFalse(raw.calls)

    def test_measured_kernel_requires_matching_verified_installation(self):
        # Entirely synthetic local files exercise receipt binding; no GPU probe.
        raw=SyntheticTransport();raw.timing_fixture=False
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'synthetic-installation.json';path.write_text('{"fixture":"NOT A GPU","concurrency":2}')
            sha=hashlib.sha256(path.read_bytes()).hexdigest()
            receipt={'status':'verified_local_process_and_file_provenance','installation_path':str(path),
                     'installation_sha256':sha,'installation':json.loads(path.read_text())}
            document=kernel(raw).document();document.update(evidence_class='measured_pilot_fit_unvalidated',
                sources=[{'installation_sha256':sha,'fixture':'synthetic code-path input only'}])
            value=EmpiricalLatencyKernel(canonical(document))
            with patch('gprme.timing.service_contract',return_value=raw.snapshot_contract()):
                with self.assertRaisesRegex(ValueError,'verified installation receipt'):
                    CalibratedBackend(raw,mode='calibrated',kernel=value,prompt_token_counter=Counter())
                backend=CalibratedBackend(raw,mode='calibrated',kernel=value,prompt_token_counter=Counter(),
                                          verified_installation=receipt)
                self.assertEqual(backend.snapshot_contract()['installation_sha256'],sha)
                class ForeignCounter(Counter):contract_id='different-prompt-contract'
                with self.assertRaisesRegex(ValueError,'counter differs'):
                    CalibratedBackend(raw,mode='calibrated',kernel=value,prompt_token_counter=ForeignCounter(),
                                      verified_installation=receipt)
                document['sources'][0]['installation_sha256']='0'*64
                with self.assertRaisesRegex(ValueError,'differs from verified'):
                    CalibratedBackend(raw,mode='calibrated',kernel=EmpiricalLatencyKernel(canonical(document)),
                                      prompt_token_counter=Counter(),verified_installation=receipt)
                path.write_text('{"fixture":"changed"}')
                with self.assertRaisesRegex(ValueError,'receipt/file mismatch'):
                    CalibratedBackend(raw,mode='calibrated',kernel=value,prompt_token_counter=Counter(),
                                      verified_installation=receipt)
            self.assertFalse(raw.calls)

    def test_due_time_barrier_waits_physically_without_advancing_simulation(self):
        raw=SyntheticTransport(immediate=False);backend=adapter(raw)
        engine=Engine(world(1),backend,timing_mode='calibrated')
        engine.advance_until(.3);self.assertEqual(engine.prompt_tokens,0)
        errors=[]
        def advance():
            try:engine.advance_until(.4)
            except Exception as e:errors.append(e)
        thread=threading.Thread(target=advance);thread.start()
        self.assertTrue(raw.calls[0][2].waiting.wait(2))
        self.assertEqual(engine.now,.4);self.assertTrue(thread.is_alive())
        self.assertEqual(engine.prompt_tokens,0)
        raw.complete(0);thread.join(2)
        self.assertFalse(thread.is_alive());self.assertFalse(errors)
        admitted=[e for e in engine.events if e['kind']=='plan_admitted']
        self.assertEqual([e['time'] for e in admitted],[.4])
        self.assertEqual(engine.prompt_tokens,10)
        self.assertEqual(engine.requests_log[0]['wall_seconds'],123.) # Actual fixture stamp retained, not sampled service.
        self.assertTrue(any(r.get('event')=='virtual_compute_barrier' for r in backend.lifecycle_records))
        self.assertFalse(engine.metrics()['latency_calibrated'])
        self.assertEqual(engine.metrics()['model_requests'],0)
        self.assertEqual(engine.metrics()['evidence_class'],'synthetic_timing_test_fixture')
        engine.close()

    def test_zero_latency_admission_retains_one_actuation_per_tick(self):
        engine=Engine(world(1),adapter(mode='zero_latency_diagnostic'),timing_mode='zero_latency_diagnostic')
        engine.agents['a0'].plan=wait_plan({'time':0})
        engine.advance_until(.1)
        primitives=[e for e in engine.events if e['kind']=='primitive_executed']
        admits=[e for e in engine.events if e['kind']=='plan_admitted']
        self.assertEqual(len(primitives),1);self.assertEqual(admits[0]['time'],.1)
        self.assertEqual(len(engine.agents['a0'].plan['steps']),1)
        engine.advance_until(.2)
        primitives=[e for e in engine.events if e['kind']=='primitive_executed']
        self.assertEqual([e['time'] for e in primitives],[.1,.2]);engine.close()
        reference=Engine(world(1),FixtureBackend(wait_plan))
        reference.advance_until(.1)
        self.assertFalse(any(e['kind']=='plan_admitted' for e in reference.events))
        reference.advance_until(.2)
        self.assertEqual([e['time'] for e in reference.events if e['kind']=='plan_admitted'],[.2])
        reference.close()

    def test_pending_fork_inherits_due_queue_budget_and_response_once(self):
        journal=CompletionJournal();raw=SyntheticTransport(immediate=False)
        parent=Engine(world(),JournaledBackend(adapter(raw),journal,'parent'),timing_mode='calibrated')
        parent.advance_until(.1);parent.request_cap=parent.requests
        snap=parent.snapshot();immutable=snap.payload
        branch_raw=SyntheticTransport();branch_backend=JournaledBackend(adapter(branch_raw),journal,'branch')
        branch=restore(snap,branch_backend)
        self.assertEqual(branch.timing_mode,'calibrated')
        self.assertEqual(branch.backend.backend.server_release,parent.backend.backend.server_release)
        self.assertFalse(branch.agents['a0'].pending.done())
        self.assertEqual(branch.agents['a0'].pending.logical_available_sim_time,.4)
        for i in range(len(raw.calls)):raw.complete(i)
        self.assertEqual(snap.payload,immutable)
        parent.advance_until(.5);branch.advance_until(.5)
        self.assertEqual(behavioral_digest(parent),behavioral_digest(branch))
        self.assertEqual(parent.prompt_tokens,20);self.assertEqual(branch.prompt_tokens,20)
        self.assertFalse(branch_raw.calls);self.assertEqual(len(raw.calls),2)
        self.assertEqual(branch.request_cap,parent.request_cap)
        for value in parent.backend.fork_evidence()['owned'].values():self.assertIsNotNone(value['completion_sha256'])
        branch.close();parent.close();journal.close()

    def test_durable_journal_reopens_original_virtual_due_not_wall_stamp(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'inference.jsonl';journal=CompletionJournal(path)
            raw=SyntheticTransport();parent=Engine(world(1),JournaledBackend(adapter(raw),journal,'parent'),timing_mode='calibrated')
            parent.advance_until(.1);parent.request_cap=1;snap=parent.snapshot()
            reference=parent.agents['a0'].pending.snapshot_reference()
            self.assertEqual(journal.dispatch_record(reference['ticket'])['timing']['available_sim_time'],.4)
            parent.close();journal.close()
            recovered=CompletionJournal(path);child_raw=SyntheticTransport()
            child=restore(snap,JournaledBackend(adapter(child_raw),recovered,'child'))
            child.advance_until(.3);self.assertEqual(child.prompt_tokens,0)
            child.advance_until(.4);self.assertEqual(child.prompt_tokens,10)
            self.assertFalse(child_raw.calls)
            child.close();recovered.close()

    def test_failed_completion_seal_does_not_silently_skip_due_barrier(self):
        journal=CompletionJournal();raw=SyntheticTransport(immediate=False)
        engine=Engine(world(1),JournaledBackend(adapter(raw),journal,'parent'),timing_mode='calibrated')
        engine.advance_until(.1);engine.request_cap=1
        append=journal._append
        def fail_seal(record):
            if record['event']=='completion':raise OSError('synthetic durability failure')
            return append(record)
        with patch.object(journal,'_append',side_effect=fail_seal):raw.complete(0)
        engine.advance_until(.4)
        self.assertIsNone(engine.agents['a0'].pending)
        self.assertEqual(len(engine.infrastructure_errors),1)
        self.assertEqual(engine.infrastructure_errors[0]['phase'],'virtual_completion_seal')
        self.assertEqual(engine.prompt_tokens,0)
        self.assertFalse(any(e['kind']=='plan_admitted' for e in engine.events))
        engine.close();journal.close()

    def test_terminal_drain_charges_actual_tokens_without_admission(self):
        raw=SyntheticTransport();engine=Engine(world(2,horizon=.2),adapter(raw,samples=(10.,)),timing_mode='calibrated')
        result=engine.run()
        self.assertEqual(result['prompt_tokens'],20);self.assertEqual(result['completion_tokens'],8)
        self.assertEqual(result['requests_pending_at_horizon'],2)
        self.assertFalse(any(e['kind']=='plan_admitted' for e in engine.events))
        self.assertTrue(all(row['terminal_or_inactive_agent'] for row in engine.requests_log))
        self.assertEqual(result['physics_steps'],2);self.assertGreater(result['wall_seconds'],0)
        engine.close()

    def test_failed_due_response_is_classified_once_and_not_retried(self):
        raw=SyntheticTransport(immediate=False);engine=Engine(world(1),adapter(raw),timing_mode='calibrated')
        engine.advance_until(.1);raw.complete(0,OSError('synthetic retained transport failure'))
        engine.request_cap=1;engine.advance_until(.5)
        self.assertEqual(len(engine.infrastructure_errors),1);self.assertEqual(len(raw.calls),1)
        self.assertEqual(engine.prompt_tokens,0);self.assertIsNone(engine.agents['a0'].pending)
        engine.close()


class SupplementConstructionTests(unittest.TestCase):
    def test_fixed_bounded_workload_preserves_private_refs_and_labels_padding(self):
        from gprme.calibration import build_workload
        class SyntheticCounter:
            def __call__(self,c):return c['base_tokens']+8*len(c.get('calibration_service_only_padding','').split())
        sources=[]
        for n in (500,1500):
            c={'base_tokens':n,'tasks':[{'id':'source-task'}],'observations':[{'id':'source-observation'}]}
            sources.append({'context':c,'context_sha256':digest(c),'local_prompt_tokens':n,
                            'source':{'fixture':'synthetic-private-projection','line':len(sources)+1}})
        before=copy.deepcopy(sources)
        spec={'schema':'latency_supplement_v1','bucket_edges':[0,1024,2048,3072,3905],
              'requests_per_bucket':40,'requests':160,'concurrent_requests':2,'request_seed':9}
        entries=build_workload(sources,SyntheticCounter(),spec)
        self.assertEqual(entries,build_workload(sources,SyntheticCounter(),spec))
        self.assertEqual(sources,before);self.assertEqual(len(entries),160)
        self.assertEqual([e['bucket_index'] for e in entries],list(range(4))*40)
        self.assertEqual(sum(e['context_class']=='synthetic_saturation' for e in entries),80)
        for entry in entries:
            self.assertTrue(entry['lower']<=entry['known_prompt_tokens']<entry['upper'])
            self.assertEqual(entry['context']['tasks'],sources[0]['context']['tasks'])
            self.assertEqual(entry['context']['observations'],sources[0]['context']['observations'])
            self.assertEqual('calibration_service_only_padding' in entry['context'],entry['context_class']=='synthetic_saturation')
        self.assertEqual(len({e['context_sha256'] for e in entries if e['context_class']=='synthetic_saturation'}),80)
        sources[0]['local_prompt_tokens']+=1
        with self.assertRaisesRegex(ValueError,'tokenizer/private prompt differs'):
            build_workload(sources,SyntheticCounter(),spec)


class SupplementCleanupTests(unittest.TestCase):
    def test_partial_telemetry_start_and_every_cleanup_failure_preserve_manifest(self):
        import importlib.util,io,sys
        from unittest.mock import patch
        from gprme.evidence import DurableRecords
        project=Path(__file__).resolve().parents[1]
        spec=importlib.util.spec_from_file_location('supplement_cleanup_fixture',project/'scripts/run_latency_supplement.py')
        runner=importlib.util.module_from_spec(spec);spec.loader.exec_module(runner)
        class Backend:
            def __init__(self,*args,**kwargs):self.context_token_counter=Counter()
            def close(self):raise OSError('synthetic backend close failure')
        class Telemetry:
            stopped=False
            def __init__(self,*args,**kwargs):pass
            def start(self):raise OSError('synthetic partial telemetry startup')
            def stop(self):Telemetry.stopped=True;raise OSError('synthetic telemetry close failure')
            def summary(self):raise OSError('synthetic unavailable telemetry')
        class ClosingSink(DurableRecords):
            def close(self):super().close();raise OSError('synthetic sink close failure')
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);genome=root/'genome.json';genome.write_text('{}')
            installation=root/'installation.json';installation.write_text('{"model_path":"synthetic","gpu_uuid":"GPU-SYNTHETIC-NO-DEVICE"}')
            contract={'model':'SYNTHETIC','model_revision':'fixture','tokenizer_revision':'fixture'}
            base=root/'base.json';base.write_text(canonical({'serving_contract':contract,'installation_sha256':runner.sha(installation)}))
            declaration=root/'supplement.json';declaration.write_text(canonical({'namespace':'SYNTHETIC_CLEANUP_UNIT_TEST',
                'request_seed':0,'runtime':{'model_contract_spec':str(base),'model_contract_sha256':runner.sha(base),
                'genome':str(genome),'genome_sha256':runner.sha(genome)}}))
            module=root/'fixture_module.py';module.write_text('# synthetic retained source\n')
            output=root/'out';entry={'request_id':'r-1','context_class':'recorded_private','context_sha256':digest({}),
                                   'source':{'manifest_sha256':'fixture'},'context':{}}
            argv=['run_latency_supplement.py','--source',str(root),'--out',str(output),'--spec',str(declaration),
                  '--installation',str(installation),'--concurrent-workloads','synthetic test only','--execute']
            with patch.object(sys,'argv',argv),patch.object(runner,'source_hashes',return_value={str(module):runner.sha(module)}),\
                 patch.object(runner,'verify_installation',return_value={'fixture':'not a real verification'}),\
                 patch.object(runner,'VLLMBackend',Backend),patch.object(runner,'service_contract',return_value=contract),\
                 patch.object(runner,'load_context_sources',return_value=[]),patch.object(runner,'build_workload',return_value=[entry]),\
                 patch.object(runner,'GPUTelemetry',Telemetry),patch.object(runner,'DurableRecords',ClosingSink),\
                 patch.object(sys,'stdout',io.StringIO()):
                with self.assertRaisesRegex(RuntimeError,'preserved attempt'):runner.main()
            manifest=json.loads((output/'manifest.json').read_text());summary=json.loads((output/'summary.json').read_text())
            self.assertEqual(manifest['status'],'cleanup_failed');self.assertTrue(Telemetry.stopped)
            self.assertEqual({e['phase'] for e in summary['cleanup_errors']},
                             {'backend_close','telemetry_stop','telemetry_summary','sink_close_0','sink_close_1'})
            self.assertEqual(summary['actual_issued_requests'],0);self.assertIsNone(summary['gpu_energy_joules'])
            self.assertEqual(summary['gpu_cost_status'],'unmeasured_or_unavailable')
            self.assertIn('source_bundle/capture.json',manifest['artifact_sha256'])
            self.assertEqual((output/'source_bundle/gprme/fixture_module.py').read_bytes(),module.read_bytes())


class KernelFitTests(unittest.TestCase):
    def test_service_queue_arithmetic_and_checksums_use_explicit_temporary_fixture(self):
        # Synthetic manifest tests the parser arithmetic only. It never leaves
        # the TemporaryDirectory or enters a research evidence/figure path.
        contract={'model':'SYNTHETIC_NOT_MODEL','model_revision':'fixture-model',
            'tokenizer_revision':'fixture-tokenizer','revision':'fixture-wire','output_cap':192,
            'temperature':.7,'top_p':.8,'top_k':20,'enable_thinking':False,
            'prompting_sha256':'p'*64,'schema_sha256':'s'*64}
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);raw=root/'model_raw.jsonl'
            request={'model':contract['model'],'max_tokens':192,'temperature':.7,'top_p':.8,'top_k':20,
                     'chat_template_kwargs':{'enable_thinking':False}}
            records=[]
            for i,(start,dispatch,end,finish) in enumerate(((0,2,5,'stop'),(0,4,9,'length'))):
                records.append({'request_id':'r-'+str(i),'status':'completed','server_request':True,
                    'request':request,'request_contract':{'revision':'fixture-wire'},
                    'start_wall':start,'dispatch_wall':dispatch,'end_wall':end,'local_prompt_tokens':500,
                    'contract_valid':False,'truncated':finish!='stop'})
            raw.write_text(''.join(canonical(r)+'\n' for r in records))
            manifest={'status':'completed','model_revision_verified':True,'confirmatory':False,
                'namespace':'EXPLICIT_SYNTHETIC_UNIT_FIXTURE','synthetic_fixture':True,'installation_sha256':'f'*64,
                'arguments':{k:contract[k] for k in ('model','model_revision','tokenizer_revision')},
                'source_file_sha256':{'prompting.py':'p'*64,'schema.py':'s'*64},
                'artifact_sha256':{'model_raw.jsonl':hashlib.sha256(raw.read_bytes()).hexdigest()}}
            (root/'manifest.json').write_text(canonical(manifest))
            result=fit_kernel([root],contract,namespace='EXPLICIT_SYNTHETIC_UNIT_FIXTURE',minimum_per_bucket=2,synthetic_fixture=True)
            self.assertEqual(result.document()['evidence_class'],'synthetic_test_fixture')
            bucket=result.document()['buckets'][0]
            self.assertEqual(bucket['service_seconds'],[3,5]);self.assertEqual(bucket['observed_worker_queue_seconds'],[2,4])
            self.assertEqual(len(bucket['record_refs']),2) # Invalid and truncated outputs remain.
            with self.assertRaises(LatencyCoverageError):result.draw(2500,0,'r-1')
            with self.assertRaisesRegex(ValueError,'empty latency kernel'):fit_kernel([root],contract,minimum_per_bucket=3,synthetic_fixture=True)
            raw.write_text(raw.read_text()+'{}\n')
            with self.assertRaisesRegex(ValueError,'checksum'):fit_kernel([root],contract,minimum_per_bucket=2,synthetic_fixture=True)


if __name__=='__main__':unittest.main()
