#!/usr/bin/env python3
"""Execute the exact frozen evidence/resilience matrix; stop on unresolved failures."""
import argparse,fcntl,json,os,shutil,subprocess,sys,time
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
def main():
 p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--execute',action='store_true');p.add_argument('--resume-sealed',action='store_true');a=p.parse_args()
 if not a.execute:raise SystemExit('Explicit --execute required')
 bundle=Path(a.bundle).resolve();sys.path.insert(0,str(bundle/'source'))
 from gprme.aggregate import sha,reference,checked
 from gprme.fixed_llm_tuning import write_new,verify_artifacts
 from gprme.schema import digest
 from gprme.jobs import JobSpec,JobStore
 from gprme.mobility_study import ExecutionWorker,validate_freeze,require
 from gprme.selection_evaluation import source_inventory
 manifest=json.loads((bundle/'bundle.json').read_text());cfg=checked(manifest['configuration']);matrix=checked(manifest['matrix']);freeze=checked(manifest['freeze']);scope=checked(cfg['protocol'])
 require(sha(manifest['runner']['path'])==manifest['runner']['sha256'],'captured runner changed')
 if False:  # Explicit outcome-blind runner amendment; retain original frozen inputs.
  env=dict(os.environ,GPRME_PROJECT_ROOT=str(ROOT),PYTHONPATH=str(bundle/'source'),PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
  cmd=[sys.executable,cfg['runner']['path'],'--bundle',str(bundle),'--execute']+(['--resume-sealed'] if a.resume_sealed else [])
  return subprocess.run(cmd,cwd=ROOT,env=env,check=True).returncode
 amendment=json.loads((ROOT/'data/manifests/mobility_pilot_runner_amendment_v1.json').read_text());require(sha(__file__)==amendment['amended_runner']['sha256'] and sha(bundle/'bundle.json')==amendment['original_bundle']['sha256'],'runner amendment identity differs')
 require(cfg['stage']=='pilot' and a.resume_sealed,'amended runner is only for explicit sealed pilot resume')
 validate_freeze(cfg,freeze,matrix);require(source_inventory()==manifest['source_sha256']==cfg['worker_contract']['source_sha256'],'captured package changed')
 for ref in cfg['analysis_sources'].values():require(sha(ref['path'])==ref['sha256'],'frozen analysis changed')
 root=Path(cfg['run_root']);root.mkdir(exist_ok=True)
 with (root/'study.lock').open('a+b') as lock:
  fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
  if (root/'started.json').exists():require(a.resume_sealed,'explicit inspected sealed resume required')
  else:write_new(root/'started.json',{'pid':os.getpid(),'bundle':reference(bundle/'bundle.json'),'started_time_ns':time.time_ns(),'automatic_retry':False})
  from gprme.installation import verify_installation
  e=cfg['worker_contract']['execution'];model=checked(cfg['local_model']);checked(cfg['installation'])
  verification=verify_installation(cfg['installation']['path'],e['endpoint'],e['model'],e['model_revision'],e['tokenizer_revision'],model['local_path'])
  require(verification['installation']['gpu_uuid']==scope['resources']['gpu_uuid'],'GPU changed')
  verification_path=root/('installation_verification-'+str(time.time_ns())+'.json');write_new(verification_path,verification)
  prior=checked(cfg['pilot_results'])['physical_costs'] if cfg['pilot_results'] is not None else {'requests':0,'gpu_seconds':0.}
  for previous in cfg.get('previous_pilots',[]):
   physical=checked(previous)['physical_costs']
   for key in ('requests','gpu_seconds'):prior[key]+=physical[key]
  worker=ExecutionWorker(cfg,model['local_path'],ROOT);store=JobStore(root/'jobs');results=[];costs={'requests':0,'gpu_seconds':0.}
  for row in matrix['rows']:
   spec=JobSpec(**dict(row['job'],protocol_hash=freeze['protocol_hash']));jobdir=store.root/spec.key
   if jobdir.exists():
    require(a.resume_sealed and (jobdir/'complete.json').exists(),'unsealed existing row requires inspection')
    result=json.loads((jobdir/'result.json').read_text());marker=json.loads((jobdir/'complete.json').read_text())
    require(marker['result_sha256']==sha(jobdir/'result.json') and result['metrics']['row']==row,'sealed result changed')
    verify_artifacts(result['metrics']['directory'],result['metrics']['artifacts'])
   else:
    if cfg['stage']=='pilot':require(costs['requests']+(row['controller']=='generative')<=scope['pilot']['model_call_ceiling'],'pilot request limit')
    require(shutil.disk_usage(ROOT).free>=scope['resources']['minimum_free_bytes']+256*1024**2,'OS free-space reserve')
    require(prior['requests']+costs['requests']+(row['controller']=='generative')<=scope['resources']['model_request_ceiling'],'model request admission limit')
    require(prior['gpu_seconds']+costs['gpu_seconds']+300<=scope['resources']['gpu_allocation_ceiling_seconds'],'GPU admission limit')
    attempt=store.begin(spec);require(attempt is not None,'unexpected completed job')
    directory=root/'episodes'/spec.key/attempt
    try:
     payload,allocation=worker.execute_resilience(row,spec,attempt,directory,cfg['policies'][row['policy_key']],cfg['world_registry']['worlds'][row['world_id']])
     store.finish(spec,attempt,payload,allocation,policy_failure=payload['metrics']['policy_errors'] if payload['metrics']['status']=='policy_failed' else None)
    except BaseException as error:
     write_new(root/'requires_inspection.json',{'job_key':spec.key,'attempt':attempt,'directory':str(directory),'error':{'type':type(error).__name__,'message':str(error)},'automatic_retry':False});raise
    result=json.loads((jobdir/'result.json').read_text())
   for key in costs:costs[key]+=result['costs'][key]
   results.append(reference(jobdir/'result.json'))
   print(json.dumps({'status':'row_closed','completed':len(results),'total':len(matrix['rows']),'job_key':spec.key,'actual_calls_so_far':costs['requests']}),flush=True)
  write_new(root/'study_complete.json',{'schema':'gprme.execution_experiments_complete.v1','status':'all_prespecified_rows_closed','freeze':reference(bundle/'freeze.json'),'results':results,'costs':costs,'analysis_complete':False})
  analyzer=cfg['analysis_sources']['analyze_mobility_replication_v1.py'];report=root/'analysis/results.json';report.parent.mkdir(exist_ok=True)
  with (root/'analysis/audit.log').open('xb') as log:subprocess.run([sys.executable,analyzer['path'],'--bundle',str(bundle),'--out',str(report)],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,check=True)
  print(json.dumps({'status':'evidence_resilience_independently_audited','results':reference(report)}),flush=True)
if __name__=='__main__':os.chdir(ROOT);main()
