"""Independent reconstruction units; synthetic records cannot qualify a pilot."""
import copy
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'analysis'))
import audit_descriptor_pilot as audit
from gprme.ledger import Ledger

class DescriptorAuditTests(unittest.TestCase):
    def fixture(self,root):
        ledger=Ledger(16,journal=root/'ledger.jsonl')
        for i in range(8):
            op=f'initial:a{i}';ledger.reserve(op,f'h{i}',f'a{i}');ledger.launch(op);ledger.acknowledge(op)
        events=[{'time':0,'kind':'initialize','agents':8,'credits':16}]
        ledger.reserve('birth:child','h0','child',parent_id='a0')
        events.append({'time':1.,'kind':'child_reserved','operation':'birth:child','agent':'child','host':'h0'})
        ledger.launch('birth:child');ledger.acknowledge('birth:child')
        events.append({'time':1.1,'kind':'child_started','operation':'birth:child','agent':'child','host':'h0'})
        ledger.terminate('initial:a0',acknowledged=True)
        events.append({'time':2.,'kind':'agent_retired','agent':'a0'})
        return ledger,events
    def test_dynamic_credits_and_liveness_differ_after_host_failure(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);ledger,events=self.fixture(root)
            ledger.quarantine('birth:child');events.append({'time':3.,'kind':'host_failed','host':'h0'});ledger.close()
            result=audit.activity(events,root/'ledger.jsonl',5.)
            self.assertAlmostEqual(result['charged_credit_seconds'],41.)
            self.assertAlmostEqual(result['live_agent_seconds'],38.8)
            self.assertEqual((result['charged_at_end'],result['alive_at_end']),(8,7))
            with self.assertRaisesRegex(AssertionError,'unreserved or duplicate child'):
                audit.activity([e for e in events if e['kind']!='child_reserved'],root/'ledger.jsonl',5.)
    def test_snapshot_prefix_is_not_metered_again(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);ledger,events=self.fixture(root);state=ledger.export_state()
            parent={'ledger':state,'engine':{'now':2.,'charged_integral':17.,'live_seconds':16.9,'role_changes':0},
                'agents':{f'a{i}':{'state':{'host':f'h{i}','alive':i!=0}} for i in range(8)}}
            parent['agents']['child']={'state':{'host':'h0','alive':True}}
            branch=Ledger.branch_from(state,root/'branch.jsonl',parent_snapshot_sha256='fixture')
            offset=len(events);branch.quarantine('birth:child');events.append({'time':3.,'kind':'host_failed','host':'h0'})
            branch.close();ledger.close()
            result=audit.activity(events,root/'branch.jsonl',5.,parent=parent,event_offset=offset)
            self.assertAlmostEqual(result['charged_credit_seconds'],41.)
            self.assertAlmostEqual(result['live_agent_seconds'],38.8)
            self.assertEqual(result['timed_occupancy_changes'],0)
    def test_unclosed_run_is_rejected_before_reading_any_outcome(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            with patch.object(audit,'read',side_effect=AssertionError('outcome read')) as reader:
                with self.assertRaisesRegex(AssertionError,'not fully closed'):
                    audit.audit(Path(folder),Path(folder)/'declaration.json')
                reader.assert_not_called()
    def test_noncollapsed_type7_edges_and_constant_axis_failure(self):
        observations=[{'descriptors':{'rho':i/18,'recovery':i/18,'switch':i/18}} for i in range(19)]
        result=audit.reconstruct_edges(observations)
        self.assertEqual(result['status'],'measured_empirical_edges_frozen')
        for i,v in enumerate(result['edges']['rho'],1):self.assertAlmostEqual(v,i/6)
        for row in observations:row['descriptors']['switch']=0
        failed=audit.reconstruct_edges(observations)
        self.assertEqual(failed['collapsed_axes'],['switch']);self.assertIsNone(failed['edges'])
        self.assertFalse(failed['automatic_expansion_or_invented_edges'])
    def test_duplicate_proposal_values_are_not_deduplicated(self):
        values=[0]*10+[i/8 for i in range(1,9)]+[1]
        records=[{'descriptors':dict.fromkeys(('rho','recovery','switch'),v)} for v in values]
        self.assertEqual(len(records),19)
        result=audit.reconstruct_edges(records)
        self.assertEqual(result['status'],'descriptor_edges_collapsed')
        self.assertEqual(result['observed_marginal_quantiles']['rho'][0],0)


class FrozenAuditImportTests(unittest.TestCase):
    def test_same_initializer_different_module_inventory_never_reuses_old_code(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);packages=[]
            for index in (1,2):
                p=root/str(index);p.mkdir();(p/'__init__.py').write_text('')
                for part in ('world','snapshot','schema','prompting','mechanisms'):
                    (p/(part+'.py')).write_text('VALUE='+str(index)+'\n')
                packages.append(p)
            left=audit.frozen_modules(packages[0]);right=audit.frozen_modules(packages[1])
            self.assertEqual(left['world'].VALUE,1);self.assertEqual(right['world'].VALUE,2)
            self.assertNotEqual(left['world'].__name__,right['world'].__name__)

    def test_frozen_mechanism_state_roundtrip_uses_its_own_registered_types(self):
        frozen=audit.frozen_modules(ROOT/'src/gprme')
        state=frozen['mechanisms'].MechanismState(
            spec=frozen['mechanisms'].MechanismSpec(arm='full',seed=91),
            counters={'explicit_unit_fixture':3})
        decoded=frozen['snapshot'].decode(frozen['snapshot'].encode(state))
        self.assertIs(type(decoded),frozen['mechanisms'].MechanismState)
        self.assertIs(type(decoded.spec),frozen['mechanisms'].MechanismSpec)
        self.assertEqual(decoded.spec.seed,91)
        self.assertEqual(decoded.counters,{'explicit_unit_fixture':3})
        with self.assertRaisesRegex(ValueError,'unregistered snapshot type'):
            frozen['snapshot'].decode({'$type':'not_a_trusted_plugin','state':{}})


class TransportAuditTests(unittest.TestCase):
    def run_transport_fixture(self,root,prompt_tokens):
        import io,json,time
        from concurrent.futures import ThreadPoolExecutor
        from types import SimpleNamespace
        from gprme import serving,schema,prompting
        from gprme.evidence import DurableRecords
        from gprme.inference_journal import CompletionJournal,JournaledBackend
        from test_serving_records import actor_context
        from test_private_plan_v4 import proposal
        class Tokenizer:
            def apply_chat_template(self,*args,**kwargs):return [1]*prompt_tokens
        b=serving.VLLMBackend.__new__(serving.VLLMBackend)
        b.tokenizer=Tokenizer();b.genome=schema.DEFAULT_GENOME;b.model='SYNTHETIC'
        b.model_revision='fixture-rev';b.tokenizer_revision='fixture-tok'
        b.endpoint='http://127.0.0.1:8000';b.seed=123;b.pool=ThreadPoolExecutor(max_workers=1)
        b.raw_records=DurableRecords(root/'model_raw.jsonl');b.lifecycle_records=DurableRecords(root/'model_lifecycle.jsonl')
        j=CompletionJournal(root/'inference_journal.jsonl');wrapped=JournaledBackend(b,j,'healthy')
        wrapped.attach_engine(SimpleNamespace(wall_start=time.monotonic()))
        envelope={'choices':[{'message':{'content':json.dumps(proposal())},'finish_reason':'stop'}],
                  'usage':{'prompt_tokens':prompt_tokens,'completion_tokens':31}}
        try:
            with patch('gprme.serving.urlopen',return_value=io.BytesIO(json.dumps(envelope).encode())) as http:
                future=wrapped.submit(actor_context(),'r-1')
                if prompt_tokens>3904:
                    with self.assertRaises(serving.LocalPromptLimit):future.result()
                    http.assert_not_called()
                else:future.result();self.assertEqual(http.call_count,1)
                future.record_collection(200,2000,.1,'terminal_drain',True)
                wrapped.close()
        finally:
            b.close();b.raw_records.close();b.lifecycle_records.close();j.close()
        dispatch,seals,_=audit.journal(root)
        transport={'model':b.model,'model_revision':b.model_revision,'tokenizer_revision':b.tokenizer_revision,'endpoint':b.endpoint}
        return (dispatch,seals,schema.DEFAULT_GENOME,{'generation_seed':123},transport,
                {'schema':schema,'prompting':prompting},b.tokenizer)
    def test_actual_transport_and_journal_reconstruction_detects_changed_http_intent(self):
        import json
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);args=self.run_transport_fixture(root,100)
            raw,_,usage,invalid=audit.model_records(root,'healthy',*args)
            self.assertEqual(usage,{'requests':1,'input_tokens':100,'output_tokens':31});self.assertFalse(invalid)
            path=root/'model_lifecycle.jsonl';records=[json.loads(line) for line in path.read_text().splitlines()]
            next(r for r in records if r['event']=='dispatch_intent')['request_body']+=' '
            path.write_text(''.join(json.dumps(row)+'\n' for row in records))
            with self.assertRaisesRegex(AssertionError,'durable HTTP intent'):
                audit.model_records(root,'healthy',*args)
    def test_local_policy_rejection_is_owned_but_has_zero_physical_requests(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);args=self.run_transport_fixture(root,4000)
            raw,_,usage,invalid=audit.model_records(root,'healthy',*args)
            self.assertEqual(len(raw),1);self.assertEqual(usage,{'requests':0,'input_tokens':0,'output_tokens':0})
            self.assertEqual(invalid,{'local_prompt_limit':1})


class ReviewEdgeCaseTests(unittest.TestCase):
    def test_same_host_agents_same_tick_same_payload_queue_is_joined_fifo(self):
        from types import SimpleNamespace
        from gprme.network import Network
        from gprme.schema import DEFAULT_GENOME
        world=SimpleNamespace(gateways={'g0':(0,0)})
        network=Network(world);observation={'id':'o0','sensor':'s0','host':'h0','acquired':0.,'x':0.,'y':0.,'value':.5,'modality':'level','quality':'nominal'}
        events=[dict(observation,time=0.,kind='observation',agent='a0'),
            {'time':.5,'kind':'child_started','agent':'child','host':'h0'}]
        priority=DEFAULT_GENOME['message_priorities'].index('fresh_evidence')+1
        for actor in ('a0','child'):
            mid=network.send('h0','g0',{'kind':'evidence','observations':[observation]},1.,10.,priority=priority)
            events.append({'time':1.,'kind':'primitive_executed','agent':actor,'op':'transmit','args':['g0','o0']})
        for mid in ('m1','m2'):network.events.append({'time':2.,'kind':'message_delivered','message':mid,'sender':'h0','receiver':'g0'})
        tasks=[{'id':'two-sensors','release':0,'deadline':10,'gateway':'g0','max_age':15,'modality':'level','x':0,'y':0,'sources':2,'weight':1}]
        completed,proof=audit.recompute_service(events,network.events,world,tasks,DEFAULT_GENOME)
        self.assertEqual(completed,{}) # Two software actors do not make two sensors.
        self.assertEqual(proof['joined_evidence_transmissions'],2)
        self.assertEqual(proof['trusted_acquisitions'],1)
    def test_active_worker_intervals_not_submission_queue_define_concurrency(self):
        # A completion at the next dispatch boundary frees its slot first.
        self.assertEqual(audit.concurrency_peak([(0,1),(1,1),(2,-1),(2,1),(3,-1),(4,-1)]),2)
        with self.assertRaisesRegex(AssertionError,'concurrency'):
            audit.concurrency_peak([(0,1),(1,1),(2,1),(3,-1),(4,-1),(5,-1)])
    def test_telemetry_counter_power_and_unavailable_methods_are_distinct(self):
        import json
        from gprme.telemetry import summarize_samples
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder)
            values=[{'wall_seconds':1+i,'gpu_uuid':'GPU-SYNTHETIC','gpu_name':'fixture','origin':'fixture',
                'memory_used_bytes':1000+i*100,'memory_total_bytes':2000,'power_mw':20000,
                'total_energy_mj':100000+i*20000,'measurement_errors':{}} for i in range(2)]
            def check():
                (root/'telemetry.jsonl').write_text(''.join(json.dumps(v)+'\n' for v in values))
                summary=summarize_samples(values,0,3)
                return summary,audit.audit_telemetry(root,summary)
            summary,result=check();self.assertEqual(result['energy_method'],'nvml_counter_delta');self.assertEqual(result['gpu_energy_joules'],20.)
            summary['peak_vram_bytes']+=1
            with self.assertRaisesRegex(AssertionError,'sampled peak'):audit.audit_telemetry(root,summary)
            for v in values:v['total_energy_mj']=None
            _,result=check();self.assertEqual(result['energy_method'],'trapezoidal_power_estimate')
            values[0]['power_mw']=None
            _,result=check();self.assertEqual(result['energy_method'],'unavailable');self.assertIsNone(result['gpu_energy_joules'])

if __name__=='__main__':unittest.main()
