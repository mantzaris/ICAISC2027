#!/usr/bin/env python3
"""One immutable, bounded timing-development panel; no retries or test-bank access."""
import argparse,hashlib,importlib.util,json,os,shutil,subprocess,sys
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,x,exclusive=False):
    data=json.dumps(x,indent=2,sort_keys=True,allow_nan=False)+'\n'
    if exclusive:
        with Path(p).open('x') as f:f.write(data);f.flush();os.fsync(f.fileno())
    else:
        temp=Path(p).with_suffix('.tmp');temp.write_text(data);temp.replace(p)
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    if not args.execute:raise SystemExit('Use --execute only after committing the prospective specification and analysis.')
    cp=ROOT/'configs/timing_validation_v1.json';c=read(cp)
    if c['schema']!='fixed_policy_timing_validation_v1' or len(c['worlds'])!=12 or len({w['seed'] for w in c['worlds']})!=12:raise ValueError('invalid registered panel')
    if sha(ROOT/c['service_auditor_path'])!=c['service_auditor_sha256']:raise ValueError('service auditor changed after declaration')
    if sha(ROOT/c['analysis_path'])!=c['analysis_sha256']:raise ValueError('analysis changed after declaration')
    if sha(ROOT/c['kernel_path'])!=c['kernel_file_sha256'] or sha(ROOT/c['genome_path'])!=c['genome_file_sha256']:raise ValueError('kernel/genome changed')
    if sha(ROOT/'data/manifests/local_installation.json')!=c['installation_sha256']:raise ValueError('installation changed')
    base=ROOT/'work/timing_validation_v1';base.mkdir(exist_ok=True)
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');claim=base/(sha(cp)+'.launch.json')
    write(claim,{'configuration_sha256':sha(cp),'attempt':stamp,'automatic_retry':False},True)
    out=base/stamp;out.mkdir()
    helper_spec=importlib.util.spec_from_file_location('_capture',ROOT/'src/gprme/source_bundle.py');helper=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(helper)
    source=helper.capture_source(ROOT,out/'source')
    for key,name in [('genome_path','genome.json'),('kernel_path','latency_kernel.json'),('analysis_path','analyze_timing_validation.py'),('service_auditor_path','audit_panel_integration.py')]:shutil.copy2(ROOT/c[key],out/name)
    shutil.copy2(cp,out/'configuration.json');shutil.copy2(__file__,out/'run_timing_validation.py')
    installation=read(ROOT/'data/manifests/local_installation.json');shutil.copy2(ROOT/'data/manifests/local_installation.json',out/'installation.json')
    manifest={'schema':1,'status':'running','confirmatory':False,'started_utc':datetime.now(timezone.utc).isoformat(),'configuration_sha256':sha(cp),'source_sha256':source,'source_digest':hashlib.sha256(json.dumps(source,sort_keys=True,separators=(',',':')).encode()).hexdigest(),'runner_sha256':sha(__file__),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'jobs':[],'automatic_retry':False,'concurrent_host_workloads':c['concurrent_host_workloads']}
    write(out/'manifest.json',manifest)
    env=dict(os.environ,PYTHONPATH=str(out/'source'),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
    for i,w in enumerate(c['worlds']):
        for mode in (['wall_clock','calibrated'] if ((i//4)+(i%4))%2==0 else ['calibrated','wall_clock']):
            if shutil.disk_usage(ROOT).free<c['minimum_free_bytes']:
                manifest['status']='resource_stopped';write(out/'manifest.json',manifest);raise RuntimeError('disk reserve; no new episode dispatched')
            name=f"{i:02d}-seed{w['seed']}-{mode}";directory=out/name
            command=[sys.executable,'-m','gprme.cli','episode','--backend','vllm','--seed',str(w['seed']),'--bodies','8','--regime',w['regime'],'--out',str(directory),'--model',installation['model'],'--model-revision',installation['model_revision'],'--tokenizer-revision',installation['tokenizer_revision'],'--tokenizer-path',installation['model_path'],'--installation-manifest',str(out/'installation.json'),'--genome',str(out/'genome.json'),'--timing-mode',mode,'--timing-seed',str(c['timing_seed_start']+i)]
            if mode=='calibrated':command+=['--latency-kernel',str(out/'latency_kernel.json'),'--latency-kernel-sha256',c['kernel_sha256']]
            job={'index':len(manifest['jobs']),'seed':w['seed'],'regime':w['regime'],'mode':mode,'directory':str(directory),'status':'running','command':command};manifest['jobs'].append(job);write(out/'manifest.json',manifest)
            print(json.dumps({'event':'start',**{k:job[k] for k in ['index','seed','regime','mode']},'directory':str(out)}),flush=True)
            with (out/(name+'.log')).open('xb') as log:
                worker=subprocess.Popen(command,cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT);job['pid']=worker.pid;write(out/'manifest.json',manifest);code=worker.wait()
            job['returncode']=code;job['status']='completed' if code==0 else 'requires_inspection'
            if (directory/'manifest.json').exists():job['manifest_sha256']=sha(directory/'manifest.json')
            write(out/'manifest.json',manifest)
            print(json.dumps({'event':'finish','index':job['index'],'mode':mode,'returncode':code}),flush=True)
            if code:
                manifest['status']='requires_inspection';write(out/'manifest.json',manifest);raise RuntimeError('failed timing case retained; no automatic rerun')
    manifest.update(status='completed_panel_unanalyzed',finished_utc=datetime.now(timezone.utc).isoformat());write(out/'manifest.json',manifest)
    subprocess.run([sys.executable,str(out/'analyze_timing_validation.py'),'--directory',str(out)],cwd=ROOT,env=env,check=True)
    print(json.dumps({'status':'completed','directory':str(out)}),flush=True)
if __name__=='__main__':main()
