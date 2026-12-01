"""Offline crash/cost/gate fixtures; none qualify actual experiments or edges."""
import copy,io,json,random,tempfile,unittest
from dataclasses import asdict
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from gprme.orchestration import (NeedsInspection,SearchCoordinator,SealedPanelRunner,validate_readiness,reference,once,evaluation_costs,sealed_evaluation,freeze_edges,derive_empirical_edges,canonical_hash)
from gprme.jobs import JobSpec,JobStore
from gprme.mutation import ModelMutation
from gprme.mutation_emitter import REVISION,target_for
from gprme.mutation_policy import TrainingFeedbackStore,digest
from gprme.schema import DEFAULT_GENOME,compile_runtime_genome
from gprme.search import Search
from test_mutation_policy import SmallTokenizer
from test_mutation_emitter import delta_for
from test_search import PANEL,EDGES,evaluation

class FixtureMeter:
    def start(self):pass
    def stop(self):pass
    def summary(self):return {'allocated_gpu_seconds':3.,'evidence_class':'synthetic_test_fixture'}

class OrchestrationTests(unittest.TestCase):
    def test_readiness_requires_receipts_not_fit_presence_or_mutable_flags(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);proof=root/'proof.json';once(proof,{'passed':True})
            identity={'status':'prospectively_declared','budget_semantics':'pre_candidate_admission_cap_one_candidate_overrun','operator_revision':REVISION,'runtime_contract_revision':'private_plan_v4','timing_mode':'calibrated','method':'FULL','bank_sha256':'bank','bank':{'sha256':'bank'},'gpu_budget_seconds':100,'candidate_reservation_seconds':20,'minimum_free_bytes':1}
            scope={'scope':'fixed synthetic test scope','screen_passed':False,'kernel_sha256':'kernel'};validation=root/'validation.json';once(validation,scope);plan=root/'plan.json';once(plan,{'status':'prospectively_declared','methods':['FULL'],'bank_sha256':'bank'})
            identity['scoped_timing']={'scope':scope['scope'],'kernel_sha256':'kernel','validation':reference(validation),'selected_method_wall_clock_plan':reference(plan)}
            ready={k:identity[k] for k in ('operator_revision','runtime_contract_revision','timing_mode','bank_sha256')};ready.update(source_sha256={'fixture.py':'sha'},checks={key:{'receipt':reference(proof),'requirements':[{'path':['passed'],'equals':True}]} for key in ('runtime','timing','resources')})
            receipt=root/'ready.json';once(receipt,ready);identity['readiness']=reference(receipt)
            with self.assertRaisesRegex(NeedsInspection,'kernel alone'):validate_readiness(identity,{'fixture.py':'sha'})
            scope['screen_passed']=True;validation.write_text(json.dumps(scope));identity['scoped_timing']['validation']=reference(validation)
            validate_readiness(identity,{'fixture.py':'sha'})
            proof.write_text('{"passed":false}')
            with self.assertRaisesRegex(NeedsInspection,'changed/missing'):validate_readiness(identity,{'fixture.py':'sha'})
    def evaluator(self,root):
        spec=JobSpec('FULL','TRAIN','candidate-0',0,7,7,'cpu_reference_v1','non_generative_fixture',digest(DEFAULT_GENOME),'fixture','fixture','fixture','fixture')
        return SimpleNamespace(root=root,store=JobStore(root/'jobs'),specification=lambda g,i:spec),spec
    def seal(self,ev,spec,policy=False):
        attempt=ev.store.begin(spec);candidate=ev.root/f'candidate-0-{spec.key[:12]}';candidate.mkdir();result=evaluation();metrics={'episodes':[asdict(v) for v in result.episodes],'probes':[asdict(v) for v in result.probes],'artifacts':{}}
        once(candidate/'candidate.json',{'genome':DEFAULT_GENOME,'job':asdict(spec),'attempt':attempt});once(candidate/'evaluation.json',metrics)
        costs={'gpu_seconds':8.,'requests':1,'input_tokens':10,'output_tokens':4};ev.store.finish(spec,attempt,metrics,costs,policy_failure={'fixture':'policy rejection'} if policy else None)
        return candidate,ev.store.root/spec.key,attempt
    def test_sealed_policy_outcome_reused_without_factory_and_cost_charged_once(self):
        with tempfile.TemporaryDirectory() as folder:
            ev,spec=self.evaluator(Path(folder));candidate,job,attempt=self.seal(ev,spec,True)
            measured,terminal=sealed_evaluation(job,candidate,spec);self.assertEqual(terminal['outcome'],'policy_failure')
            self.assertEqual(SealedPanelRunner(ev)(0,DEFAULT_GENOME,PANEL),measured)
            costs=evaluation_costs(ev,0,DEFAULT_GENOME);self.assertEqual(costs['observed_costs']['gpu_seconds'],8);self.assertFalse(costs['unknown'])
            once(candidate/'failure.json',{'attempt':attempt,'costs':{'gpu_seconds':9,'requests':1,'input_tokens':10,'output_tokens':4}})
            with self.assertRaisesRegex(NeedsInspection,'conflicting failure'):evaluation_costs(ev,0,DEFAULT_GENOME)
    def test_unsealed_panel_is_not_automatically_retried_even_with_result_file(self):
        with tempfile.TemporaryDirectory() as folder:
            ev,spec=self.evaluator(Path(folder));candidate,job,_=self.seal(ev,spec)
            (job/'complete.json').unlink()
            with self.assertRaisesRegex(NeedsInspection,'unsealed'):SealedPanelRunner(ev)(0,DEFAULT_GENOME,PANEL)
            self.assertFalse((job/'complete.json').exists())
    def coordinator_fixture(self,root):
        # Construct only the transaction unit under test, deliberately bypassing
        # production launch readiness. No fixture result can qualify a study.
        c=SearchCoordinator.__new__(SearchCoordinator);c.root=root;root.mkdir(exist_ok=True);c.identity={'operator_revision':REVISION,'policy_seed':7,'method':'FULL','source_commit':'fixture','proposal_limit':1,'seed_genome_sha256':digest(DEFAULT_GENOME),'gpu_budget_seconds':100,'candidate_reservation_seconds':20,'minimum_free_bytes':1};c.edges={k:list(v) for k,v in EDGES.items()}
        cfg={'panel':PANEL};evaluator=SimpleNamespace(config=cfg,root=root/'evaluation');c.panels=SimpleNamespace(evaluator=evaluator)
        c.identity.update(timing_mode='measured_wall_clock',panel_configuration_sha256=canonical_hash(cfg),execution_contract=None);evaluator.timing_mode='measured_wall_clock';evaluator.method='FULL';evaluator.source_commit='fixture';evaluator.policy_seed=7
        c.compiler=compile_runtime_genome;c.meter_factory=lambda path:FixtureMeter()
        feedback=TrainingFeedbackStore('private_plan_v4',allow_missing_seed=True,initial_seed_hashes=(digest(DEFAULT_GENOME),))
        def factory(path,store):return ModelMutation('http://127.0.0.1:8000','fixture','fixture',SmallTokenizer(),'fixture',lambda r:{'gpu_seconds':2.,'allocation_basis':'synthetic fixture'},run_id='crash-test',journal_dir=path,seed=47000,operator_revision=REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4',emitter_seed=57001)
        c.mutation_factory=factory;temporary=factory(root/'contract-only-journal',feedback);c.operator_contract=temporary.snapshot_contract();temporary.close()
        return c,feedback
    def response(self):
        raw=json.dumps(delta_for(target_for(0,57001),DEFAULT_GENOME,True))
        return io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':raw}}],'usage':{'prompt_tokens':300,'completion_tokens':20}}).encode())
    def test_sealed_wal_recovery_issues_no_second_http_and_charges_stage_once(self):
        with tempfile.TemporaryDirectory() as folder:
            c,feedback=self.coordinator_fixture(Path(folder));search=Search('FULL',PANEL,EDGES,7,mutation_revision=REVISION)
            original=c._seal_proposal
            with patch('gprme.mutation.urlopen',return_value=self.response()) as transport,patch.object(c,'_seal_proposal',side_effect=RuntimeError('crash after terminal+meter')):
                with self.assertRaisesRegex(RuntimeError,'crash'):c.run(search,feedback,proposal_limit=1,seed_genome=DEFAULT_GENOME)
                self.assertEqual(transport.call_count,1)
            with patch('gprme.mutation.urlopen') as transport:
                restored,_=c.run(search,feedback,proposal_limit=1,seed_genome=DEFAULT_GENOME,explicit_resume=True)
                self.assertFalse(transport.called)
            self.assertEqual(restored.history[0]['status'],'identity_proposal');self.assertEqual(restored.total_gpu_seconds,3)
            cost=c.physical_costs();self.assertEqual(cost['observed_costs'],{'gpu_seconds':3.,'requests':1,'input_tokens':300,'output_tokens':20});self.assertFalse(cost['unknown'])
    def test_unknown_http_work_blocks_resume_instead_of_free_retry(self):
        with tempfile.TemporaryDirectory() as folder:
            c,feedback=self.coordinator_fixture(Path(folder));search=Search('FULL',PANEL,EDGES,7,mutation_revision=REVISION)
            with patch('gprme.mutation.urlopen',side_effect=TimeoutError('synthetic unknown server work')):
                with self.assertRaises(TimeoutError):c.run(search,feedback,proposal_limit=1,seed_genome=DEFAULT_GENOME)
            with patch('gprme.mutation.urlopen') as transport:
                with self.assertRaisesRegex(NeedsInspection,'unknown physical'):c.run(search,feedback,proposal_limit=1,seed_genome=DEFAULT_GENOME,explicit_resume=True)
                self.assertFalse(transport.called)
            self.assertEqual(c.physical_costs()['observed_costs']['requests'],1)
    def test_collapsed_empirical_axes_never_get_invented_edges(self):
        records=[{'genome_sha256':'same','descriptors':{'rho':.5,'recovery':0.,'switch':0.}} for _ in range(16)]
        with self.assertRaisesRegex(ValueError,'collapsed'):derive_empirical_edges(records)

class EdgeEvidenceTests(unittest.TestCase):
    def test_synthetic_timing_results_cannot_become_edges_with_a_live_label(self):
        from gprme.orchestration import require_live_evaluation
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);once(root/'healthy/metrics.json',{'ordinary_metrics':{'status':'completed','evidence_class':'synthetic_timing_test_fixture'}})
            with self.assertRaisesRegex(NeedsInspection,'synthetic/non-generative'):require_live_evaluation(root)
    def test_live_zero_request_policy_failure_is_retained(self):
        from gprme.orchestration import require_live_evaluation
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            paths=[root/role/'metrics.json' for role in ('healthy','partition','fault','mixed')]+[root/role/f'probe-{cut}'/'metrics.json' for role in ('partition','mixed') for cut in (0,1)]
            for path in paths:once(path,{'ordinary_metrics':{'status':'policy_failed','evidence_class':'live_development','model_requests':0}})
            self.assertTrue(require_live_evaluation(root))

class PartialCostTests(unittest.TestCase):
    evaluator=OrchestrationTests.evaluator
    def test_partial_settled_stages_are_observed_cost_not_erased_by_missing_candidate_seal(self):
        with tempfile.TemporaryDirectory() as folder:
            ev,spec=self.evaluator(Path(folder));attempt=ev.store.begin(spec);candidate=ev.root/f'candidate-0-{spec.key[:12]}'
            once(candidate/'candidate.json',{'attempt':attempt})
            once(candidate/'healthy/settlement.json',{'costs':{'gpu_seconds':2.,'requests':1,'input_tokens':10,'output_tokens':4},'unknown_usage_request_ids':[]})
            cost=evaluation_costs(ev,0,DEFAULT_GENOME)
            self.assertEqual(cost['observed_costs']['gpu_seconds'],2);self.assertEqual(cost['observed_costs']['requests'],1);self.assertTrue(cost['unknown'])
            with self.assertRaisesRegex(NeedsInspection,'unsealed'):SealedPanelRunner(ev)(0,DEFAULT_GENOME,PANEL)

if __name__=='__main__':unittest.main()
