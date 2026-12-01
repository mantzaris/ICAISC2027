import unittest
from gprme.deterministic_replacement import DeterministicReplacementBackend
from gprme.timing import EmpiricalLatencyKernel
from gprme.schema import DEFAULT_GENOME,canonical,compile_plan_v4_for_context,InvalidPlan
from gprme.engine import Engine
from gprme.serving import FixtureBackend
from gprme.world import World,Body
from gprme.schema import Task,plan

class Counter:
    contract_id='explicit-test-counter'
    def __call__(self,context):return 100

def output_counter(raw):return 40

def fixture_kernel():
    return EmpiricalLatencyKernel(canonical({'schema':'empirical_runtime_service_v1','servers':2,'evidence_class':'synthetic_test_fixture','serving_contract':{'fixture':'declared'},'buckets':[{'id':'all','lower':0,'upper':3905,'service_seconds':[.3]}]}))

class ReplacementTests(unittest.TestCase):
    def backend(self,mode='deterministic_matched_latency',**kwargs):
        kernel=fixture_kernel() if mode=='deterministic_matched_latency' else None
        return DeterministicReplacementBackend(DEFAULT_GENOME,mode=mode,context_token_counter=Counter(),output_token_counter=kwargs.get('output_token_counter',output_counter),output_counter_contract_id=kwargs.get('output_counter_contract_id','explicit-test-output-counter-40'),tokenizer_revision='declared-fixture',kernel=kernel,expected_kernel_sha256=kernel.sha256 if kernel else None,serving_contract={'fixture':'declared'} if kernel else None,diagnostic_fixture=True,seed=7)
    def engine(self,backend):
        world=World(10,[Body('h0',5.,5.)],[Task('t0',0,80,5.,5.,1,1.)],horizon=3,obstacles=())
        engine=Engine(world,backend,genome=DEFAULT_GENOME,context_token_counter=backend.context_token_counter,timing_mode=backend.timing_mode,mechanism={'arm':backend.timing_mode,'seed':7})
        self.addCleanup(engine.close);return engine
    def test_same_production_output_with_actual_and_matched_timing(self):
        actual=self.backend('deterministic_actual_latency');matched=self.backend();e=self.engine(actual);context=e.actor_context(e.agents['a0'])
        first=actual.submit(context,'x').result();second=matched.submit(context,'x').result()
        self.assertEqual(first.raw,second.raw);compile_plan_v4_for_context(first.raw,context,DEFAULT_GENOME)
        self.assertFalse(first.generated);self.assertFalse(actual.generative);self.assertFalse(matched.generative)
        self.assertEqual(first.prompt_tokens+first.completion_tokens,0);self.assertGreater(first.latency_seconds,0)
        self.assertGreater(actual.accounting()['composition_cpu_seconds'],0);self.assertIsNone(actual.accounting()['electrical_energy_joules'])
    def test_due_time_survives_snapshot_without_new_cpu_composition(self):
        backend=self.backend();e=self.engine(backend);e.advance_until(.1)
        self.assertEqual(len(backend.raw_records),1);self.assertAlmostEqual(e.agents['a0'].pending.available_sim_time,.4)
        restored_backend=self.backend();restored=Engine.restore(e.snapshot(),restored_backend,expected_mechanism={'arm':'deterministic_matched_latency','seed':7},context_token_counter=restored_backend.context_token_counter);self.addCleanup(restored.close)
        self.assertAlmostEqual(restored.agents['a0'].pending.available_sim_time,.4);self.assertEqual(restored_backend.accounting()['physical_compositions_owned'],0)
        restored.advance_until(.3);self.assertFalse(any(r['kind']=='plan_admitted' for r in restored.events))
        restored.advance_until(.4);self.assertTrue(any(r['kind']=='plan_admitted' for r in restored.events))
        self.assertEqual(restored.metrics()['model_requests'],0);self.assertEqual(restored.inference_energy,0)
    def test_journaled_replacement_preserves_due_and_shared_request_caps(self):
        from gprme.inference_journal import JournaledBackend,CompletionJournal
        journal=CompletionJournal();self.addCleanup(journal.close)
        raw=self.backend();wrapped=JournaledBackend(raw,journal,'parent')
        e=self.engine(wrapped);e.world.horizon=40.;e.advance_until(.1)
        self.assertAlmostEqual(e.agents['a0'].pending.logical_available_sim_time,.4)
        self.assertTrue(wrapped.enforces_request_budget)
        branchraw=self.backend();branchwrapped=JournaledBackend(branchraw,journal,'branch')
        branch=Engine.restore(e.snapshot(),branchwrapped,context_token_counter=branchraw.context_token_counter);self.addCleanup(branch.close)
        branch.run()
        self.assertEqual(branch.requests,12);self.assertEqual(branch.host_requests['h0'],12)
        self.assertEqual(branch.metrics()['model_requests'],0)
        self.assertEqual(branch.metrics()['deterministic_composition_accounting']['physical_compositions_owned'],11)
        self.assertTrue(any(r['kind']=='trigger_suppressed' and r['reason']=='request_budget_exhausted' for r in branch.events))
    def test_invalid_output_cap_preserves_real_local_work_without_model_charge(self):
        backend=self.backend('deterministic_actual_latency',output_token_counter=lambda raw:193,output_counter_contract_id='explicit-test-output-counter-193');e=self.engine(backend);context=e.actor_context(e.agents['a0'])
        future=backend.submit(context,'bad')
        with self.assertRaisesRegex(InvalidPlan,'cap'):future.result()
        record=backend.raw_records[-1];self.assertEqual(record['local_interface_output_tokens'],193);self.assertIn('raw',record);self.assertEqual(record['status'],'failed')
        self.assertEqual(backend.accounting()['model_tokens'],0);self.assertGreater(record['composition_wall_seconds'],0)
    def test_no_generative_spoofing_or_unpinned_kernel(self):
        world=World(10,[Body('h0',5.,5.)],[Task('t0',0,80,5.,5.,1,1.)])
        with self.assertRaisesRegex(ValueError,'capability'):Engine(world,FixtureBackend(lambda c:plan(c['time'],('wait',[]))),timing_mode='deterministic_matched_latency')
        with self.assertRaisesRegex(ValueError,'kernel'):DeterministicReplacementBackend(DEFAULT_GENOME,mode='deterministic_matched_latency',context_token_counter=Counter(),output_token_counter=output_counter,output_counter_contract_id='explicit-test-output-counter-40',tokenizer_revision='test',kernel=fixture_kernel(),expected_kernel_sha256='wrong',serving_contract={'fixture':'declared'},diagnostic_fixture=True)
    def test_restore_rejects_different_output_counter_before_mutating_backend(self):
        source=self.engine(self.backend());source.advance_until(.1);snapshot=source.snapshot()
        changed=self.backend(output_token_counter=lambda raw:193,output_counter_contract_id='explicit-test-output-counter-193')
        with self.assertRaisesRegex(ValueError,'backend configuration mismatch'):
            Engine.restore(snapshot,changed,context_token_counter=changed.context_token_counter)
        self.assertEqual(changed.submitted,set());self.assertEqual(changed.inherited_history,[])
        with self.assertRaisesRegex(ValueError,'pinned exact'):
            self.backend(output_counter_contract_id='')
    def test_synthetic_fixture_is_labeled_in_engine_metrics(self):
        e=self.engine(self.backend())
        self.assertEqual(e.metrics()['evidence_class'],'synthetic_timing_test_fixture')
        event=next(r for r in e.events if r['kind']=='virtual_clock_initialized')
        self.assertIn('no model calls',event['scope']);self.assertIn('non-generative diagnostic',event['validation'])
        self.assertIn('empirical virtual latency',e.metrics()['timing_scope'])
        actual=self.engine(self.backend('deterministic_actual_latency'))
        self.assertIn('measured local CPU',actual.metrics()['timing_scope'])
    def test_matched_draw_depends_only_on_known_input_and_registered_seed(self):
        a,b=self.backend(),self.backend();e=self.engine(a);context=e.actor_context(e.agents['a0'])
        first=a.submit(context,'r1');context2=dict(context);context2['extra_untrusted_detail']='different output irrelevant'
        second=b.submit(context2,'r1')
        self.assertEqual(first.available_sim_time,second.available_sim_time);self.assertEqual(a.raw_records[0]['timing'],b.raw_records[0]['timing'])
        with self.assertRaisesRegex(ValueError,'reissued'):a.submit(context,'r1')
if __name__=='__main__':unittest.main()
