#!/usr/bin/env python3
"""Prepare once, then explicitly launch a bounded five-seed CPU queue.

Preparation performs no training. Every child executes the same verified runner
and source bundle. Failures/resource stops retain evidence and stop the queue;
there is no retry or learning-score stopping rule.
"""
import argparse,hashlib,importlib.metadata,importlib.util,json,os,shutil,signal,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
PROJECT=next(p for p in Path(__file__).resolve().parents if (p/'src/gprme').is_dir())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load_runner(path):
 spec=importlib.util.spec_from_file_location('_mappo_queue_runner',path);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

def atomic_json(path,value):
 path=Path(path);temp=Path(str(path)+'.partial')
 with temp.open('w') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
 temp.replace(path)
 descriptor=os.open(path.parent,os.O_RDONLY)
 try:os.fsync(descriptor)
 finally:os.close(descriptor)

def prepare(config_path):
 config_path=Path(config_path);cfg=json.loads(config_path.read_text());runner_path=PROJECT/'scripts/train_mappo.py';runner=load_runner(runner_path)
 stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');out=PROJECT/'work/mappo_full_bundles'/stamp;out.mkdir(parents=True,exist_ok=False)
 spec=importlib.util.spec_from_file_location('_capture',PROJECT/'src/gprme/source_bundle.py');capture=importlib.util.module_from_spec(spec);spec.loader.exec_module(capture)
 source=capture.capture_source(PROJECT,out/'source');auxiliary=runner.capture_auxiliary(out,cfg)
 for origin,name in [(config_path,'config.json'),(PROJECT/cfg['genome_path'],'genome.json'),(runner_path,'train_mappo.py'),(Path(__file__),'launch_mappo_full.py')]:shutil.copyfile(origin,out/name)
 hashes={name:sha(out/name) for name in ['config.json','genome.json','train_mappo.py','launch_mappo_full.py']}
 if hashes['train_mappo.py']!=sha(runner_path) or hashes['config.json']!=sha(config_path):raise ValueError('runner/config changed during common capture')
 git=subprocess.run(['git','rev-parse','HEAD'],cwd=PROJECT,text=True,capture_output=True,check=True).stdout.strip()
 metadata={'schema':1,'status':'prepared_not_launched','utc':stamp,'git_head':git,'source_sha256':source,'runner_sha256':hashes['train_mappo.py'],'launcher_sha256':hashes['launch_mappo_full.py'],'config_sha256':hashes['config.json'],'genome_sha256':hashes['genome.json'],'auxiliary_sha256':auxiliary,'source_digest':runner.source_digest(source,hashes['train_mappo.py'],hashes['config.json'],hashes['genome.json'],auxiliary),'python_version':sys.version.split()[0],'runtime_distribution_versions':{name:importlib.metadata.version(name) for name in ['torch','numpy','transformers']},'training_seeds':cfg['training_seeds'],'max_concurrent_workers':cfg['max_concurrent_workers'],'minimum_free_bytes':cfg['minimum_free_bytes']}
 atomic_json(out/'bundle.json',metadata);runner.verify_bundle(out)
 print(json.dumps({'status':'prepared_not_launched','bundle':str(out),'bundle_sha256':sha(out/'bundle.json'),'source_digest':metadata['source_digest']}),flush=True)

def finished(log):
 result=None
 for line in Path(log).read_text(errors='replace').splitlines():
  try:row=json.loads(line)
  except json.JSONDecodeError:continue
  if row.get('event')=='finished':result=row
 return result

def launch(bundle,expected_sha):
 bundle=Path(bundle).resolve()
 if sha(bundle/'bundle.json')!=expected_sha:raise ValueError('bundle differs from reviewed preparation')
 runner=load_runner(bundle/'train_mappo.py');meta=runner.verify_bundle(bundle);cfg=json.loads((bundle/'config.json').read_text());maximum=cfg['max_concurrent_workers']
 if not cfg.get('full_training_authorized_by_config') or not 1<=maximum<=3 or len(cfg['training_seeds'])!=5:raise ValueError('invalid full-training concurrency/seed contract')
 if sha(__file__)!=meta['launcher_sha256']:raise ValueError('execute the exact captured launch_mappo_full.py')
 if not runner.reserve_available(cfg):raise RuntimeError('20GiB reserve plus concurrent-worker headroom is unavailable; no jobs launched')
 output=bundle/'queue';output.mkdir(exist_ok=False);pending=list(cfg['training_seeds']);active={};stop=False;reason=None
 state={'schema':1,'status':'running','bundle_sha256':expected_sha,'source_digest':meta['source_digest'],'max_workers':maximum,'minimum_free_bytes':cfg['minimum_free_bytes'],'jobs':[],'automatic_retry':False,'started_utc':datetime.now(timezone.utc).isoformat()}
 def request_stop(signum,frame):
  nonlocal stop,reason
  stop=True;reason='explicit_controlled_stop'
 signal.signal(signal.SIGUSR1,request_stop);signal.signal(signal.SIGINT,request_stop)
 env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',NUMEXPR_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false',PYTHONDONTWRITEBYTECODE='1')
 atomic_json(output/'queue.json',state)
 try:
  while pending or active:
   if not stop and not runner.reserve_available(cfg):stop=True;reason='disk_reserve_guard'
   while pending and len(active)<maximum and not stop:
    if sha(bundle/'bundle.json')!=expected_sha:raise ValueError('common bundle manifest changed while queue active')
    runner.verify_bundle(bundle);seed=pending.pop(0);log=output/f'seed-{seed}.log';stream=log.open('x')
    command=[str(PROJECT/'.venv/bin/python'),str(bundle/'train_mappo.py'),'--execute','--config',str(bundle/'config.json'),'--source-bundle',str(bundle),'--bundle-sha256',expected_sha,'--seed',str(seed),'--threads','1']
    process=subprocess.Popen(command,cwd=PROJECT,env=env,stdout=stream,stderr=subprocess.STDOUT)
    row={'seed':seed,'status':'running','pid':process.pid,'log':str(log.relative_to(PROJECT)),'command':command,'started_monotonic':time.monotonic()};state['jobs'].append(row);active[seed]=(process,stream,row,log);atomic_json(output/'queue.json',state)
   if stop:
    for process,stream,row,log in active.values():
     if process.poll() is None and not row.get('stop_requested'):
      process.send_signal(signal.SIGUSR1);row['stop_requested']=True
   for seed,(process,stream,row,log) in list(active.items()):
    code=process.poll()
    if code is None:continue
    stream.close();terminal=finished(log);row.update(exit_code=code,finished_monotonic=time.monotonic(),terminal_event=terminal)
    success=False
    if code==0 and terminal and terminal['status']=='completed_training_run':
     report=json.loads(Path(terminal['manifest']).read_text());success=report['source_digest']==meta['source_digest'] and report['seed']==seed and report['joint_transitions']==cfg['actual_full_joint_transitions_per_seed']
    row['status']='complete' if success else 'stopped_requires_review';active.pop(seed)
    if not success:stop=True;reason=reason or 'worker_incomplete_or_failed'
    atomic_json(output/'queue.json',state)
   if stop and not active:break
   time.sleep(.5)
  state.update(status='complete' if not pending and all(row['status']=='complete' for row in state['jobs']) else 'stopped_requires_review',unstarted_seeds=pending,stop_reason=reason,finished_utc=datetime.now(timezone.utc).isoformat());atomic_json(output/'queue.json',state);print(json.dumps({'status':state['status'],'queue':str(output/'queue.json')}),flush=True)
 except BaseException as error:
  for process,stream,row,log in active.values():
   if process.poll() is None:process.send_signal(signal.SIGUSR1);row['stop_requested']=True
  state.update(status='orchestrator_error_controlled_stops_requested',error={'type':type(error).__name__,'message':str(error)},unstarted_seeds=pending,running_owned_pids=[process.pid for process,_,_,_ in active.values() if process.poll() is None]);atomic_json(output/'queue.json',state)
  # Continue owning these exact Popen children until their episode-boundary
  # stops settle. No global PID search, process-group signal or retry is used.
  while active:
   for seed,(process,stream,row,log) in list(active.items()):
    code=process.poll()
    if code is None:continue
    stream.close();row.update(status='settled_after_orchestrator_error',exit_code=code,finished_monotonic=time.monotonic(),terminal_event=finished(log));active.pop(seed)
   state['running_owned_pids']=[process.pid for process,_,_,_ in active.values() if process.poll() is None];atomic_json(output/'queue.json',state)
   if active:time.sleep(.5)
  state['status']='orchestrator_error_owned_children_settled';atomic_json(output/'queue.json',state);raise

def main():
 parser=argparse.ArgumentParser();group=parser.add_mutually_exclusive_group(required=True);group.add_argument('--prepare',action='store_true');group.add_argument('--launch',action='store_true');parser.add_argument('--config',default='configs/mappo_full_v5.json');parser.add_argument('--bundle',type=Path);parser.add_argument('--bundle-sha256');args=parser.parse_args()
 if args.prepare:prepare(PROJECT/args.config)
 else:
  if not args.bundle or not args.bundle_sha256:raise ValueError('launch requires reviewed bundle path and SHA256')
  launch(args.bundle,args.bundle_sha256)
if __name__=='__main__':main()
