"""Explicit synthetic sealed jobs only; no measured policy or held-out data."""
import copy,json,tempfile,unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
from gprme.aggregate import (analyze,selection_receipt,analysis_sources,reference,sha,load_matrix,METHODS,COMPARATORS,registration_contract,matrix_registration,verify_registration)
from gprme.jobs import JobSpec,JobStore
from gprme.schema import digest,canonical


def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True);path.write_text(canonical(value)+'\n');return reference(path)

class Fixture:
    def __init__(self,root,*,retry=False,policy_failure=False):
        self.root=Path(root);self.store=JobStore(self.root/'jobs')
        self.protocol={'status':'synthetic_analysis_fixture_not_frozen',
            'analysis':{'bootstrap_resamples':10000},'splits':{'nested_realizations':2,'search_seeds':5,'fixed_llm_generation_seeds':5,'test_blocks':{'stress':60,'composition':60,'healthy':60,'external':12}},
            'hypotheses':{'H1':{'suite':'stress','minimum_difference':.05},'H2':{'suite':'stress','minimum_difference':.02},'H3':{'suite':'composition','minimum_difference':.03},'G1':{'suite':'healthy','minimum_difference':-.02},'G2':{'max_executed_structural_violations':0}}}
        self.protocol_ref=write(self.root/'protocol.json',self.protocol);self.protocol_hash=digest(self.protocol)
        runtime=Path(__file__).resolve()
        self.runtime_ref=write(self.root/'runtime.json',{'source_commit':'synthetic_source','files':{'fixture.py':reference(runtime)}})
        self.contract={'source_commit':'synthetic_source','engine':'synthetic_engine','timing_mode':'synthetic_clock','model_revision':'synthetic_model','tokenizer_revision':'synthetic_tokenizer'}
        self.retry=retry;self.policy_failure=policy_failure
        self.validation_plan,self.validation_index=self.build('validation_selection')
        self.selection=selection_receipt(self.validation_plan,self.validation_index,fixture=True)
        self.selection_ref=write(self.root/'selection.json',self.selection)
        self.plan,self.index=self.build('confirmatory')
    def build(self,stage):
        folder=self.root/stage;methods=COMPARATORS if stage=='validation_selection' else METHODS
        suites=['VALIDATION'] if stage=='validation_selection' else ['stress','composition','healthy']
        matrix={'schema':'gprme.analysis_matrix.v1','stage':stage,'methods':{},'suites':{},'jobs':[]}
        index={'schema':'gprme.analysis_index.v1','job_directories':{}}
        for method in methods:
            matrix['methods'][method]={'policy_seeds':[0],'deterministic':method=='CLASSICAL','genomes':{'0':digest({'method':method})},'runtime_contract':self.contract,'runtime_source':self.runtime_ref}
        for j,suite in enumerate(suites):
            offset=100 if stage=='validation_selection' else 1000+j*10
            matrix['suites'][suite]={'blocks':{f'{suite}-b{i}':{'block_sha256':digest(['block',suite,i]),'regime':'partition' if suite!='healthy' else 'healthy','realizations':{str(r):{'world_seed':offset+i*2+r,'scenario_sha256':digest([suite,i,r])} for r in (0,1)}} for i in range(2)},'realizations':[0,1]}
            for method in methods:
                for block,world in matrix['suites'][suite]['blocks'].items():
                    for realization in (0,1):
                        scenario=world['realizations'][str(realization)]
                        spec=JobSpec(method,suite,block,realization,0,70+realization,self.contract['engine'],self.contract['timing_mode'],digest({'method':method}),self.protocol_hash,self.contract['model_revision'],self.contract['tokenizer_revision'],self.contract['source_commit'])
                        matrix['jobs'].append(asdict(spec));index['job_directories'][spec.key]=str(self.store.root/spec.key)
                        allocation={'gpu_seconds':2.,'requests':1,'input_tokens':100,'output_tokens':20}
                        fail=self.policy_failure and stage=='confirmatory' and method=='FULL' and suite=='stress' and block.endswith('b0') and realization==0
                        retry=self.retry and stage=='confirmatory' and method=='FULL' and suite=='stress' and block.endswith('b0') and realization==0
                        # Only the freeze gate is stubbed for these labelled fixtures.
                        # Real JobStore claim/attempt/result/durability code is used.
                        with patch('gprme.jobs.require_frozen',return_value=self.protocol_hash):
                            attempt=self.store.begin(spec,protocol=self.protocol)
                            if retry:
                                self.store.infrastructure_failure(spec,attempt,'explicit synthetic infrastructure failure',{'gpu_seconds':3.,'requests':1,'input_tokens':50,'output_tokens':2})
                                attempt=self.store.begin(spec,protocol=self.protocol,retry_infrastructure=True)
                        valid=0 if fail else (8 if method=='FULL' else 4 if method=='MAPPO' else 3)
                        metrics={'analysis_provenance':{'job_key':spec.key,'runtime_source_sha256':self.runtime_ref['sha256'],'block_sha256':world['block_sha256'],'realization':realization,'world_seed':scenario['world_seed'],'scenario_sha256':scenario['scenario_sha256']},
                            'status':'policy_failed' if fail else 'completed','completion':valid/10,'issued_tasks':10,'valid_tasks':valid,'weighted_numerator':valid,'weighted_denominator':10,
                            'valid_latencies_seconds':list(range(1,valid+1)),'p95_valid_latency_seconds':valid if valid else None,
                            'radio_bytes':100,'structural_violations':0,'decision_requests':1,'model_requests':1,'late_plans':0,'plan_rejections':int(fail)}
                        self.store.finish(spec,attempt,metrics,allocation,policy_failure={'reason':'synthetic invalid plan'} if fail else None)
        matrix_ref=write(folder/'matrix.json',matrix);index_path=folder/'index.json';write(index_path,index)
        plan={'schema':'gprme.registered_analysis.v1','status':'prospective','evidence_class':'synthetic_analysis_fixture','stage':stage,'analysis_source_sha256':analysis_sources(),'launcher_sha256':'f'*64,
            'protocol':self.protocol_ref,'matrix':matrix_ref,'bootstrap':{'resamples':20,'seed':7719},'quantile_rule':'R_type7','infrastructure_retry':{'maximum_attempts':2,'rule':'explicit_infrastructure_only_all_attempt_costs'},'endpoint_definitions':{}}
        if stage=='confirmatory':plan['comparator_selection']=self.selection_ref
        plan_path=folder/'plan.json';write(plan_path,plan);return plan_path,index_path
    def rewrite_plan(self,edit):
        plan=json.loads(self.plan.read_text());edit(plan);write(self.plan,plan)
    def rewrite_matrix(self,edit):
        plan=json.loads(self.plan.read_text());matrix=json.loads(Path(plan['matrix']['path']).read_text());edit(matrix)
        plan['matrix']=write(plan['matrix']['path'],matrix);write(self.plan,plan)
    def first_job(self):
        index=json.loads(self.index.read_text());return Path(next(iter(index['job_directories'].values())))
    def reseal_result(self,directory,edit):
        result=json.loads((directory/'result.json').read_text());edit(result);write(directory/'result.json',result)
        write(directory/'complete.json',{'job_key':directory.name,'result_sha256':sha(directory/'result.json')})

class AggregateTests(unittest.TestCase):
    def fixture(self,**kwargs):
        temp=tempfile.TemporaryDirectory();self.addCleanup(temp.cleanup);return Fixture(temp.name,**kwargs)
    def test_complete_source_bound_synthetic_matrix_and_type7(self):
        f=self.fixture();result=analyze(f.plan,f.index,fixture=True)
        self.assertFalse(result['confirmatory_evidence']);self.assertEqual(len(result['all_pairwise']),45)
        self.assertEqual(result['hypothesis_bindings']['H1'],['stress','FULL','MAPPO'])
        self.assertEqual(result['hypothesis_bindings']['H3'],['composition','FULL','MAPPO'])
        self.assertAlmostEqual(result['effects']['H1']['effect'],.4)
        self.assertTrue(result['conjunction']['conjunction_supported'])
        practical=result['practical']['FULL/stress'];self.assertEqual(practical['optional_endpoints']['recovery']['status'],'incomplete')
        self.assertEqual(practical['optional_endpoints']['evidence_age']['status'],'incomplete')
        self.assertEqual(practical['historical_p95'][0]['value'],8)
        self.assertEqual(practical['physical_costs']['gpu_seconds'],8.)
        with self.assertRaisesRegex(ValueError,'lane'):analyze(f.plan,f.index)
    def test_policy_failure_is_retained_and_retry_cost_counted_once(self):
        f=self.fixture(retry=True,policy_failure=True);result=analyze(f.plan,f.index,fixture=True)
        group=result['practical']['FULL/stress'];self.assertEqual(group['episodes'],4)
        self.assertEqual(group['policy_failure_episodes'],1);self.assertEqual(group['physical_attempts'],5)
        self.assertEqual(group['physical_costs']['gpu_seconds'],11.)
        self.assertAlmostEqual(result['effects']['H1']['effect'],.2)
    def test_missing_extra_matrix_and_duplicate_realizations_rejected(self):
        f=self.fixture();index=json.loads(f.index.read_text());index['job_directories'].pop(next(iter(index['job_directories'])));write(f.index,index)
        with self.assertRaisesRegex(ValueError,'missing/extra'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();f.rewrite_matrix(lambda m:m['jobs'].pop())
        with self.assertRaisesRegex(ValueError,'incomplete registered'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();f.rewrite_matrix(lambda m:m['suites']['stress'].update(realizations=[0,0,1]))
        with self.assertRaisesRegex(ValueError,'distinct registered realizations'):analyze(f.plan,f.index,fixture=True)
    def test_source_metric_provenance_and_result_checksum_are_required(self):
        f=self.fixture();f.rewrite_plan(lambda p:p['analysis_source_sha256'].update({'statistics.py':'0'*64}))
        with self.assertRaisesRegex(ValueError,'source drift'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();f.reseal_result(f.first_job(),lambda r:r['metrics']['analysis_provenance'].update(world_seed=999999))
        with self.assertRaisesRegex(ValueError,'provenance'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();(f.first_job()/'result.json').write_text('{}')
        with self.assertRaisesRegex(ValueError,'checksum'):analyze(f.plan,f.index,fixture=True)
    def test_attempt_order_ceiling_and_policy_retry_fail_closed(self):
        f=self.fixture(retry=True);f.rewrite_plan(lambda p:p['infrastructure_retry'].update(maximum_attempts=1))
        with self.assertRaisesRegex(ValueError,'attempt ceiling'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();directory=f.first_job();events=[json.loads(x) for x in (directory/'attempts.jsonl').read_text().splitlines()]
        events.append({'event':'started','attempt':'not-authorized','job_key':directory.name})
        (directory/'attempts.jsonl').write_text(''.join(canonical(x)+'\n' for x in events))
        with self.assertRaisesRegex(ValueError,'infrastructure failures'):analyze(f.plan,f.index,fixture=True)
    def test_sealed_result_before_final_journal_append_recovers_without_double_cost(self):
        f=self.fixture();directory=f.first_job();events=(directory/'attempts.jsonl').read_text().splitlines();(directory/'attempts.jsonl').write_text(events[0]+'\n')
        result=analyze(f.plan,f.index,fixture=True)
        self.assertEqual(result['jobs'][directory.name]['costs']['gpu_seconds'],2.)
    def test_selected_comparator_cannot_be_swapped_or_use_other_cohort(self):
        f=self.fixture();receipt=copy.deepcopy(f.selection);receipt['selected']['H1']='CLASSICAL'
        ref=write(f.root/'forged-selection.json',receipt);f.rewrite_plan(lambda p:p.update(comparator_selection=ref))
        with self.assertRaisesRegex(ValueError,'not reproducible'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();f.rewrite_matrix(lambda m:m['methods']['MAPPO']['runtime_contract'].update(model_revision='changed'))
        with self.assertRaisesRegex(ValueError,'runtime contract mismatch'):analyze(f.plan,f.index,fixture=True)
    def test_hypotheses_are_bound_and_optional_data_is_not_invented(self):
        f=self.fixture();protocol=copy.deepcopy(f.protocol);protocol['hypotheses']['H1']['minimum_difference']=.001
        # Change only declared hypothesis text while preserving existing job hash;
        # this fails protocol identity before any confidence-bound decision.
        ref=write(f.root/'wrong-protocol.json',protocol);f.rewrite_plan(lambda p:p.update(protocol=ref))
        with self.assertRaisesRegex(ValueError,'protocol hash mismatch'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();definition=write(f.root/'age.json',{'endpoint':'evidence_age','unit':'seconds','definition':'explicit synthetic definition only'})
        f.rewrite_plan(lambda p:p['endpoint_definitions'].update(evidence_age=definition))
        result=analyze(f.plan,f.index,fixture=True);value=result['practical']['FULL/stress']['optional_endpoints']['evidence_age']
        self.assertEqual(value['status'],'incomplete');self.assertEqual(len(value['missing_jobs']),4);self.assertIsNone(value['p95_seconds'])

    def test_nested_realizations_bind_distinct_environment_not_only_model_seed(self):
        f=self.fixture()
        def duplicate(matrix):
            block=next(iter(matrix['suites']['stress']['blocks'].values()))
            block['realizations']['1']=copy.deepcopy(block['realizations']['0'])
        f.rewrite_matrix(duplicate)
        with self.assertRaisesRegex(ValueError,'duplicate underlying world'):analyze(f.plan,f.index,fixture=True)
        f=self.fixture();directory=f.first_job()
        f.reseal_result(directory,lambda r:r['metrics']['analysis_provenance'].update(realization=99))
        with self.assertRaisesRegex(ValueError,'provenance'):analyze(f.plan,f.index,fixture=True)

    def test_headline_comparator_rational_tie_uses_cost_not_float_noise(self):
        f=self.fixture();index=json.loads(f.validation_index.read_text())
        for path in index['job_directories'].values():
            directory=Path(path);spec=json.loads((directory/'spec.json').read_text())
            method=spec['method'];position=(0 if spec['block'].endswith('b0') else 2)+spec['realization']
            valid=([0,0,0,5] if method=='ORDINARY_QD' else [0,0,1,4] if method=='SCALAR_EVOLUTION' else [0,0,0,0])[position]
            gpu=3. if method=='ORDINARY_QD' else 1. if method=='SCALAR_EVOLUTION' else 2.
            def edit(result):
                result['metrics'].update(completion=valid/12,weighted_numerator=valid,weighted_denominator=12,
                    valid_tasks=valid,issued_tasks=12,valid_latencies_seconds=list(range(1,valid+1)))
                result['costs']['gpu_seconds']=gpu
            f.reseal_result(directory,edit)
            events=[json.loads(line) for line in (directory/'attempts.jsonl').read_text().splitlines()]
            events[-1]['costs']['gpu_seconds']=gpu
            (directory/'attempts.jsonl').write_text(''.join(canonical(e)+'\n' for e in events))
        receipt=selection_receipt(f.validation_plan,f.validation_index,fixture=True)
        self.assertGreater(receipt['summary']['ORDINARY_QD']['completion'],receipt['summary']['SCALAR_EVOLUTION']['completion'])
        for method in ('ORDINARY_QD','SCALAR_EVOLUTION'):
            self.assertEqual(receipt['summary'][method]['completion_exact'],{'numerator':5,'denominator':48})
        self.assertEqual(receipt['selected']['H1'],'SCALAR_EVOLUTION')

    def test_complete_policy_hash_joins_actual_metrics_beyond_genome(self):
        f=self.fixture()
        f.rewrite_matrix(lambda m:m['methods']['FULL'].update(deployment_policy_sha256={'0':'e'*64}))
        with self.assertRaisesRegex(ValueError,'executed deployment policy'):load_matrix(f.plan,f.index,fixture=True)
        index=json.loads(f.index.read_text())
        for path in index['job_directories'].values():
            directory=Path(path);spec=json.loads((directory/'spec.json').read_text())
            if spec['method']=='FULL':f.reseal_result(directory,lambda r:r['metrics'].update(policy_sha256='e'*64))
        load_matrix(f.plan,f.index,fixture=True)

    def test_non_circular_frozen_analysis_registration_pins_all_choices(self):
        f=self.fixture();plan=json.loads(f.plan.read_text());matrix=json.loads(Path(plan['matrix']['path']).read_text())
        registration={'analysis_contract_sha256':registration_contract(plan),'run_matrix_registration_sha256':matrix_registration(matrix),
            'comparator_selection_sha256':plan['comparator_selection']['sha256'],'scenario_manifest_sha256':digest(matrix['suites'])}
        protocol={'aggregate_analysis_registration':registration,'analysis_sha256':registration['analysis_contract_sha256'],'run_matrix_sha256':registration['run_matrix_registration_sha256']}
        verify_registration(plan,protocol,matrix)
        changed=copy.deepcopy(plan);changed['bootstrap']['seed']+=1
        with self.assertRaisesRegex(ValueError,'registration differs'):verify_registration(changed,protocol,matrix)
        changed_matrix=copy.deepcopy(matrix);changed_matrix['jobs'][0]['generation_seed']+=1
        with self.assertRaisesRegex(ValueError,'registration differs'):verify_registration(plan,protocol,changed_matrix)

if __name__=='__main__':unittest.main()
