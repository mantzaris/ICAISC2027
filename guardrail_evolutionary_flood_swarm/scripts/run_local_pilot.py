#!/usr/bin/env python3
"""Actual mixed-model serving workload alongside CPU physics; not a method test."""
import argparse
from concurrent.futures import ThreadPoolExecutor, wait, FIRST_COMPLETED
from dataclasses import asdict
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import threading
import time
from urllib.request import Request, urlopen

from gprme.controllers import ClassicalController
from gprme.engine import Engine
from gprme.evidence import DurableRecords
from gprme.pilot import summarize_pilot
from gprme.schema import DEFAULT_GENOME, GENOME_SCHEMA, PLAN_SCHEMA, canonical, compile_genome, compile_plan, generation_schema
from gprme.serving import FixtureBackend, VLLMBackend, LocalPromptLimit
from gprme.telemetry import GPUTelemetry
from gprme.world import development_world

PROJECT=Path(__file__).resolve().parents[1]
REFLECTION_SCHEMA={'type':'object','additionalProperties':False,
 'required':['summary','evidence_ids','task_ids'],
 'properties':{'summary':{'type':'string','maxLength':320},
               'evidence_ids':{'type':'array','maxItems':8,'items':{'type':'string'}},
               'task_ids':{'type':'array','maxItems':8,'items':{'type':'string'}}}}


def validate_reflection(raw, context):
    value=json.loads(raw)
    if not isinstance(value,dict) or set(value)!=set(REFLECTION_SCHEMA['required']): raise ValueError('reflection fields')
    if not isinstance(value['summary'],str) or len(value['summary'])>320: raise ValueError('reflection length')
    for key,field in [('evidence_ids','observations'),('task_ids','tasks')]:
        if not isinstance(value[key],list) or len(value[key])>8: raise ValueError('reflection references')
        known={item['id'] for item in context[field]}
        if any(not isinstance(item,str) or item not in known for item in value[key]): raise ValueError('invented reflection reference')
    return value


def atomic_json(path,value):
    temporary=path.with_suffix(path.suffix+'.tmp')
    temporary.write_text(json.dumps(value,sort_keys=True,indent=2,allow_nan=False)+'\n'); temporary.replace(path)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',type=Path,required=True)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--count',type=int,default=1000)
    args=parser.parse_args()
    if args.count<=0 or args.count%10: parser.error('--count must be a positive multiple of ten; only >=1000 meets request count gate')
    args.out.mkdir(parents=True,exist_ok=False)
    config=json.loads((PROJECT/'configs/local_pilot.json').read_text())
    installation_path=PROJECT/'data/manifests/local_installation.json'
    installation=json.loads(installation_path.read_text())
    from gprme.installation import verify_installation
    verify_installation(installation_path,'http://127.0.0.1:8000',installation['model'],installation['model_revision'],installation['tokenizer_revision'],installation['model_path'])
    shutil.copy2(installation_path,args.out/'installation.json')
    model_manifest=PROJECT/'data/manifests/local_model.json'
    shutil.copy2(model_manifest,args.out/'model.json')
    preceding=json.loads((args.episode/'manifest.json').read_text())
    metrics=json.loads((args.episode/'metrics.json').read_text())
    raw_path=args.episode/'model_raw.stream.jsonl'
    if (preceding.get('status')!='completed' or not preceding.get('model_revision_verified')
            or preceding['arguments'].get('backend')!='vllm'
            or preceding['arguments'].get('model_revision')!=installation['model_revision']
            or preceding['arguments'].get('model')!=installation['model']
            or preceding['arguments'].get('tokenizer_revision')!=installation['tokenizer_revision']
            or metrics.get('status')!='completed' or metrics.get('model_requests',0)<=0
            or preceding.get('artifact_sha256',{}).get('metrics.json')!=hashlib.sha256((args.episode/'metrics.json').read_bytes()).hexdigest()
            or metrics.get('evidence_class')!='live_development' or metrics.get('physics_steps')!=1800
            or preceding.get('artifact_sha256',{}).get(raw_path.name)!=hashlib.sha256(raw_path.read_bytes()).hexdigest()):
        raise ValueError('preceding actual episode provenance/completion/checksum mismatch')
    genome_path=args.episode/'genome.json'
    if preceding.get('genome_sha256')!=hashlib.sha256(genome_path.read_bytes()).hexdigest():
        raise ValueError('preceding episode genome checksum mismatch')
    genome=compile_genome(json.loads(genome_path.read_text()))
    shutil.copy2(genome_path,args.out/'genome.json')
    contexts=[json.loads(line)['context'] for line in (args.episode/'model_raw.stream.jsonl').read_text().splitlines() if json.loads(line).get('status')=='completed']
    if not contexts: raise ValueError('preceding actual episode contexts required')
    source_hashes={str(p.relative_to(PROJECT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((PROJECT/'src/gprme').glob('*.py'))}
    source_hashes['scripts/run_local_pilot.py']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    for relative in source_hashes:
        target=args.out/'source_snapshot'/relative; target.parent.mkdir(parents=True,exist_ok=True)
        shutil.copy2(Path(__file__) if relative=='scripts/run_local_pilot.py' else PROJECT/relative,target)
    manifest={'status':'running','namespace':config['namespace'],'config':config,'count':args.count,
              'source_sha256':source_hashes,'installation_sha256':hashlib.sha256(installation_path.read_bytes()).hexdigest(),
              'source_episode':str(args.episode),'source_episode_manifest_sha256':hashlib.sha256((args.episode/'manifest.json').read_bytes()).hexdigest(),
              'started_utc':datetime.now(timezone.utc).isoformat(),'confirmatory':False}
    atomic_json(args.out/'manifest.json',manifest)
    records=DurableRecords(args.out/'requests.jsonl')
    lifecycle=DurableRecords(args.out/'lifecycle.jsonl')
    try:
        backend=VLLMBackend('http://127.0.0.1:8000',installation['model'],installation['model_revision'],installation['model_path'],installation['tokenizer_revision'],genome=genome)
        backend.lifecycle_records=lifecycle
        # Runtime records also go to the same durable terminal ledger; no model fixture.
        backend.raw_records=DurableRecords(args.out/'runtime_terminal.jsonl')
        tokenizer=backend.tokenizer
    except BaseException as error:
        records.close(); lifecycle.close()
        manifest.update(status='setup_failed',failure={'type':type(error).__name__,'message':str(error)})
        atomic_json(args.out/'manifest.json',manifest)
        raise
    stop=threading.Event(); physics={'sim_steps':0,'episodes':0}; physics_errors=[]
    def run_physics():
        try:
            while not stop.is_set():
                controller=FixtureBackend(ClassicalController().decide)
                engine=Engine(development_world(9000+physics['episodes'],8,'mixed'),controller)
                start=time.monotonic()
                while engine.now+engine.world.dt<=engine.world.horizon+1e-8 and not stop.is_set():
                    target=start+(engine.tick_index+1)*engine.world.dt
                    if stop.wait(max(0,target-time.monotonic())): break
                    engine.step(); physics['sim_steps']+=1
                engine.close(); physics['episodes']+=1
        except Exception as error:
            physics_errors.append({'type':type(error).__name__,'error':str(error)}); stop.set()
    worker=threading.Thread(target=run_physics,name='pilot-cpu-physics',daemon=True)
    telemetry=GPUTelemetry(installation['gpu_uuid'],raw_path=args.out/'telemetry.jsonl',extra_sample=lambda:dict(physics))
    storage_start=shutil.disk_usage(PROJECT).free
    outstanding=0
    outstanding_lock=threading.Lock()
    def generate(index):
        kind=config['mixture_per_ten'][index%10]; context=contexts[index%len(contexts)]
        rid=f'pilot-{index}'; start=time.monotonic()
        with outstanding_lock: observed_outstanding=outstanding
        record={'request_id':rid,'kind':kind,'origin':'vllm','start_wall':start,'queue_depth':observed_outstanding,
                'queue_depth_definition':'measured local outstanding requests including in-service; server internal queue unmeasured',
                'admission_audit':('runtime grammar only' if kind=='runtime' else 'reflection grammar and reference membership only' if kind=='reflection' else 'genome compiler only')+'; no engine admission or semantic entailment claim',
                'context_index':index%len(contexts),'status':'request_failed','server_request':False,
                'malformed':False,'rejected':False,'truncated':False}
        lifecycle.append({'event':'submitted','request_id':rid,'kind':kind,'monotonic':start,'context':context})
        fatal=None
        try:
            if kind=='runtime':
                completion=backend._generate(context,rid,start)
                record.update(status='completed',server_request=True,prompt_tokens=completion.prompt_tokens,
                              completion_tokens=completion.completion_tokens,truncated=completion.finish_reason!='stop',
                              raw=completion.raw)
                try: compile_plan(completion.raw)
                except ValueError: record.update(malformed=True,rejected=True)
            else:
                if kind=='mutation':
                    schema=generation_schema(GENOME_SCHEMA); cap=1024
                    system='Mutate this civilian sensing protocol. Return a compact valid complete version 2 genome under 1024 tokens. Typed rules and tool permissions must remain within the schema. Do not add physical sensors. Use only allowlisted triggers/memory orders/message classes. Keep instruction strings short.'
                    content=canonical({'parent':genome,'proposal_index':index})
                else:
                    schema=generation_schema(REFLECTION_SCHEMA); cap=192
                    system='Summarize only this civilian sensing agent local evidence and pending tasks. Return compact JSON under 192 tokens, with summary at most 320 characters. Cite only provided evidence/task IDs, preserve uncertainty, and invent no measurement. This is a reflection serving workload, not an action plan.'
                    content=canonical(context)
                messages=[{'role':'system','content':system},{'role':'user','content':content}]
                prompt=tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False)
                if len(prompt)>4096-cap: raise LocalPromptLimit('local pilot prompt cap')
                payload={'model':installation['model'],'messages':messages,'max_tokens':cap,'temperature':.7,'top_p':.8,'top_k':20,'seed':10000+index,
                         'chat_template_kwargs':{'enable_thinking':False},
                         'response_format':{'type':'json_schema','json_schema':{'name':kind,'schema':schema}}}
                body=json.dumps(payload,separators=(',',':'),allow_nan=False).encode()
                record['request']=payload; record['server_request']=True; record['request_body']=body.decode()
                lifecycle.append({'event':'dispatch_intent','request_id':rid,'monotonic':time.monotonic(),'request':payload,'request_body':body.decode()})
                request=Request('http://127.0.0.1:8000/v1/chat/completions',data=body,headers={'Content-Type':'application/json'})
                with urlopen(request,timeout=180) as response: result=json.load(response)
                record['response']=result
                choice=result['choices'][0]; usage=result['usage']; raw=choice['message']['content']
                record.update(status='completed',prompt_tokens=usage['prompt_tokens'],completion_tokens=usage['completion_tokens'],
                              raw=raw,truncated=choice['finish_reason']!='stop')
                try:
                    if kind=='mutation': compile_genome(raw,lambda s:len(tokenizer.encode(s)))
                    else: validate_reflection(raw,context)
                except (ValueError,TypeError,KeyError): record.update(malformed=True,rejected=True)
        except Exception as error:
            record.update(error=str(error),error_type=type(error).__name__)
            if not isinstance(error,(OSError,TimeoutError,LocalPromptLimit)): fatal=error
        if kind=='runtime':
            terminal=next((r for r in reversed(backend.raw_records) if r['request_id']==rid),None)
            if terminal is not None:
                record['server_request']=terminal['server_request']
                record['runtime_terminal_request_id']=rid
        record['end_wall']=time.monotonic()
        record['rejected']=record['rejected'] or record['truncated']
        records.append(record)
        if fatal is not None: raise fatal
        return record
    try:
        telemetry.start(); worker.start()
        with ThreadPoolExecutor(max_workers=2) as pool:
            active=set(); next_index=0
            while next_index<args.count or active:
                while next_index<args.count and len(active)<2:
                    with outstanding_lock: outstanding+=1
                    active.add(pool.submit(generate,next_index)); next_index+=1
                done,active=wait(active,return_when=FIRST_COMPLETED)
                for future in done:
                    future.result()
                    with outstanding_lock: outstanding-=1
                if len(records)%10==0:
                    print(json.dumps({'completed_attempts':len(records),'target':args.count,'physics_steps':physics['sim_steps']}),flush=True)
                if physics_errors: raise RuntimeError('concurrent physics failed')
        manifest['status']='completed_workload'
    except BaseException as error:
        manifest.update(status='failed',failure={'type':type(error).__name__,'message':str(error)}); raise
    finally:
        cleanup_errors=[]
        stop.set()
        for name,cleanup in [('physics',lambda:worker.join() if worker.ident else None),
                             ('telemetry',lambda:telemetry.stop() if telemetry.wall_start is not None else None),
                             ('backend',backend.close),('runtime_records',backend.raw_records.close)]:
            try: cleanup()
            except Exception as error: cleanup_errors.append({'stage':name,'type':type(error).__name__,'error':str(error)})
        if cleanup_errors:
            manifest.update(status='cleanup_failed',cleanup_errors=cleanup_errors)
        try:
            measured=telemetry.summary() if telemetry.wall_end is not None else {}

            measured.update(physics_samples=[{'wall_seconds':s['wall_seconds'],'sim_steps':s['sim_steps']} for s in telemetry.samples if 'sim_steps' in s],
                            simulator_steps=physics['sim_steps'],installation_manifest_sha256=manifest['installation_sha256'])
            summary=summarize_pilot(list(records),[],measured)
            summary.update(physics_errors=physics_errors,cleanup_errors=cleanup_errors,
                           gpu_energy_joules=measured.get('gpu_energy_joules'),energy_method=measured.get('energy_method'),
                           scope='mixed serving workload only; real episodes and row-specific forecasts joined separately',
                           directory_bytes=sum(p.stat().st_size for p in args.out.rglob('*') if p.is_file()),
                           filesystem_free_change_bytes=storage_start-shutil.disk_usage(PROJECT).free)
            atomic_json(args.out/'summary.json',summary); atomic_json(args.out/'telemetry_summary.json',measured)
        except BaseException as error:
            manifest.update(status='analysis_failed',analysis_failure={'type':type(error).__name__,'message':str(error)})
            raise
        finally:
            records.close(); lifecycle.close()
            manifest.update(finished_utc=datetime.now(timezone.utc).isoformat(),
                            artifact_sha256={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in args.out.iterdir() if p.is_file() and p.name!='manifest.json'})
            atomic_json(args.out/'manifest.json',manifest)
    print(json.dumps(summary,sort_keys=True),flush=True)

if __name__=='__main__': main()
