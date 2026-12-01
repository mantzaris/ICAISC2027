#!/usr/bin/env python3
"""CPU-only synthetic plan acceptance against exact retained serving schemas.

No model call, inferred model intent, or executed policy result. Schemas preserve
original HTTP property order and are checksum-bound to actual episode artifacts.
"""
import argparse
import gzip
import hashlib
import importlib.metadata
import json
import math
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]

def sha(data): return hashlib.sha256(data).hexdigest()

def load_episode(path):
    manifest = json.loads((path/'manifest.json').read_text())
    raw_path = path/'model_raw.jsonl.gz'
    if sha(raw_path.read_bytes()) != manifest['artifact_sha256']['model_raw.jsonl.gz']:
        raise ValueError('retained raw-record checksum mismatch')
    with gzip.open(raw_path,'rt') as stream:
        return manifest,[json.loads(line) for line in stream]

def retained_schema(row):
    body = row['request_body'].encode()
    if sha(body) != row['request_body_sha256']:
        raise ValueError('exact request body checksum mismatch')
    payload = json.loads(body)
    if payload != row['request']:
        raise ValueError('parsed request differs from retained payload')
    return payload['response_format']['json_schema']['schema']

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--episode',type=Path,default=PROJECT/'work/local_pilot/episode-n8-healthy-seed100-attempt4')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists(): raise FileExistsError('use a new diagnostic output')
    from transformers import AutoTokenizer
    import xgrammar as xgr
    from gprme.schema import compile_plan
    manifest,rows=load_episode(args.episode)
    installation=json.loads((args.episode/'installation.json').read_text())
    if installation['structured_outputs_config']!={'backend':'xgrammar','disable_any_whitespace':True}:
        raise ValueError('unexpected decoder formatting configuration')
    model=json.loads((PROJECT/'data/manifests/local_model.json').read_text())
    if model['tokenizer_revision']!=manifest['arguments']['tokenizer_revision']:
        raise ValueError('tokenizer revision differs from actual episode')
    vocab=json.loads((Path(model['local_path'])/'config.json').read_text())['vocab_size']
    tokenizer=AutoTokenizer.from_pretrained(model['local_path'],revision=model['tokenizer_revision'],local_files_only=True)
    compiler=xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(tokenizer,vocab_size=vocab),max_threads=1,cache_enabled=True)
    empty=next(row for row in rows if not row['context']['tasks'])
    wait={'expires':empty['context']['time']+30,'requires':[],
          'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
    compound_case=None
    for row in rows:
        c=row['context']
        for task in c['tasks']:
            for peer in c['neighbors']:
                # Choose an observed gateway within radio range of the known
                # task, leaving positive deadline/travel slack. This is only a
                # synthetic grammar fixture, not an executed feasibility proof.
                distance=math.dist(c['host']['position'],(task['x'],task['y']))
                if (peer['id']==task['gateway'] and distance>2
                    and math.dist(peer['position'],(task['x'],task['y']))<=12
                    and c['time']+17+distance/.5+2<task['deadline']):
                    expiry=min(c['time']+60,task['deadline'])
                    if expiry<c['time']+30: continue
                    plan={'expires':expiry,'requires':[], 'steps':[
                        {'op':'move','args':[str(task['x']),str(task['y'])]},
                        {'op':'sample','args':[]},
                        {'op':'transmit','args':[peer['id'],'$sample']}], 'fallback':'wait'}
                    compound_case=(row,plan,{'task_id':task['id'],'peer_id':peer['id'],
                        'host_position':c['host']['position'],'task_position':[task['x'],task['y']],
                        'task_deadline':task['deadline'],'straight_line_distance_m':distance,
                        'scope':'format/admissibility fixture; no trajectory or task service executed'})
                    break
            if compound_case:break
        if compound_case:break
    if compound_case is None:raise ValueError('no qualifying known-context format fixture')
    invalid={'expires':wait['expires'],'requires':[], 'steps':[{'op':'sample','args':['extra']}],'fallback':'wait'}
    cases=[('wait_only_empty_tasks',empty,wait,True,{'task_count':0}),
           ('move_sample_transmit_return_reference',*compound_case[:2],True,compound_case[2]),
           ('invalid_sample_argument',empty,invalid,False,{})]
    results=[]
    for name,row,value,expected,details in cases:
        schema=retained_schema(row)
        assert schema['properties']['expires']['minimum']<=value['expires']<=schema['properties']['expires']['maximum']
        compiled=compiler.compile_json_schema(schema,any_whitespace=False)
        text=json.dumps(value,ensure_ascii=False,allow_nan=False)
        tokens=tokenizer.encode(text,add_special_tokens=False)
        matcher=xgr.GrammarMatcher(compiled,terminate_without_stop_token=True)
        accepted=True;failure_index=None
        for index,token in enumerate(tokens):
            if not matcher.accept_token(token):accepted=False;failure_index=index;break
        accepted=accepted and matcher.is_terminated()
        semantic_valid=True
        try:compile_plan(value)
        except ValueError:semantic_valid=False
        if accepted!=expected or semantic_valid!=expected:
            raise AssertionError(f'{name}: decoder/compiler acceptance differs from expected')
        results.append({'case':name,'request_id':row['request_id'],'context_time':row['context']['time'],
            'request_body_sha256':row['request_body_sha256'],
            'ordered_schema_sha256':sha(json.dumps(schema,separators=(',',':')).encode()),
            'synthetic_plan':value,'synthetic_token_count':len(tokens),'accepted_all_tokens_and_terminated':accepted,
            'independent_plan_compiler_accepted':semantic_valid,'failure_token_index':failure_index,**details})
    output={'schema':1,'status':'synthetic_retained_schema_acceptance_checks_passed',
        'episode':str(args.episode.relative_to(PROJECT)),'server_requests':0,'gpu_inference':False,
        'tokenizer_revision':model['tokenizer_revision'],'vocab_size':vocab,
        'versions':{name:importlib.metadata.version(name) for name in ('xgrammar','transformers','tokenizers')},
        'any_whitespace':False,'cases':results,
        'conclusion':'The retained grammars permit a single wait and the tested compound return-value plan; they do not force request primitives or four-step plans. Acceptance does not establish why the model chose its outputs or that a synthetic plan completes a task.',
        'artifacts_sha256':{'episode_manifest':sha((args.episode/'manifest.json').read_bytes()),
            'episode_raw':sha((args.episode/'model_raw.jsonl.gz').read_bytes()),
            'script':sha(Path(__file__).read_bytes()),'tokenizer_json':sha((Path(model['local_path'])/'tokenizer.json').read_bytes())}}
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as stream:json.dump(output,stream,indent=2,sort_keys=True);stream.write('\n')
    print(json.dumps(output,indent=2,sort_keys=True))

if __name__=='__main__':main()
