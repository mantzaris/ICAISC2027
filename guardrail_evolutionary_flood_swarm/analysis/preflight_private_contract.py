#!/usr/bin/env python3
"""Exact emitted-body grammar/token preflight for prospective private_plan_v3.

Transport is intercepted with a labeled synthetic envelope. No HTTP or model
request occurs; actual pinned tokenizer, xgrammar and production body builder run.
"""
import argparse
from copy import deepcopy
import gzip,hashlib,io,json,math,time
from pathlib import Path
from unittest.mock import patch
from gprme.serving import VLLMBackend
from gprme.schema import DEFAULT_GENOME, compile_genome, compile_plan_for_context, canonical
from gprme.prompting import RuntimePromptCounter
from gprme.runtime_policy import RuntimePolicy

ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    if args.out.exists():raise FileExistsError('retain prior preflights')
    import xgrammar as xgr
    model=json.loads((ROOT/'data/manifests/local_model.json').read_text())
    genome=json.loads((ROOT/'configs/pilot_genome.json').read_text())
    episode=ROOT/'work/local_pilot/episode-n8-healthy-seed100-attempt4'
    manifest=json.loads((episode/'manifest.json').read_text())
    assert sha(episode/'model_raw.jsonl.gz')==manifest['artifact_sha256']['model_raw.jsonl.gz']
    with gzip.open(episode/'model_raw.jsonl.gz','rt') as f:rows=[json.loads(line) for line in f]
    contexts=[deepcopy(next(r['context'] for r in rows if not r['context']['tasks'])),deepcopy(next(r['context'] for r in rows if r['context']['tasks']))]
    backend=VLLMBackend('http://127.0.0.1:8000',model['model'],model['model_revision'],model['local_path'],model['tokenizer_revision'],genome=genome)
    vocab=json.loads((Path(model['local_path'])/'config.json').read_text())['vocab_size']
    compiler=xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(backend.tokenizer,vocab_size=vocab),max_threads=1,cache_enabled=True)
    results=[]
    try:
        for index,c in enumerate(contexts):
            good={'expires':math.ceil(c['time']+30),'requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
            if c['tasks']:
                task=c['tasks'][0]
                good['steps']=[{'op':'move','args':[str(task['x']),str(task['y'])]},{'op':'sample','args':[]},{'op':'transmit','args':[task['gateway'],'$sample']}]
            captured={}
            def intercept(request,**kwargs):
                captured['body']=request.data.decode();payload=json.loads(captured['body'])
                prompt=len(backend.tokenizer.apply_chat_template(payload['messages'],tokenize=True,add_generation_prompt=True,enable_thinking=False))
                return io.BytesIO(json.dumps({'choices':[{'message':{'content':json.dumps(good)},'finish_reason':'stop'}],
                    'usage':{'prompt_tokens':prompt,'completion_tokens':len(backend.tokenizer.encode(json.dumps(good),add_special_tokens=False))}}).encode())
            with patch('gprme.serving.urlopen',side_effect=intercept):completion=backend._generate(c,'r-'+str(index+1),time.monotonic())
            body=captured['body'];payload=json.loads(body);schema=payload['response_format']['json_schema']['schema']
            assert hashlib.sha256(body.encode()).hexdigest()==backend.raw_records[-1]['request_body_sha256']
            started=time.perf_counter();compiled=compiler.compile_json_schema(schema,any_whitespace=False);compile_seconds=time.perf_counter()-started
            variants=[('valid',good,True)]
            reflected=deepcopy(good);reflected['reflection']={'summary':'Need fresh local evidence.','evidence_ids':[], 'task_ids':[c['tasks'][0]['id']] if c['tasks'] else []}
            variants.append(('valid_optional_reflection',reflected,True))
            bad=deepcopy(reflected);bad['reflection']['task_ids']=['invented_task'];variants.append(('forged_reflection_citation',bad,False))
            for name,op,args_ in [('unknown_task','request',['g0','invented_task']),('unknown_observation','transmit',['g0','invented_observation']),('unknown_peer','transmit',['invented_peer','$sample']),('alias_before_sample','inspect',['$sample'])]:
                bad=deepcopy(good);bad['steps']=[{'op':op,'args':args_}];variants.append((name,bad,False))
            for name,expiry in [('too_early',math.floor(c['time']+29)),('too_late',math.ceil(c['time']+91)),('fractional',c['time']+30.25)]:
                bad=deepcopy(good);bad['expires']=expiry;variants.append((name,bad,False))
            checks=[]
            for name,value,expected in variants:
                tokens=backend.tokenizer.encode(json.dumps(value),add_special_tokens=False);matcher=xgr.GrammarMatcher(compiled,terminate_without_stop_token=True)
                mask=xgr.allocate_token_bitmask(1,vocab);accepted=True;mask_seconds=0
                for token in tokens:
                    started=time.perf_counter();matcher.fill_next_token_bitmask(mask,0);mask_seconds+=time.perf_counter()-started
                    if not matcher.accept_token(token):accepted=False;break
                accepted=accepted and matcher.is_terminated()
                independent=True
                try:compile_plan_for_context(value,c,genome)
                except ValueError:independent=False
                if accepted!=expected or independent!=expected:raise AssertionError((index,name,accepted,independent,expected))
                checks.append({'case':name,'accepted':accepted,'independent_valid':independent,'tokens':len(tokens),'mask_seconds':mask_seconds})
            results.append({'context':'empty_tasks' if not c['tasks'] else 'known_task','request_body_sha256':hashlib.sha256(body.encode()).hexdigest(),
                'request_body':body,'schema_bytes':len(json.dumps(schema).encode()),'compile_seconds':compile_seconds,'prompt_tokens':backend.raw_records[-1]['local_prompt_tokens'],'checks':checks})
        # Exercise maximum retrieval ceilings plus a near-maximum admitted
        # genome against an intentionally dense context; no string truncation.
        dense=deepcopy(contexts[1]);dense['observations']=[{'id':'o'+str(i).zfill(16),'host':'h'+str(i%24),'sensor':'s'+str(i%24),'acquired':30-i*.1,'x':8.123456789012345,'y':18.98765432109876,'value':.123456789012345,'modality':'level','quality':'unverified'} for i in range(24)]
        dense['tasks']=[dict(dense['tasks'][0],id='t'+str(i),deadline=90+i) for i in range(24)]
        dense['assertions']=[{'sender':'h'+str(i),'time':29.7,'content':'Unverified local summary. '*10} for i in range(8)]
        dense['sent']=['h'+str(i%24)+':o'+str(i).zfill(16) for i in range(32)]
        dense['neighbors']=[{'id':'h'+str(i),'position':[9.123456789012345,19.98765432109876]} for i in range(1,24)]
        large=deepcopy(DEFAULT_GENOME)
        while True:
            candidate=deepcopy(large)
            target=min(('delegation','replication','plan'),key=lambda k:len(candidate[k]))
            candidate[target]+=' Qxz.'
            try:compile_genome(candidate,lambda s:len(backend.tokenizer.encode(s)))
            except ValueError:break
            large=candidate
        projection=[]
        for label,g in [('pilot',genome),('maximal_retrieval_near_token_cap',large)]:
            counter=RuntimePromptCounter(backend.tokenizer,g,model['tokenizer_revision'])
            selected=deepcopy(dense)
            for clause in g['memory']:selected[clause['store']]=selected[clause['store']][:clause['limit']]
            before=deepcopy(selected);view,receipt=RuntimePolicy(g).project_context(selected,counter)
            assert selected==before and counter(view)<=3904
            projection.append({'genome':label,'genome_tokens':len(backend.tokenizer.encode(canonical(g))),
                'counter_contract_id':counter.contract_id,'receipt':receipt,'kept_counts':{k:len(view[k]) for k in ('observations','tasks','assertions','sent')}})
        output={'schema':1,'status':'prospective_private_plan_preflight_passed','server_requests':0,'gpu_inference':False,
            'synthetic_transport_interceptions':len(contexts),'tokenizer_revision':model['tokenizer_revision'],
            'cases':results,'projection_checks':projection,
            'source_sha256':{str(p.relative_to(ROOT)):sha(p) for p in [ROOT/'src/gprme/schema.py',ROOT/'src/gprme/serving.py',ROOT/'src/gprme/prompting.py',ROOT/'src/gprme/runtime_policy.py',Path(__file__)]}}
        args.out.parent.mkdir(parents=True,exist_ok=True)
        with args.out.open('x') as f:json.dump(output,f,indent=2,sort_keys=True);f.write('\n')
        print(json.dumps({'status':output['status'],'cases':[{k:r[k] for k in ('context','schema_bytes','compile_seconds','prompt_tokens','checks')} for r in results],'projection':[{k:r[k] for k in ('genome','genome_tokens','kept_counts')}|{'before':r['receipt']['before_tokens'],'after':r['receipt']['after_tokens']} for r in projection]},indent=2))
    finally:backend.close()

if __name__=='__main__':main()
