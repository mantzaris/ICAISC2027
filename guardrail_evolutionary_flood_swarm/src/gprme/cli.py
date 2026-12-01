"""Reproducible development episode entry point; test-bank execution is separate."""
import argparse
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import shutil
import sys
from .evidence import DurableRecords
from .installation import verify_installation
from .telemetry import GPUTelemetry
from .controllers import ClassicalController
from .engine import Engine
from .gateway import GatewayFixture, audit_gateway, gateway_engine_class, apply_gateway_accounting
from .schema import canonical, DEFAULT_GENOME, compile_genome
from .serving import FixtureBackend, VLLMBackend
from .world import development_world


def write_json(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')
    temporary.replace(path)


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command',required=True)
    episode=sub.add_parser('episode',help='PILOT namespace only; CPU reference is not confirmatory')
    episode.add_argument('--backend',choices=['classical','vllm'],default='classical')
    episode.add_argument('--seed',type=int,default=0)
    episode.add_argument('--bodies',type=int,choices=[4,8,16,24],default=8)
    episode.add_argument('--regime',choices=['healthy','partition','sensor','host','mixed'],default='healthy')
    episode.add_argument('--fixed-total',action='store_true')
    episode.add_argument('--out',type=Path,required=True)
    episode.add_argument('--timing-mode',choices=['wall_clock','calibrated','zero_latency_diagnostic'],default='wall_clock')
    episode.add_argument('--latency-kernel',type=Path)
    episode.add_argument('--latency-kernel-sha256')
    episode.add_argument('--timing-seed',type=int,default=0)
    episode.add_argument('--gateway-fault',action='store_true',help='owned local HTTP503 gateway at50..80s; upstream verified at8000')
    episode.add_argument('--endpoint',default='http://127.0.0.1:8000')
    episode.add_argument('--model',default='Qwen/Qwen3-8B')
    episode.add_argument('--installation-manifest',type=Path,default=Path(__file__).resolve().parents[2]/'data/manifests/local_installation.json')
    episode.add_argument('--genome',type=Path)
    episode.add_argument('--model-revision')
    episode.add_argument('--tokenizer-path')
    episode.add_argument('--tokenizer-revision')
    args=parser.parse_args(argv)
    if args.backend=='vllm' and not all([args.model_revision,args.tokenizer_path,args.tokenizer_revision]):
        parser.error('live model requires --model-revision, --tokenizer-path and --tokenizer-revision')
    if args.gateway_fault and args.backend!='vllm':
        parser.error('--gateway-fault requires verified live vllm backend')
    if args.timing_mode!='wall_clock' and (args.backend!='vllm' or args.gateway_fault):
        parser.error('virtual timing requires direct verified live vllm; gateway unsupported')
    if (args.latency_kernel is not None or args.latency_kernel_sha256 is not None) and args.timing_mode!='calibrated':
        parser.error('kernel arguments require calibrated timing')
    if args.timing_mode=='calibrated' and not all([args.latency_kernel,args.latency_kernel_sha256]):
        parser.error('calibrated timing requires immutable kernel path and checksum')
    # No destructive output replacement and no silent rerun of completed attempts.
    args.out.mkdir(parents=True,exist_ok=False)
    source=Path(__file__).parent
    snapshot=args.out/'source_snapshot'; snapshot.mkdir()
    for path in sorted(source.glob('*.py')): shutil.copy2(path,snapshot/path.name)
    source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(snapshot.glob('*.py'))}
    try: commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    except subprocess.CalledProcessError: commit=None
    manifest={'schema':1,'status':'running','namespace':'PILOT_REFERENCE_V1','source_commit':commit,
              'source_file_sha256':source_hashes,'started_utc':datetime.now(timezone.utc).isoformat(),
              'arguments':{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},
              'model_revision_verified':False,'confirmatory':False}
    write_json(args.out/'manifest.json',manifest)
    engine=None
    backend=None
    metrics=None
    failure=None
    durable=[]
    telemetry=None
    gateway=None
    try:
        genome=compile_genome(json.loads(args.genome.read_text()) if args.genome else DEFAULT_GENOME)
        write_json(args.out/'genome.json',genome)
        manifest['genome_sha256']=hashlib.sha256((args.out/'genome.json').read_bytes()).hexdigest()
        write_json(args.out/'manifest.json',manifest)
        if args.backend=='classical':
            backend=FixtureBackend(ClassicalController().decide)
            backend.name='CLASSICAL_DEVELOPMENT'
        else:
            verification=verify_installation(args.installation_manifest,args.endpoint,args.model,args.model_revision,args.tokenizer_revision,args.tokenizer_path)
            shutil.copy2(args.installation_manifest,args.out/'installation.json')
            write_json(args.out/'installation_verification.json',verification)
            manifest.update(model_revision_verified=True,installation_sha256=verification['installation_sha256'],
                            verification_scope=verification['scope'])
            write_json(args.out/'manifest.json',manifest)
            endpoint=args.endpoint
            if args.gateway_fault:
                gateway=GatewayFixture(args.out/'gateway',verification)
                gateway.start();endpoint=gateway.endpoint
                manifest['controlled_gateway']={'fixture':'LOCAL_HTTP_GATEWAY_503','upstream':args.endpoint,
                    'endpoint':endpoint,'after_seconds':50,'duration_seconds':30,'gpu_or_server_crash':False}
                write_json(args.out/'manifest.json',manifest)
            backend=VLLMBackend(endpoint,args.model,args.model_revision,args.tokenizer_path,args.tokenizer_revision,seed=args.seed,genome=genome)
        transport=backend
        if args.timing_mode!='wall_clock':
            from .timing import CalibratedBackend,EmpiricalLatencyKernel
            kernel=EmpiricalLatencyKernel.read(args.latency_kernel,args.latency_kernel_sha256) if args.timing_mode=='calibrated' else None
            if kernel is not None:
                shutil.copy2(args.latency_kernel,args.out/'latency_kernel.json')
            backend=CalibratedBackend(transport,mode=args.timing_mode,kernel=kernel,seed=args.timing_seed,verified_installation=verification)
        engine_type=gateway_engine_class() if gateway else Engine
        engine=engine_type(development_world(args.seed,args.bodies,args.regime),backend,wall_clock=args.backend=='vllm' and args.timing_mode=='wall_clock',
                      timing_mode=args.timing_mode if args.backend=='vllm' else 'reference',
                      fixed_total=args.fixed_total,journal=args.out/'credits.jsonl',genome=genome,
                      context_token_counter=getattr(backend,'context_token_counter',None),
                      **({'gateway_fixture':gateway} if gateway else {}))
        for owner, attribute, name in [(engine, 'events', 'events'), (engine.network, 'events', 'network'),
                                       (engine, 'trajectory', 'trajectories'), (engine, 'requests_log', 'completions'),
                                       (transport, 'raw_records', 'model_raw'),
                                       (transport, 'lifecycle_records', 'model_lifecycle')]:
            if hasattr(owner, attribute):
                sink=DurableRecords(args.out/(name+'.stream.jsonl'), getattr(owner, attribute))
                setattr(owner, attribute, sink); durable.append(sink)
        if args.backend=='vllm':
            telemetry=GPUTelemetry(verification['installation']['gpu_uuid'],raw_path=args.out/'telemetry.stream.jsonl',extra_sample=lambda:{'sim_steps':engine.tick_index}).start()
        metrics=engine.run()
    except Exception as error:
        failure=error
        # Correctness/programming failures are never automatically eligible for
        # infrastructure retry. Preserve all available evidence before rethrow.
        status='correctness_failed' if isinstance(error,AssertionError) else ('infrastructure_failed' if isinstance(error,(OSError,TimeoutError,ConnectionError)) else 'execution_failed')
        manifest.update(status=status,failure={'type':type(error).__name__,'message':str(error)},retry_eligible=False)
        if engine:
            if isinstance(error,AssertionError): engine.structural_violations+=1
            engine.emit('episode_aborted',failure_type=type(error).__name__,reason=str(error),classification=status)
    finally:
        if engine:
            try: engine.close()
            except Exception as close_error:
                manifest['cleanup_failure']={'type':type(close_error).__name__,'message':str(close_error)}
                if failure is None:
                    failure=close_error
                    if isinstance(close_error,AssertionError): engine.structural_violations+=1
                    manifest.update(status='correctness_failed' if isinstance(close_error,AssertionError) else 'execution_failed',retry_eligible=False)
            if metrics is None:
                try: metrics=engine.metrics()
                except Exception as metric_error:
                    manifest['partial_metrics_failure']=type(metric_error).__name__
            for name,records in [('events',engine.events),('network',engine.network.events),
                                 ('trajectories',engine.trajectory),('completions',engine.requests_log),
                                 ('model_raw',getattr(backend,'raw_records',[]))]:
                with gzip.open(args.out/(name+'.jsonl.gz'),'wt') as stream:
                    for record in records:
                        stream.write(json.dumps(record,sort_keys=True,allow_nan=False,default=lambda x:asdict(x) if is_dataclass(x) else str(x))+'\n')
        elif backend:
            backend.close()
        if gateway is not None:
            try:
                gateway.close()  # Backend drained first; retain every upstream completion.
                gateway_audit=audit_gateway(gateway.out,getattr(backend,'raw_records',[]))
                write_json(args.out/'gateway_summary.json',gateway_audit)
                if metrics is not None:
                    apply_gateway_accounting(metrics,gateway_audit,expected_steps=round(engine.world.horizon/engine.world.dt))
            except Exception as gateway_error:
                manifest['gateway_cleanup_failure']={'type':type(gateway_error).__name__,'message':str(gateway_error)}
                if failure is None:
                    failure=gateway_error
                    manifest.update(status='execution_failed',retry_eligible=False)
        if telemetry is not None:
            telemetry.stop()
            measured=telemetry.summary()
            write_json(args.out/'telemetry.json',measured)
            if metrics is not None:
                metrics.update(gpu_seconds=measured['allocated_gpu_seconds'],gpu_time_definition=measured['allocation_time_definition'],gpu_energy_joules=measured['gpu_energy_joules'],gpu_energy_method=measured['energy_method'])
        if metrics is not None:
            if failure is not None: metrics['status']=manifest['status']
            write_json(args.out/'metrics.json',metrics)
            if failure is None: manifest['status']=metrics['status']
        for sink in durable: sink.close()
        manifest['finished_utc']=datetime.now(timezone.utc).isoformat()
        manifest['raw_evidence_durability']='append-only stream files fsync every record; abrupt loss retains complete prior records; partial final line requires explicit recovery audit; not automatic episode resume'
        manifest['artifact_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.out.iterdir()) if p.is_file() and p.name!='manifest.json'}
        write_json(args.out/'manifest.json',manifest)
    if failure is not None: raise failure
    print(json.dumps(metrics,sort_keys=True,allow_nan=False))
    return 0 if metrics['status'] in ('completed','completed_controlled_gateway_fault') else 2


if __name__=='__main__':
    raise SystemExit(main())
