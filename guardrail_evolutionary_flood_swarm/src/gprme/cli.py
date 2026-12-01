"""Reproducible development episode entry point; test-bank execution is separate."""
import argparse
from dataclasses import asdict, is_dataclass
from datetime import datetime, timezone
import gzip
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from .controllers import ClassicalController
from .engine import Engine
from .schema import canonical
from .serving import FixtureBackend, VLLMBackend
from .world import development_world


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n')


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
    episode.add_argument('--endpoint',default='http://127.0.0.1:8000')
    episode.add_argument('--model',default='Qwen/Qwen3-8B')
    episode.add_argument('--model-revision')
    episode.add_argument('--tokenizer-path')
    episode.add_argument('--tokenizer-revision')
    args=parser.parse_args(argv)
    if args.backend=='vllm' and not all([args.model_revision,args.tokenizer_path,args.tokenizer_revision]):
        parser.error('live model requires --model-revision, --tokenizer-path and --tokenizer-revision')
    # No destructive output replacement and no silent rerun of completed attempts.
    args.out.mkdir(parents=True,exist_ok=False)
    source=Path(__file__).parent
    source_hashes={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(source.glob('*.py'))}
    try: commit=subprocess.check_output(['git','rev-parse','HEAD'],text=True).strip()
    except subprocess.CalledProcessError: commit=None
    manifest={'schema':1,'status':'running','namespace':'PILOT_REFERENCE_V1','source_commit':commit,
              'source_file_sha256':source_hashes,'started_utc':datetime.now(timezone.utc).isoformat(),
              'arguments':{k:str(v) if isinstance(v,Path) else v for k,v in vars(args).items()},
              'model_revision_verified':False,'confirmatory':False}
    write_json(args.out/'manifest.json',manifest)
    engine=None
    try:
        if args.backend=='classical':
            backend=FixtureBackend(ClassicalController().decide)
            backend.name='CLASSICAL_DEVELOPMENT'
        else:
            backend=VLLMBackend(args.endpoint,args.model,args.model_revision,args.tokenizer_path,args.tokenizer_revision,seed=args.seed)
        engine=Engine(development_world(args.seed,args.bodies,args.regime),backend,wall_clock=args.backend=='vllm',
                      fixed_total=args.fixed_total,journal=args.out/'credits.jsonl')
        metrics=engine.run()
        for name,records in [('events',engine.events),('network',engine.network.events),
                             ('trajectories',engine.trajectory),('completions',engine.requests_log),
                             ('model_raw',getattr(backend,'raw_records',[]))]:
            with gzip.open(args.out/(name+'.jsonl.gz'),'wt') as stream:
                for record in records:
                    stream.write(json.dumps(record,sort_keys=True,allow_nan=False,default=lambda x:asdict(x) if is_dataclass(x) else str(x))+'\n')
        write_json(args.out/'metrics.json',metrics)
        manifest.update(status=metrics['status'],finished_utc=datetime.now(timezone.utc).isoformat())
        manifest['artifact_sha256']={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(args.out.iterdir()) if p.is_file() and p.name!='manifest.json'}
        write_json(args.out/'manifest.json',manifest)
        print(json.dumps(metrics,sort_keys=True,allow_nan=False))
        return 0 if metrics['status']=='completed' else 2
    except Exception as error:
        manifest.update(status='infrastructure_failed',failure={'type':type(error).__name__,'message':str(error)})
        write_json(args.out/'manifest.json',manifest)
        raise
    finally:
        if engine: engine.close()


if __name__=='__main__':
    raise SystemExit(main())
