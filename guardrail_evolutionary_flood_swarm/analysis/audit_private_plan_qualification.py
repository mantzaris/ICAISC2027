#!/usr/bin/env python3
"""Audit the closed two-seed v3 qualification from immutable episode evidence."""
import argparse,collections,gzip,hashlib,json,math,importlib.util,importlib,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):return [json.loads(line) for line in gzip.open(p,'rt')]
def audit(seed):
    directory=ROOT/f'work/private_plan_v3/qualification-seed{seed}-attempt0'
    manifest=json.loads((directory/'manifest.json').read_text());genome=json.loads((directory/'genome.json').read_text())
    for name,value in manifest['artifact_sha256'].items():
        if sha(directory/name)!=value:raise ValueError('artifact checksum mismatch '+name)
    snapshot=directory/'source_snapshot'
    for name in ('schema.py','reflection.py','__init__.py'):
        if sha(snapshot/name)!=manifest['source_file_sha256'][name]:raise ValueError('frozen validator checksum mismatch '+name)
    package_name='_qualification_frozen_'+str(seed)
    spec=importlib.util.spec_from_file_location(package_name,snapshot/'__init__.py',submodule_search_locations=[str(snapshot)])
    package=importlib.util.module_from_spec(spec);sys.modules[package_name]=package;spec.loader.exec_module(package)
    frozen=importlib.import_module(package_name+'.schema')
    compile_plan_for_context,InvalidPlan=frozen.compile_plan_for_context,frozen.InvalidPlan
    raw=rows(directory/'model_raw.jsonl.gz');events=rows(directory/'events.jsonl.gz');trajectories=rows(directory/'trajectories.jsonl.gz')
    metrics=json.loads((directory/'metrics.json').read_text());by_id={r['request_id']:r for r in raw}
    expiry=[];contract_errors=collections.Counter();ops=collections.Counter();semantic=collections.Counter();valid={};reflection_visible=0
    for row in raw:
        body=row['request_body'].encode()
        if hashlib.sha256(body).hexdigest()!=row['request_body_sha256']:raise ValueError('body hash mismatch')
        request=json.loads(body);schema=request['response_format']['json_schema']['schema']
        if request!=row['request']:raise ValueError('request body mapping mismatch')
        context=row['context'];content=row['response']['choices'][0]['message']['content']
        try:compile_plan_for_context(content,context,genome);valid[row['request_id']]=True
        except InvalidPlan as error:contract_errors[str(error)]+=1;valid[row['request_id']]=False
        if any(a.get('type')=='model_reflection' for a in context['assertions']):reflection_visible+=1
        try:plan=json.loads(content)
        except ValueError:continue
        if plan['expires'] not in schema['properties']['expires']['enum']:
            enum=schema['properties']['expires']['enum'];expiry.append({'request':row['request_id'],'time':context['time'],'expires':plan['expires'],'wire_type':type(plan['expires']).__name__,'enum_min':min(enum),'enum_max':max(enum),'request_body_sha256':row['request_body_sha256']})
        steps=plan['steps'];ops.update(s['op'] for s in steps)
        if not context['tasks']:
            semantic['taskless_parsed_outputs']+=1
            semantic['taskless_sample_outputs']+=any(s['op']=='sample' for s in steps)
            semantic['taskless_wait_only_outputs']+=all(s['op']=='wait' for s in steps)
        position=context['host']['position'];sample_seen=False
        for i,step in enumerate(steps):
            if step['op']=='move':
                position=[float(x) for x in step['args']]
                semantic['moves_to_submitted_position_within_0.1m']+=math.dist(position,context['host']['position'])<.1
            if step['op']=='sample':
                sample_seen=True;semantic['sample_in_plan']+=1
                semantic['sample_planned_outside_all_known_task_radii']+=not any(math.dist(position,[t['x'],t['y']])<=2 for t in context['tasks'])
            if step['op']=='transmit':
                semantic['transmit_before_later_move']+=any(s['op']=='move' for s in steps[i+1:])
                semantic['post_sample_transmit_omits_sample_handle']+=sample_seen and '$sample' not in step['args'][1:]
    admitted=[e for e in events if e['kind']=='plan_admitted']
    if any(not valid[e['request_id']] for e in admitted):raise AssertionError('invalid contract admitted')
    counters=collections.Counter(e['kind'] for e in events)
    displacements={h:math.dist(trajectories[0]['bodies'][h][:2],trajectories[-1]['bodies'][h][:2]) for h in trajectories[0]['bodies']}
    return {'seed':seed,'source_commit':manifest['source_commit'],'manifest_sha256':sha(directory/'manifest.json'),
        'raw_sha256':sha(directory/'model_raw.jsonl.gz'),'metrics':metrics,'events':dict(counters),
        'independent_raw_contract_rejections':dict(contract_errors),'admitted_invalid_contracts':0,
        'exact_expiry_escapes':expiry,'generated_operations':dict(ops),'descriptive_plan_patterns':dict(semantic),
        'pattern_limit':'Parsed generated plans only; geometric position is target implied by preceding move or submitted host position, not executed sensor evidence.',
        'primitive_execution_counts':dict(collections.Counter(e['op'] for e in events if e['kind']=='primitive_executed')),
        'primitive_and_admission_reasons':dict(collections.Counter(e['reason'] for e in events if e['kind']=='plan_rejected')),
        'contexts_containing_prior_private_reflection':reflection_visible,'maximum_prompt_tokens':max(r['local_prompt_tokens'] for r in raw),
        'projection_removed_records':sum(len(e['receipt']['removed_records']) for e in events if e['kind']=='context_projected'),
        'requests_per_host':dict(collections.Counter(r['context']['host']['id'] for r in raw)),
        'physical_net_displacement_1s_to180s_m':displacements,
        'one_hz_chord_path_sum_m':{h:sum(math.dist(a['bodies'][h][:2],b['bodies'][h][:2]) for a,b in zip(trajectories,trajectories[1:])) for h in displacements}}
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    result={'schema':1,'status':'closed_v3_qualification_independently_audited','analysis_sha256':sha(Path(__file__)),
        'configuration_sha256':sha(ROOT/'configs/private_plan_v3_development.json'),'episodes':[audit(100),audit(2001)],
        'conclusion':'Both completed all1800 steps with zero admitted contract escapes and zero valid tasks. Engineering admission checks hold; fixed policy failed predeclared service-feasibility criterion. Live numeric enum escapes are retained and independently rejected; decoder enforcement remains unresolved.',
        'historical_batch_closed':True,'future_changes_require_new_prospective_revision':True}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'status':result['status'],'episodes':[{k:e[k] for k in ('seed','events','exact_expiry_escapes','descriptive_plan_patterns','contexts_containing_prior_private_reflection','maximum_prompt_tokens')} for e in result['episodes']]},indent=2))
if __name__=='__main__':main()
