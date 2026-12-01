"""Frozen ordinary native-fidelity evaluation; no tuning, probes or snapshots.

Actual execution requires selected policies, independently frozen explicit
worlds and pinned native dependencies. Fixtures exercise orchestration only.
"""
from dataclasses import asdict
from pathlib import Path
import copy,json,math,resource,shutil,time
from .fixed_llm_tuning import require,write_new,checksum,artifacts,verify_artifacts
from .jobs import JobSpec,JobStore
from .schema import compile_genome,digest,Task
from .world import World,Body
from .engine import Engine
from .compressed_evidence import CompressedDurableRecords
from .inference_journal import CompletionJournal,JournaledBackend
from .serving import VLLMBackend,FixtureBackend
from .protocol import require_frozen
from .request_evidence import reconcile_request_evidence

ENGINES=('motor_bounded_vmas_v3','calibrated_gazebo_v3')
HOST_REMOVAL_ENGINES=('motor_bounded_vmas_v3','host_removal_gazebo_v4')

def engine_pair(config):
    schema=config.get('schema')
    require(schema in ('selected_native_fidelity_v1','selected_native_fidelity_v2'),'unknown native evaluation schema')
    return HOST_REMOVAL_ENGINES if schema=='selected_native_fidelity_v2' else ENGINES
FEATURES={'turning_obstacles','sensing','relay_removal','delayed_decisions'}


def reference(root,ref):
    require(isinstance(ref,dict) and set(ref)=={'path','sha256'},'exact file reference required')
    root=Path(root).resolve();requested=Path(ref['path'])
    if requested.is_absolute() and root not in requested.resolve().parents:
        mapping=root/'reference_origin.json'
        require(mapping.is_file(),'absolute reference is outside declared root')
        origin=json.loads(mapping.read_text())
        require(set(origin)=={'schema','project_root'} and origin['schema']=='gprme.immutable_input_origin.v1','captured reference origin invalid')
        try:requested=requested.resolve().relative_to(Path(origin['project_root']).resolve())
        except ValueError:raise ValueError('absolute reference escapes captured original project')
    path=(root/requested).resolve()
    require(root in path.parents and path.is_file(),'reference must be inside declared root')
    require(checksum(path)==ref['sha256'],'referenced bytes changed: '+ref['path'])
    return path


def document(root,ref):return json.loads(reference(root,ref).read_text())


def seed_inventory(value):
    result=set()
    if isinstance(value,dict):
        for key,item in value.items():
            if key in ('seed','world_seed') and type(item) is int:result.add(item)
            elif key in ('seeds','world_seeds','transfer_seeds') and isinstance(item,list):
                result.update(x for x in item if type(x) is int)
            result.update(seed_inventory(item))
    elif isinstance(value,list):
        for item in value:result.update(seed_inventory(item))
    return result


def world_from_record(record):
    """Explicit world bytes, never a guessed seed or newly sampled layout."""
    s=record['world'];allowed={'seed','bodies','tasks','horizon','dt','stopped_speed_tolerance',
        'gateways','obstacles','partition','additional_cuts','loss','delay','bias','host_failure'}
    require(set(s)==allowed,'explicit complete world specification required')
    kwargs=copy.deepcopy(s);kwargs['bodies']=[Body(**x) for x in kwargs['bodies']];kwargs['tasks']=[Task(**x) for x in kwargs['tasks']]
    for key in ('obstacles','delay'):
        kwargs[key]=tuple(tuple(x) if isinstance(x,list) else x for x in kwargs[key])
    return World(**kwargs)


def validate_inputs(config,root,*,fixture=False):
    engines=engine_pair(config)
    require(config['engines']==list(engines),'native engine pair changed')
    require(config['timing_mode']=='measured_wall_clock','native generative comparison requires measured wall timing')
    require(config.get('snapshots') is False and config.get('probes') is False,'ordinary-only native runner')
    require(config.get('automatic_retry') is False,'no implicit native retry')
    e=config['execution']
    require(e['concurrency']==2 and e['context_tokens']==4096 and e['runtime_output_cap']==192 and e['runtime_prompt_cap']==3904 and e['temperature']==.7 and e['top_p']==.8 and e['top_k']==20 and e['enable_thinking'] is False and e['runtime_contract_revision']=='private_plan_v4','common actual runtime caps/contract changed')
    selection=document(root,config.get('selection_manifest'));bank=document(root,config.get('world_manifest'))
    require(selection.get('status')=='frozen_selected_methods','selected methods must already be frozen')
    require(bank.get('status')=='frozen_before_native_outcomes','independent worlds must already be frozen')
    require(selection.get('evidence_class')==('synthetic_test_fixture' if fixture else 'actual_development_selection'),'selection evidence class mismatch')
    require(bank.get('evidence_class')==('synthetic_test_fixture' if fixture else 'independent_native_world_design'),'world evidence class mismatch')
    worlds=bank['worlds'];policies=selection['policies'];by_id={x['id']:x for x in worlds}
    require(len(by_id)==len(worlds) and len({x['world']['seed'] for x in worlds})==len(worlds),'world identities/seeds must be unique')
    excluded=set();exclusion_kinds=set()
    for entry in bank['independence_evidence']:
        excluded|=seed_inventory(document(root,entry['reference']));exclusion_kinds.add(entry['scope'])
    require(not excluded & {x['world']['seed'] for x in worlds},'native world seed overlaps declared excluded bank')
    seen=set();features=set()
    for row in worlds:
        world=world_from_record(row)
        require(row['world_sha256']==digest(row['world']),'world contents differ from freeze')
        require(world.dt==.1 and world.stopped_speed_tolerance==.001,'shared physical controller changed')
        require(world.tasks and len({t.id for t in world.tasks})==len(world.tasks),'nonempty unique tasks required')
        require(all(b.alive and b.speed==0 for b in world.bodies),'initial native bodies must be live and stationary')
        require(len({b.id for b in world.bodies})==len(world.bodies),'duplicate physical body')
        require(all(world.free(b.x,b.y) for b in world.bodies),'invalid initial body geometry')
        require(all(math.dist((b.x,b.y),(o.x,o.y))>=.5 for i,b in enumerate(world.bodies) for o in world.bodies[i+1:]),'initial body overlap')
        require(set(row['coverage'])<=FEATURES,'unknown declared diagnostic feature');features|=set(row['coverage'])
        if 'relay_removal' in row['coverage']:require(world.host_failure is not None,'relay removal must declare physical host failure')
        if 'turning_obstacles' in row['coverage']:require(world.obstacles,'obstacle coverage lacks geometry')
    for policy in policies:
        key=(policy['method'],policy['policy_seed']);require(key not in seen,'duplicate policy identity');seen.add(key)
        require(policy['method'] in ('FULL','ORDINARY_QD','CLASSICAL','MAPPO'),'unsupported selected method')
        require(compile_genome(policy['genome'])==policy['genome'] and digest(policy['genome'])==policy['genome_sha256'],'selected genome changed')
        evidence=document(root,policy['selection_evidence'])
        if config['schema']=='selected_native_fidelity_v2':
            from .selection_identity import canonical_selected_policy
            canonical_selected_policy(policy,read_reference=lambda ref:document(root,ref),fixture=fixture)
        require(evidence['method']==policy['method'] and evidence['policy_seed']==policy['policy_seed'] and evidence['selected_genome_sha256']==policy['genome_sha256'],'selection receipt differs')
        require(evidence['selection_split']=='VALIDATION' and evidence['status']=='selected_frozen','development-only frozen selection receipt required')
        require(type(policy['generation_seed']) is int and policy['generation_seed']>=0,'explicit paired generation/action RNG seed required')
        if policy['method']=='CLASSICAL':
            from .baselines import ClassicalConfig
            ClassicalConfig(**policy['classical_config'])
            require(policy['policy_seed']==0 and policy['generation_seed']==0,'deterministic comparator uses one sentinel seed')
        if policy['method']=='MAPPO':
            reference(root,policy['checkpoint']);meta=document(root,policy['checkpoint_metadata'])
            require(meta['sha256']==policy['checkpoint']['sha256'] and meta['contract']==policy['training_contract'],'MAPPO checkpoint contract mismatch')
            require(policy['deployment_mappo_sha256']==checksum(Path(__file__).with_name('mappo.py')),'MAPPO actor representation changed')
            training=document(root,policy['training_bundle'])
            require(policy['training_bundle']['sha256']==policy['training_contract']['common_bundle_manifest_sha256'] and training['source_digest']==policy['training_contract']['source_digest'] and training['source_sha256']['mappo.py']==policy['deployment_mappo_sha256'],'MAPPO training/deployment source binding differs')
            require(document(root,policy['training_genome'])==policy['genome'] and policy['training_genome']['sha256']==policy['training_contract']['genome_sha256'],'MAPPO selected retrieval/genome differs from training')
            require(policy['training_contract']['seed']==policy['policy_seed'] and policy['training_contract']['target_joint_transitions']>=2000000 and meta['progress']['joint_transitions']>=policy['training_contract']['target_joint_transitions'] and meta['pending_decisions']==0,'MAPPO training budget/update boundary incomplete')
    if not fixture:
        installation=document(root,config.get('installation'))
        require(installation.get('status')=='local_server_ready' and installation['gpu_uuid']==config.get('gpu_uuid'),'frozen native installation/GPU differs')
        require(len(worlds)==12 and sum(len(x['world']['bodies'])==4 for x in worlds)==6 and sum(len(x['world']['bodies'])==8 for x in worlds)==6,'exact six4-body plus six8-body worlds required')
        require(all(x['world']['horizon']==180 for x in worlds),'original diagnostic horizon is180seconds')
        require(features==FEATURES,'original four native diagnostic features must remain declared')
        require({'training','selection','native_development','other_diagnostics','confirmatory'}<=exclusion_kinds,'complete independent-world exclusion evidence required')
        for method in ('FULL','ORDINARY_QD'):
            order=selection['registered_policy_seed_order'][method]
            require(len(order)>=2 and len(set(order))==len(order),'registered policy seed order required')
            require([x['policy_seed'] for x in policies if x['method']==method]==order[:2],'use first two registered method seeds')
        comparator=selection['conventional_comparator'];require(comparator in ('CLASSICAL','MAPPO'),'selected conventional comparator required')
        require({x['method'] for x in policies}=={'FULL','ORDINARY_QD',comparator},'matrix must include selected comparator only')
        selected=[x['policy_seed'] for x in policies if x['method']==comparator]
        if comparator=='MAPPO':
            order=selection['registered_policy_seed_order']['MAPPO']
            require(len(order)>=2 and len(set(order))==len(order),'two registered MAPPO policy seeds required')
        require(selected==([0] if comparator=='CLASSICAL' else selection['registered_policy_seed_order']['MAPPO'][:2]),'conventional seed multiplicity differs')
    rows=[]
    for wi,world in enumerate(worlds):
        for pi,policy in enumerate(policies):
            for engine in (engines if (wi+pi)%2==0 else tuple(reversed(engines))):
                rows.append({'world_id':world['id'],'method':policy['method'],'policy_seed':policy['policy_seed'],
                    'generation_seed':policy['generation_seed'],'engine':engine,'genome_sha256':policy['genome_sha256']})
    generative=[r for r in rows if r['method'] in ('FULL','ORDINARY_QD')]
    ceiling=sum(12*len(by_id[r['world_id']]['world']['bodies']) for r in generative)
    if not fixture:require(len(generative)==96 and ceiling==6912,'original96episode matrix changed')
    return selection,bank,rows


def frozen_native_protocol(config,root,rows):
    protocol=document(root,config.get('frozen_protocol'))
    require_frozen(protocol)
    require(protocol['model_revision']==config['execution']['model_revision'] and protocol['tokenizer_revision']==config['execution']['tokenizer_revision'],'native model differs from global freeze')
    design={k:v for k,v in config.items() if k!='frozen_protocol'}
    require(protocol.get('native_design_sha256')==digest(design),'frozen native design mismatch')
    require(protocol.get('native_matrix_sha256')==digest(rows),'frozen native matrix mismatch')
    actual={p.name:checksum(p) for p in sorted(Path(__file__).resolve().parent.glob('*.py'))}
    require(protocol.get('native_source_sha256')==actual,'frozen native source inventory mismatch')
    return protocol


def validate_capabilities(config,bank,root=None):
    # Capability evidence permits preparation only; full protocol and selected
    # policy/world/resource/installation gates remain independent requirements.
    engines=engine_pair(config)
    if engines==ENGINES:
        require(all(x['world']['host_failure'] is None for x in bank['worlds']),
            'Gazebo physical host removal unsupported in preserved v3; cannot execute original relay-removal suite')
    else:
        require(root is not None,'capability evidence root required')
        capability=document(root,config.get('host_removal_capability'))
        require(capability.get('schema')=='gprme.native_host_removal_capability.v1' and capability.get('status')=='independently_audited_api_and_lifecycle_capability','reviewed host-removal capability required')
        require(capability['full_selected_fidelity_passed'] is False,'development capability cannot substitute selected-policy fidelity')
        api_audit=document(root,capability['api_audit']);api=document(root,capability['api_outcome'])
        life_audit=document(root,capability['lifecycle_audit']);life=document(root,capability['lifecycle_outcome'])
        require(api_audit['status']=='passed_independent_artifact_audit' and api_audit['manifest_sha256']==capability['api_outcome']['sha256'] and api['all_cases_passed'] and len(api['rows'])==3,'complete audited native API cases required')
        require(life_audit['status']=='passed_independent_lifecycle_artifact_audit' and life_audit['manifest_sha256']==capability['lifecycle_outcome']['sha256'] and life['all_cases_passed'] and life_audit['total_physics_ticks']==180,'complete audited three-engine lifecycle cases required')
        contract=document(root,capability['lifecycle_contract'])
        require(life['contract_sha256']==capability['lifecycle_contract']['sha256'],'lifecycle executed contract differs')
        require(capability['runtime_source_sha256']=={k:v for k,v in contract['source_sha256'].items() if k.startswith('src/gprme/')},'capability source inventory differs from executed lifecycle contract')
        for name,expected in capability['runtime_source_sha256'].items():
            require(checksum(Path(__file__).with_name(Path(name).name))==expected,'executed native capability source changed: '+name)
        require(capability['backend_identities']=={k:v for k,v in contract['backend_identities'].items() if k!='reference'},'capability backend identity differs from executed contract')
        require(config['backend_identities']==capability['backend_identities'],'frozen native backend differs from audited capability')
    require(set(config['backend_identities'])==set(engines),'frozen native backend identities required')


def verify_native_files(root,manifest):
    require(manifest.get('status')=='frozen_native_dependencies','native dependency inventory must be frozen')
    require(set(x['root'] for x in manifest['inventories'])=={'cache/fidelity_packages/vmas','cache/gazebo/root'},'complete local native prefixes required')
    for inventory in manifest['inventories']:
        base=Path(root)/inventory['root']
        files={str(p.relative_to(base)):checksum(p) for p in sorted(base.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
        require(files==inventory['file_sha256'],'native installed dependency inventory changed')


class ConventionalBackend(FixtureBackend):
    """Actual selected local policy, not a generated-response fixture."""
    def __init__(self,decide,method,counter,genome):
        super().__init__(decide);self.name=method;self.context_token_counter=counter;self.genome=genome
        self.raw_records=[];self.lifecycle_records=[]
    def snapshot_contract(self):raise ValueError('ordinary native evaluator has no snapshot capability')


def make_backend(policy,execution,model_path,inputs):
    # Shared deployment factory; native matrix validation remains FULL/ORDINARY_QD.
    require(policy['method'] in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM','CLASSICAL','MAPPO'),'unknown selected deployment method')
    if policy['method'] in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM'):
        raw=VLLMBackend(execution['endpoint'],execution['model'],execution['model_revision'],model_path,
            execution['tokenizer_revision'],policy['genome'],concurrency=2,seed=policy['generation_seed'])
        raw.name=policy['method'];return raw
    from transformers import AutoTokenizer
    from .prompting import RuntimePromptCounter
    tokenizer=AutoTokenizer.from_pretrained(model_path,local_files_only=True,revision=execution['tokenizer_revision'])
    counter=RuntimePromptCounter(tokenizer,policy['genome'],execution['tokenizer_revision'])
    if policy['method']=='CLASSICAL':
        from .baselines import ClassicalConfig,TunableClassical
        actor=TunableClassical(ClassicalConfig(**policy['classical_config']))
    else:
        import gzip,torch
        from .mappo import ActorCritic,MAPPOController
        path=reference(inputs,policy['checkpoint'])
        # Only checksum-bound, project-created local training files are allowed.
        with gzip.open(path,'rb') as stream:payload=torch.load(stream,map_location='cpu',weights_only=False)
        require(payload['contract']==policy['training_contract'],'checkpoint payload contract changed')
        model=ActorCritic();expected=model.state_dict()
        require(set(expected)==set(payload['model']) and all(expected[k].shape==payload['model'][k].shape and torch.isfinite(payload['model'][k]).all() for k in expected),'invalid actor checkpoint tensors')
        model.load_state_dict(payload['model']);model.eval()
        require(counter.contract_id==policy['training_contract']['counter_contract_id'],'MAPPO deployment context projection differs from training')
        actor=MAPPOController(model,policy['genome']['roles'],seed=policy['generation_seed'])
        require(actor.training_state is None,'central critic prohibited at deployment')
    return ConventionalBackend(actor.decide,policy['method'],counter,policy['genome'])


def adapt_world(record,engine,worker_path):
    base=world_from_record(record)
    if engine==ENGINES[0]:
        from .fidelity_vmas_v3 import MotorBoundedVmasWorld
        return MotorBoundedVmasWorld.from_world(base)
    if engine==HOST_REMOVAL_ENGINES[1]:
        from .fidelity_gazebo_v4 import HostRemovalGazeboWorld
        return HostRemovalGazeboWorld.from_world(base,worker_path=worker_path)
    require(engine==ENGINES[1],'unknown native engine')
    from .fidelity_gazebo_v3 import CalibratedGazeboWorld
    return CalibratedGazeboWorld.from_world(base,worker_path=worker_path)


def physical_record(world,now):
    positions={**world.gateways,**{b.id:(b.x,b.y) for b in world.bodies if b.alive and b.energy>0}}
    names=sorted(positions)
    links=[[a,b] for i,a in enumerate(names) for b in names[i+1:] if world.linked(positions[a],positions[b],now)]
    penetration=0.
    living=[b for b in world.bodies if b.alive]
    for i,b in enumerate(living):
        for o in living[i+1:]:penetration=max(penetration,.5-math.dist((b.x,b.y),(o.x,o.y)))
        for x0,y0,x1,y1 in world.obstacles:
            penetration=max(penetration,.25-math.hypot(b.x-max(x0,min(x1,b.x)),b.y-max(y0,min(y1,b.y))))
    return {'time':now,'phase':'initial_before_any_tick' if now==0 else 'post_native_physics_before_network_and_controller','bodies':{b.id:asdict(b) for b in world.bodies},'native_states':copy.deepcopy(getattr(world,'native_states',{})),
        'native_force_audit':copy.deepcopy(getattr(world,'native_force_audit',None)),
        'radio_geometry_links':links,'maximum_endpoint_penetration_m':max(0.,penetration)}


class NativeEvaluationRunner:
    def __init__(self,root,config,inputs,backend_factory,world_factory,*,source_commit,bundle_sha256,
                 gpu_uuid=None,telemetry_factory=None,fixture=False):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.config=copy.deepcopy(config);self.inputs=Path(inputs)
        self.fixture=fixture;self.selection,self.bank,self.rows=validate_inputs(config,inputs,fixture=fixture)
        self.protocol=None if fixture else frozen_native_protocol(config,inputs,self.rows)
        if not fixture:
            validate_capabilities(config,self.bank,inputs)
            require(type(config['request_allocation']['requests']) is int and config['request_allocation']['requests']>=6912,'explicit native request allocation required')
            require(type(config['gpu_admission_seconds']) in (int,float) and math.isfinite(config['gpu_admission_seconds']) and config['gpu_admission_seconds']>0,'finite GPU admission ceiling required')
            require(type(config['minimum_free_bytes']) is int and config['minimum_free_bytes']>=20*1024**3 and type(config['episode_reservation_seconds']) in (int,float) and math.isfinite(config['episode_reservation_seconds']) and config['episode_reservation_seconds']>=180,'finite native disk/GPU admission guard required')
            require(gpu_uuid==config['gpu_uuid'],'collector GPU differs from frozen installation')
        self.policies={(p['method'],p['policy_seed']):p for p in self.selection['policies']};self.worlds={w['id']:w for w in self.bank['worlds']}
        self.backend_factory=backend_factory;self.world_factory=world_factory;self.source_commit=source_commit;self.bundle_sha256=bundle_sha256
        self.gpu_uuid=gpu_uuid;self.telemetry_factory=telemetry_factory;self.store=JobStore(self.root/'jobs');self.stop_requested=False
    def specification(self,row):
        return JobSpec(row['method'],'FIXTURE' if self.fixture else 'NATIVE_FIDELITY',row['world_id'],0,row['policy_seed'],row['generation_seed'],row['engine'],
            'synthetic_fixture' if self.fixture else 'measured_wall_clock',row['genome_sha256'],
            digest({'config':self.config,'bundle':self.bundle_sha256}) if self.fixture else require_frozen(self.protocol),
            self.config['execution']['model_revision'],self.config['execution']['tokenizer_revision'],self.source_commit)
    def completed(self,spec):
        r=self.store.result(spec);payload=r['metrics'];directory=self.root/'episodes'/spec.key/r['attempt']
        require(json.loads((self.store.root/spec.key/'spec.json').read_text())==asdict(spec) and payload['job']==asdict(spec),'sealed native job mismatch')
        verify_artifacts(directory,payload['artifacts'])
        for path,record in payload['external_native_artifacts'].items():
            require(Path(path).is_file() and checksum(path)==record['sha256'] and Path(path).stat().st_size==record['bytes'],'external native raw artifact changed')
        require(payload['metrics']==json.loads((directory/'metrics.json').read_text()),'sealed native metrics differ')
        require(r['costs']==json.loads((directory/'settlement.json').read_text())['costs'],'sealed native cost join differs')
        status=payload['metrics']['status'];require(status in ('completed','policy_failed'),'failed execution is not a policy result')
        require((r['outcome']=='policy_failure')==(status=='policy_failed') and (r['policy_failure'] is not None)==(status=='policy_failed'),'policy classification join differs')
        return r
    def validate_backend(self,raw,policy):
        if self.fixture:
            require(not raw.generative,'fixture cannot issue actual model work');return
        counter=getattr(raw,'context_token_counter',None);require(counter is not None and getattr(counter,'contract_id',None),'exact shared context budget required')
        if policy['method'] in ('FULL','ORDINARY_QD'):
            require(type(raw) is VLLMBackend and raw.generative,'actual VLLMBackend required')
            expected=self.config['execution'];contract=raw.snapshot_contract();mapping={'revision':'runtime_contract_revision','output_cap':'runtime_output_cap'}
            for key in ('revision','endpoint','model','model_revision','tokenizer_revision','concurrency','context_tokens','output_cap','temperature','top_p','top_k','enable_thinking'):
                require(contract[key]==expected[mapping.get(key,key)],'actual model contract changed: '+key)
            require(contract['seed']==policy['generation_seed'] and contract['genome_sha256']==policy['genome_sha256'],'selected actual policy/seed changed')
            require(contract.get('context_counter_id')==counter.contract_id,'transport/shared projection identity differs')
            require(getattr(raw,'timing_mode',None) is None,'native comparison forbids virtual timing')
        else:require(type(raw) is ConventionalBackend and not raw.generative,'selected conventional local backend required')
    def episode(self,row,spec,attempt):
        directory=self.root/'episodes'/spec.key/attempt;directory.mkdir(parents=True)
        policy=self.policies[(row['method'],row['policy_seed'])];world_record=self.worlds[row['world_id']]
        write_new(directory/'declaration.json',{'job':asdict(spec),'policy':policy,'world':world_record,'row':row,'ordinary_only':True})
        world=raw=engine=journal=telemetry=None;sinks=[];error=None;metrics=None;summary=None;cleanup=[]
        cpu=time.process_time();started=time.monotonic();child_start=resource.getrusage(resource.RUSAGE_CHILDREN);allocation_start=None;allocation_end=None
        try:
            world=self.world_factory(world_record,row['engine'])
            identity={'engine':'synthetic_fixture','native_engine_claim':False} if self.fixture else world.backend_identity()
            if not self.fixture:require(identity==self.config['backend_identities'][row['engine']],'native backend differs from frozen contract')
            write_new(directory/'native_identity.json',identity)
            raw=self.backend_factory(policy);self.validate_backend(raw,policy)
            for field in ('raw_records','lifecycle_records'):
                require(not getattr(raw,field,[]),'backend must be fresh per episode')
                sink=CompressedDurableRecords(directory/(field+'.jsonl.gz'));setattr(raw,field,sink);sinks.append(sink)
            # Ordinary jobs need durable receipts but never restore/fork them.
            journal=CompletionJournal(directory/'inference_journal.jsonl');backend=JournaledBackend(raw,journal,'ordinary')
            engine=Engine(world,backend,genome=policy['genome'],wall_clock=not self.fixture,journal=directory/'ledger.jsonl',context_token_counter=getattr(raw,'context_token_counter',None))
            for field in ('events','requests_log','trajectory'):
                sink=CompressedDurableRecords(directory/(field+'.jsonl.gz'),getattr(engine,field));setattr(engine,field,sink);sinks.append(sink)
            sink=CompressedDurableRecords(directory/'network.jsonl.gz',engine.network.events);engine.network.events=sink;sinks.append(sink)
            trace=CompressedDurableRecords(directory/'physics_ticks.jsonl.gz');sinks.append(trace);trace.append(physical_record(world,0.))
            original_physics=world.physics
            def observed_physics():
                result=original_physics();trace.append(physical_record(world,engine.now));return result
            world.physics=observed_physics
            if not self.fixture:
                require(self.telemetry_factory is not None and self.gpu_uuid,'GPU telemetry required')
                telemetry=self.telemetry_factory(self.gpu_uuid,directory/'telemetry.jsonl.gz',record_factory=CompressedDurableRecords,
                    extra_sample=lambda:{'sim_time':engine.now,'sim_steps':engine.tick_index})
                allocation_start=time.monotonic();telemetry.start()
            metrics=engine.run()
            if self.fixture:metrics.update(evidence_class='synthetic_test_fixture',native_engine_claim=False)
            if not self.fixture:require(metrics['engine']==identity['engine'],'reported native engine changed')
        except BaseException as caught:error=caught
        finally:
            def close_native():
                if world is None:return
                if hasattr(world,'close'):world.close()
                elif not self.fixture and row['engine']==ENGINES[0]:
                    from .fidelity_vmas import clear_native_cache
                    clear_native_cache(world)
            for stage,operation in [('engine_close',lambda:engine.close() if engine else raw.close() if raw else None),
                                    ('native_close',close_native)]:
                try:operation()
                except BaseException as caught:cleanup.append({'stage':stage,'error':repr(caught)});error=error or caught
            if telemetry is not None:
                try:telemetry.stop();summary=telemetry.summary()
                except BaseException as caught:cleanup.append({'stage':'telemetry','error':repr(caught)});error=error or caught
                allocation_end=time.monotonic()
            physical=list(getattr(raw,'raw_records',[]));usage=reconcile_request_evidence(physical,list(getattr(raw,'lifecycle_records',[])));unknown=usage['unresolved_request_ids']
            if not usage['complete'] and error is None:error=AssertionError('request WAL integrity mismatch') if usage['anomalies'] else RuntimeError('unknown actual model usage requires inspection')
            child=resource.getrusage(resource.RUSAGE_CHILDREN)
            costs={'gpu_seconds':summary['allocated_gpu_seconds'] if summary else (allocation_end-allocation_start if allocation_start is not None and allocation_end is not None else 0.),
                'requests':usage['requests'],'input_tokens':usage['input_tokens'],'output_tokens':usage['output_tokens'],
                'cpu_seconds':time.process_time()-cpu,'native_child_cpu_seconds':max(0.,child.ru_utime+child.ru_stime-child_start.ru_utime-child_start.ru_stime),'wall_seconds':time.monotonic()-started}
            for sink in reversed(sinks):
                try:sink.close()
                except BaseException as caught:cleanup.append({'stage':'sink_close','error':repr(caught)});error=error or caught
            if journal is not None:
                try:journal.close()
                except BaseException as caught:cleanup.append({'stage':'journal_close','error':repr(caught)});error=error or caught
            native_artifacts={}
            try:
                if world is not None and getattr(world,'native_run_path',None):
                    project=next(p for p in Path(__file__).resolve().parents if (p/'cache/gazebo').exists())
                    native_dir=(project/world.native_run_path).resolve()
                    require(project/'work' in native_dir.parents,'native raw evidence must remain inside project work')
                    native_artifacts={str(p.resolve()):{'sha256':checksum(p),'bytes':p.stat().st_size} for p in native_dir.rglob('*') if p.is_file()}
            except BaseException as caught:
                cleanup.append({'stage':'native_artifact_discovery','error':repr(caught)});error=error or caught
            write_new(directory/'native_artifacts.json',native_artifacts)
            write_new(directory/'settlement.json',{'costs':costs,'telemetry':summary,'unknown_usage_requests':unknown,'request_evidence_reconciliation':usage,'cleanup_errors':cleanup,
                'error':None if error is None else {'type':type(error).__name__,'message':str(error)},'fixture':self.fixture,
                'cpu_scope':'main process plus separately reaped owned native child; CPU energy unmeasured',
                'gpu_scope':'exclusive stage collector includes drain/native close and loaded-server idle during conventional CPU rows; conventional model calls/tokens remain0; setup outside row intervals retained separately'})
        if metrics is not None:write_new(directory/'metrics.json',metrics)
        status=metrics['status'] if metrics is not None else None
        if error is None and status not in ('completed','policy_failed'):error=RuntimeError('native episode '+str(status))
        if error is not None:
            classification=status if status in ('correctness_failed','execution_failed','infrastructure_failed') else 'correctness_failed' if isinstance(error,AssertionError) else 'infrastructure_failed' if isinstance(error,(OSError,TimeoutError,ConnectionError)) or unknown else 'execution_failed'
            write_new(directory/'failure.json',{'classification':classification,'error':repr(error),'costs':costs,'automatic_retry':False})
            if classification=='infrastructure_failed':self.store.infrastructure_failure(spec,attempt,repr(error),costs)
            else:self.store.execution_failure(spec,attempt,repr(error),costs,classification=classification)
            raise RuntimeError('native attempt retained; no automatic retry: '+str(directory)) from error
        payload={'job':asdict(spec),'row':row,'metrics':metrics,'artifacts':artifacts(directory),
            'external_native_artifacts':native_artifacts,'scope':'synthetic CPU fixture' if self.fixture else 'selected-policy ordinary native diagnostic; not broad physical validation'}
        self.store.finish(spec,attempt,payload,costs,policy_failure={'policy_errors':metrics['policy_errors']} if status=='policy_failed' else None)
        return self.completed(spec)
    def run(self,*,resume_sealed=False):
        identity={'configuration':self.config,'bundle_sha256':self.bundle_sha256};declaration=self.root/'configuration.json'
        if declaration.exists():require(resume_sealed and json.loads(declaration.read_text())==identity,'explicit unchanged sealed-only resume required')
        else:write_new(declaration,identity)
        results=[]
        for row in self.rows:
            spec=self.specification(row);job=self.store.root/spec.key
            if (job/'complete.json').exists():
                require(resume_sealed,'explicit sealed-only resume required');results.append(self.completed(spec));continue
            if (job/'result.json').exists():raise RuntimeError('unsealed native result requires explicit reconciliation')
            if (job/'attempts.jsonl').exists():raise RuntimeError('unresolved native attempt requires inspection')
            gpu=sum(r['costs']['gpu_seconds'] for r in results)
            if self.stop_requested or (not self.fixture and (shutil.disk_usage(self.root).free<self.config['minimum_free_bytes'] or gpu+self.config['episode_reservation_seconds']>self.config['gpu_admission_seconds'])):
                return {'status':'stopped_at_episode_boundary','completed_rows':len(results),'full_matrix_completed':False,'selection':None}
            attempt=self.store.begin(spec,protocol=self.protocol);results.append(self.episode(row,spec,attempt))
        return {'status':'complete_ordinary_native_matrix','completed_rows':len(results),'full_matrix_completed':True,
            'fixture':self.fixture,'actual_model_calls':sum(r['costs']['requests'] for r in results),'selection':None,
            'full_fidelity_gate_passed':False,'limits':['ordinary episodes only; no native snapshots/probes','native endpoint chords are not continuous path lengths','Gazebo motor forces unmeasured; VMAS angular motor torque not capped','comparative results require separate independent artifact/ranking audit']}
