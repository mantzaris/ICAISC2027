#!/usr/bin/env python3
"""One predeclared actual mutation plus four ordinary/four recovery executions."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import random
import shutil
import subprocess
import sys
import time
PROJECT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    with p.open('x') as f:json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())

def main():
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--fixture',action='store_true')
    args=p.parse_args()
    if not args.execute:raise SystemExit('Use --execute for the prospectively specified integration')
    os.environ['PYTHONDONTWRITEBYTECODE']='1'
    config=json.loads((PROJECT/'configs/integration_development.json').read_text())
    serving=json.loads((PROJECT/'configs/serving_local_development.json').read_text())
    model_manifest=json.loads((PROJECT/'data/manifests/local_model.json').read_text())
    seed_genome=json.loads((PROJECT/'configs/pilot_genome.json').read_text())
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=PROJECT/'work/panel_integration'/stamp;out.mkdir(parents=True)
    source={str(x.relative_to(PROJECT)):sha(x) for x in sorted((PROJECT/'src/gprme').glob('*.py'))}
    source['scripts/run_panel_integration.py']=sha(Path(__file__))
    source['configs/integration_development.json']=sha(PROJECT/'configs/integration_development.json')
    shutil.copytree(PROJECT/'src/gprme',out/'source/gprme',ignore=shutil.ignore_patterns('__pycache__'))
    shutil.copyfile(__file__,out/'run_panel_integration.py');sys.path.insert(0,str(out/'source'))
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=PROJECT,text=True).strip()
    from gprme.schema import compile_runtime_genome,plan,digest
    from gprme.evaluation import PanelEvaluator
    from gprme.serving import VLLMBackend,FixtureBackend
    from gprme.evidence import DurableRecords
    from gprme.installation import verify_installation
    from gprme.mutation import ModelMutation
    from gprme.telemetry import GPUTelemetry
    manifest={'status':'started','utc':stamp,'source':source,'source_commit':commit,'configuration':config,
        'fixture':args.fixture,'source_digest':digest(source),'model_manifest_sha256':sha(PROJECT/'data/manifests/local_model.json')}
    installation_path=PROJECT/'data/manifests/local_installation.json'
    if not args.fixture:
        manifest['installation']=verify_installation(installation_path,serving['server_endpoint'],serving['model'],
            config['model_revision'],config['tokenizer_revision'],model_manifest['local_path'])
        shutil.copyfile(installation_path,out/'installation.json')
    write(out/'manifest.json',manifest)
    print(json.dumps({'event':'started','directory':str(out),'fixture':args.fixture}),flush=True)
    def factory(genome,seed):
        if args.fixture:
            b=FixtureBackend(lambda c:plan(c['time'],('wait',[]),ttl=2));b.name='INTEGRATION_TEST_FIXTURE';return b
        b=VLLMBackend(serving['server_endpoint'],serving['model'],config['model_revision'],
                      model_manifest['local_path'],config['tokenizer_revision'],genome,concurrency=2,seed=seed)
        b.name='FULL_DEVELOPMENT_INTEGRATION';return b
    mutation_cost=None;mutation_telemetry=None
    if args.fixture:genome=seed_genome
    else:
        from transformers import AutoTokenizer
        tokenizer=AutoTokenizer.from_pretrained(model_manifest['local_path'],revision=config['tokenizer_revision'],local_files_only=True)
        mutation=ModelMutation(serving['server_endpoint'],serving['model'],config['model_revision'],tokenizer,
            config['tokenizer_revision'],lambda r:{'gpu_seconds':r['end_wall']-r['start_wall'],
                'allocation_basis':'exclusive request wall interval on sole serving GPU; enclosing stage telemetry separately retains overhead'},
            run_id=stamp,seed=3400,installation_manifest_sha256=sha(installation_path))
        sinks=[]
        for field in ('raw_records','lifecycle_records'):
            if hasattr(mutation,field):
                sink=DurableRecords(out/('mutation_'+field+'.jsonl'));setattr(mutation,field,sink);sinks.append(sink)
        meter=GPUTelemetry(serving['gpu_uuid'],out/'mutation_telemetry.jsonl');meter.start()
        try:proposal=mutation(seed_genome,0,random.Random(3400))
        finally:
            meter.stop();mutation_telemetry=meter.summary();write(out/'mutation_telemetry_summary.json',mutation_telemetry)
            for s in sinks:s.close()
        mutation_cost={'gpu_seconds':mutation_telemetry['allocated_gpu_seconds'],
            'requests':sum(bool(x.get('server_request')) for x in mutation.raw_records),
            'input_tokens':sum(x.get('prompt_tokens',0) for x in mutation.raw_records),
            'output_tokens':sum(x.get('completion_tokens',0) for x in mutation.raw_records)}
        write(out/'proposal.json',{'proposal':proposal,'stage_costs':mutation_cost})
        try:genome=compile_runtime_genome(proposal['raw'],lambda text:len(tokenizer.encode(text)))
        except (ValueError,TypeError) as error:
            write(out/'result.json',{'status':'mutation_rejected','error':str(error),'costs':mutation_cost,
                  'limitations':'No four-world/fork evaluation ran; invalid mutation consumes the only declared proposal.'})
            print(json.dumps({'event':'mutation_rejected','error':str(error),'directory':str(out)}),flush=True);return
    write(out/'genome.json',genome)
    evaluator=PanelEvaluator(out/'evaluation',config,factory,method='FULL',policy_seed=3400,source_commit=commit,
        gpu_uuid=None if args.fixture else serving['gpu_uuid'])
    try:
        result=evaluator(genome,config['panel']);values=result.descriptors(config['panel'])
    except BaseException as error:
        write(out/'failure.json',{'type':type(error).__name__,'error':str(error),'mutation_costs':mutation_cost});raise
    record={'status':'completed_non_generative_integration_fixture' if args.fixture else 'completed_real_mutation_four_episode_four_fork_integration',
            'directory':str(out),'source_digest':manifest['source_digest'],'source_commit':commit,
            'genome_sha256':digest(genome),'configuration_sha256':digest(config),'descriptors':values,
            'mutation_costs':mutation_cost,'mutation_telemetry':mutation_telemetry,'evaluations':evaluator.calls,
            'confirmatory':False,'archive_edges_frozen':False,'limitations':['CPU reference dynamics only.',
                'Single candidate is integration evidence, not a descriptor pilot, efficacy comparison, or adequate search.',
                'No archive bins fabricated; raw descriptors retained until independent pilot determines empirical edges.']}
    write(out/'result.json',record);record['result_sha256']=sha(out/'result.json');record['manifest_sha256']=sha(out/'manifest.json')
    target=PROJECT/'data/manifests'/f'panel_integration_{stamp}.json';write(target,record)
    print(json.dumps({'event':'finished','manifest':str(target),'descriptors':values}),flush=True)
if __name__=='__main__':main()
