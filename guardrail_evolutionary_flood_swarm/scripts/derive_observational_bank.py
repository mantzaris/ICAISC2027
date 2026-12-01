#!/usr/bin/env python3
"""Derive an observational replay bank without model calls or source mutation."""
import argparse,copy,hashlib,json,math
from pathlib import Path


def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()


def observed_record(record,collection,horizon,dt):
    value=copy.deepcopy(record);physical=record['available_sim_time']
    ready=collection.get('ready_time')
    if ready is None:
        if not collection.get('terminal_or_inactive_agent'):
            raise ValueError('missing explicit terminal collection receipt')
        at=collection['terminal_collection_time'];phase='terminal_drain'
        available=max(physical,round(horizon+dt,8))
    else:
        at=ready;phase='ordinary_controller_collection';available=ready
        if ready+1e-8<physical:raise ValueError('engine observed response before physical availability')
    tick=round(at/dt)
    if abs(tick*dt-at)>1e-7 or at>horizon+1e-7:raise ValueError('collection receipt is not an executed physics boundary')
    value.update(available_sim_time=available,physical_available_sim_time=physical,
                 observed_collection={'phase':phase,'time':at,'tick':tick},
                 availability_rule='observed Engine collection tick; terminal-only results ineligible through horizon')
    return value


def derive(direct_directory,declaration):
    root=Path(direct_directory).resolve();manifest_path=root/'manifest.json'
    if str(root)!=declaration['original_direct_directory'] or sha(manifest_path)!=declaration['original_direct_manifest_sha256']:
        raise ValueError('declared original direct manifest mismatch')
    manifest=json.loads(manifest_path.read_text())
    if (manifest['mode']!='live-direct' or manifest['status']!='completed' or
            manifest['runner_sha256']!=declaration['original_runner_sha256'] or
            {Path(k).name:v for k,v in manifest['source_sha256'].items()}!=declaration['frozen_source_sha256']):
        raise ValueError('original direct source/status differs from declared repair')
    artifacts={}
    for relative in ('completion_bank.json','episode/inference.jsonl','episode/completions.jsonl','episode/events.jsonl'):
        path=root/relative;actual=sha(path)
        if manifest['artifact_sha256'][relative]!=actual:raise ValueError('original artifact checksum mismatch: '+relative)
        artifacts[relative]=actual
    original=json.loads((root/'completion_bank.json').read_text())
    if artifacts['completion_bank.json']!=declaration['original_completion_bank_sha256']:
        raise ValueError('declared original bank mismatch')
    if original['source_journal_sha256']!=artifacts['episode/inference.jsonl']:
        raise ValueError('original bank/journal lineage mismatch')
    if original['world']!=manifest['world'] or original['genome_sha256']!=manifest['genome_sha256']:
        raise ValueError('original bank world/genome mismatch')
    dispatch={};seals={};previous='0'*64
    for sequence,line in enumerate((root/'episode/inference.jsonl').read_text().splitlines()):
        wrapper=json.loads(line);payload=wrapper['payload'];value=payload['value']
        if payload['sequence']!=sequence or payload['previous_hash']!=previous or digest(payload)!=wrapper['sha256']:
            raise ValueError('original journal hash chain mismatch')
        previous=wrapper['sha256']
        target=dispatch if value['event']=='dispatch' else seals
        if value['ticket'] in target:raise ValueError('duplicate original journal event')
        target[value['ticket']]=value
    collections={}
    for line in (root/'episode/completions.jsonl').read_text().splitlines():
        row=json.loads(line)
        if row['request_id'] in collections:raise ValueError('duplicate original collection receipt')
        collections[row['request_id']]=row
    submitted={};admitted={}
    for line in (root/'episode/events.jsonl').read_text().splitlines():
        event=json.loads(line)
        if event['kind']=='request_submitted':submitted[event['request_id']]=event
        if event['kind']=='plan_admitted':admitted[event['request_id']]=event
    if set(collections)!=set(original['requests']) or set(submitted)!=set(original['requests']):
        raise ValueError('request/collection/bank IDs do not join exactly')
    d_by_id={d['request_id']:d for d in dispatch.values()}
    if set(d_by_id)!=set(original['requests']):raise ValueError('dispatch IDs differ from original bank')
    result=copy.deepcopy(original);result['schema']='recorded_process_bank_v2_observed'
    changed=[]
    for rid,record in original['requests'].items():
        d=d_by_id[rid];seal=seals[d['ticket']];c=collections[rid]
        if (record['context_sha256']!=d['context_sha256'] or digest(d['context'])!=d['context_sha256'] or
                submitted[rid]['context_hash']!=d['context_sha256'] or submitted[rid]['time']!=d['submitted_sim_time'] or
                record['completion']!=seal['response'] or record.get('error')!=seal['error'] or
                record['available_sim_time']!=seal['available_sim_time']):
            raise ValueError('original immutable bank/journal/context join mismatch')
        if record['completion'] is not None:
            for field in ('raw','prompt_tokens','completion_tokens'):
                if c[field]!=record['completion'][field]:raise ValueError('collection altered raw response/usage')
        if rid in admitted and admitted[rid]['time']!=c['ready_time']:
            raise ValueError('admission and collection tick differ')
        value=observed_record(record,c,original['world']['horizon'],declaration['physics_dt'])
        result['requests'][rid]=value
        earliest=round(math.ceil((record['available_sim_time']-1e-10)/declaration['physics_dt'])*declaration['physics_dt'],8)
        if c.get('ready_time') is not None and value['available_sim_time']!=earliest:
            changed.append({'request_id':rid,'physical_available_sim_time':record['available_sim_time'],
                            'earliest_tick':earliest,'observed_collection_time':value['available_sim_time']})
    result['derivation']={'schema':'observed_collection_derivation_v1','original_direct_directory':str(root),
        'original_direct_manifest_sha256':sha(manifest_path),'original_bank_sha256':artifacts['completion_bank.json'],
        'source_artifact_sha256':artifacts,'declaration_sha256':digest(declaration),
        'deriver_sha256':sha(__file__),'late_observation_receipts':changed,
        'raw_response_usage_context_rule':'all original values retained exactly; no new model work',
        'terminal_rule':'retain physical and collection timestamps; observational eligibility strictly after final physics step'}
    return result


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--declaration',required=True,type=Path);parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args();declaration=json.loads(args.declaration.read_text())
    if sha(__file__)!=declaration['deriver_sha256']:raise ValueError('declared derivation source mismatch')
    value=derive(declaration['original_direct_directory'],declaration)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as stream:stream.write(json.dumps(value,sort_keys=True,indent=2)+'\n')
    print(json.dumps({'path':str(args.out.resolve()),'sha256':sha(args.out),
                     'requests':len(value['requests']),'late_observation_receipts':value['derivation']['late_observation_receipts'],
                     'model_calls':0},indent=2))


if __name__=='__main__':main()
