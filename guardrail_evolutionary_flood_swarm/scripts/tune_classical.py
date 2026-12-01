#!/usr/bin/env python3
"""Execute and retain all prospectively declared conventional tuning attempts."""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
import multiprocessing as mp
import os
from pathlib import Path
import shutil
import sys
import time

PROJECT = Path(__file__).resolve().parents[1]

def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path, value):
    with path.open('x') as f:
        json.dump(value,f,indent=2,allow_nan=False); f.write('\n'); f.flush(); os.fsync(f.fileno())

def episode(job):
    directory, source, config, scenario, genome = job
    sys.path.insert(0, source)
    from gprme.baselines import ClassicalConfig, TunableClassical
    from gprme.engine import Engine
    from gprme.world import development_world
    from gprme.serving import FixtureBackend
    from gprme.evidence import DurableRecords
    d = Path(directory); d.mkdir()
    compressed=bool(scenario.pop('_compressed',False));projected=bool(scenario.pop('_projected',False))
    if compressed:
        from gprme.compressed_evidence import CompressedDurableRecords
        Recorder=CompressedDurableRecords
    else:Recorder=DurableRecords
    counter=None;setup_cpu=time.process_time();setup_wall=time.monotonic()
    if projected:
        from gprme.prompting import RuntimePromptCounter
        from transformers import AutoTokenizer
        mm=json.loads((PROJECT/'data/manifests/local_model.json').read_text())
        tokenizer=AutoTokenizer.from_pretrained(mm['local_path'],revision=mm['tokenizer_revision'],local_files_only=True)
        counter=RuntimePromptCounter(tokenizer,genome,mm['tokenizer_revision'])
    setup={'cpu_seconds':time.process_time()-setup_cpu,'wall_seconds':time.monotonic()-setup_wall}
    write(d/'job.json', {'config':config,'scenario':scenario,'genome':genome})
    backend = FixtureBackend(TunableClassical(ClassicalConfig(**config)).decide)
    backend.name = 'CLASSICAL'
    e = Engine(development_world(scenario['seed'],8,scenario['regime']),backend,genome=genome,
               journal=d/'credits.jsonl',context_token_counter=counter)
    records = []
    for attribute in ('events','requests_log','trajectory'):
        recorder=Recorder(d/(attribute+('.jsonl.gz' if compressed else '.jsonl'))); setattr(e,attribute,recorder); records.append(recorder)
    recorder=Recorder(d/('network.jsonl.gz' if compressed else 'network.jsonl')); e.network.events=recorder; records.append(recorder)
    start,cpu=time.monotonic(),time.process_time()
    try:
        metrics=e.run()
        result={'status':'completed','metrics':metrics,'cpu_seconds':time.process_time()-cpu,
                'wall_seconds':time.monotonic()-start,'setup':setup}
    except BaseException as error:
        write(d/'failure.json',{'type':type(error).__name__,'error':str(error),'time':e.now,
              'cpu_seconds':time.process_time()-cpu,'wall_seconds':time.monotonic()-start})
        raise
    finally:
        e.close()
        for recorder in records: recorder.close()
    result['raw']={p.name:{'sha256':sha(p),'bytes':p.stat().st_size} for p in d.iterdir() if p.is_file()}
    write(d/'result.json',result)
    return {'path':str(d),'config':config,'scenario':scenario,**result}

def main():
    p=argparse.ArgumentParser(); p.add_argument('--execute',action='store_true'); p.add_argument('--workers',type=int,default=3); p.add_argument('--config',type=Path,default=PROJECT/'configs/baseline_development.json')
    a=p.parse_args()
    if not a.execute: raise SystemExit('Use --execute to run prospectively declared development jobs')
    if not 1<=a.workers<=4: raise ValueError('1–4 CPU workers allowed')
    os.environ['CUDA_VISIBLE_DEVICES']=''; os.environ['PYTHONDONTWRITEBYTECODE']='1'
    config=json.loads(a.config.read_text())
    genome=json.loads((PROJECT/config.get('genome','configs/pilot_genome.json')).read_text())
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=PROJECT/'work/classical_tuning'/stamp;out.mkdir(parents=True)
    import importlib.util
    spec=importlib.util.spec_from_file_location('_source_bundle',PROJECT/'src/gprme/source_bundle.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    hashes=helper.capture_source(PROJECT,out/'source')
    sources={'src/gprme/'+name:value for name,value in hashes.items()}
    sources['scripts/tune_classical.py']=sha(Path(__file__))
    sources[str(a.config.resolve().relative_to(PROJECT))]=sha(a.config)
    digest=hashlib.sha256(json.dumps(sources,sort_keys=True).encode()).hexdigest()
    shutil.copyfile(__file__,out/'tune_classical.py')
    write(out/'manifest.json',{'source_hashes':sources,'source_digest':digest,'configuration':config,'genome':genome,
          'created_utc':stamp,'status':'started','confirmatory':False,'workers':a.workers})
    jobs=[(str(out/f'config-{i}-world-{s["seed"]}'),str(out/'source'),c,dict(s,_compressed=config.get('evidence_compression')=='independent_gzip_members_v1',_projected=config.get('shared_prompt_projection',False)),genome)
          for i,c in enumerate(config['configurations']) for s in config['worlds']]
    started=time.monotonic(); rows=[]
    print(json.dumps({'event':'started','directory':str(out),'episodes':len(jobs)}),flush=True)
    with ProcessPoolExecutor(max_workers=a.workers,mp_context=mp.get_context('spawn')) as pool:
        for r in pool.map(episode,jobs):
            rows.append(r)
            print(json.dumps({'event':'completed','episodes':len(rows),'completion':r['metrics']['completion']}),flush=True)
    scores=[]
    for c in config['configurations']:
        rr=[r for r in rows if r['config']==c]
        scores.append({'config':c,'config_sha256':hashlib.sha256(json.dumps(c,sort_keys=True).encode()).hexdigest(),
                       'episodes':len(rr),'mean_completion':sum(r['metrics']['completion'] for r in rr)/len(rr),
                       'mean_cpu_seconds':sum(r['cpu_seconds'] for r in rr)/len(rr)})
    scores.sort(key=lambda r:(-r['mean_completion'],r['mean_cpu_seconds'],r['config_sha256']))
    result={'status':'completed_development_tuning','directory':str(out),'scores':scores,'selected':scores[0],
            'episodes':len(rows),'wall_seconds':time.monotonic()-started,'cpu_seconds':sum(r['cpu_seconds'] for r in rows),
            'model_requests':0,'source_digest':digest,'setup_cpu_seconds':sum(r['setup']['cpu_seconds'] for r in rows),'setup_wall_seconds':sum(r['setup']['wall_seconds'] for r in rows),'rows':rows}
    write(out/'result.json',result)
    compact={k:v for k,v in result.items() if k!='rows'}
    compact.update(result_sha256=sha(out/'result.json'),manifest_sha256=sha(out/'manifest.json'))
    target=PROJECT/'data/manifests'/f'classical_tuning_{stamp}.json'; write(target,compact)
    print(json.dumps({'event':'finished','manifest':str(target),'selected':scores[0]}),flush=True)

if __name__=='__main__': main()
