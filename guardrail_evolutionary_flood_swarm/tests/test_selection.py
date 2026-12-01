import copy,json,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from dataclasses import asdict
from gprme.schema import DEFAULT_GENOME,digest
from gprme.aggregate import reference,analysis_sources
from gprme.world import development_world
from gprme.fixed_llm_tuning import write_new,artifacts
from gprme.selection import (METHODS,SEARCHED,ValidationCoordinator,canonical_world,validate_design,
    diagnostic_rows,run_diagnostics,finalize_selection,ValidationAttemptError)
from gprme.jobs import JobSpec


def save(root,name,value):
    path=root/name;write_new(path,value);return reference(path)


def design(root):
    bank={'suites':{'VALIDATION':[{'id':'fixture-healthy','seed':900001,'bodies':4,'regime':'healthy','horizon':40},
                                {'id':'fixture-stress','seed':900002,'bodies':4,'regime':'partition','horizon':40}]},'policy_seeds':[7]}
    bank['manifest_hash']=digest(bank);bankref=save(root,'bank.json',bank)
    blocks={}
    for i,r in enumerate(bank['suites']['VALIDATION']):
        base=canonical_world(development_world(r['seed'],4,r['regime'],40));realizations={}
        for n in (0,1):
            world=copy.deepcopy(base);world['seed']=910000+i*2+n
            realizations[str(n)]={'world_seed':world['seed'],'world':world,'scenario_sha256':digest(world)}
        blocks[r['id']]={'bank_record':r,'base_world':base,'block_sha256':digest({'bank_record':r,'base_world':base}),'realizations':realizations}
    worlds=save(root,'worlds.json',{'schema':'gprme.validation_realizations.v1','status':'prospective_before_validation_outcomes','common_bank':bankref,
        'rule':'fixed_registered_block_distinct_exogenous_seed_v1','realization_ids':[0,1],'blocks':blocks})
    methods={}
    for method in METHODS:
        seed=0 if method=='CLASSICAL' else 7;candidates=[]
        for n in range(2 if method in SEARCHED else 1):
            genome=copy.deepcopy(DEFAULT_GENOME);genome['plan']+=' test'+str(n)
            candidates.append({'method':method,'policy_seed':seed,'genome':genome,'genome_sha256':digest(genome),'generation_seed':7})
        methods[method]={'policy_seed_order':[seed],'seed_kind':'deterministic' if method=='CLASSICAL' else 'generation_replicate' if method=='FIXED_LLM' else 'trained_policy',
                         'groups':{str(seed):{'candidates':candidates}}}
    manifest=save(root,'finalists.json',{'status':'registered_before_validation_outcomes','evidence_class':'synthetic_selection_fixture','methods':methods})
    sourcefile=root/'source.txt';sourcefile.write_text('explicit synthetic runtime fixture')
    runtime=save(root,'source.json',{'source_commit':'fixture-commit','files':{'fixture':reference(sourcefile)}})
    probes=[]
    for n in range(8):
        probes.append({'id':'fresh-'+str(n),'source_block':'fixture-healthy','realization':0,'snapshot_time':1.0,'cut_x':10+n,
            'tasks':[{'id':'probe-task-'+str(n),'release':2.,'deadline':20.,'x':5.,'y':5.,'gateway':'g0','weight':1.,'sources':1,'max_age':15.}]})
    preg=save(root,'probes.json',{'status':'registered_before_validation_outcomes','selection_use':'diagnostic_only','world_realizations':worlds,'probes':probes})
    return {'schema':'gprme.final_validation.v1','status':'prospectively_declared','evidence_class':'synthetic_selection_fixture','automatic_retry':False,'confirmatory':False,
        'selection_rule':{'completion':'equal_mean_all12_blocks_both_realizations','tie_cost':'mean_ordinary_validation_deployment_gpu_seconds_all_attempts','final_tie':'canonical_genome_sha256','fresh_probe_scores_used_for_selection':False,'fresh_probe_costs_used_for_selection':False},
        'common_bank':bankref,'world_realizations':worlds,'finalist_manifest':manifest,'fresh_probe_registry':preg,
        'runtime':{m:{'runtime_source':runtime,'job_contract':{'engine':'fixture','timing_mode':'fixture','model_revision':'fixture','tokenizer_revision':'fixture','source_commit':'fixture-commit'}} for m in METHODS},
        'protocol':save(root,'protocol.json',{'analysis':{'bootstrap_resamples':10000},'splits':{'nested_realizations':2,'search_seeds':5,'fixed_llm_generation_seeds':5}}),
        'realization_ids':[0,1],'generation_seed_map':{m:{str(0 if m=='CLASSICAL' else 7):{b:{str(r):0 if m=='CLASSICAL' else 700+r for r in (0,1)} for b in blocks}} for m in METHODS},
        'headline_comparator_stress_blocks':['fixture-stress'],'worker_contract':{'fixture':'sealed synthetic worker'},'episode_reservation_seconds':1,
        'analysis_source_sha256':analysis_sources(),'launcher_sha256':'a'*64,'bootstrap':{'resamples':10,'seed':5}}


class SealedWorker:
    def __init__(self,config):self.config=config;self.calls=[];self.probe_calls=[];self.stop=None;self.fail=False
    def snapshot_contract(self):return self.config['worker_contract']
    def execute(self,row,spec,attempt,directory,policy,world,provenance,probes):
        self.calls.append(spec.key)
        if self.fail:raise ValidationAttemptError('retained transport failure',{'gpu_seconds':2.,'requests':1,'input_tokens':4,'output_tokens':0,'cpu_seconds':.1,'wall_seconds':2.},'infrastructure_failed',['unknown'])
        directory.mkdir(parents=True);write_new(directory/'declaration.json',row)
        write_new(directory/'inference_journal.jsonl',{'fixture':'no actual request'})
        for p in probes['probes']:
            if spec.method in SEARCHED and p['source_block']==spec.block and p['realization']==spec.realization:
                path=directory/'snapshots'/('time-'+str(p['snapshot_time'])+'.json')
                if not path.exists():write_new(path,{'fixture':'no actual engine snapshot'})
        # Equal completion; candidate0 deliberately more expensive, so cost tie
        # must choose candidate1 even if its fresh probe diagnostics are worse.
        cheaper=policy['genome']['plan'].endswith('test1')
        cost={'gpu_seconds':3. if getattr(self,'equal_costs',False) else 1. if cheaper else 3.,'requests':0,'input_tokens':0,'output_tokens':0,'cpu_seconds':.1,'wall_seconds':.2}
        metrics={'status':'policy_failed' if spec.method=='FIXED_LLM' else 'completed','policy_errors':[{'reason':'synthetic policy rejection'}] if spec.method=='FIXED_LLM' else [],
            'evidence_class':'synthetic_selection_fixture','completion':.5,'weighted_numerator':1.,'weighted_denominator':2.,'valid_tasks':1,'issued_tasks':2,'valid_latencies_seconds':[3.],
            'radio_bytes':0,'structural_violations':0,'decision_requests':0,'model_requests':0,'late_plans':0,'plan_rejections':0,
            'analysis_provenance':provenance,'validation_design_sha256':digest(self.config),'policy_sha256':digest(policy)}
        if getattr(self,'rational_tie',False):
            at=(0 if spec.block=='fixture-healthy' else 2)+spec.realization
            numerator=([0,0,1,4] if cheaper else [0,0,0,5])[at]
            metrics.update(completion=numerator/12,weighted_numerator=numerator,weighted_denominator=12,valid_tasks=numerator,issued_tasks=12,valid_latencies_seconds=list(range(numerator)))
        if getattr(self,'favor_expensive',False) and not cheaper:
            metrics.update(completion=1.,weighted_numerator=2.,valid_tasks=2,valid_latencies_seconds=[3.,4.])
        write_new(directory/'metrics.json',metrics);write_new(directory/'settlement.json',{'costs':cost})
        if self.stop:self.stop.stop_requested=True
        return dict(metrics,episode_directory=str(directory),validation_artifacts=artifacts(directory)),cost
    def execute_probe(self,row,spec,attempt,directory,policy,parent_directory,parent_result):
        self.probe_calls.append(spec.key);directory.mkdir(parents=True)
        cost={'gpu_seconds':1000.,'requests':0,'input_tokens':0,'output_tokens':0,'cpu_seconds':.1,'wall_seconds':.2}
        metrics={'status':'completed','model_requests':0,'completion':0. if policy['genome']['plan'].endswith('test1') else 1.}
        for name,value in [('metrics.json',metrics),('settlement.json',{'costs':cost}),('declaration.json',row),('inference_journal.jsonl',{'fixture':'no actual request'})]:write_new(directory/name,value)
        return {'kind':'fresh_validation_probe','validation_design_sha256':digest(self.config),'probe_registry':self.config['fresh_probe_registry'],'probe':row['probe'],
            'policy_key':row['policy_key'],'policy_sha256':digest(policy),'parent_result':parent_result,
            'parent_snapshot':reference(parent_directory/'snapshots'/('time-'+str(row['probe']['snapshot_time'])+'.json')),
            'directory':str(directory),'metrics':metrics,'artifacts':artifacts(directory)},cost


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.config=design(self.root)
    def tearDown(self):self.tmp.cleanup()
    def coordinator(self):
        worker=SealedWorker(self.config);return ValidationCoordinator(self.root/'run',self.config,worker,fixture=True)
    def test_complete_matrix_cost_tie_and_diagnostic_noninterference(self):
        c=self.coordinator();ordinary=c.run();self.assertEqual(ordinary['status'],'ordinary_validation_complete_awaiting_fresh_probe_diagnostics')
        with self.assertRaisesRegex(ValueError,'diagnostic probes'):finalize_selection(c)
        run_diagnostics(c);result=finalize_selection(c)
        for p in result['policies']:
            if p['method'] in SEARCHED:self.assertTrue(p['genome']['plan'].endswith('test1'))
        self.assertEqual(result['fresh_probe_physical_costs']['gpu_seconds'],48000.)
        self.assertEqual(len(c.worker.calls),36);self.assertEqual(len(c.worker.probe_calls),48)
        c.run(resume_sealed=True);run_diagnostics(c,resume_sealed=True)
        self.assertEqual(len(c.worker.calls),36);self.assertEqual(len(c.worker.probe_calls),48)
        self.assertEqual(finalize_selection(c),result)
        comparison=json.loads((c.root/'selection/comparator_matrix.json').read_text())
        self.assertNotIn('FULL',comparison['methods']);self.assertEqual(list(comparison['suites']['VALIDATION']['blocks']),['fixture-stress'])
    def test_primary_completion_precedes_cost_and_hash_breaks_exact_ties(self):
        # Separate synthetic runs bind the two scientifically different cases.
        c=self.coordinator();c.worker.favor_expensive=True;c.run();run_diagnostics(c)
        selected=finalize_selection(c)
        self.assertTrue(all(p['genome']['plan'].endswith('test0') for p in selected['policies'] if p['method'] in SEARCHED))
        other=ValidationCoordinator(self.root/'equal',self.config,SealedWorker(self.config),fixture=True)
        other.worker.equal_costs=True;other.run();run_diagnostics(other);selected=finalize_selection(other)
        for p in selected['policies']:
            if p['method'] in SEARCHED:
                self.assertEqual(p['genome_sha256'],min(v['genome_sha256'] for v in other.groups[p['method'],p['policy_seed']]))

    def test_equal_rational_means_invoke_cost_tie_despite_float_rounding(self):
        from statistics import fmean
        self.assertGreater(fmean([0,0,0,5/12]),fmean([0,0,1/12,1/3]))
        c=self.coordinator();c.worker.rational_tie=True;c.run();run_diagnostics(c);result=finalize_selection(c)
        for p in result['policies']:
            if p['method'] in SEARCHED:
                self.assertTrue(p['genome']['plan'].endswith('test1'))
                receipt=json.loads(Path(p['selection_evidence']['path']).read_text())
                self.assertEqual(receipt['selected_summary']['completion_exact'],{'numerator':5,'denominator':48})

    def test_partial_matrix_cannot_select_and_sealed_resume_executes_only_remaining(self):
        c=self.coordinator();c.worker.stop=c;c.run();self.assertEqual(len(c.worker.calls),1)
        with self.assertRaisesRegex(ValueError,'unsealed validation'):finalize_selection(c)
        with self.assertRaisesRegex(ValueError,'explicit sealed-only'):c.run()
        c.stop_requested=False;c.worker.stop=None;c.run(resume_sealed=True);self.assertEqual(len(c.worker.calls),36)
    def test_unsealed_unknown_is_not_replayed(self):
        c=self.coordinator();row=c.rows[0];c.store.begin(JobSpec(**row['job']))
        with self.assertRaisesRegex(ValueError,'unsealed or failed'):c.run()
        self.assertEqual(c.worker.calls,[]);self.assertEqual(len(c.physical_costs()['unknown']),1)
    def test_failed_attempt_cost_retained_and_no_retry(self):
        c=self.coordinator();c.worker.fail=True
        with self.assertRaises(ValidationAttemptError):c.run()
        self.assertEqual(c.physical_costs()['observed_costs']['gpu_seconds'],2.)
        self.assertEqual(c.physical_costs()['observed_costs']['requests'],1)
        with self.assertRaisesRegex(ValueError,'unsealed or failed'):c.run(resume_sealed=True)
        self.assertEqual(len(c.worker.calls),1)
    def test_realizations_need_distinct_environment_not_generation_seeds(self):
        path=Path(self.config['world_realizations']['path']);doc=json.loads(path.read_text());r=doc['blocks']['fixture-healthy']['realizations'];r['1']=copy.deepcopy(r['0']);path.write_text(json.dumps(doc));self.config['world_realizations']=reference(path)
        with self.assertRaisesRegex(ValueError,'reused environmental'):validate_design(self.config,fixture=True)
    def test_layout_change_rejected_even_with_updated_scenario_hash(self):
        path=Path(self.config['world_realizations']['path']);doc=json.loads(path.read_text());r=doc['blocks']['fixture-healthy']['realizations']['1'];r['world']['tasks'][0]['x']+=1;r['scenario_sha256']=digest(r['world']);path.write_text(json.dumps(doc));self.config['world_realizations']=reference(path)
        with self.assertRaisesRegex(ValueError,'changed layout'):validate_design(self.config,fixture=True)
    def test_fixed_generation_replicates_are_not_trained_policies(self):
        path=Path(self.config['finalist_manifest']['path']);doc=json.loads(path.read_text());doc['methods']['FIXED_LLM']['seed_kind']='trained_policy';path.write_text(json.dumps(doc));self.config['finalist_manifest']=reference(path)
        with self.assertRaisesRegex(ValueError,'seed distinction'):validate_design(self.config,fixture=True)
    def test_raw_artifact_drift_blocks_reuse(self):
        c=self.coordinator();c.worker.stop=c;c.run();row=c.rows[0];result=c.store.result(JobSpec(**row['job']));path=Path(result['metrics']['episode_directory'])/'metrics.json';path.write_text('{}')
        with self.assertRaisesRegex(ValueError,'artifact changed'):c.completed(row)
    def test_forged_worker_source_contract_rejected(self):
        worker=SealedWorker(copy.deepcopy(self.config));worker.config['worker_contract']={'different':True}
        with self.assertRaisesRegex(ValueError,'executor differs'):ValidationCoordinator(self.root/'run',self.config,worker,fixture=True)

if __name__=='__main__':unittest.main()
