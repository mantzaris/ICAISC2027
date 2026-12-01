import copy,importlib.util,json,tempfile,unittest
from dataclasses import asdict
from pathlib import Path
from unittest.mock import patch
from gprme.native_evaluation import (NativeEvaluationRunner,validate_inputs,validate_capabilities,
    world_from_record,ENGINES,reference,frozen_native_protocol)
from gprme.fixed_llm_tuning import checksum
from gprme.schema import Task,digest,plan
from gprme.world import World,Body
from gprme.serving import FixtureBackend,LocalPromptLimit
from gprme.jobs import JobStore,JobSpec
ROOT=Path(__file__).resolve().parents[1]

class NativeEvaluationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(dir=ROOT/'work');self.root=Path(self.tmp.name)
        self.config=json.loads((ROOT/'configs/selected_native_fidelity_v1.json').read_text())
        self.genome=json.loads((ROOT/'configs/pilot_genome.json').read_text())
        self.selection={'status':'frozen_selected_methods','evidence_class':'synthetic_test_fixture','policies':[],
            'registered_policy_seed_order':{'FULL':[10,11,12],'ORDINARY_QD':[20,21,22],'MAPPO':[30,31,32]},'conventional_comparator':'CLASSICAL'}
        for method,seed in [('FULL',10),('CLASSICAL',0)]:self.add_policy(method,seed)
        self.bank={'status':'frozen_before_native_outcomes','evidence_class':'synthetic_test_fixture','independence_evidence':[],'worlds':[]}
        for i in range(2):self.add_world(50000+i,4,horizon=.5)
        self.save_inputs()
    def tearDown(self):self.tmp.cleanup()
    def ref(self,name,value):
        p=self.root/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_text(json.dumps(value,sort_keys=True));return {'path':name,'sha256':checksum(p)}
    def add_policy(self,method,seed):
        receipt={'status':'selected_frozen','selection_split':'VALIDATION','method':method,'policy_seed':seed,'selected_genome_sha256':digest(self.genome)}
        p={'method':method,'policy_seed':seed,'generation_seed':0 if method=='CLASSICAL' else seed+100,'genome':copy.deepcopy(self.genome),'genome_sha256':digest(self.genome),'selection_evidence':self.ref('selections/'+method+str(seed)+'.json',receipt)}
        if method=='CLASSICAL':p['classical_config']={}
        self.selection['policies'].append(p)
    def add_world(self,seed,n,horizon=180):
        w=asdict(World(seed,[Body('h'+str(i),5.+i,20.) for i in range(n)],[Task('t0',0,min(30,horizon),5.,20.)],horizon=horizon))
        w=json.loads(json.dumps(w));self.bank['worlds'].append({'id':'native-'+str(seed),'world':w,'world_sha256':digest(w),'coverage':['sensing','delayed_decisions']})
    def save_inputs(self):
        self.config['selection_manifest']=self.ref('selection.json',self.selection);self.config['world_manifest']=self.ref('worlds.json',self.bank)
    def runner(self,*,factory=None,world_factory=None,path='run',bundle='a'*64):
        return NativeEvaluationRunner(self.root/path,self.config,self.root,factory or (lambda p:FixtureBackend(lambda c:plan(c['time'],('wait',[])))),
            world_factory or (lambda w,e:world_from_record(w)),source_commit='synthetic',bundle_sha256=bundle,fixture=True)
    def test_exact_plan_matrix_includes_conventional_once_and_native_gate_rejects_removal(self):
        self.selection['policies']=[]
        for method,seed in [('FULL',10),('FULL',11),('ORDINARY_QD',20),('ORDINARY_QD',21),('CLASSICAL',0)]:self.add_policy(method,seed)
        self.config['gpu_uuid']='GPU-synthetic-test';self.config['installation']=self.ref('installation-fixture.json',{'status':'local_server_ready','gpu_uuid':'GPU-synthetic-test'});self.selection['evidence_class']='actual_development_selection';self.bank['evidence_class']='independent_native_world_design';self.bank['worlds']=[]
        for i in range(12):self.add_world(50000+i,4 if i<6 else 8)
        row=self.bank['worlds'][0];row['world']['host_failure']=[90.,'h2'];row['coverage']+=['relay_removal','turning_obstacles'];row['world_sha256']=digest(row['world'])
        self.bank['independence_evidence']=[{'scope':k,'reference':self.ref('exclusions/'+k+'.json',{'seeds':[1,2]})} for k in ('training','selection','native_development','other_diagnostics','confirmatory')]
        self.save_inputs();selection,bank,rows=validate_inputs(self.config,self.root)
        self.assertEqual(len(rows),120);llm=[r for r in rows if r['method']!='CLASSICAL'];self.assertEqual(len(llm),96)
        byid={x['id']:x for x in bank['worlds']};self.assertEqual(sum(12*len(byid[r['world_id']]['world']['bodies']) for r in llm),6912)
        self.assertEqual(len([r for r in rows if r['method']=='CLASSICAL']),24)
        with self.assertRaisesRegex(ValueError,'host removal unsupported'):validate_capabilities(self.config,bank)
        self.selection['registered_policy_seed_order']['FULL']=[11,10,12];self.save_inputs()
        with self.assertRaisesRegex(ValueError,'first two'):validate_inputs(self.config,self.root)
        self.selection['registered_policy_seed_order']['FULL']=[10,11,12]
        self.selection['policies']=[p for p in self.selection['policies'] if p['method']!='CLASSICAL'];self.selection['conventional_comparator']='MAPPO'
        for seed in (30,31):
            self.add_policy('MAPPO',seed);policy=self.selection['policies'][-1]
            bundle=self.ref('training-bundle-'+str(seed)+'.json',{'source_digest':'synthetic','source_sha256':{'mappo.py':checksum(ROOT/'src/gprme/mappo.py')}})
            genome_ref=self.ref('training-genome-'+str(seed)+'.json',self.genome)
            checkpoint=self.ref('synthetic-checkpoint-'+str(seed)+'.json',{'fixture_only':True})
            contract={'common_bundle_manifest_sha256':bundle['sha256'],'source_digest':'synthetic','genome_sha256':genome_ref['sha256'],'seed':seed,'target_joint_transitions':2001600}
            meta=self.ref('checkpoint-meta-'+str(seed)+'.json',{'sha256':checkpoint['sha256'],'contract':contract,'progress':{'joint_transitions':2001600},'pending_decisions':0})
            policy.update(checkpoint=checkpoint,checkpoint_metadata=meta,training_bundle=bundle,training_genome=genome_ref,training_contract=contract,deployment_mappo_sha256=checksum(ROOT/'src/gprme/mappo.py'))
        self.save_inputs();_,_,rows=validate_inputs(self.config,self.root)
        self.assertEqual(len(rows),144);self.assertEqual(sum(r['method']=='MAPPO' for r in rows),48)
        self.selection['registered_policy_seed_order']['MAPPO']=[30];self.selection['policies']=self.selection['policies'][:-1];self.save_inputs()
        with self.assertRaisesRegex(ValueError,'two registered MAPPO'):validate_inputs(self.config,self.root)
    def test_independent_world_overlap_and_changed_selected_genome_rejected(self):
        self.bank['independence_evidence']=[{'scope':'training','reference':self.ref('old.json',{'world_seed':50000})}];self.save_inputs()
        with self.assertRaisesRegex(ValueError,'overlaps'):validate_inputs(self.config,self.root,fixture=True)
        self.bank['independence_evidence']=[];self.selection['policies'][0]['genome']['plan']='changed';self.save_inputs()
        with self.assertRaisesRegex(ValueError,'genome changed'):validate_inputs(self.config,self.root,fixture=True)
    def test_complete_fixture_matrix_and_sealed_resume_without_reexecution(self):
        calls=[];r=self.runner(factory=lambda p:(calls.append(p['method']) or FixtureBackend(lambda c:plan(c['time'],('wait',[])))))
        result=r.run();self.assertEqual(result['completed_rows'],8);self.assertEqual(result['actual_model_calls'],0);self.assertTrue(result['fixture']);self.assertFalse(result['full_fidelity_gate_passed'])
        again=self.runner(factory=lambda p:self.fail('sealed row cannot replay'));self.assertEqual(again.run(resume_sealed=True),result)
        self.assertEqual(len(calls),8)
        for row in r.rows:
            value=r.completed(r.specification(row));self.assertEqual(value['metrics']['metrics']['evidence_class'],'synthetic_test_fixture');self.assertEqual(value['costs']['gpu_seconds'],0)
    def test_unsealed_result_blocks_without_auto_seal(self):
        r=self.runner();r.run();spec=r.specification(r.rows[0]);seal=r.store.root/spec.key/'complete.json';seal.unlink()
        with self.assertRaisesRegex(RuntimeError,'unsealed'):self.runner().run(resume_sealed=True)
        self.assertFalse(seal.exists())
    def test_policy_failure_is_retained_numeric_not_retry(self):
        def reject(c):raise LocalPromptLimit('synthetic policy failure')
        r=self.runner(factory=lambda p:FixtureBackend(reject));result=r.run();self.assertEqual(result['completed_rows'],8)
        for row in r.rows:self.assertEqual(r.completed(r.specification(row))['outcome'],'policy_failure')
    def test_setup_execution_failure_retained_and_not_retryable(self):
        r=self.runner(factory=lambda p:(_ for _ in ()).throw(RuntimeError('setup defect')))
        with self.assertRaisesRegex(RuntimeError,'retained'):r.run()
        spec=r.specification(r.rows[0]);events=r.store._events(r.store.root/spec.key);self.assertEqual(events[-1]['event'],'execution_failure');self.assertEqual(events[-1]['costs']['requests'],0)
        with self.assertRaisesRegex(RuntimeError,'inspection'):self.runner().run(resume_sealed=True)
        with self.assertRaises(RuntimeError):r.store.begin(spec,retry_infrastructure=True)
    def test_native_error_still_closes_world_and_charges_cpu(self):
        closed=[]
        def factory(row,engine):
            w=world_from_record(row)
            def failed():raise OSError('synthetic native IPC failure')
            w.physics=failed;w.close=lambda:closed.append(True);return w
        r=self.runner(world_factory=factory)
        with self.assertRaises(RuntimeError):r.run()
        event=r.store._events(r.store.root/r.specification(r.rows[0]).key)[-1]
        self.assertEqual(event['event'],'infrastructure_failure');self.assertGreater(event['costs']['cpu_seconds'],0);self.assertEqual(closed,[True])
    def test_metrics_cost_and_external_native_integrity_joins(self):
        for variant in ('metrics','cost','external'):
            r=self.runner(path=variant);r.run();spec=r.specification(r.rows[0]);job=r.store.root/spec.key;v=json.loads((job/'result.json').read_text())
            if variant=='metrics':v['metrics']['metrics']['completion']=.5
            elif variant=='cost':v['costs']['requests']=99
            else:v['metrics']['external_native_artifacts'][str(self.root/'missing-native')]=dict(sha256='b'*64,bytes=1)
            (job/'result.json').write_text(json.dumps(v));marker=json.loads((job/'complete.json').read_text());marker['result_sha256']=checksum(job/'result.json');(job/'complete.json').write_text(json.dumps(marker))
            with self.assertRaisesRegex(ValueError,'differ|changed'):r.completed(spec)
    def test_source_bundle_and_unfinished_matrix_never_select(self):
        r=self.runner();r.stop_requested=True;out=r.run();self.assertFalse(out['full_matrix_completed']);self.assertIsNone(out['selection'])
        with self.assertRaisesRegex(ValueError,'unchanged'):self.runner(bundle='b'*64).run(resume_sealed=True)
    def test_global_native_suite_requires_full_protocol(self):
        spec=JobSpec('FULL','NATIVE_FIDELITY','world',0,10,110,ENGINES[0],'measured_wall_clock','a'*64,'b'*64,'model','tok','source')
        with self.assertRaisesRegex(ValueError,'frozen protocol'):JobStore(self.root/'strict-jobs').begin(spec)
        _,_,rows=validate_inputs(self.config,self.root,fixture=True)
        self.config['frozen_protocol']=self.ref('badfreeze.json',{'status':'frozen'})
        with self.assertRaisesRegex(ValueError,'protocol hash|missing measured'):frozen_native_protocol(self.config,self.root,rows)
    def test_actual_lane_rejects_fixture_before_dispatch(self):
        r=self.runner();r.fixture=False;raw=FixtureBackend(lambda c:self.fail('must not dispatch'));raw.context_token_counter=type('Counter',(),{'contract_id':'fixture'})()
        with self.assertRaisesRegex(ValueError,'actual VLLMBackend'):r.validate_backend(raw,self.selection['policies'][0])
    def test_resource_guards_reject_nonfinite_ceilings(self):
        selection,bank,rows=validate_inputs(self.config,self.root,fixture=True)
        for field,value in [('gpu_admission_seconds',float('nan')),('gpu_admission_seconds',float('inf')),('episode_reservation_seconds',float('inf')),('minimum_free_bytes',True)]:
            config=copy.deepcopy(self.config);config.update(request_allocation={'requests':6912},gpu_admission_seconds=60000.,minimum_free_bytes=20*1024**3,episode_reservation_seconds=360.,gpu_uuid='GPU-synthetic');config[field]=value
            with patch('gprme.native_evaluation.validate_inputs',return_value=(selection,bank,rows)),patch('gprme.native_evaluation.frozen_native_protocol',return_value={}),patch('gprme.native_evaluation.validate_capabilities'):
                with self.assertRaisesRegex(ValueError,'finite'):
                    NativeEvaluationRunner(self.root/('invalid-'+field+str(value)),config,self.root,lambda p:self.fail('no backend'),lambda r,e:self.fail('no world'),source_commit='synthetic',bundle_sha256='a'*64,gpu_uuid='GPU-synthetic')
    def test_shared_factory_generalizes_only_deployment_not_native_matrix(self):
        from gprme.native_evaluation import make_backend
        for method in ('SCALAR_EVOLUTION','FIXED_LLM'):
            policy={'method':method,'genome':self.genome,'generation_seed':9}
            with patch('gprme.native_evaluation.VLLMBackend') as factory:
                backend=make_backend(policy,self.config['execution'],'unused-local-model',self.root)
                self.assertEqual(backend.name,method);self.assertEqual(factory.call_args.kwargs,{'concurrency':2,'seed':9})
        self.selection['policies'][0]['method']='SCALAR_EVOLUTION';self.save_inputs()
        with self.assertRaisesRegex(ValueError,'unsupported selected method'):validate_inputs(self.config,self.root,fixture=True)

    def test_missing_raw_completion_is_unresolved_charged_and_unsealed(self):
        from gprme.native_evaluation import reconcile_request_evidence
        life=[{'event':'submitted','request_id':'r-1'},{'event':'dispatch_intent','request_id':'r-1'}]
        usage=reconcile_request_evidence([],life);self.assertEqual(usage['requests'],1);self.assertFalse(usage['complete']);self.assertEqual(usage['unresolved_request_ids'],['r-1'])
        raw=[{'request_id':'r-1','server_request':True,'prompt_tokens':30,'completion_tokens':8}]
        self.assertTrue(reconcile_request_evidence(raw,life)['complete'])
        self.assertFalse(reconcile_request_evidence(raw+raw,life)['complete'])
        class MissingRaw(FixtureBackend):
            def close(self):
                self.lifecycle_records.append({'event':'submitted','request_id':'synthetic-r-1'})
                self.lifecycle_records.append({'event':'dispatch_intent','request_id':'synthetic-r-1'})
        r=self.runner(factory=lambda p:MissingRaw(lambda c:plan(c['time'],('wait',[]))))
        with self.assertRaisesRegex(RuntimeError,'retained'):r.run()
        job=r.store.root/r.specification(r.rows[0]).key;event=r.store._events(job)[-1]
        self.assertEqual(event['costs']['requests'],1);self.assertFalse((job/'complete.json').exists())
    def test_native_artifact_hash_error_still_settles_known_costs(self):
        native=self.root/'synthetic-native';native.mkdir();(native/'native.dat').write_text('synthetic fixture')
        def factory(row,engine):
            w=world_from_record(row);w.native_run_path=str(native.relative_to(ROOT));return w
        original=checksum
        def broken(path):
            if Path(path).name=='native.dat':raise OSError('synthetic raw artifact IO failure')
            return original(path)
        r=self.runner(world_factory=factory)
        with patch('gprme.native_evaluation.checksum',side_effect=broken):
            with self.assertRaisesRegex(RuntimeError,'retained'):r.run()
        spec=r.specification(r.rows[0]);event=r.store._events(r.store.root/spec.key)[-1]
        self.assertEqual(event['event'],'infrastructure_failure');self.assertGreater(event['costs']['cpu_seconds'],0)
        settlement=next((r.root/'episodes'/spec.key).glob('*/settlement.json'));value=json.loads(settlement.read_text())
        self.assertIn('native_artifact_discovery',[x['stage'] for x in value['cleanup_errors']])

    def test_mappo_actor_load_uses_cpu_and_no_training_critic(self):
        import gzip,torch
        from gprme.mappo import ActorCritic
        from gprme.native_evaluation import make_backend
        torch.set_num_threads(1);model=ActorCritic()
        checkpoint=self.root/'synthetic-actor.pt.gz'
        with gzip.open(checkpoint,'wb') as f:torch.save({'contract':{'synthetic':True,'counter_contract_id':'synthetic-counter'},'model':model.state_dict()},f)
        policy={'method':'MAPPO','genome':self.genome,'generation_seed':31,'training_contract':{'synthetic':True,'counter_contract_id':'synthetic-counter'},'checkpoint':{'path':checkpoint.name,'sha256':checksum(checkpoint)}}
        class Counter:
            contract_id='synthetic-counter'
            def __init__(self,*args):pass
        with patch('transformers.AutoTokenizer.from_pretrained',return_value=object()),patch('gprme.prompting.RuntimePromptCounter',Counter):
            backend=make_backend(policy,self.config['execution'],'synthetic-unused',self.root)
        actor=backend.decide.__self__;self.assertIsNone(actor.training_state)
        context={'agent':{'id':'a0','role':'sampler'},'host':{'id':'h0','position':[5.,20.],'heading':0.,'energy':100.,'requests_remaining':12,'charged_local_slots':1},'time':0.,'tasks':[],'observations':[],'assertions':[],'sent':{},'neighbors':[],'map':{'gateways':{'g0':[5.,20.]}}}
        with patch.object(actor.model,'value',side_effect=AssertionError('critic called')):
            result=backend.submit(context,'synthetic').result()
        self.assertFalse(result.generated);self.assertEqual(result.prompt_tokens,0);self.assertEqual(next(actor.model.parameters()).device.type,'cpu')
        checkpoint.write_bytes(b'changed')
        with patch('transformers.AutoTokenizer.from_pretrained',return_value=object()),patch('gprme.prompting.RuntimePromptCounter',Counter):
            with self.assertRaisesRegex(ValueError,'changed'):make_backend(policy,self.config['execution'],'synthetic-unused',self.root)

    def test_reference_escape_and_source_bundle_tamper_rejected(self):
        with self.assertRaisesRegex(ValueError,'inside'):reference(self.root,{'path':'../outside','sha256':'a'*64})
        path=ROOT/'scripts/run_native_fidelity.py';spec=importlib.util.spec_from_file_location('native_script',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
        # Input refs are relative to the project in a captured fixture config.
        def prefix(value):
            if isinstance(value,dict):
                if set(value)=={'path','sha256'}:value['path']=str(self.root.relative_to(ROOT)/value['path'])
                else:
                    for child in value.values():prefix(child)
            elif isinstance(value,list):
                for child in value:prefix(child)
        selection=copy.deepcopy(self.selection);prefix(selection);self.config['selection_manifest']=self.ref('capture-selection.json',selection)
        self.config['selection_manifest']['path']=str(self.root.relative_to(ROOT)/'capture-selection.json');self.config['world_manifest']['path']=str(self.root.relative_to(ROOT)/'worlds.json')
        config=self.root/'capture.json';config.write_text(json.dumps(self.config));bundle=self.root/'bundle'
        result=module.prepare(config,bundle,ROOT/'data/manifests/local_installation.json',fixture=True);self.assertTrue(result['fixture']);module.check_bundle(bundle)
        (bundle/'source/gprme/native_evaluation.py').write_text('# changed')
        with self.assertRaisesRegex(ValueError,'checksum'):module.check_bundle(bundle)

if __name__=='__main__':unittest.main()
