#!/usr/bin/env python3
"""Read-only audit of both closed v4 qualification episodes; no inference."""
import argparse,collections,gzip,hashlib,importlib,importlib.util,json,math,sys
from pathlib import Path
from audit_panel_integration import recompute_service,require,near,canonical,digest
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rows(p):
    with (gzip.open(p,'rt') if p.suffix=='.gz' else p.open()) as stream:return [json.loads(line) for line in stream]
def read(p):return json.loads(p.read_text())
def quantile(values,p):
    values=sorted(values);i=(len(values)-1)*p;low=math.floor(i);high=math.ceil(i)
    return values[low]+(i-low)*(values[high]-values[low])
def audit(seed):
    directory=ROOT/f'work/private_plan_v4/qualification-seed{seed}-attempt0'
    manifest=read(directory/'manifest.json');metrics=read(directory/'metrics.json');genome=read(directory/'genome.json')
    require(manifest['status']==metrics['status']=='completed','episode not terminal completed')
    require(manifest['model_revision_verified'] and not manifest['confirmatory'],'live development provenance')
    require(metrics['physics_steps']==1800 and metrics['unfinished_requests']==0 and metrics['structural_violations']==0,'physics/drain/invariant gate')
    require(not any(metrics[k] for k in ('execution_errors','infrastructure_errors','policy_errors')),'episode error')
    for name,value in manifest['artifact_sha256'].items():require(sha(directory/name)==value,'artifact checksum '+name)
    require(sha(directory/'genome.json')==manifest['genome_sha256'],'genome binding')
    snapshot=directory/'source_snapshot'
    for name,value in manifest['source_file_sha256'].items():require(sha(snapshot/name)==value,'frozen source checksum '+name)
    name='_v4_qualification_'+str(seed);spec=importlib.util.spec_from_file_location(name,snapshot/'__init__.py',submodule_search_locations=[str(snapshot)])
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    schema=importlib.import_module(name+'.schema');world=importlib.import_module(name+'.world').development_world(seed,8,'healthy')
    require(schema.VALIDITY_SECONDS=={'short':30,'medium':60,'long':90},'wrong frozen validity mapping')
    raw=rows(directory/'model_raw.jsonl.gz');events=rows(directory/'events.jsonl.gz');network=rows(directory/'network.jsonl.gz');completions=rows(directory/'completions.jsonl.gz');trajectory=rows(directory/'trajectories.jsonl.gz')
    by_id={r['request_id']:r for r in raw};complete_by_id={r['request_id']:r for r in completions}
    require(len(by_id)==len(raw)==len(complete_by_id)==len(completions)==metrics['model_requests']==metrics['decision_requests'],'physical request/completion accounting')
    life=rows(directory/'model_lifecycle.stream.jsonl');submitted={r['request_id']:r for r in life if r['event']=='submitted'};dispatch={r['request_id']:r for r in life if r['event']=='dispatch_intent'}
    require(len(life)==2*len(raw) and set(submitted)==set(dispatch)==set(by_id)==set(complete_by_id),'durable intent settlement')
    contract_errors=collections.Counter();nonreflection_errors=collections.Counter();wire_errors=collections.Counter();parsed_labels=collections.Counter();ops=collections.Counter();patterns=collections.Counter();valid={};tokens=[0,0];reflection_visible=0
    reflection_by_request={e['request_id']:e for e in events if e['kind']=='model_reflection'}
    for r in raw:
        rid=r['request_id'];context=r['context'];request=json.loads(r['request_body']);response=r['response'];content=response['choices'][0]['message']['content'];completion=complete_by_id[rid]
        require(r['server_request'] and r['status']=='completed','failed/unknown request')
        require(hashlib.sha256(r['request_body'].encode()).hexdigest()==r['request_body_sha256'],'exact body hash')
        require(request==r['request'] and json.loads(request['messages'][1]['content'])==context==submitted[rid]['context'],'body/private context')
        require(dispatch[rid]['request_body']==r['request_body'] and hashlib.sha256(dispatch[rid]['request_body'].encode()).hexdigest()==r['request_body_sha256'],'durable dispatch body')
        require(request['response_format']['json_schema']['schema']==schema.private_plan_v4_schema(context,genome),'exact submitted grammar')
        require(request['max_tokens']==192 and request['temperature']==.7 and request['top_p']==.8 and request['top_k']==20 and request['chat_template_kwargs']=={'enable_thinking':False},'fixed generation settings')
        require(r['local_prompt_tokens']<=3904 and r['completion_tokens']<=192,'token cap')
        require(completion['raw']==content,'raw output modified')
        for i,k in enumerate(('prompt_tokens','completion_tokens')):
            require(r[k]==response['usage'][k]==completion[k],'usage not settled');tokens[i]+=r[k]
        try:valid[rid]=schema.compile_plan_v4_for_context(content,context,genome)
        except schema.InvalidPlan as error:contract_errors[str(error)]+=1;valid[rid]=None
        seen=False
        for assertion in context['assertions']:
            if assertion.get('type')!='model_reflection':continue
            seen=True;source=reflection_by_request[assertion['request']]
            require(assertion['trusted'] is False and source['trusted'] is False and assertion['actor']==source['agent']==context['agent']['id'],'reflection gained authority or crossed actor')
            require(assertion['time']==source['time']<=context['time'] and assertion['content']==source['reflection']['summary'],'reflection provenance')
            require(assertion['evidence_ids']==source['reflection']['evidence_ids'] and assertion['task_ids']==source['reflection']['task_ids'],'reflection citations changed')
        reflection_visible+=seen
        try:value=json.loads(content)
        except ValueError:wire_errors['non_json']+=1;continue
        try:schema.compile_plan_v4_for_context({k:v for k,v in value.items() if k!='reflection'},context,genome)
        except schema.InvalidPlan as error:nonreflection_errors[str(error)]+=1
        label=value.get('validity');parsed_labels[str(label)]+=1
        if label not in schema.VALIDITY_SECONDS or 'expires' in value:wire_errors['invalid_validity_wire']+=1
        position=context['host']['position'];sampled=False;steps=value.get('steps',[]);ops.update(s.get('op') for s in steps)
        if not context['tasks']:
            patterns['taskless_parsed_outputs']+=1;patterns['taskless_wait_only_outputs']+=all(s.get('op')=='wait' for s in steps);patterns['taskless_sample_outputs']+=any(s.get('op')=='sample' for s in steps)
        for i,step in enumerate(steps):
            if step.get('op')=='move':
                try:position=[float(x) for x in step['args']];patterns['moves_to_submitted_position_within_0.1m']+=math.dist(position,context['host']['position'])<.1
                except (ValueError,TypeError):continue
            if step.get('op')=='sample':
                sampled=True;patterns['samples_in_plans']+=1;patterns['sample_planned_outside_all_known_task_radii']+=not any(math.dist(position,[t['x'],t['y']])<=2 for t in context['tasks'])
            if step.get('op')=='transmit':patterns['transmit_before_later_move']+=any(s.get('op')=='move' for s in steps[i+1:]);patterns['post_sample_transmit_omits_handle']+=sampled and '$sample' not in step['args'][1:]
    require(tokens==[metrics['prompt_tokens'],metrics['completion_tokens']],'episode token totals')
    admitted=[e for e in events if e['kind']=='plan_admitted']
    for e in admitted:
        decoded=valid[e['request_id']];require(decoded is not None and e['plan']==decoded,'invalid or altered admitted plan')
        raw_plan=json.loads(by_id[e['request_id']]['response']['choices'][0]['message']['content'])
        near(e['plan']['expires'],by_id[e['request_id']]['context']['time']+schema.VALIDITY_SECONDS[raw_plan['validity']],'derived expiry')
    for rid,event in reflection_by_request.items():require(valid[rid] is not None and event['reflection']==valid[rid]['reflection'],'reflection bypassed complete proposal compiler')
    projections=[e for e in events if e['kind']=='context_projected']
    for e in projections:require(e['receipt']['after_tokens']<=3904 and e['receipt']['raw_private_stores_retained'],'projection hidden truncation')
    tasks=[vars(t) for t in world.tasks];completed,service=recompute_service(events,network,world,tasks,genome)
    numerator=sum(t['weight'] for t in tasks if t['id'] in completed);denominator=sum(t['weight'] for t in tasks)
    require(metrics['valid_tasks']==len(completed) and metrics['issued_tasks']==len(tasks)==16 and metrics['weighted_numerator']==numerator and metrics['weighted_denominator']==denominator==28,'task count/weight denominator')
    near(metrics['completion'],numerator/denominator,'independent task score')
    observations={e['id']:e for e in events if e['kind']=='observation'};task_proofs=[]
    for task in tasks:
        if task['id'] not in completed:continue
        proof=completed[task['id']];now=proof['time'];evidence=[]
        for oid in proof['observations']:
            o=observations[oid];truth=.4+.15*math.sin(o['x']/9+o['acquired']/60)+.1*math.cos(o['y']/8-o['acquired']/45)
            evidence.append({'id':oid,'sensor':o['sensor'],'acquired':o['acquired'],'age_at_delivery':now-o['acquired'],'distance_to_task':math.dist([o['x'],o['y']],[task['x'],task['y']]),'absolute_error':abs(o['value']-truth)})
        task_proofs.append({'task':task,'completion_time':now,'trusted_evidence':evidence})
    meter=read(directory/'telemetry.json');tele=rows(directory/'telemetry.stream.jsonl');require(all(r['gpu_uuid']==meter['gpu_uuid'] for r in tele),'telemetry GPU identity')
    require(all(a['wall_seconds']<b['wall_seconds'] for a,b in zip(tele,tele[1:])),'telemetry order')
    near((tele[-1]['total_energy_mj']-tele[0]['total_energy_mj'])/1000,metrics['gpu_energy_joules'],'energy counter')
    near(meter['wall_end']-meter['wall_start'],metrics['gpu_seconds'],'GPU allocation interval')
    require(all(meter['wall_start']<=r['start_wall']<=r['end_wall']<=meter['wall_end'] for r in raw),'request outside telemetry interval')
    displacement={h:math.dist(trajectory[0]['bodies'][h][:2],trajectory[-1]['bodies'][h][:2]) for h in trajectory[0]['bodies']}
    host_counts=collections.Counter(r['context']['host']['id'] for r in raw);latencies=[r['queue_inclusive_seconds'] for r in raw]
    return {'seed':seed,'directory':str(directory),'source_commit':manifest['source_commit'],'source_digest':digest(manifest['source_file_sha256']),'manifest_sha256':sha(directory/'manifest.json'),'genome_sha256':manifest['genome_sha256'],
        'metrics':metrics,'independent_task_proofs':task_proofs,'service_reconstruction':service,'independent_raw_contract_rejections':dict(contract_errors),'independent_nonreflection_contract_rejections':dict(nonreflection_errors),'wire_errors':dict(wire_errors),'validity_choices':dict(parsed_labels),'admitted_invalid_contracts':0,
        'admitted_plans':len(admitted),'generated_operations':dict(ops),'descriptive_plan_patterns':dict(patterns),'primitive_execution_counts':dict(collections.Counter(e['op'] for e in events if e['kind']=='primitive_executed')),'rejection_reasons':dict(collections.Counter(e['reason'] for e in events if e['kind']=='plan_rejected')),
        'reflections_accepted':len(reflection_by_request),'contexts_containing_prior_private_reflection':reflection_visible,'maximum_prompt_tokens':max(r['local_prompt_tokens'] for r in raw),'projection_removed_records':sum(len(e['receipt']['removed_records']) for e in projections),'requests_per_host':dict(host_counts),'hosts_at_12_request_budget':[h for h,n in host_counts.items() if n==12],
        'physical_net_displacement_1s_to180s_m':displacement,'one_hz_chord_path_sum_m':{h:sum(math.dist(a['bodies'][h][:2],b['bodies'][h][:2]) for a,b in zip(trajectory,trajectory[1:])) for h in displacement},
        'queue_inclusive_latency_seconds':{'min':min(latencies),'median':quantile(latencies,.5),'p95_type7':quantile(latencies,.95),'max':max(latencies)},'telemetry_window':[meter['wall_start'],meter['wall_end']],'gpu_uuid':meter['gpu_uuid']}
def main():
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    config=read(ROOT/'configs/private_plan_v4_development.json');require([e['seed'] for e in config['episodes']]==[100,2001],'registered seed pair')
    episodes=[audit(100),audit(2001)];require(len({e['source_digest'] for e in episodes})==len({e['genome_sha256'] for e in episodes})==len({e['gpu_uuid'] for e in episodes})==1,'batch changed frozen source/genome/GPU')
    require(episodes[0]['telemetry_window'][1]<episodes[1]['telemetry_window'][0],'episode GPU windows overlap')
    result={'schema':1,'status':'closed_v4_qualification_independently_audited','confirmatory':False,'actual_new_model_requests':0,'analysis_sha256':sha(Path(__file__)),'service_auditor_sha256':sha(ROOT/'analysis/audit_panel_integration.py'),'configuration_sha256':sha(ROOT/'configs/private_plan_v4_development.json'),'episodes':episodes,
        'engineering_gate_passed':True,'service_feasibility_passed':sum(e['metrics']['valid_tasks'] for e in episodes)>=1,'limitations':['Two fixed development seeds, no efficacy or superiority inference.','Task reconstruction uses exact trusted-observation/queue/delivery records; continuous contact physics and packet fate are not independently rerun.','Descriptive generated plan geometry uses requested targets, not executed measurements.','GPU seconds are allocated wall intervals, not per-kernel active time.','Shared drive-stop v2 correction was applied before this batch; v3/v4 outcome differences are not isolated prompt-treatment estimates.'],'historical_batch_closed':True}
    with args.out.open('x') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({'status':result['status'],'engineering_gate_passed':True,'service_feasibility_passed':result['service_feasibility_passed'],'episodes':[{k:e[k] for k in ('seed','admitted_plans','independent_raw_contract_rejections','wire_errors','reflections_accepted','contexts_containing_prior_private_reflection','maximum_prompt_tokens')}|{'valid_tasks':e['metrics']['valid_tasks']} for e in episodes]},indent=2))
if __name__=='__main__':main()
