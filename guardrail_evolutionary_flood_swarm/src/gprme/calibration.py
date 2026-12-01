"""Prospectively fixed service-only workload construction from private records.

These contexts never enter an Engine. Synthetic padding has no evidence authority
and is not represented as a reachable actor memory state.
"""
import copy
import gzip
import hashlib
import json
from pathlib import Path
from .schema import digest


def load_context_sources(directories,spec,contract_spec):
    result=[];seeds=set();seen_paths=set()
    for directory in sorted(map(lambda p:Path(p).resolve(),directories)):
        if directory in seen_paths:raise ValueError('duplicate context source directory')
        seen_paths.add(directory)
        path=directory/'manifest.json';manifest=json.loads(path.read_text());args=manifest['arguments']
        expected=spec['context_sources'];contract=contract_spec['serving_contract']
        if (manifest.get('status')!='completed' or not manifest.get('model_revision_verified') or
                manifest.get('confirmatory') is not False or args.get('seed') not in expected['world_seeds'] or
                args.get('bodies')!=expected['bodies'] or args.get('regime')!=expected['regime'] or
                manifest.get('installation_sha256')!=contract_spec['installation_sha256']):
            raise ValueError('context source is not a fixed verified development pilot')
        if args['seed'] in seeds:raise ValueError('duplicate source world attempt')
        seeds.add(args['seed'])
        for key in ('model','model_revision','tokenizer_revision'):
            if args.get(key)!=contract[key]:raise ValueError('context source model revision mismatch')
        for key in ('prompting','schema'):
            if manifest['source_file_sha256'].get(key+'.py')!=contract[key+'_sha256']:
                raise ValueError('context source prompt/compiler mismatch')
        genome=directory/'genome.json'
        if hashlib.sha256(genome.read_bytes()).hexdigest()!=manifest['genome_sha256']:
            raise ValueError('context source genome checksum mismatch')
        expected_genome=json.loads(Path(spec['runtime']['genome']).read_text())
        if json.loads(genome.read_text())!=expected_genome:raise ValueError('context source genome differs')
        raw=next((directory/name for name in ('model_raw.stream.jsonl','model_raw.jsonl','model_raw.jsonl.gz') if (directory/name).exists()),None)
        if raw is None or hashlib.sha256(raw.read_bytes()).hexdigest()!=manifest['artifact_sha256'].get(raw.name):
            raise ValueError('context source raw checksum mismatch')
        opener=gzip.open if raw.suffix=='.gz' else open
        with opener(raw,'rt') as stream:
            for line_index,line in enumerate(stream,1):
                record=json.loads(line);context=record.get('context')
                if not isinstance(context,dict):raise ValueError('raw private submitted context missing')
                result.append({'context':copy.deepcopy(context),'context_sha256':digest(context),
                    'local_prompt_tokens':record['local_prompt_tokens'],
                    'source':{'directory':str(directory),'manifest_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                              'raw_path':str(raw),'raw_sha256':manifest['artifact_sha256'][raw.name],
                              'line':line_index,'request_id':record['request_id'],'world_seed':args['seed']}})
    if seeds!=set(spec['context_sources']['world_seeds']):raise ValueError('both fixed source worlds required')
    if not result:raise ValueError('empty private context pool')
    return result


def build_workload(sources,counter,spec):
    edges=spec['bucket_edges'];per_bucket=spec['requests_per_bucket']
    if (spec['schema']!='latency_supplement_v1' or edges!=[0,1024,2048,3072,3905] or
            per_bucket!=40 or spec['requests']!=160 or spec['concurrent_requests']!=2):
        raise ValueError('unsupported prospective supplementary design')
    counts=[]
    for source in sources:
        count=counter(source['context'])
        if count!=source['local_prompt_tokens']:raise ValueError('pinned tokenizer/private prompt differs from retained source')
        if not 0<=count<=3904:raise ValueError('source private prompt exceeds cap')
        if digest(source['context'])!=source['context_sha256']:raise ValueError('source context mutated')
        counts.append(count)
    result=[]
    for round_index in range(per_bucket):
        for bucket_index,(lower,upper) in enumerate(zip(edges,edges[1:])):
            index=len(result);pool=[i for i,n in enumerate(counts) if lower<=n<upper]
            context_class='recorded_private' if pool else 'synthetic_saturation'
            if not pool:pool=[i for i,n in enumerate(counts) if n<lower]
            if not pool:raise ValueError('no causal shorter source for missing bucket')
            source_index=pool[round_index%len(pool)];source=sources[source_index]
            context=copy.deepcopy(source['context'])
            if context_class=='synthetic_saturation':
                target=(lower+upper-1)//2
                # No model output determines text or target. SHA text is an opaque
                # synthetic payload, not a policy instruction or sensor record.
                words=[hashlib.sha256(f"{spec['request_seed']}:{index}:{source['context_sha256']}:{i}".encode()).hexdigest()[:16]
                       for i in range(2048)]
                def size(length):
                    context['calibration_service_only_padding']=' '.join(words[:length])
                    return counter(context)
                left=0;right=1
                while size(right)<target:
                    right*=2
                    if right>len(words):raise ValueError('bounded saturation text cannot reach target')
                while left<right:
                    middle=(left+right)//2
                    if size(middle)<target:left=middle+1
                    else:right=middle
                size(left)
            tokens=counter(context)
            if not lower<=tokens<upper:raise ValueError('constructed prompt outside fixed bucket')
            result.append({'request_id':f'r-{index+1}','index':index,'bucket_index':bucket_index,
                'bucket':f'prompt_{lower}_{upper-1}','lower':lower,'upper':upper,
                'context_class':context_class,'known_prompt_tokens':tokens,'context':context,
                'context_sha256':digest(context),'source_context_sha256':source['context_sha256'],
                'source':copy.deepcopy(source['source']),
                'authority':'service-only; no engine admission or task scoring'})
    return result
