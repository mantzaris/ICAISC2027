#!/usr/bin/env python3
"""Gated native ordinary matrix. Default check never starts a native/model job."""
import argparse,hashlib,importlib.util,json,os,shutil,signal,subprocess,sys
from pathlib import Path

def project_root():
    return next(p for p in Path(__file__).resolve().parents if (p/'src/gprme').is_dir())
ROOT=project_root()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def write(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as f:json.dump(value,f,indent=2,sort_keys=True);f.write('\n');f.flush();os.fsync(f.fileno())
def copy_exact(source,target):
    target.parent.mkdir(parents=True,exist_ok=True)
    with target.open('xb') as f:f.write(source.read_bytes());f.flush();os.fsync(f.fileno())
    if sha(source)!=sha(target):raise ValueError('input changed during copy')
def references(value):
    if isinstance(value,dict):
        if set(value)=={'path','sha256'}:yield value
        else:
            for v in value.values():yield from references(v)
    elif isinstance(value,list):
        for v in value:yield from references(v)
def check_bundle(bundle):
    if ROOT/'work' not in bundle.resolve().parents:raise ValueError('bundle must remain inside project work')
    manifest=read(bundle/'bundle.json')
    if manifest['runner_sha256']!=sha(__file__):raise ValueError('executing runner differs from frozen runner')
    for name,expected in manifest['files'].items():
        path=(bundle/name).resolve()
        if bundle.resolve() not in path.parents or not path.is_file() or sha(path)!=expected:raise ValueError('frozen bundle checksum mismatch: '+name)
    expected={p for p in manifest['files'] if p.startswith('source/gprme/')}
    actual={'source/gprme/'+p.name for p in (bundle/'source/gprme').glob('*.py')}
    if actual!=expected:raise ValueError('source inventory changed')
    return manifest

def prepare(config_path,bundle,installation,*,fixture=False):
    sys.path.insert(0,str(ROOT/'src'))
    from gprme.native_evaluation import validate_inputs,validate_capabilities,frozen_native_protocol,reference
    if bundle.exists() or ROOT/'work' not in bundle.resolve().parents:raise ValueError('new project-work bundle required')
    bundle.mkdir(parents=True);write(bundle/'preparation_attempt.json',{'config':str(config_path),'config_sha256':sha(config_path),'runner_sha256':sha(__file__),'fixture':fixture,'model_calls':0})
    try:
        config=read(config_path);selection,bank,rows=validate_inputs(config,ROOT,fixture=fixture)
        if not fixture:
            declared_installation=reference(ROOT,config.get('installation'))
            if sha(installation)!=sha(declared_installation):raise ValueError('CLI installation differs from frozen design')
            protocol=frozen_native_protocol(config,ROOT,rows);validate_capabilities(config,bank,ROOT)
            if protocol.get('native_runner_sha256')!=sha(__file__):raise ValueError('frozen native runner differs')
        # Recursively capture every exact reference, including selection proofs,
        # exclusion banks, checkpoints and dependency inventories. Avoid loops.
        write(bundle/'inputs/reference_origin.json',{'schema':'gprme.immutable_input_origin.v1','project_root':str(ROOT)})
        captured=set();pending=list(references(config))
        while pending:
            ref=pending.pop();source=reference(ROOT,ref)
            relative=source.relative_to(ROOT)
            if str(relative) in captured:continue
            if shutil.disk_usage(bundle).free-source.stat().st_size<20*1024**3:raise RuntimeError('capture cannot preserve20GiB reserve')
            copy_exact(source,bundle/'inputs'/relative);captured.add(str(relative))
            if source.suffix=='.json':pending.extend(references(read(source)))
        from gprme.source_bundle import capture_source
        capture_source(ROOT,bundle/'source')
        for dest,source in [('configuration.json',config_path),('installation.json',installation),('run_native_fidelity.py',Path(__file__)),
                            ('workers/gazebo_world_worker_v3.py',ROOT/'scripts/gazebo_world_worker_v3.py'),('workers/gazebo_world_worker_v4.py',ROOT/'scripts/gazebo_world_worker_v4.py'),('workers/run_gazebo_primitives.py',ROOT/'scripts/run_gazebo_primitives.py')]:
            copy_exact(source,bundle/dest)
        files={str(p.relative_to(bundle)):sha(p) for p in bundle.rglob('*') if p.is_file() and p.name!='preparation_attempt.json'}
        manifest={'schema':1,'status':'prepared_no_execution','fixture':fixture,'runner_sha256':sha(__file__),
            'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'files':files,'matrix_rows':len(rows),'model_calls':0,'native_steps':0}
        write(bundle/'bundle.json',manifest);return manifest
    except BaseException as error:
        write(bundle/'preparation_failure.json',{'type':type(error).__name__,'message':str(error),'model_calls':0,'native_steps':0});raise

def main():
    p=argparse.ArgumentParser();p.add_argument('--config',type=Path,default=ROOT/'configs/selected_native_fidelity_v1.json');p.add_argument('--stage',choices=['check','prepare','run'],default='check');p.add_argument('--bundle',type=Path);p.add_argument('--installation',type=Path,default=ROOT/'data/manifests/local_installation.json');p.add_argument('--execute',action='store_true');p.add_argument('--resume-sealed',action='store_true');args=p.parse_args();os.chdir(ROOT)
    if args.stage=='prepare':
        if args.bundle is None:raise ValueError('new bundle required')
        result=prepare(args.config.resolve(),args.bundle.resolve(),args.installation.resolve());print(json.dumps(result));return
    if args.stage=='run':
        if not args.execute or args.bundle is None:raise ValueError('explicit execution and immutable bundle required')
        bundle=args.bundle.resolve();manifest=check_bundle(bundle)
        if manifest['fixture']:raise ValueError('fixture bundle cannot execute native/model experiments')
        if Path(__file__).resolve()!=bundle/'run_native_fidelity.py':
            env=dict(os.environ,PYTHONPATH=str(bundle/'source'),PYTHONDONTWRITEBYTECODE='1',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',TOKENIZERS_PARALLELISM='false')
            cmd=[sys.executable,str(bundle/'run_native_fidelity.py'),'--stage','run','--bundle',str(bundle),'--execute']
            if args.resume_sealed:cmd.append('--resume-sealed')
            return subprocess.run(cmd,cwd=ROOT,env=env,check=True).returncode
        sys.path.insert(0,str(bundle/'source'));config=read(bundle/'configuration.json');inputs=bundle/'inputs'
    else:sys.path.insert(0,str(ROOT/'src'));config=read(args.config);inputs=ROOT
    from gprme.native_evaluation import validate_inputs,validate_capabilities,frozen_native_protocol,document,verify_native_files,NativeEvaluationRunner,make_backend,adapt_world
    if args.stage=='check':
        try:
            selection,bank,rows=validate_inputs(config,inputs);frozen_native_protocol(config,inputs,rows);validate_capabilities(config,bank,inputs)
            status={'status':'offline_design_complete_not_launch_approval','rows':len(rows)}
        except (ValueError,KeyError,TypeError) as error:status={'status':'blocked_missing_or_unsupported_inputs','reason':str(error)}
        print(json.dumps({**status,'actual_model_calls':0,'native_steps':0,'launch_ready':False},indent=2));return
    selection,bank,rows=validate_inputs(config,inputs);protocol=frozen_native_protocol(config,inputs,rows);validate_capabilities(config,bank,inputs)
    if protocol.get('native_runner_sha256')!=sha(__file__):raise ValueError('frozen native runner differs')
    native_manifest=document(inputs,config['native_environment_manifest']);verify_native_files(ROOT,native_manifest)
    from gprme.installation import verify_installation
    from gprme.telemetry import GPUTelemetry
    from gprme.schema import compile_runtime_genome
    from transformers import AutoTokenizer
    from uuid import uuid4
    out=bundle/'run';installation=read(bundle/'installation.json');e=config['execution']
    if sha(bundle/'installation.json')!=config['installation']['sha256'] or installation['gpu_uuid']!=config['gpu_uuid']:raise ValueError('captured installation/GPU differs from frozen native design')
    receipt=out/'verification'/(uuid4().hex+'.json')
    try:
        attestation=verify_installation(bundle/'installation.json',e['endpoint'],e['model'],e['model_revision'],e['tokenizer_revision'],installation['model_path'])
        if attestation['installation_sha256']!=config['installation']['sha256'] or attestation['installation']['gpu_uuid']!=config['gpu_uuid']:raise ValueError('live installation attestation differs from frozen native design')
        write(receipt,attestation)
    except BaseException as error:
        write(receipt,{'status':'failed','type':type(error).__name__,'message':str(error),'model_calls':0,'native_steps':0});raise
    tokenizer=AutoTokenizer.from_pretrained(installation['model_path'],local_files_only=True,revision=e['tokenizer_revision'])
    for policy in selection['policies']:compile_runtime_genome(policy['genome'],lambda text:len(tokenizer.encode(text,add_special_tokens=False)))
    runner=NativeEvaluationRunner(out,config,inputs,lambda policy:make_backend(policy,e,installation['model_path'],inputs),
        lambda row,engine:adapt_world(row,engine,bundle/'workers'/('gazebo_world_worker_v4.py' if engine=='host_removal_gazebo_v4' else 'gazebo_world_worker_v3.py')),source_commit=manifest['source_commit'],bundle_sha256=sha(bundle/'bundle.json'),
        gpu_uuid=installation['gpu_uuid'],telemetry_factory=GPUTelemetry)
    signal.signal(signal.SIGUSR1,lambda signum,frame:setattr(runner,'stop_requested',True))
    result=runner.run(resume_sealed=args.resume_sealed)
    # Recheck dependency bytes before publishing the stage completion record.
    verify_native_files(ROOT,native_manifest);check_bundle(bundle)
    write(out/'invocations'/(uuid4().hex+'.json'),result);print(json.dumps(result,indent=2))
if __name__=='__main__':
    try:main()
    except BaseException as error:
        # A launch/preflight failure is retained even before job claims. Never
        # infer zero calls here: a later failure may follow completed row work.
        if '--bundle' in sys.argv:
            candidate=Path(sys.argv[sys.argv.index('--bundle')+1]).resolve()
            if ROOT/'work' in candidate.parents and candidate.is_dir():
                from uuid import uuid4
                write(candidate/'runner_failures'/(uuid4().hex+'.json'),{'type':type(error).__name__,'message':str(error),'physical_cost_status':'inspect retained per-job settlements; no automatic retry'})
        raise
