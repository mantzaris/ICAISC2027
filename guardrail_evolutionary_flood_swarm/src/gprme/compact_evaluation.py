"""Complete reduced-study evaluation, with separate frozen namespaces and WAL.

Every actual policy comes from sealed development or budget-selected training.
The original full-study selection/native gates are neither invoked nor asserted.
"""
from copy import deepcopy
from dataclasses import asdict,replace
from pathlib import Path
import fcntl,json,os,resource,shutil,time
from .aggregate import sha,reference,checked
from .compact_scope import protocol,require,require_job_freeze
from .schema import digest,compile_runtime_genome
from .search import Search,canonical_hash
from .jobs import JobSpec,JobStore
from .orchestration import once,read
from .fixed_llm_tuning import artifacts,verify_artifacts,write_new
from .selection import exact_completion_mean,ValidationAttemptError
from .selection_evaluation import ValidationWorker
from .native_evaluation import world_from_record,adapt_world
from .engine import Engine

ARM={'base':'full','replication_disabled':'no_replication','private_memory_disabled':'no_private_memory','role_changes_disabled':'no_role_changes'}
GEN=('FULL','ORDINARY_QD','SCALAR_EVOLUTION','FIXED_LLM')
PHASES=('validation','test','mechanism','scaling','native','transfer')


def policy_key(p):return p['method']+':'+str(p['policy_seed'])


def runtime_seed(phase,policy,world_index):
    """Disjoint1024-request ranges; searched methods intentionally share per row."""
    phase_index=PHASES.index(phase)
    cohort=(policy['policy_seed']-3100) if policy['method'] in GEN[:3] else 10 if policy['method']=='FIXED_LLM' else 20+(policy['policy_seed']-3100) if policy['method']=='MAPPO' else 30
    return 0 if policy['method']=='CLASSICAL' else 1500000000+phase_index*10000000+cohort*200000+world_index*2048


def make_row(config,phase,key,policy,world_id,world_index,*,engine='cpu_reference_v1',condition='base'):
    seed=runtime_seed(phase,policy,world_index)
    spec=JobSpec(policy['method'],'COMPACT_'+phase.upper(),world_id+'|'+condition,0,policy['policy_seed'],seed,engine,
        'measured_wall_clock' if policy['method'] in GEN else 'reference',policy['genome_sha256'],'BOUND_AT_FREEZE',
        config['worker_contract']['execution']['model_revision'],config['worker_contract']['execution']['tokenizer_revision'],config['source_commit'])
    return {'phase':phase,'policy_key':key,'policy_sha256':digest(policy),'world_id':world_id,'condition':condition,'job':asdict(spec)}


def evaluation_rows(config,policies):
    out=[];worlds=config['world_registry']['worlds']
    for phase in PHASES[1:]:
        ids=config['world_registry']['phase_order'][phase]
        for i,wid in enumerate(ids):
            if phase=='test':keys=list(policies)
            elif phase=='mechanism':keys=['FULL:3100']
            elif phase in ('scaling','transfer'):keys=['FULL:3100','FIXED_LLM:0','CLASSICAL:0']
            else:keys=['FULL:3100','ORDINARY_QD:3100']
            for key in keys:
                conditions=list(ARM) if phase=='mechanism' else ['base']
                engines=config['native_engines'] if phase=='native' else ['cpu_reference_v1']
                for condition in conditions:
                    for engine in engines:out.append(make_row(config,phase,key,policies[key],wid,i,engine=engine,condition=condition))
    counts={phase:sum(r['phase']==phase for r in out) for phase in PHASES[1:]}
    require(counts=={'test':80,'mechanism':16,'scaling':24,'native':16,'transfer':12},'declared compact matrix counts changed')
    return out


def freeze_matrix(config,root,rows,policies,kind,provenance):
    root=Path(root);matrix={'schema':'gprme.compact_matrix.v1','phase':kind,'jobs':rows,'policies':policies,
        'world_registry_sha256':digest(config['world_registry']),'provenance':provenance}
    once(root/'matrix.json',matrix)
    f={'schema':'gprme.compact_'+kind+'_freeze.v1','status':'FROZEN','confirmatory':False,
        'compact_protocol':config['compact_protocol'],'matrix':reference(root/'matrix.json'),
        'configuration_sha256':digest(config),'source_commit':config['source_commit'],
        'model_revision':config['worker_contract']['execution']['model_revision'],
        'tokenizer_revision':config['worker_contract']['execution']['tokenizer_revision'],
        'usgs_data_manifest_sha256':config['usgs_manifest']['sha256'],
        'scope':'Prospective compact exploratory matrix; does not pass or replace original confirmatory gates.'}
    f['protocol_hash']=digest(f);once(root/'freeze.json',f)
    for row in rows:require_job_freeze(f,JobSpec(**dict(row['job'],protocol_hash=f['protocol_hash'])))
    return f,matrix


def sealed_candidates(config):
    queue=checked(config['search_queue']);state=read(Path(config['search_queue']['path']).parent/'queue_state.json')
    require(state['status']=='all_six_compact_searches_completed' and state['queue_sha256']==config['search_queue']['sha256'],'all six search cohorts must close before selection')
    candidates={};groups={};lineage=[]
    for entry in queue['items']:
        directory=Path(entry['directory']);completion=read(directory/'compact_search_complete.json')
        require(completion['status']=='completed_six_attempt_compact_search','compact search incomplete')
        cfg=checked(completion['configuration']);checkpoint=checked(completion['final_checkpoint']);cost=checked(completion['costs'])
        require(not cost['unknown'] and len(checkpoint['search']['history'])==6,'unsettled or truncated search')
        search=Search.from_state(checkpoint['search']);require(search.pending is None,'unresolved candidate')
        finalists=search.finalists(2);require(bool(finalists),'empty search result is retained; no substitute policy permitted')
        group=cfg['method']+':'+str(cfg['policy_seed']);groups[group]=[]
        for candidate in finalists:
            key=group+':'+candidate.genome_hash
            p={'method':cfg['method'],'policy_seed':cfg['policy_seed'],'genome':candidate.genome,'genome_sha256':candidate.genome_hash,
                'training_kind':'compact_six_attempt_search','search_completion':reference(directory/'compact_search_complete.json')}
            require(digest(p['genome'])==p['genome_sha256'],'candidate bytes changed');candidates[key]=p;groups[group].append(key)
        lineage.append(reference(directory/'compact_search_complete.json'))
    require(len(groups)==6,'six prospective groups required')
    return candidates,groups,lineage


class CompactWorker(ValidationWorker):
    def execute_compact(self,row,spec,attempt,directory,policy,world_record,freeze_path):
        directory=Path(directory);owned={};child0=resource.getrusage(resource.RUSAGE_CHILDREN)
        project=self.inputs_root
        def close_world():
            world=owned.get('world')
            if world is None or owned.get('close_attempted'):return
            owned['close_attempted']=True
            try:
                if hasattr(world,'close'):world.close()
                elif spec.engine=='motor_bounded_vmas_v3':
                    from .fidelity_vmas import clear_native_cache
                    clear_native_cache(world)
            except BaseException as error:
                owned['close_error']={'type':type(error).__name__,'message':str(error)};raise
            else:owned['closed']=True
        class ManagedEngine(Engine):
            def close(self):
                try:super().close()
                finally:close_world()
        def build(wrapped,raw,out):
            if spec.engine!='cpu_reference_v1':
                worker=self.config['workers']['gazebo_world_worker_v4.py']['path']
                require(sha(worker)==self.config['workers']['gazebo_world_worker_v4.py']['sha256'],'native worker source changed')
                world=adapt_world(world_record,spec.engine,worker);owned['world']=world
                identity=world.backend_identity();require(identity==self.config['native_backend_identities'][spec.engine],'actual native backend differs')
                if spec.engine=='host_removal_gazebo_v4':world.evidence_owner={'case':spec.key,'native_paths_journal':str(out/'native-paths.jsonl')}
                write_new(out/'native_identity.json',identity)
            else:
                world=world_from_record(world_record);owned['world']=world
                if row['phase']=='transfer':
                    from .replay import ReplayWorld,load_replay
                    require(sha(project/'data/manifests/usgs_data_manifest.json')==self.config['usgs_manifest']['sha256'],'USGS dataset changed')
                    replay=load_replay(project,world_record['event_id'],simulation_horizon=180.,frozen_protocol_path=freeze_path)
                    world=ReplayWorld.from_world(world,replay);owned['world']=world
                    write_new(out/'replay_identity.json',{'event_id':replay.event_id,'manifest_sha256':replay.data_manifest_sha256,'records_sha256':replay.records_sha256,'time_rule':'causal_previous_only','uniform_spatial_forcing':True})
            return ManagedEngine(world,wrapped,genome=policy['genome'],wall_clock=raw.generative,journal=out/'ledger.jsonl',
                context_token_counter=raw.context_token_counter,mechanism={'arm':ARM[row['condition']],'seed':spec.generation_seed})
        try:
            metrics,costs=self._run(row,spec,attempt,directory,policy,build)
        finally:
            close_world();child=resource.getrusage(resource.RUSAGE_CHILDREN)
            native={};world=owned.get('world')
            if world is not None and getattr(world,'native_run_path',None):
                native_dir=(project/world.native_run_path).resolve();require(project/'work' in native_dir.parents,'native artifact escaped project')
                native={str(p.resolve()):{'sha256':sha(p),'bytes':p.stat().st_size} for p in native_dir.rglob('*') if p.is_file()}
            extra={'native_child_cpu_seconds':max(0.,child.ru_utime+child.ru_stime-child0.ru_utime-child0.ru_stime),'native_artifacts':native,
                'world_closed':owned.get('closed',False),'close_error':owned.get('close_error'),'cpu_energy_joules':None}
            write_new(directory/'compact_native_settlement.json',extra)
        costs=dict(costs,native_child_cpu_seconds=extra['native_child_cpu_seconds'])
        require(metrics['status'] in ('completed','policy_failed'),'nonpolicy execution failure cannot be scored')
        require(metrics['model_requests']<=12*len(world_record['world']['bodies']),'episode exceeded declared per-body request ceiling')
        if self.fixture:metrics.update(evidence_class='synthetic_test_fixture',native_engine_claim=False)
        if spec.engine!='cpu_reference_v1':require(metrics['engine']==self.config['native_backend_identities'][spec.engine]['engine'],'reported native engine differs')
        metrics.update(compact_phase=row['phase'],condition=row['condition'],policy_sha256=digest(policy),world_record_sha256=digest(world_record),confirmatory=False)
        write_new(directory/'metrics.json',metrics)
        return {'metrics':metrics,'row':row,'policy_sha256':digest(policy),'world_record_sha256':digest(world_record),'directory':str(directory),'artifacts':artifacts(directory)},costs


class CompactCoordinator:
    def __init__(self,root,config,freeze,matrix,worker,*,resume=False):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True);self.config=config;self.freeze=freeze;self.matrix=matrix;self.worker=worker;self.resume=resume
        self.store=JobStore(self.root/'jobs')
        require(digest(config)==freeze['configuration_sha256'],'frozen worker configuration differs')
    def completed(self,row):
        spec=JobSpec(**dict(row['job'],protocol_hash=self.freeze['protocol_hash']));directory=self.store.root/spec.key
        if not directory.exists():return None
        require((directory/'complete.json').exists(),'existing unsealed row requires explicit inspection; no auto retry')
        marker=read(directory/'complete.json');result=read(directory/'result.json')
        require(marker['job_key']==spec.key==result['job_key'] and marker['result_sha256']==sha(directory/'result.json'),'completed job receipt changed')
        require(read(directory/'spec.json')==asdict(spec),'sealed job specification changed')
        payload=result['metrics'];require(payload['row']==row,'sealed matrix row changed')
        path=Path(payload['directory']);verify_artifacts(path,payload['artifacts'])
        require(read(path/'metrics.json')==payload['metrics'],'sealed measured metrics changed')
        if payload['metrics']['status']=='data_unavailable':
            availability=checked(self.config['transfer_availability']);world=self.config['world_registry']['worlds'][row['world_id']]
            require(row['phase']=='transfer' and world['data_available'] is False and availability['availability'][world['event_id']] is False,'missing-data row not prospectively registered')
            require(payload['metrics']['completion'] is None and payload['no_policy_execution'] is True,'unavailable event cannot acquire a score')
            require(result['costs']=={'gpu_seconds':0.,'requests':0,'input_tokens':0,'output_tokens':0},'unavailable row cannot claim physical execution')
            return result
        base=read(path/'settlement.json');extra=read(path/'compact_native_settlement.json')
        require(result['costs']==dict(base['costs'],native_child_cpu_seconds=extra['native_child_cpu_seconds']),'physical settlement differs')
        require(not base['unknown_usage_request_ids'] and not base['cleanup_errors'],'unresolved usage cannot be completed')
        for name,item in extra['native_artifacts'].items():require(sha(name)==item['sha256'] and Path(name).stat().st_size==item['bytes'],'external native evidence changed')
        return result
    def prior_costs(self):
        total={'gpu_seconds':0.,'requests':0,'input_tokens':0,'output_tokens':0};queue=checked(self.config['search_queue'])
        for item in queue['items']:
            c=read(Path(item['directory'])/'search/physical_costs.json');require(not c['unknown'],'unknown search work')
            for k in total:total[k]+=c['observed_costs'][k]
        for path in Path(self.config['run_root']).glob('*/episodes/*/*/settlement.json'):
            s=read(path);require(not s['unknown_usage_request_ids'],'unknown runtime usage prevents new work')
            for k in total:total[k]+=s['costs'][k]
        return total
    def run(self):
        results=[];limit=protocol(self.config['compact_protocol'])['resources']
        for row in self.matrix['jobs']:
            prior=self.completed(row)
            if prior is not None:
                require(self.resume,'completed rows require explicit sealed resume');results.append(prior);continue
            require(shutil.disk_usage(self.root).free>=limit['minimum_free_bytes']+256*1024**2,'OS storage reserve prevents next episode')
            totals=self.prior_costs();world=self.config['world_registry']['worlds'][row['world_id']];policy=self.matrix['policies'][row['policy_key']]
            reserve=12*len(world['world']['bodies']) if policy['method'] in GEN else 0
            require(totals['gpu_seconds']+(limit['episode_reservation_seconds'] if reserve else 0)<=limit['gpu_admission_seconds'],'global GPU admission limit')
            require(totals['requests']+reserve<=limit['future_model_request_reserve'],'global request admission limit')
            require(row['policy_sha256']==digest(policy),'frozen policy identity differs')
            spec=JobSpec(**dict(row['job'],protocol_hash=self.freeze['protocol_hash']));require_job_freeze(self.freeze,spec)
            attempt=self.store.begin(spec,protocol=self.freeze);require(attempt is not None,'unexpected already completed row')
            directory=self.root/'episodes'/spec.key/attempt
            try:
                if row['phase']=='transfer' and not world['data_available']:
                    availability=checked(self.config['transfer_availability'])
                    require(availability['availability'][world['event_id']] is False,'unregistered missing data')
                    directory.mkdir(parents=True)
                    metrics={'status':'data_unavailable','completion':None,'confirmatory':False,'event_id':world['event_id'],'coverage_status':world['coverage_status'],'reason':'Frozen acquisition manifest has no eligible series; no substitution and no policy execution.'}
                    write_new(directory/'metrics.json',metrics);write_new(directory/'availability.json',{'declaration':self.config['transfer_availability'],'world_record':world,'policy_sha256':digest(policy),'job':asdict(spec)})
                    payload={'metrics':metrics,'row':row,'policy_sha256':digest(policy),'world_record_sha256':digest(world),'directory':str(directory),'artifacts':artifacts(directory),'no_policy_execution':True}
                    costs={'gpu_seconds':0.,'requests':0,'input_tokens':0,'output_tokens':0}
                else:payload,costs=self.worker.execute_compact(row,spec,attempt,directory,policy,world,self.root/'freeze.json')
                failure=payload['metrics']['policy_errors'] if payload['metrics']['status']=='policy_failed' else None
                self.store.finish(spec,attempt,payload,costs,policy_failure=failure)
            except BaseException as error:
                once(self.root/'requires_inspection.json',{'job_key':spec.key,'attempt':attempt,'directory':str(directory),'error':{'type':type(error).__name__,'message':str(error)},'automatic_retry':False})
                raise
            results.append(self.completed(row))
            print(json.dumps({'phase':row['phase'],'completed':len(results),'total':len(self.matrix['jobs']),'job_key':spec.key}),flush=True)
        once(self.root/'complete.json',{'schema':'gprme.compact_matrix_complete.v1','status':'complete_fixed_compact_matrix','freeze':reference(self.root/'freeze.json'),'rows':len(results),'job_results':[reference(self.store.root/r['job_key']/'result.json') for r in results]})
        return results


def select_policies(config,groups,candidates,results):
    selected={};receipts={}
    for group,keys in groups.items():
        records=[]
        for key in keys:
            rows=[r for r in results if r['metrics']['row']['policy_key']==key]
            require(len(rows)==4,'all four validation rows required for every finalist')
            score=exact_completion_mean([r['metrics']['metrics'] for r in rows]);cost=sum(r['costs']['gpu_seconds'] for r in rows)
            records.append((key,score,cost,candidates[key]['genome_sha256']))
        winner=min(records,key=lambda r:(-r[1],r[2],r[3]))
        selected[group]=deepcopy(candidates[winner[0]])
        receipts[group]={'selection_split':'COMPACT_VALIDATION','criterion':'exact mean ordinary completion; GPU seconds; genome SHA256','selected_candidate_key':winner[0],
            'candidates':[{'key':k,'exact_mean':[s.numerator,s.denominator],'gpu_seconds':c,'genome_sha256':h} for k,s,c,h in records]}
    for key,p in config['baseline_policies'].items():selected[key]=deepcopy(p)
    require(len(selected)==10,'compact selected cohort count changed')
    return selected,receipts
