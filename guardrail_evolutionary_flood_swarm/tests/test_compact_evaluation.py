import copy,importlib.util,json,tempfile,unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
from gprme.compact_evaluation import evaluation_rows,select_policies,CompactWorker,ARM,runtime_seed,freeze_matrix,CompactCoordinator
from gprme.compact_scope import protocol
from gprme.aggregate import reference
from gprme.schema import DEFAULT_GENOME,digest,Task,plan
from gprme.world import World,Body
from gprme.serving import FixtureBackend
from gprme.jobs import JobSpec
ROOT=Path(__file__).resolve().parents[1]

def policies():
    result={}
    for method,seeds in [('FULL',[3100,3101]),('ORDINARY_QD',[3100,3101]),('SCALAR_EVOLUTION',[3100,3101]),('FIXED_LLM',[0]),('CLASSICAL',[0]),('MAPPO',[3100,3101])]:
        for seed in seeds:result[method+':'+str(seed)]={'method':method,'policy_seed':seed,'genome':copy.deepcopy(DEFAULT_GENOME),'genome_sha256':digest(DEFAULT_GENOME)}
    return result

def configuration():
    s=importlib.util.spec_from_file_location('compact_eval_preparer_test',ROOT/'scripts/prepare_compact_evaluation.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)
    scope_ref=reference(ROOT/'configs/compact_study_v1.json');scope=protocol(scope_ref)
    with patch('gprme.replay.load_replay',side_effect=AssertionError('preparation must not open heldout streams')):worlds=m.world_registry(scope)
    return {'compact_protocol':scope_ref,'world_registry':worlds,'native_engines':scope['native']['engines'],'source_commit':'unit_test_source',
        'worker_contract':{'execution':{'model_revision':'model','tokenizer_revision':'tokenizer'}},'usgs_manifest':worlds['usgs_manifest'],
        'transfer_availability':reference(ROOT/'configs/compact_transfer_availability_v1.json')}

class CompactEvaluationTests(unittest.TestCase):
    def test_complete_counts_and_paired_streams_are_fixed(self):
        cfg=configuration();rows=evaluation_rows(cfg,policies())
        self.assertEqual(len(rows),148)
        self.assertEqual(sum(r['phase']=='transfer' and not cfg['world_registry']['worlds'][r['world_id']]['data_available'] for r in rows),3)
        keys=[digest(r['job']) for r in rows];self.assertEqual(len(keys),len(set(keys)))
        test=next(r['world_id'] for r in rows if r['phase']=='test')
        paired=[r for r in rows if r['world_id']==test and r['job']['method'] in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION') and r['job']['policy_seed']==3100]
        self.assertEqual(len({r['job']['generation_seed'] for r in paired}),1)
        seed0=paired[0]['job']['generation_seed'];seed1=next(r['job']['generation_seed'] for r in rows if r['world_id']==test and r['job']['method']=='FULL' and r['job']['policy_seed']==3101)
        self.assertGreater(abs(seed0-seed1),1024)
        mech=[r for r in rows if r['phase']=='mechanism'];self.assertEqual({r['job']['policy_seed'] for r in mech},{3100});self.assertEqual({r['condition'] for r in mech},set(ARM))
    def test_exact_selection_tie_uses_cost_and_hash_not_rounded_score(self):
        cfg=configuration();allp=policies();cfg['baseline_policies']={k:v for k,v in allp.items() if v['method'] in ('FIXED_LLM','CLASSICAL','MAPPO')}
        groups={};candidates={};results=[]
        for group,p in allp.items():
            if p['method'] not in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION'):continue
            groups[group]=[]
            for label,cost in [('a',2.),('b',1.)]:
                key=group+':'+label;groups[group].append(key);candidates[key]=dict(p,genome_sha256=label*64)
                for _ in range(4):results.append({'metrics':{'row':{'policy_key':key},'metrics':{'weighted_numerator':1.,'weighted_denominator':3.}},'costs':{'gpu_seconds':cost}})
        selected,receipts=select_policies(cfg,groups,candidates,results)
        self.assertEqual(len(selected),10);self.assertTrue(all(r['selected_candidate_key'].endswith(':b') for r in receipts.values()))
        with self.assertRaisesRegex(ValueError,'four validation'):select_policies(cfg,groups,candidates,results[:-1])
    def test_fixture_worker_closes_and_retains_all_request_accounting(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
            root=Path(tmp);p=policies()['FULL:3100'];cfg={'worker_contract':{'execution':{}}}
            def backend(policy):
                raw=FixtureBackend(lambda c:plan(c['time'],('wait',[])));raw.name='FULL';raw.genome=policy['genome'];raw.context_token_counter=None;return raw
            worker=CompactWorker(cfg,'fixture',root,fixture=True,backend_factory=backend)
            world=asdict(World(7,[Body('h0',5.,5.)],[Task('t',0,.2,5.,5.)],horizon=.2,obstacles=(),gateways={'g0':(5.,5.)},loss=0.,delay=(.1,.1)))
            row={'phase':'test','condition':'private_memory_disabled'}
            spec=JobSpec('FULL','COMPACT_TEST','fixture',0,3100,1,'cpu_reference_v1','reference',digest(p['genome']),'fixture','model','tokenizer','fixture')
            payload,cost=worker.execute_compact(row,spec,'attempt',root/'episode',p,{'world':world},root/'unused-freeze.json')
            self.assertEqual(cost['requests'],0);self.assertEqual(cost['gpu_seconds'],0)
            self.assertEqual(payload['metrics']['evidence_class'],'synthetic_test_fixture')
            self.assertEqual(payload['metrics']['mechanism']['arm'],'no_private_memory')
            self.assertTrue(json.loads((root/'episode/compact_native_settlement.json').read_text())['world_closed'])
            self.assertFalse(json.loads((root/'episode/settlement.json').read_text())['unknown_usage_request_ids'])
    def test_unavailable_row_never_calls_policy_worker_or_gets_score(self):
        cfg=configuration();allp=policies();row=next(r for r in evaluation_rows(cfg,allp) if r['phase']=='transfer' and not cfg['world_registry']['worlds'][r['world_id']]['data_available'])
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
            root=Path(tmp);cfg['run_root']=str(root)
            freeze,matrix=freeze_matrix(cfg,root/'evaluation',[row],{row['policy_key']:allp[row['policy_key']]},'evaluation',{'unit_fixture':True})
            class Forbidden:
                def execute_compact(self,*args,**kwargs):raise AssertionError('unavailable data cannot execute a policy')
            runner=CompactCoordinator(root/'evaluation',cfg,freeze,matrix,Forbidden())
            runner.prior_costs=lambda:{'gpu_seconds':0.,'requests':0,'input_tokens':0,'output_tokens':0}
            results=runner.run();self.assertEqual(len(results),1)
            self.assertIsNone(results[0]['metrics']['metrics']['completion']);self.assertEqual(results[0]['costs']['requests'],0)
            self.assertIsNotNone(runner.completed(row))
