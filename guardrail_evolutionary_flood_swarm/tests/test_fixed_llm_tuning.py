import copy,importlib.util,json,subprocess,sys,tempfile,unittest
from pathlib import Path
from gprme.banks import ScenarioBank
from gprme.fixed_llm_tuning import OrdinaryTuningRunner,validate_design,grid,require_allocation,checksum
from gprme.schema import digest,plan,Task,InvalidPlan
from gprme.serving import FixtureBackend,LocalPromptLimit
from gprme.world import World,Body

ROOT=Path(__file__).resolve().parents[1]
class TuningTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'work');self.addCleanup(self.temp.cleanup);self.root=Path(self.temp.name)
        self.config=json.loads((ROOT/'configs/fixed_llm_tuning_v1.json').read_text());self.bank=ScenarioBank(ROOT/self.config['bank_path'])
    def fixture_config(self):
        c=copy.deepcopy(self.config);c['evidence_class']='synthetic_test_fixture';c['world_ids']=c['world_ids'][:1];c['generation_seeds']=c['generation_seeds'][:1];c['candidates']=c['candidates'][:2];c['episode_count']=2;c['maximum_runtime_calls']=192;return c
    def world(self,identifier):
        return World(1,[Body('h0',5.,5.)],[Task('t0',0,.5,5.,5.,1,1.)],horizon=.5,obstacles=(),loss=0.,delay=(.1,.1))
    def runner(self,root=None,config=None,factory=None,**kwargs):
        return OrdinaryTuningRunner(root or self.root/'run',config or self.fixture_config(),self.bank,factory or (lambda g,s:FixtureBackend(lambda c:plan(c['time'],('wait',[])))),source_commit='fixture-source',fixture=True,world_factory=self.world,**kwargs)
    def test_exact_factorial_complete_grid_and_prospective_budget(self):
        rows=validate_design(self.config,self.bank)
        self.assertEqual(len(rows),144);self.assertEqual(len({(r['candidate_id'],r['world_id'],r['generation_seed']) for r in rows}),144)
        self.assertEqual(self.config['maximum_runtime_calls'],13824);self.assertEqual(self.config['candidates'][0]['genome'],self.config['anchor_genome'])
        self.assertEqual({r['generation_seed'] for r in rows},{4100,4101})
        with self.assertRaisesRegex(ValueError,'reserve allocation'):require_allocation(self.config)
        bad=copy.deepcopy(self.config);bad['candidates'][1]['genome']['delegation']='undeclared extra change';bad['candidates'][1]['genome_sha256']=digest(bad['candidates'][1]['genome'])
        with self.assertRaisesRegex(ValueError,'beyond'):validate_design(bad,self.bank)
    def test_validation_and_training_worlds_are_rejected_before_construction(self):
        for identifier in ('validation-2200','train-2300'):
            bad=copy.deepcopy(self.config);bad['world_ids'][0]=identifier
            with self.assertRaisesRegex(ValueError,'non-tuning'):validate_design(bad,self.bank)
    def test_sealed_resume_never_reexecutes_and_artifact_corruption_blocks(self):
        count=[]
        def factory(g,s):count.append(s);return FixtureBackend(lambda c:plan(c['time'],('wait',[])))
        runner=self.runner(factory=factory);result=runner.run();self.assertEqual(len(count),2);self.assertEqual(result['actual_model_requests'],0)
        self.assertEqual(result['evidence_class'],'synthetic_test_fixture');self.assertFalse(result['validation_accessed'])
        again=self.runner(factory=lambda g,s:self.fail('sealed resume must not construct backend'))
        self.assertEqual(again.run(resume_sealed=True),result)
        spec=runner.specification(runner.rows[0]);sealed=runner.store.result(spec);directory=runner.root/'episodes'/spec.key/sealed['attempt'];(directory/'metrics.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'checksum'):again.run(resume_sealed=True)
    def test_crash_after_result_before_seal_requires_explicit_reconciliation(self):
        runner=self.runner();runner.run();spec=runner.specification(runner.rows[0]);marker=runner.store.root/spec.key/'complete.json';marker.unlink()
        with self.assertRaisesRegex(RuntimeError,'unsealed result'):self.runner().run(resume_sealed=True)
        self.assertFalse(marker.exists())
    def test_sealed_cross_join_rejects_inconsistent_outcome_or_costs(self):
        for kind in ('outcome','costs','metrics'):
            runner=self.runner(root=self.root/kind);runner.run();spec=runner.specification(runner.rows[0]);job=runner.store.root/spec.key
            result=json.loads((job/'result.json').read_text())
            if kind=='outcome':result['outcome']='policy_failure';result['policy_failure']={'unrecorded':True}
            elif kind=='costs':result['costs']['input_tokens']=999
            else:result['metrics']['metrics']['completion']=.5
            (job/'result.json').write_text(json.dumps(result))
            marker=json.loads((job/'complete.json').read_text());marker['result_sha256']=checksum(job/'result.json');(job/'complete.json').write_text(json.dumps(marker))
            with self.assertRaisesRegex(ValueError,'classification differs|sealed costs differ|sealed metrics differ'):runner.run(resume_sealed=True)
    def test_partial_grid_cannot_select_or_masquerade_as_generation_replicates(self):
        runner=self.runner();runner.stop_requested=True;result=runner.run()
        self.assertIsNone(result['selection']);self.assertEqual(result['completed_episodes'],0)
        with self.assertRaisesRegex(ValueError,'complete fixed grid'):runner.select([])
        spec=runner.specification(runner.rows[0]);self.assertEqual(spec.policy_seed,0);self.assertEqual(spec.suite,'FIXTURE')
    def test_policy_failure_is_sealed_numeric_outcome_and_not_retried(self):
        def decide(context):raise LocalPromptLimit('retained deterministic fixture policy failure')
        runner=self.runner(factory=lambda g,s:FixtureBackend(decide));result=runner.run()
        self.assertEqual(result['completed_episodes'],2)
        for row in runner.rows:
            sealed=runner.store.result(runner.specification(row));self.assertEqual(sealed['outcome'],'policy_failure');self.assertEqual(sealed['metrics']['metrics']['completion'],0)
    def test_setup_failure_costs_retained_and_nonretryable(self):
        def fail(g,s):raise RuntimeError('fixture setup defect')
        runner=self.runner(factory=fail)
        with self.assertRaisesRegex(RuntimeError,'retained'):runner.run()
        spec=runner.specification(runner.rows[0]);events=runner.store._events(runner.store.root/spec.key)
        self.assertEqual(events[-1]['event'],'execution_failure');self.assertGreater(events[-1]['costs']['cpu_seconds'],0)
        self.assertEqual(events[-1]['costs']['requests'],0)
        with self.assertRaisesRegex(RuntimeError,'inspection'):self.runner().run(resume_sealed=True)
        with self.assertRaises(RuntimeError):runner.store.begin(spec,retry_infrastructure=True)
    def test_infrastructure_failure_remains_distinct_and_runner_has_no_retry(self):
        runner=self.runner(factory=lambda g,s:(_ for _ in ()).throw(OSError('fixture unavailable')))
        with self.assertRaises(RuntimeError):runner.run()
        spec=runner.specification(runner.rows[0]);self.assertEqual(runner.store._events(runner.store.root/spec.key)[-1]['event'],'infrastructure_failure')
        with self.assertRaisesRegex(RuntimeError,'inspection'):self.runner().run(resume_sealed=True)
    def test_wal_without_raw_completion_or_tokens_blocks_success_and_retry(self):
        for variant in ('missing_raw','missing_usage'):
            class BrokenReceipt(FixtureBackend):
                def close(self):
                    for rid in ('synthetic-1','synthetic-2'):
                        self.lifecycle_records.append({'event':'submitted','request_id':rid})
                        self.lifecycle_records.append({'event':'dispatch_intent','request_id':rid})
                    self.raw_records.append({'request_id':'synthetic-1','server_request':True,'prompt_tokens':10,'completion_tokens':2})
                    if variant=='missing_usage':self.raw_records.append({'request_id':'synthetic-2','server_request':True,'completion_tokens':3})
            runner=self.runner(root=self.root/variant,factory=lambda g,s:BrokenReceipt(lambda c:plan(c['time'],('wait',[]))))
            with self.assertRaisesRegex(RuntimeError,'retained'):runner.run()
            spec=runner.specification(runner.rows[0]);job=runner.store.root/spec.key;event=runner.store._events(job)[-1]
            self.assertEqual(event['event'],'infrastructure_failure');self.assertEqual(event['costs']['requests'],2);self.assertEqual(event['costs']['input_tokens'],10)
            self.assertFalse((job/'complete.json').exists());self.assertFalse((job/'result.json').exists())
            settlement=json.loads(next((runner.root/'episodes'/spec.key).glob('*/settlement.json')).read_text())
            self.assertEqual(settlement['unknown_usage_request_ids'],['synthetic-2']);self.assertFalse(settlement['request_evidence_reconciliation']['complete'])
            with self.assertRaisesRegex(RuntimeError,'inspection'):runner.run(resume_sealed=True)
            with self.assertRaisesRegex(RuntimeError,'explicit'):runner.store.begin(spec)

    def test_source_bundle_identity_blocks_resume(self):
        runner=self.runner(source_bundle_sha256='a'*64);runner.run()
        with self.assertRaisesRegex(ValueError,'configuration changed'):self.runner(source_bundle_sha256='b'*64).run(resume_sealed=True)
    def test_live_lane_rejects_fixture_backend_before_any_dispatch(self):
        c=copy.deepcopy(self.config);c['request_reserve_allocation']={'id':'test','source':'existing_request_reserve','requests':13824};c['gpu_admission_budget_seconds']=30000
        runner=OrdinaryTuningRunner(self.root/'production-validation',c,self.bank,lambda g,s:None,source_commit='test',source_bundle_sha256='a'*64,gpu_uuid='GPU-fixture')
        with self.assertRaisesRegex(ValueError,'actual VLLMBackend'):runner._validate_backend(FixtureBackend(lambda c:plan(c['time'],('wait',[]))),c['candidates'][0],4100)
    def test_captured_launcher_checks_source_and_stops_before_gpu_without_allocation(self):
        path=ROOT/'scripts/run_fixed_llm_tuning.py';spec=importlib.util.spec_from_file_location('tuning_script',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        out=self.root/'bundle';module.prepare(ROOT/'configs/fixed_llm_tuning_v1.json',out,ROOT/'data/manifests/local_installation.json')
        result=subprocess.run([sys.executable,str(out/'run_fixed_llm_tuning.py'),'--stage','run','--bundle',str(out),'--execute'],cwd=ROOT,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('reserve allocation',result.stderr);self.assertFalse((out/'run').exists())
        (out/'source/gprme/jobs.py').write_text('#changed')
        result=subprocess.run([sys.executable,str(out/'run_fixed_llm_tuning.py'),'--stage','run','--bundle',str(out),'--execute'],cwd=ROOT,capture_output=True,text=True)
        self.assertNotEqual(result.returncode,0);self.assertIn('checksum mismatch',result.stderr)
if __name__=='__main__':unittest.main()
