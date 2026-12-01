#!/usr/bin/env python3
"""Reproduce the retained decoder feature diagnostic on CPU, without inference.

Run with the pinned project .venv and --out pointing to a new ignored work file.
Original server token IDs were unavailable: text is re-tokenized, explicitly.
"""
import argparse
from copy import deepcopy
import hashlib
import json
from pathlib import Path
import time
from gprme.schema import generation_schema

PROJECT=Path(__file__).resolve().parents[1]

def change_string_limits(value,limit):
    if isinstance(value,dict):
        if value.get('type')=='string' and 'maxLength' in value:value['maxLength']=limit
        for child in value.values():change_string_limits(child,limit)
    elif isinstance(value,list):
        for child in value:change_string_limits(child,limit)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest',type=Path,default=PROJECT/'data/manifests/decoder_mask_diagnostic.json')
    parser.add_argument('--out',type=Path,required=True)
    args=parser.parse_args()
    if args.out.exists():raise FileExistsError('retain previous diagnostic; select a new output path')
    provenance=json.loads(args.manifest.read_text());episode=PROJECT/provenance['episode']
    stream=episode/'model_raw.stream.jsonl'
    if hashlib.sha256(stream.read_bytes()).hexdigest()!=provenance['artifacts_sha256'][provenance['episode']+'/model_raw.stream.jsonl']:
        raise ValueError('retained source stream checksum mismatch')
    record=next(json.loads(line) for line in stream.read_text().splitlines() if json.loads(line)['request_id']==provenance['request_id'])
    schema=json.loads(provenance['ordered_schema_json'])
    if schema!=record['request']['response_format']['json_schema']['schema']:
        raise ValueError('ordered schema differs from retained schema value')
    archived=record['request']
    ordered={key:archived[key] for key in ['model','messages','max_tokens','temperature','top_p','top_k','seed','chat_template_kwargs','response_format']}
    ordered['messages']=[{'role':m['role'],'content':m['content']} for m in archived['messages']]
    ordered['response_format']={'type':'json_schema','json_schema':{'name':'local_plan','schema':schema}}
    checksum=hashlib.sha256(json.dumps(ordered,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    if checksum!=record['request_body_sha256'] or checksum!=provenance['request_body_sha256']:
        raise ValueError('original HTTP request body order checksum mismatch')
    from transformers import AutoTokenizer
    import xgrammar as xgr
    model=json.loads((PROJECT/'data/manifests/local_model.json').read_text())
    if model['tokenizer_revision']!=provenance['tokenizer_revision']:raise ValueError('pinned tokenizer changed')
    vocab=json.loads((Path(model['local_path'])/'config.json').read_text())['vocab_size']
    tokenizer=AutoTokenizer.from_pretrained(model['local_path'],revision=model['tokenizer_revision'],local_files_only=True)
    compiler=xgr.GrammarCompiler(xgr.TokenizerInfo.from_huggingface(tokenizer,vocab_size=vocab),max_threads=8,cache_enabled=True)
    mask=xgr.allocate_token_bitmask(1,vocab)
    raw=record['response']['choices'][0]['message']['content'];tokens=tokenizer.encode(raw,add_special_tokens=False)
    variants=[('archived',deepcopy(schema))]
    value=deepcopy(schema);value['properties']['expires']={'type':'number'};variants.append(('static_expiry',value))
    variants.append(('no_generic_string_lengths',generation_schema(schema)))
    value=deepcopy(schema);change_string_limits(value,32);variants.append(('generic_strings_max32',value))
    value=deepcopy(schema);value['properties']['steps']['items']['oneOf']=value['properties']['steps']['items'].pop('anyOf');variants.append(('oneOf',value))
    rows=[]
    for name,value in variants:
        started=time.monotonic();compiled=compiler.compile_json_schema(value);compile_seconds=time.monotonic()-started
        matcher=xgr.GrammarMatcher(compiled,terminate_without_stop_token=True);timings=[];accepted=True
        for index,token in enumerate(tokens):
            started=time.perf_counter();matcher.fill_next_token_bitmask(mask,0);elapsed=time.perf_counter()-started
            accepted=matcher.accept_token(token)
            timings.append({'index':index,'token_text':tokenizer.decode([token]),'mask_seconds':elapsed})
            if not accepted:break
        row={'variant':name,'compile_seconds':compile_seconds,'accepted_complete_text':accepted and matcher.is_terminated(),
             'mask_seconds':sum(t['mask_seconds'] for t in timings),'slowest_tokens':sorted(timings,key=lambda t:-t['mask_seconds'])[:8]}
        rows.append(row);print(json.dumps(row),flush=True)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as output:
        json.dump({'request':provenance['episode']+'/'+provenance['request_id'],'rows':rows,
                   'reconstructed_output_tokens':len(tokens),'server_requests':0,'gpu_inference':False,
                   'basis':provenance['token_basis'],'manifest_sha256':hashlib.sha256(args.manifest.read_bytes()).hexdigest()},output,indent=2)
        output.write('\n')

if __name__=='__main__':main()
