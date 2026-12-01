#!/usr/bin/env python3
"""Prepare and execute one immutable fixed-LLM tuning grid; default is offline.

Preparation copies source/config/bank/installation bytes before importing the
runtime. Execution re-verifies those exact copies and never falls back to main.
"""
import argparse,hashlib,importlib.util,json,os,signal,subprocess,sys
from pathlib import Path

def project_root():
    for candidate in Path(__file__).resolve().parents:
        if (candidate/'src/gprme').is_dir():return candidate
    raise RuntimeError('project root absent')
ROOT=project_root()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:json.dump(value,f,indent=2,sort_keys=True,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def checked_bundle(bundle):
    manifest=read(bundle/'bundle.json')
    if manifest['runner_sha256']!=sha(__file__):raise ValueError('executing runner differs from frozen bundle')
    for name,record in manifest['files'].items():
        path=(bundle/name).resolve()
        if bundle.resolve() not in path.parents or not path.is_file() or sha(path)!=record:raise ValueError('frozen bundle checksum mismatch: '+name)
    inventory={'source/gprme/'+p.name for p in (bundle/'source/gprme').glob('*.py')}
    if inventory!={name for name in manifest['files'] if name.startswith('source/gprme/')}:raise ValueError('frozen source inventory differs')
    return manifest

def prepare(config_path,out,installation_path):
    if out.exists():raise ValueError('bundle directory must be new')
    if ROOT/'work' not in out.resolve().parents:raise ValueError('bundle must be inside project work')
    out.mkdir(parents=True)
    original_config_sha256=sha(config_path);original_runner_sha256=sha(__file__)
    write(out/'preparation_attempt.json',{'config_path':str(config_path),'config_sha256':original_config_sha256,'runner_sha256':original_runner_sha256,'automatic_retry':False})
    try:
        helper_spec=importlib.util.spec_from_file_location('_capture',ROOT/'src/gprme/source_bundle.py');helper=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(helper)
        source=helper.capture_source(ROOT,out/'source')
        cfg=read(config_path);bank_path=ROOT/cfg['bank_path']
        if sha(bank_path)!=cfg['bank_file_sha256']:raise ValueError('declared bank bytes differ')
        for destination,path in [('configuration.json',config_path),('bank.json',bank_path),('installation.json',installation_path),('run_fixed_llm_tuning.py',Path(__file__))]:
            with (out/destination).open('xb') as f:f.write(Path(path).read_bytes());f.flush();os.fsync(f.fileno())
        if sha(out/'configuration.json')!=original_config_sha256 or sha(out/'bank.json')!=cfg['bank_file_sha256'] or sha(out/'run_fixed_llm_tuning.py')!=original_runner_sha256:raise ValueError('configuration/bank/runner changed during preparation')
        files={name:sha(out/name) for name in ['configuration.json','bank.json','installation.json','run_fixed_llm_tuning.py']}
        files.update({'source/gprme/'+name:value for name,value in source.items()})
        manifest={'schema':1,'status':'prepared_no_model_calls','project_root':str(ROOT),'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
                  'runner_sha256':sha(__file__),'files':files,'actual_model_requests':0,'all_workers_use_this_bundle':True}
        write(out/'bundle.json',manifest)
        return manifest
    except BaseException as error:
        write(out/'preparation_failure.json',{'type':type(error).__name__,'message':str(error),'actual_model_requests':0});raise

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/fixed_llm_tuning_v1.json');p.add_argument('--stage',choices=['check','prepare','run'],default='check');p.add_argument('--bundle',type=Path);p.add_argument('--installation',type=Path,default=ROOT/'data/manifests/local_installation.json');p.add_argument('--execute',action='store_true');p.add_argument('--resume-sealed',action='store_true');args=p.parse_args();os.chdir(ROOT)
    if args.stage=='prepare':
        if args.bundle is None:raise ValueError('new bundle path required')
        result=prepare(args.config.resolve(),args.bundle.resolve(),args.installation.resolve());print(json.dumps({'status':result['status'],'actual_model_requests':0,'bundle':str(args.bundle)}));return
    if args.stage=='run':
        if not args.execute or args.bundle is None:raise ValueError('live execution requires explicit --execute and prepared bundle')
        bundle=args.bundle.resolve();manifest=checked_bundle(bundle)
        if Path(__file__).resolve()!=bundle/'run_fixed_llm_tuning.py':
            env=dict(os.environ,PYTHONPATH=str(bundle/'source'),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
            command=[sys.executable,str(bundle/'run_fixed_llm_tuning.py'),'--stage','run','--bundle',str(bundle),'--execute']
            if args.resume_sealed:command.append('--resume-sealed')
            return subprocess.run(command,cwd=ROOT,env=env,check=True).returncode
        sys.path.insert(0,str(bundle/'source'));cfg=read(bundle/'configuration.json');bank_path=bundle/'bank.json'
    else:
        sys.path.insert(0,str(ROOT/'src'));cfg=read(args.config);bank_path=ROOT/cfg['bank_path']
    from gprme.fixed_llm_tuning import validate_design,require_allocation,OrdinaryTuningRunner,write_new
    from gprme.banks import ScenarioBank
    bank=ScenarioBank(bank_path);rows=validate_design(cfg,bank)
    if args.stage=='check':
        try:require_allocation(cfg);allocation='declared'
        except ValueError as error:allocation=str(error)
        print(json.dumps({'status':'offline_design_validated','episodes':len(rows),'maximum_runtime_calls':cfg['maximum_runtime_calls'],'episode_wall_hours_lower_bound':cfg['episode_wall_hours_lower_bound'],'allocation':allocation,'actual_model_requests':0,'installation_not_contacted':True},indent=2));return
    require_allocation(cfg)
    from gprme.installation import verify_installation
    from gprme.serving import VLLMBackend
    from gprme.schema import compile_runtime_genome
    from transformers import AutoTokenizer
    installation=read(bundle/'installation.json');c=cfg['execution'];out=bundle/'run'
    # Verification attempts are retained even when local serving is unavailable.
    from uuid import uuid4
    receipt=out/'verification_receipts'/(uuid4().hex+'.json')
    try:
        verify=verify_installation(bundle/'installation.json',c['endpoint'],c['model'],c['model_revision'],c['tokenizer_revision'],installation['model_path'])
        write_new(receipt,verify)
    except BaseException as error:
        write_new(receipt,{'status':'verification_failed','type':type(error).__name__,'message':str(error),'model_calls':0});raise
    tokenizer=AutoTokenizer.from_pretrained(installation['model_path'],local_files_only=True,revision=c['tokenizer_revision'])
    for candidate in cfg['candidates']:compile_runtime_genome(candidate['genome'],lambda text:len(tokenizer.encode(text,add_special_tokens=False)))
    def backend_factory(genome,seed):
        return VLLMBackend(c['endpoint'],c['model'],c['model_revision'],installation['model_path'],c['tokenizer_revision'],genome,concurrency=c['concurrency'],seed=seed)
    runner=OrdinaryTuningRunner(out,cfg,bank,backend_factory,source_commit=manifest['source_commit'],source_bundle_sha256=sha(bundle/'bundle.json'),gpu_uuid=installation['gpu_uuid'])
    def stop(signum,frame):runner.stop_requested=True
    signal.signal(signal.SIGUSR1,stop)
    result=runner.run(resume_sealed=args.resume_sealed)
    write_new(out/'invocations'/(uuid4().hex+'.json'),result)
    print(json.dumps({'status':result['status'],'completed_episodes':result['completed_episodes'],'actual_model_requests':result.get('actual_model_requests'),'run':str(out)}))
if __name__=='__main__':main()
