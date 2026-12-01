#!/usr/bin/env python3
"""CPU MAPPO training with immutable sources and verified episode-boundary resume."""
import argparse
from datetime import datetime,timezone
import fcntl,gzip,hashlib,importlib.util,importlib.metadata,json,os,random,resource,shutil,signal,sys,time
from pathlib import Path
PROJECT=next(p for p in Path(__file__).resolve().parents if (p/'src/gprme').is_dir())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,value):
    with Path(p).open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
def tree_bytes(folder):return sum(p.stat().st_size for p in Path(folder).rglob('*') if p.is_file())
def source_digest(source,runner,config,genome,auxiliary):
    values={**{'src/gprme/'+name:value for name,value in source.items()},'runner':runner,'config':config,'genome':genome,**{'aux:'+name:value for name,value in auxiliary.items()}}
    return hashlib.sha256(json.dumps(values,sort_keys=True).encode()).hexdigest()

def capture_auxiliary(out,cfg):
    sources={'local_model.json':PROJECT/'data/manifests/local_model.json'}
    if cfg.get('development_bank_path'):
        bank=PROJECT/cfg['development_bank_path']
        if sha(bank)!=cfg['development_bank_sha256']:raise ValueError('common development bank changed')
        sources['development_banks.json']=bank
    if cfg.get('evidence_format')=='dictionary_frames_v1':
        path=PROJECT/cfg['evidence_dictionary_manifest_path']
        if sha(path)!=cfg['evidence_dictionary_manifest_sha256']:raise ValueError('dictionary manifest changed')
        catalog=json.loads(path.read_text());sources['evidence_dictionaries.json']=path
        for name,item in catalog['dictionaries'].items():
            source=PROJECT/item['path']
            if sha(source)!=item['sha256']:raise ValueError('dictionary bytes changed')
            sources['dictionaries/'+name+'.bin']=source
    for name,source in sources.items():
        target=out/name;target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(source,target)
    return {name:sha(out/name) for name in sources}

def verify_bundle(bundle):
    bundle=Path(bundle).resolve();meta=json.loads((bundle/'bundle.json').read_text())
    actual={p.name:sha(p) for p in (bundle/'source/gprme').glob('*.py')}
    if actual!=meta['source_sha256']:raise ValueError('common bundle Python source mismatch')
    for name,key in [('train_mappo.py','runner_sha256'),('config.json','config_sha256'),('genome.json','genome_sha256')]:
        if sha(bundle/name)!=meta[key]:raise ValueError('common bundle '+name+' mismatch')
    for name,value in meta['auxiliary_sha256'].items():
        if sha(bundle/name)!=value:raise ValueError('common bundle auxiliary mismatch')
    if source_digest(actual,meta['runner_sha256'],meta['config_sha256'],meta['genome_sha256'],meta['auxiliary_sha256'])!=meta['source_digest']:raise ValueError('common bundle digest mismatch')
    return meta

def reserve_available(cfg,free=None):
    free=shutil.disk_usage(PROJECT).free if free is None else free
    margin=cfg.get('max_concurrent_workers',1)*(cfg.get('per_worker_episode_headroom_bytes',0)+cfg.get('per_worker_checkpoint_headroom_bytes',0))
    return free-margin>=cfg.get('minimum_free_bytes',0)

def resume_directory(checkpoint):
    checkpoint=Path(checkpoint).resolve();allowed=(PROJECT/'work/mappo').resolve()
    if not checkpoint.is_relative_to(allowed):raise ValueError('only project-local training checkpoints can be resumed')
    for parent in checkpoint.parents:
        if (parent/'manifest.json').is_file() and (parent/'source/gprme').is_dir():return parent
    raise ValueError('checkpoint lacks original immutable run manifest')
def verify_sources(out,manifest):
    actual={p.name:sha(p) for p in (out/'source/gprme').glob('*.py')}
    if actual!=manifest['source_sha256']:raise ValueError('archived Python source mismatch')
    for name,key in [('config.json','config_sha256'),('genome.json','genome_sha256'),('train_mappo.py','runner_sha256')]:
        if sha(out/name)!=manifest[key]:raise ValueError('archived '+name+' mismatch')
    if sha(__file__)!=manifest['runner_sha256']:raise ValueError('resume with the exact archived train_mappo.py')
    for name,value in manifest.get('auxiliary_sha256',{}).items():
        if sha(out/name)!=value:raise ValueError('archived auxiliary mismatch')
    if source_digest(actual,manifest['runner_sha256'],manifest['config_sha256'],manifest['genome_sha256'],manifest.get('auxiliary_sha256',{}))!=manifest['source_digest']:raise ValueError('source digest mismatch')

def account_attempts(out):
    from gprme.compressed_evidence import recover_compressed
    complete=[];failed=[];unknown=[];update_cpu=0.;update_wall=0.
    for directory in sorted((out/'segments').glob('*/episode-*')):
        if (directory/'metrics.json').exists():
            row=json.loads((directory/'metrics.json').read_text());complete.append({'path':str(directory.relative_to(out)),'episode':row['episode'],'steps':row['metrics']['physics_steps'],'cpu_seconds':row['cpu_seconds'],'wall_seconds':row['wall_seconds']})
        elif (directory/'failure.json').exists():
            row=json.loads((directory/'failure.json').read_text());failed.append({'path':str(directory.relative_to(out)),'steps':row['partial_joint_transitions'],'cpu_seconds':row['cpu_seconds'],'wall_seconds':row['wall_seconds']})
        else:unknown.append(str(directory.relative_to(out)))
    for curve in (out/'segments').glob('*/learning_curve.jsonl.gz'):
        recovery=recover_compressed(curve)
        if recovery['truncated_tail_bytes']:unknown.append(str(curve.relative_to(out)))
        for row in recovery['records']:
            if row.get('event')=='update':update_cpu+=row['cpu_seconds'];update_wall+=row['wall_seconds']
    duplicates=len(complete)-len({row['episode'] for row in complete})
    return {'completed_episode_attempts':len(complete),'recomputed_completed_episode_attempts':duplicates,'failed_attempts':failed,'unmetered_interrupted_paths':unknown,'known_attempted_joint_transitions':sum(row['steps'] for row in complete+failed),'known_collection_and_update_cpu_seconds':sum(row['cpu_seconds'] for row in complete+failed)+update_cpu,'known_collection_and_update_wall_seconds':sum(row['wall_seconds'] for row in complete+failed)+update_wall,'scope':'All retained attempts, including discarded work after a checkpoint, are counted. Hard-kill unmetered intervals remain unknown; they are never assigned zero. Startup/checkpoint overhead is separate in segment results.'}


_ATTEMPT_STREAM=None
_ATTEMPT_CONTEXT={}
def attempt_event(event,**values):
    if _ATTEMPT_STREAM is not None:
        _ATTEMPT_STREAM.write(json.dumps({'event':event,**_ATTEMPT_CONTEXT,**values},allow_nan=False)+'\n');_ATTEMPT_STREAM.flush();os.fsync(_ATTEMPT_STREAM.fileno())

def monitored_main():
    global _ATTEMPT_STREAM
    if '--execute' not in sys.argv:return main()
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');folder=PROJECT/'work/mappo_setup_attempts';folder.mkdir(exist_ok=True);path=folder/f'{stamp}-{os.getpid()}.jsonl';started=time.monotonic();cpu=time.process_time()
    _ATTEMPT_CONTEXT.update(setup_attempt_path=str(path),runner_sha256=sha(__file__),pid=os.getpid(),argv=sys.argv[1:])
    with path.open('x') as stream:
        _ATTEMPT_STREAM=stream;attempt_event('attempt_started',utc=stamp)
        try:main()
        except BaseException as error:
            attempt_event('attempt_failed',error={'type':type(error).__name__,'message':str(error)},cpu_seconds=time.process_time()-cpu,wall_seconds=time.monotonic()-started);raise
        else:attempt_event('attempt_returned',cpu_seconds=time.process_time()-cpu,wall_seconds=time.monotonic()-started)
        finally:_ATTEMPT_STREAM=None


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');parser.add_argument('--pilot',action='store_true')
    parser.add_argument('--seed',type=int,default=3100);parser.add_argument('--threads',type=int,default=1)
    parser.add_argument('--config',default='configs/mappo_performance_v4.json');parser.add_argument('--resume',type=Path);parser.add_argument('--source-bundle',type=Path);parser.add_argument('--bundle-sha256')
    parser.add_argument('--stop-after-episodes',type=int,default=0)
    args=parser.parse_args();process_start=time.monotonic();process_cpu=time.process_time()
    stop_requested=False
    def request_controlled_stop(signum,frame):
        nonlocal stop_requested
        stop_requested=True
    signal.signal(signal.SIGUSR1,request_controlled_stop)
    if not args.execute:raise SystemExit('Use --execute for a registered development run')
    if args.threads!=1:raise ValueError('this performance revision is registered for exactly one CPU thread')
    if args.stop_after_episodes<0:raise ValueError('invalid episode stop boundary')
    os.environ.update(CUDA_VISIBLE_DEVICES='',PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
    sys.dont_write_bytecode=True
    config_path=PROJECT/args.config;cfg=json.loads(config_path.read_text())
    if args.seed not in cfg['training_seeds'] or (args.pilot and args.seed!=cfg['pilot_seed']):raise ValueError('unregistered seed')
    if not args.pilot and not cfg.get('full_training_authorized_by_config',False):raise ValueError('full training requires a separately coordinated registered configuration')
    target=cfg['implementation_pilot_joint_transitions'] if args.pilot else cfg['actual_full_joint_transitions_per_seed']
    steps_per_episode=round(cfg['episode_seconds']/cfg['dt_seconds'])
    if target%steps_per_episode:raise ValueError('registered target must contain complete episodes')
    if not args.pilot and not args.resume and not args.source_bundle:raise ValueError('full training requires one shared prepared source bundle')
    if args.source_bundle and (not args.bundle_sha256 or sha(Path(args.source_bundle)/'bundle.json')!=args.bundle_sha256):raise ValueError('approved common bundle manifest mismatch')
    bundle_meta=verify_bundle(args.source_bundle) if args.source_bundle else None
    if bundle_meta:
        actual_versions={name:importlib.metadata.version(name) for name in bundle_meta['runtime_distribution_versions']}
        if actual_versions!=bundle_meta['runtime_distribution_versions'] or sys.version.split()[0]!=bundle_meta['python_version']:raise ValueError('common bundle runtime versions changed')
    if bundle_meta and (sha(__file__)!=bundle_meta['runner_sha256'] or sha(config_path)!=bundle_meta['config_sha256']):raise ValueError('execute exact common bundle runner and configuration')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    if args.resume:
        out=resume_directory(args.resume);_ATTEMPT_CONTEXT['directory']=str(out);manifest=json.loads((out/'manifest.json').read_text());verify_sources(out,manifest)
        if sha(config_path)!=manifest['config_sha256']:raise ValueError('requested configuration differs from checkpoint run')
        genome=json.loads((out/'genome.json').read_text())
    else:
        bundle=Path(args.source_bundle).resolve() if args.source_bundle else None
        genome_path=bundle/'genome.json' if bundle else PROJECT/cfg['genome_path'];genome=json.loads(genome_path.read_text());out=PROJECT/'work/mappo'/f'{stamp}-seed{args.seed}';out.mkdir(parents=True,exist_ok=False);_ATTEMPT_CONTEXT['directory']=str(out)
        if bundle:
            shutil.copytree(bundle/'source',out/'source');copied=bundle_meta['source_sha256'];auxiliary=bundle_meta['auxiliary_sha256']
            for name in auxiliary:
                target_path=out/name;target_path.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(bundle/name,target_path)
            verify_bundle(bundle)
        else:
            spec=importlib.util.spec_from_file_location('_source_bundle',PROJECT/'src/gprme/source_bundle.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper);copied=helper.capture_source(PROJECT,out/'source');auxiliary=capture_auxiliary(out,cfg)
        shutil.copyfile(config_path,out/'config.json');shutil.copyfile(genome_path,out/'genome.json');shutil.copyfile(__file__,out/'train_mappo.py')
        runner_hash,config_hash,genome_hash=sha(out/'train_mappo.py'),sha(out/'config.json'),sha(out/'genome.json');digest=source_digest(copied,runner_hash,config_hash,genome_hash,auxiliary)
        if bundle_meta and digest!=bundle_meta['source_digest']:raise ValueError('worker copy differs from common bundle')
        renamed=out.with_name(out.name+'-'+digest[:12]);out.rename(renamed);out=renamed;_ATTEMPT_CONTEXT['directory']=str(out)
        manifest={'schema':3,'status':'started','source_sha256':copied,'source_digest':digest,'runner_sha256':runner_hash,'config_sha256':config_hash,'genome_sha256':genome_hash,'auxiliary_sha256':auxiliary,'common_bundle_manifest_sha256':sha(bundle/'bundle.json') if bundle else None,'config':cfg,'seed':args.seed,'target_joint_transitions':target,'device':'cpu','threads':args.threads,'pilot':args.pilot,'utc':stamp}
    attempt_event('sources_verified',source_digest=manifest['source_digest'])
    lock=(out/'run.lock').open('a+');fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
    sys.path.insert(0,str(out/'source'))
    import numpy as np,torch
    from transformers import AutoTokenizer
    import gprme
    if Path(gprme.__file__).resolve().parent!=(out/'source/gprme').resolve():raise ValueError('training imported outside immutable source bundle')
    from gprme.engine import Engine
    from gprme.world import development_world
    from gprme.serving import FixtureBackend
    from gprme.mappo import ActorCritic,MAPPOController,CentralCriticState,TrainingBackend,mark_training_eligibility,finish_trajectory,ppo_update,save_training_checkpoint,load_training_checkpoint
    from gprme.compressed_evidence import CompressedDurableRecords
    from gprme.dictionary_evidence import DictionaryDurableRecords
    from gprme.prompting import RuntimePromptCounter
    model_manifest=out/'local_model.json';model_meta=json.loads(model_manifest.read_text())
    dictionaries={}
    if cfg.get('evidence_format')=='dictionary_frames_v1':
        catalog=json.loads((out/'evidence_dictionaries.json').read_text())
        for name,item in catalog['dictionaries'].items():
            path=out/'dictionaries'/(name+'.bin')
            if sha(path)!=item['sha256']:raise ValueError('runtime dictionary identity mismatch')
            dictionaries[name]=path.read_bytes()
    def make_records(directory,name,records=()):
        if dictionaries:return DictionaryDurableRecords(directory/(name+'.jsonl.zdict'),dictionaries[name],records)
        return CompressedDurableRecords(directory/(name+'.jsonl.gz'),records)
    if cfg.get('development_bank_path'):
        bank=json.loads((out/'development_banks.json').read_text())
        expected=[(seed,cfg['regimes'][i%len(cfg['regimes'])],cfg['bodies'],cfg['episode_seconds']) for i,seed in enumerate(cfg['training_world_seeds'])]
        if [(r['seed'],r['regime'],r['bodies'],r['horizon']) for r in bank['suites']['TRAIN']]!=expected or bank['policy_seeds']!=cfg['training_seeds']:raise ValueError('common48world schedule mismatch')
    tokenizer=AutoTokenizer.from_pretrained(model_meta['local_path'],revision=model_meta['tokenizer_revision'],local_files_only=True);counter=RuntimePromptCounter(tokenizer,genome,model_meta['tokenizer_revision'])
    torch.set_num_threads(args.threads);torch.set_num_interop_threads(1);torch.manual_seed(args.seed);np.random.seed(args.seed);random.seed(args.seed)
    model=ActorCritic(cfg['hidden']);optimizer=torch.optim.Adam(model.parameters(),lr=cfg['learning_rate'],eps=1e-5)
    contract={'schema':3,'source_digest':manifest['source_digest'],'auxiliary_sha256':manifest.get('auxiliary_sha256',{}),'common_bundle_manifest_sha256':manifest.get('common_bundle_manifest_sha256'),'config_sha256':manifest['config_sha256'],'genome_sha256':manifest['genome_sha256'],'counter_contract_id':counter.contract_id,'model_manifest_sha256':sha(model_manifest),'seed':args.seed,'target_joint_transitions':target,'steps_per_episode':steps_per_episode,'episodes_per_update':cfg['episodes_per_update'],'device':'cpu','threads':args.threads,'torch':str(torch.__version__),'numpy':np.__version__,'python':sys.version.split()[0]}
    if args.resume:
        if manifest.get('training_contract')!=contract:raise ValueError('resume runtime/seed/source/tokenizer/config differs')
        checkpoints=sorted((out/'segments').glob('*/checkpoint-*.pt.gz.json'),key=lambda p:(json.loads(p.read_text())['progress']['joint_transitions'],str(p)))
        if not checkpoints or Path(str(args.resume.resolve())+'.json')!=checkpoints[-1].resolve():raise ValueError('only latest committed episode boundary may resume')
        loaded=load_training_checkpoint(args.resume,model,optimizer,expected_contract=contract);progress=loaded['progress'];batch=loaded['batch'];last_policy_rng=loaded['last_policy_rng']
        if progress['joint_transitions']>=target:raise ValueError('training target already complete')
    else:
        manifest['training_contract']=contract;write(out/'manifest.json',manifest)
        progress={'episodes':0,'joint_transitions':0,'updates':0,'next_actor_seed':args.seed*100000,'actor_decisions':0,'training_cpu_seconds':0.,'training_wall_seconds':0.,'completion_sum':0.};batch=[];last_policy_rng=None
    if args.stop_after_episodes and progress['episodes']>=args.stop_after_episodes:raise ValueError('requested stop boundary already reached')
    attempt_event('manifest_ready',source_digest=manifest['source_digest'])
    segments=out/'segments';segments.mkdir(exist_ok=True);index=max([int(p.name.split('-')[-1]) for p in segments.glob('segment-*')],default=-1)+1
    segment=segments/f'segment-{index:04}';segment.mkdir();write(segment/'start.json',{'utc':stamp,'resumed_checkpoint':str(args.resume) if args.resume else None,'start_progress':progress,'contract':contract})
    curve=CompressedDurableRecords(segment/'learning_curve.jsonl.gz');checkpoint=None;print(json.dumps({'event':'started','directory':str(out),'segment':str(segment),'target_joint_transitions':target,'resume':bool(args.resume)}),flush=True)
    try:
        while progress['joint_transitions']<target:
            if stop_requested or not reserve_available(cfg):
                stop_requested=True
                if progress['episodes']:
                    checkpoint=segment/f"checkpoint-{progress['joint_transitions']:09}.pt.gz"
                    if not checkpoint.exists():save_training_checkpoint(checkpoint,model,optimizer,contract=contract,progress=progress.copy(),batch=batch,last_policy_rng=last_policy_rng)
                    else:
                        stored=json.loads(Path(str(checkpoint)+'.json').read_text())
                        if stored['progress']!=progress or stored['sha256']!=sha(checkpoint):raise ValueError('existing stop checkpoint differs')
                curve.append({'event':'controlled_or_resource_stop','phase':'before_episode','free_bytes':shutil.disk_usage(PROJECT).free,'minimum_free_bytes':cfg.get('minimum_free_bytes',0),'joint_transitions':progress['joint_transitions']});break
            episode=progress['episodes'];seed=cfg['training_world_seeds'][episode%len(cfg['training_world_seeds'])];regime=cfg['regimes'][episode%len(cfg['regimes'])];directory=segment/f'episode-{episode:05}';directory.mkdir()
            world=development_world(seed,cfg['bodies'],regime)
            if world.dt!=cfg['dt_seconds'] or world.horizon!=cfg['episode_seconds'] or world.stopped_speed_tolerance!=cfg['physics_stop_tolerance_m_per_s']:raise ValueError('registered world/controller contract drift')
            policy=MAPPOController(model,genome['roles'],seed=progress['next_actor_seed']);backend=TrainingBackend(policy)
            engine=Engine(world,backend,genome=genome,journal=directory/'credits.jsonl',context_token_counter=counter);central=CentralCriticState(engine);policy.training_state=central
            streams=[]
            for attr in ('events','requests_log','trajectory'):
                recorder=make_records(directory,attr,getattr(engine,attr));setattr(engine,attr,recorder);streams.append(recorder)
            recorder=make_records(directory,'network',engine.network.events);engine.network.events=recorder;streams.append(recorder)
            began=time.monotonic();cpu=time.process_time();reward_events=[];previous_reward=0.
            try:
                for _ in range(steps_per_episode):
                    engine.step()
                    reward=sum(t.weight for t in world.tasks if t.id in engine.completed)/sum(t.weight for t in world.tasks)
                    if reward>previous_reward:reward_events.append((engine.now,reward-previous_reward));previous_reward=reward
                engine._drain_terminal_requests();metrics=engine.metrics(time.monotonic()-began)
                if metrics['status']!='completed':raise RuntimeError('training execution failure: '+metrics['status'])
                mark_training_eligibility(policy.records,engine.requests_log)
                trainable=finish_trajectory(policy.records,metrics['completion'],engine.now,gamma=cfg['gamma_per_second'],lam=cfg['gae_lambda_per_second'],reward_events=reward_events)
                batch.extend(trainable)
                with_records=make_records(directory,'training_decisions')
                try:
                    for record in policy.records:
                        receipt={key:record.get(key) for key in ('request_id','agent','time','actor_training_eligible','actor_mask_reason','old_logp','old_value','advantage','return')}
                        receipt['feature_sha256']={key:hashlib.sha256(record[key].tobytes()).hexdigest() for key in ('context','actions','central')}
                        with_records.append(receipt)
                finally:with_records.close()
            except BaseException as error:
                write(directory/'failure.json',{'error':str(error),'type':type(error).__name__,'time':engine.now,'partial_joint_transitions':engine.tick_index,'cpu_seconds':time.process_time()-cpu,'wall_seconds':time.monotonic()-began});raise
            finally:
                engine.close()
                for recorder in streams:recorder.close()
            elapsed=time.monotonic()-began;cpu_elapsed=time.process_time()-cpu;progress['episodes']+=1;progress['joint_transitions']+=steps_per_episode;progress['next_actor_seed']=args.seed*100000+progress['episodes'];progress['actor_decisions']+=len(policy.records);progress['completion_sum']+=metrics['completion'];progress['training_cpu_seconds']+=cpu_elapsed;progress['training_wall_seconds']+=elapsed
            row={'event':'episode','episode':episode,'joint_transitions':progress['joint_transitions'],'world_seed':seed,'regime':regime,'metrics':metrics,'decisions':len(policy.records),'training_decisions':len(trainable),'masked_terminal_only_decisions':len(policy.records)-len(trainable),'cpu_seconds':cpu_elapsed,'wall_seconds':elapsed,'critic':central.meters()}
            write(directory/'metrics.json',row);write(directory/'reward_events.json',reward_events);row['artifacts']={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in directory.iterdir() if p.is_file()};curve.append(row)
            print(json.dumps({key:row[key] for key in ('event','episode','joint_transitions','decisions','wall_seconds')}|{'completion':metrics['completion'],'critic':row['critic']}),flush=True)
            last_policy_rng=policy.generator.get_state()
            if not reserve_available(cfg):
                stop_requested=True;curve.append({'event':'resource_stop','phase':'update_boundary','free_bytes':shutil.disk_usage(PROJECT).free,'minimum_free_bytes':cfg.get('minimum_free_bytes',0),'joint_transitions':progress['joint_transitions']})
            updated=False
            if progress['episodes']%cfg['episodes_per_update']==0 or progress['joint_transitions']>=target:
                began_update=time.monotonic();cpu_update=time.process_time();stats=ppo_update(model,optimizer,batch,epochs=cfg['ppo_epochs'],clip=cfg['clip'],entropy=cfg['entropy'],max_grad_norm=cfg['gradient_norm']);elapsed_update=time.monotonic()-began_update;cpu_update=time.process_time()-cpu_update;progress['updates']+=1;updated=True;progress['training_cpu_seconds']+=cpu_update;progress['training_wall_seconds']+=elapsed_update
                curve.append({'event':'update','update':progress['updates'],'joint_transitions':progress['joint_transitions'],'actor_decisions':len(batch),'losses':stats,'wall_seconds':elapsed_update,'cpu_seconds':cpu_update});batch=[]
                print(json.dumps({'event':'update','joint_transitions':progress['joint_transitions'],'wall_seconds':elapsed_update}),flush=True)
            controlled_stop=stop_requested or bool(args.stop_after_episodes and progress['episodes']>=args.stop_after_episodes)
            if controlled_stop or progress['joint_transitions']>=target or (updated and progress['updates']%cfg['checkpoint_every_updates']==0):
                checkpoint=segment/f"checkpoint-{progress['joint_transitions']:09}.pt.gz";receipt=save_training_checkpoint(checkpoint,model,optimizer,contract=contract,progress=progress.copy(),batch=batch,last_policy_rng=policy.generator.get_state());curve.append({'event':'checkpoint','path':str(checkpoint.relative_to(out)),'sha256':receipt['sha256'],'pending_decisions':len(batch),'joint_transitions':progress['joint_transitions'],'reason':'controlled_stop' if controlled_stop else 'final' if progress['joint_transitions']>=target else 'scheduled_completed_update'})
            if controlled_stop:break
        curve.close();completed=progress['joint_transitions']>=target
        result={'setup_attempt_path':_ATTEMPT_CONTEXT.get('setup_attempt_path'),'status':'stopped_before_first_episode' if not progress['episodes'] else 'completed_performance_verification' if completed and args.pilot else 'completed_training_run' if completed else 'paused_at_verified_episode_boundary','directory':str(out),'segment':str(segment),'seed':args.seed,**progress,'final_checkpoint':str(checkpoint) if checkpoint else None,'checkpoint_sha256':sha(checkpoint) if checkpoint else None,'source_digest':manifest['source_digest'],'training_contract':contract,'model_requests':0,'gpu_work':False,'adequate_baseline':False,'mean_training_completion':progress['completion_sum']/progress['episodes'] if progress['episodes'] else None,'segment_process_wall_seconds':time.monotonic()-process_start,'segment_process_cpu_seconds':time.process_time()-process_cpu,'peak_process_rss_bytes':resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*1024,'bytes_in_run':tree_bytes(out),'checkpoint_schedule':'every10completed updates, final, or explicit controlled episode-boundary stop; no automatic per-episode pending checkpoint','retained_attempt_accounting':account_attempts(out),'raw_storage':cfg.get('evidence_format','gzip_members')+'; separate durable uncompressed credit journals','resume_verified':bool(args.resume),'limitations':['Engineering verification only; no heldout selection/evaluation or adequacy claim.','Critic projection/cache is a prospective training-only amendment; not equality to prior budgeted-per-decision critic.','Actor feature hashing/action enumeration unchanged; retrieval limits strengthened24/24/8.','Measured training costs include episode collection and PPO update; segment totals additionally include startup/checkpointing.','Full five-run budget remains five1112-complete-episode runs,2,001,600actual transitions each.']}
        write(segment/'result.json',result)
        if completed:write(out/'result.json',result)
        result['result_sha256']=sha(segment/'result.json');result['learning_curve_sha256']=sha(segment/'learning_curve.jsonl.gz');result['learning_curve']=str(segment/'learning_curve.jsonl.gz')
        report=PROJECT/'data/manifests'/f'mappo_performance_{stamp}.json';write(report,result);print(json.dumps({'event':'finished','manifest':str(report),'checkpoint':str(checkpoint) if checkpoint else None,'status':result['status']}),flush=True)
    finally:curve.close();fcntl.flock(lock,fcntl.LOCK_UN);lock.close()

if __name__=='__main__':monitored_main()
