#!/usr/bin/env python3
"""Audit the single predeclared development prompt diagnostic, without inference.

This recomputes request/primitive denominators, verifies immutable evidence and
source/config provenance, and distinguishes prompt guidance from schema bounds.
No independent trials, confirmatory comparison or task benefit are inferred.
"""
import argparse
import ast
from collections import Counter,defaultdict
from datetime import datetime,timezone
import gzip
import hashlib
import json
import math
from pathlib import Path
import subprocess
from gprme.schema import compile_plan

PROJECT=Path(__file__).resolve().parents[1]
REPO=PROJECT.parent

def require(condition,message):
    if not condition: raise ValueError(message)

def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def read(path): return json.loads(Path(path).read_text())

def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)

def quantile(values,q):
    values=sorted(values);index=(len(values)-1)*q;low=math.floor(index)
    return values[low]+(values[min(low+1,len(values)-1)]-values[low])*(index-low)

def describe(values):
    require(values and all(math.isfinite(x) for x in values),'finite nonempty statistics required')
    return {'n':len(values),'min':min(values),'p50':quantile(values,.5),'p95_type7':quantile(values,.95),'max':max(values)}

def records(directory,name):
    with gzip.open(directory/(name+'.jsonl.gz'),'rt') as stream: archived=[json.loads(s) for s in stream]
    streamed=[json.loads(s) for s in (directory/(name+'.stream.jsonl')).read_text().splitlines()]
    require(archived==streamed,name+' archived/streamed records differ')
    return archived

def unique(rows,key,label):
    answer={row[key]:row for row in rows}
    require(len(answer)==len(rows),label+' duplicate identity')
    return answer

def audit_episode(directory):
    manifest=read(directory/'manifest.json');metrics=read(directory/'metrics.json')
    require(manifest['status']=='completed' and manifest['confirmatory'] is False,'terminal development run required')
    for name,digest in manifest['artifact_sha256'].items():
        require(Path(name).name==name and sha(directory/name)==digest,'artifact mismatch: '+name)
    for name,digest in manifest['source_file_sha256'].items():
        require(Path(name).name==name and sha(directory/'source_snapshot'/name)==digest,'source snapshot mismatch: '+name)
    require(sha(directory/'genome.json')==manifest['genome_sha256'],'genome hash mismatch')
    raw=records(directory,'model_raw');events=records(directory,'events');completions=records(directory,'completions')
    trajectories=records(directory,'trajectories')
    lifecycle=[json.loads(s) for s in (directory/'model_lifecycle.stream.jsonl').read_text().splitlines()]
    byid=unique(raw,'request_id','raw');done=unique(completions,'request_id','completion')
    submitted=unique([r for r in lifecycle if r['event']=='submitted'],'request_id','submission')
    dispatched=unique([r for r in lifecycle if r['event']=='dispatch_intent'],'request_id','dispatch')
    attempted=unique([e for e in events if e['kind']=='request_attempted'],'request_id','engine attempt')
    require(set(byid)==set(done)==set(submitted)==set(dispatched)==set(attempted),'request lifecycle IDs differ')
    plans={};per_request=[];unknown=[];schema_violations=[];expiry_prompt_violations=[]
    requests_by_host=defaultdict(list);host_by_agent={};generated=Counter();empty_patterns=Counter()
    prompt_total=output_total=0;request_count=late=empty=empty_with_request=empty_wait_only=0
    settings={}
    for rid,row in byid.items():
        require(row['status']=='completed' and row['origin']=='vllm' and row['server_request'] is True,'not a settled real HTTP response')
        body=row['request_body'].encode();require(hashlib.sha256(body).hexdigest()==row['request_body_sha256'],'request body hash mismatch')
        payload=json.loads(body);require(payload==row['request'],'request payload mismatch')
        require(dispatched[rid]['request_body']==row['request_body'],'dispatch/raw body mismatch')
        context=row['context'];require(context==submitted[rid]['context'],'causal context mismatch')
        require(payload['messages'][1]['content']==canonical(context),'user prompt is not exact private context')
        require(hashlib.sha256(canonical(context).encode()).hexdigest()==attempted[rid]['context_hash'],'engine context hash mismatch')
        envelope=row['response'];choice=envelope['choices'][0];usage=envelope['usage']
        require(choice['finish_reason']=='stop','diagnostic denominator requires complete retained plans')
        for key in ('prompt_tokens','completion_tokens'):
            require(type(usage[key]) is int and usage[key]>=0 and usage[key]==row[key]==done[rid][key],'token settlement mismatch')
        prompt_total+=usage['prompt_tokens'];output_total+=usage['completion_tokens']
        require(usage['prompt_tokens']<=3904 and usage['completion_tokens']<=192,'runtime token cap violation')
        require(done[rid]['raw']==choice['message']['content'],'runtime/raw completion mismatch')
        plan=compile_plan(choice['message']['content']);plans[rid]=plan
        require(done[rid].get('ready_time') is not None,'unexpected terminal-only completion')
        is_late=plan['expires']<done[rid]['ready_time'];late+=is_late
        current={k:payload[k] for k in ('model','max_tokens','temperature','top_p','top_k','chat_template_kwargs')}
        require(not settings or current==settings,'generation settings changed within run');settings=current
        bounds=payload['response_format']['json_schema']['schema']['properties']['expires']
        require(abs(bounds['minimum']-(context['time']+10))<1e-8 and abs(bounds['maximum']-(context['time']+90))<1e-8,'schema expiry behavior changed')
        ttl=plan['expires']-context['time'];viol=not bounds['minimum']-1e-8<=plan['expires']<=bounds['maximum']+1e-8
        detail={'request_id':rid,'context_time':context['time'],'expires':plan['expires'],'minimum':bounds['minimum'],'maximum':bounds['maximum'],'request_body_sha256':row['request_body_sha256']}
        if viol:schema_violations.append(detail)
        if not 30-1e-8<=ttl<=90+1e-8:expiry_prompt_violations.append(detail)
        known={t['id'] for t in context['tasks']};request_steps=[s for s in plan['steps'] if s['op']=='request'];request_count+=len(request_steps)
        generated.update(s['op'] for s in plan['steps'])
        for step in request_steps:
            if step['args'][1] not in known:unknown.append({'request_id':rid,'args':step['args'],'context_time':context['time'],'known_task_ids':sorted(known)})
        if not known:
            empty+=1;empty_with_request+=bool(request_steps);empty_wait_only+=all(s['op']=='wait' for s in plan['steps'])
            empty_patterns[','.join(s['op'] for s in plan['steps'])]+=1
        host=context['host']['id'];agent=context['agent']['id']
        require(agent not in host_by_agent or host_by_agent[agent]==host,'unexpected host migration')
        host_by_agent[agent]=host;requests_by_host[host].append(context['time'])
        require(row['start_wall']<=row['dispatch_wall']<=row['end_wall'],'request clocks out of order')
        per_request.append({'request_id':rid,'host':host,'context_time':context['time'],'task_count':len(known),'expires':plan['expires'],'validity_seconds':ttl,'late_at_runtime_admission':is_late,
            'end_to_end_seconds':row['end_wall']-row['start_wall'],'host_worker_queue_seconds':row['dispatch_wall']-row['start_wall'],'worker_seconds':row['end_wall']-row['dispatch_wall']})
    reasons=Counter(e['reason'] for e in events if e['kind']=='plan_rejected')
    require(late==metrics['late_plans']==reasons['late plan'],'late-plan denominator/count mismatch')
    require(len(byid)==metrics['model_requests']==metrics['decision_requests'],'model/decision request mismatch')
    require(prompt_total==metrics['prompt_tokens'] and output_total==metrics['completion_tokens'],'aggregate usage mismatch')
    require(metrics['physics_steps']==1800 and not metrics['unfinished_requests'] and not metrics['requests_pending_at_horizon'],'incomplete simulation or terminal settlement')
    require(not metrics['infrastructure_errors'] and not metrics['execution_errors'] and not metrics['policy_errors'],'unexpected episode failure')
    require(sum(reasons.values())==metrics['plan_rejections'],'plan rejection count mismatch')
    latest_binding={};observations={};resolutions=[]
    for event in events:
        kind=event['kind']
        if kind=='observation':observations[event['id']]=event
        elif kind=='plan_sample_bound':
            observation=observations[event['observation']]
            require(observation['agent']==event['agent'] and observation['sensor']==event['sensor'] and observation['time']<=event['time'],'binding lacks trusted same-actor sample')
            latest_binding[(event['agent'],event['generation'])]=event
        elif kind=='plan_reference_resolved':
            binding=latest_binding[(event['agent'],event['generation'])]
            require(binding['observation']==event['observation'] and binding['sensor']==event['sensor'] and binding['time']<=event['time'],'resolution lacks earlier same-plan sample')
            resolutions.append(event)
    first,last=trajectories[0],trajectories[-1]
    require(first['time']==1 and last['time']==180,'unexpected trajectory window')
    displacement={h:math.dist(first['bodies'][h][:2],last['bodies'][h][:2]) for h in first['bodies']}
    path={h:sum(math.dist(a['bodies'][h][:2],b['bodies'][h][:2]) for a,b in zip(trajectories,trajectories[1:])) for h in first['bodies']}
    require(all(len(times)==12 for times in requests_by_host.values()) and len(requests_by_host)==8,'unexpected budget allocation')
    suppressions=defaultdict(list)
    for event in events:
        if event['kind']=='trigger_suppressed' and event['reason']=='request_budget_exhausted':suppressions[host_by_agent[event['agent']]].append(event['time'])
    summary={'episode':str(directory.relative_to(PROJECT)),'source_commit':manifest['source_commit'],
        'settled_http_responses':len(raw),'late_plans':late,'late_plan_rate':late/len(raw),
        'request_primitives':request_count,'unknown_task_request_primitives':len(unknown),'unknown_task_reference_rate':len(unknown)/request_count,
        'taskless_contexts':empty,'taskless_with_request':empty_with_request,'taskless_wait_only':empty_wait_only,'taskless_step_patterns':dict(empty_patterns),
        'schema_numeric_bounds_violations':len(schema_violations),'schema_counterexamples':schema_violations,
        'outside_30_to_90_guidance':len(expiry_prompt_violations),'guidance_example':expiry_prompt_violations[:1],
        'validity_seconds':describe([r['validity_seconds'] for r in per_request]),
        'end_to_end_seconds':describe([r['end_to_end_seconds'] for r in per_request]),
        'host_worker_queue_seconds':describe([r['host_worker_queue_seconds'] for r in per_request]),
        'worker_seconds':describe([r['worker_seconds'] for r in per_request]),
        'plan_rejection_reasons':dict(reasons),'admitted_plans':sum(e['kind']=='plan_admitted' for e in events),
        'generated_primitives':dict(generated),'executed_primitives':dict(Counter(e['op'] for e in events if e['kind']=='primitive_executed')),
        'trusted_sample_bindings':sum(e['kind']=='plan_sample_bound' for e in events),'validated_same_plan_handle_resolutions':len(resolutions),
        'requests_by_host':{h:{'count':len(times),'budget_exhausted_at_last_submission':max(times),'first_budget_suppression':min(suppressions[h]) if suppressions[h] else None} for h,times in sorted(requests_by_host.items())},
        'position_measurement':{'first_sample_seconds':first['time'],'last_sample_seconds':last['time'],'interval_seconds':1,'net_displacement_m':displacement,'sampled_path_chord_sum_m':path,'path_scope':'1 Hz chord sum is a lower bound on path length, not exact tick-integrated travel.'},
        'valid_tasks':metrics['valid_tasks'],'issued_tasks':metrics['issued_tasks'],'weighted_numerator':metrics['weighted_numerator'],'weighted_denominator':metrics['weighted_denominator'],
        'prompt_tokens':prompt_total,'output_tokens':output_total,'maximum_prompt_tokens':max(r['prompt_tokens'] for r in raw),
        'physics_steps':metrics['physics_steps'],'unfinished_requests':metrics['unfinished_requests'],'requests_pending_at_horizon':metrics['requests_pending_at_horizon'],
        'generation_settings':settings,'installation_sha256':manifest['installation_sha256'],'genome_sha256':manifest['genome_sha256'],
        'evidence_sha256':{'manifest.json':sha(directory/'manifest.json'),**manifest['artifact_sha256']}}
    return summary,{'per_request':per_request,'unknown_task_references':unknown,'handle_resolutions':resolutions},manifest,raw

def without_docstrings(source):
    tree=ast.parse(source)
    for node in ast.walk(tree):
        if isinstance(node,(ast.Module,ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef)) and node.body and isinstance(node.body[0],ast.Expr) and isinstance(node.body[0].value,ast.Constant) and isinstance(node.body[0].value.value,str):node.body.pop(0)
    return ast.dump(tree,include_attributes=False)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',type=Path,required=True)
    parser.add_argument('--detail-out',type=Path,required=True)
    args=parser.parse_args()
    require(not args.out.exists() and not args.detail_out.exists(),'retain prior audits; select new output paths')
    config_path=PROJECT/'configs/prompt_timing_task_context_development.json';config=read(config_path)
    preflight_path=PROJECT/'data/manifests/timing_prompt_development_revision.json';preflight=read(preflight_path)
    base=PROJECT/config['parent_episode'];new=PROJECT/'work/local_pilot/episode-n8-healthy-seed100-attempt4'
    a,ad,am,ar=audit_episode(base);b,bd,bm,br=audit_episode(new)
    require((a['late_plans'],a['settled_http_responses'],a['unknown_task_request_primitives'],a['request_primitives'])==(74,96,56,94),'predeclared reference changed')
    require(a['generation_settings']==b['generation_settings'],'generation settings changed beyond prompt')
    require(a['genome_sha256']==b['genome_sha256']==config['fixed']['pilot_genome_sha256'],'pilot genome changed')
    require(a['installation_sha256']==b['installation_sha256'],'server installation changed')
    for name in ('engine.py','world.py','network.py','ledger.py','runtime_policy.py'):
        require(am['source_file_sha256'][name]==bm['source_file_sha256'][name],name+' behavior source changed')
    old_source=(base/'source_snapshot/serving.py').read_text()
    for replacement in config['replacements']:
        require(old_source.count(replacement['old'])==1,'unexpected source replacement count')
        old_source=old_source.replace(replacement['old'],replacement['new'])
    require(old_source==(new/'source_snapshot/serving.py').read_text(),'serving change exceeds exact two predeclared replacements')
    require(without_docstrings((base/'source_snapshot/schema.py').read_text())==without_docstrings((new/'source_snapshot/schema.py').read_text()),'schema behavior changed')
    for name,digest in config['applied_source_sha256'].items():require(sha(new/'source_snapshot'/Path(name).name)==digest,'applied source does not match config')
    for name,digest in preflight['artifact_sha256'].items():require(sha(PROJECT/name)==digest,'preflight artifact hash mismatch: '+name)
    for name in ('serving.py','schema.py','engine.py'):
        require(bm['source_file_sha256'][name]==preflight['prompt_preflight']['source_sha256']['src/gprme/'+name],'episode source differs from tokenizer preflight')
    config_at_commit=subprocess.check_output(['git','show',bm['source_commit']+':guardrail_evolutionary_flood_swarm/configs/prompt_timing_task_context_development.json'],cwd=REPO)
    require(hashlib.sha256(config_at_commit).hexdigest()==sha(config_path),'predeclaration absent or different at episode source commit')
    commit_time=int(subprocess.check_output(['git','show','-s','--format=%ct',bm['source_commit']],cwd=REPO))
    start_time=datetime.fromisoformat(bm['started_utc']).timestamp();require(commit_time<start_time,'predeclaration commit does not precede episode')
    for field in ('seed','bodies','regime'):require(bm['arguments'][field]==config['episode'][field],'episode differs from predeclared configuration')
    installation=read(new/'installation.json')
    require((installation['dtype'],installation['context_tokens'],installation['concurrency'])==('bfloat16',4096,2),'fixed serving configuration changed')
    revised=[]
    for path in (PROJECT/'work/local_pilot').glob('episode-*/manifest.json'):
        record=read(path)
        if record.get('source_file_sha256',{}).get('serving.py')==bm['source_file_sha256']['serving.py']:revised.append(str(path.parent.relative_to(PROJECT)))
    require(revised==[str(new.relative_to(PROJECT))],'more than one revised-prompt episode found')
    grammar_path=PROJECT/'work/timing_prompt_revision/retained_grammar_acceptance.json';grammar=read(grammar_path)
    require(grammar['artifacts_sha256']['episode_manifest']==sha(new/'manifest.json') and grammar['artifacts_sha256']['episode_raw']==sha(new/'model_raw.jsonl.gz'),'grammar diagnostic evidence mismatch')
    require(grammar['artifacts_sha256']['script']==sha(PROJECT/'analysis/check_retained_plan_grammar.py'),'grammar reproduction source changed')
    result={'schema':1,'status':'independent_predeclared_development_diagnostic_audit_passed','confirmatory':False,'model_requests_by_this_audit':0,
        'before':a,'after':b,'primary_change':{'late_plan_percentage_points':100*(b['late_plan_rate']-a['late_plan_rate']),'unknown_task_reference_percentage_points':100*(b['unknown_task_reference_rate']-a['unknown_task_reference_rate'])},
        'provenance':{'predeclaration_config_sha256':sha(config_path),'preflight_manifest_sha256':sha(preflight_path),'source_commit':bm['source_commit'],'commit_utc':datetime.fromtimestamp(commit_time,timezone.utc).isoformat(),'episode_started_utc':bm['started_utc'],'seconds_commit_precedes_episode':start_time-commit_time,'serving_exact_two_replacements':True,'schema_behavior_unchanged':True,'physical_engine_sources_unchanged':True,'same_genome_and_verified_installation':True,'one_revised_prompt_episode_observed':revised,'source_matches_pinned_tokenizer_preflight':True,'script_sha256':sha(Path(__file__))},
        'grammar_check':grammar,
        'interpretation':['Late-plan fraction decreased in this one selected development run; unknown-task-reference fraction did not improve.','Both runs completed zero tasks. More primitive completions and valid sample-handle resolution did not establish useful task service.','The revised run ignored the 30-second prompt guidance in 74 proposals but violated none of its unchanged numeric schema bounds. The earlier actual schema counterexample remains preserved.','Body movement is measured separately from completed move commands; 1 Hz path chords are lower bounds.','A single before/after development case is not an independent replication, causal ablation or confirmatory comparison. No further policy tuning or runs follow this diagnostic.']}
    detail={'before':ad,'after':bd}
    for path,value in ((args.out,result),(args.detail_out,detail)):
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('x') as stream:json.dump(value,stream,indent=2,sort_keys=True);stream.write('\n')
    print(json.dumps({'status':result['status'],'before_primary':[a['late_plans'],a['settled_http_responses'],a['unknown_task_request_primitives'],a['request_primitives']],'after_primary':[b['late_plans'],b['settled_http_responses'],b['unknown_task_request_primitives'],b['request_primitives']],'primary_change':result['primary_change'],'predeclaration_seconds_before_start':result['provenance']['seconds_commit_precedes_episode'],'revised_schema_violations':b['schema_numeric_bounds_violations'],'revised_guidance_violations':b['outside_30_to_90_guidance']},indent=2))

if __name__=='__main__':main()
