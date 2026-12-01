#!/usr/bin/env python3
"""Audit actual four-case process gate; CPU recorded re-execution, no model calls.

This is an independent record/score/accounting audit plus same-frozen-enforcer
causal re-execution. It is not an independent physics implementation or an
additional stochastic policy trial. Original physical and collection clocks
remain separate; all input evidence is read only.
"""
import argparse,collections,copy,hashlib,importlib,importlib.util,json,math,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
CASES=('direct-n4-attempt0','process-n4-attempt0','direct-n8-attempt0','process-n8-attempt0')
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def rows(p):return [json.loads(s) for s in Path(p).read_text().splitlines()]
def require(v,msg):
    if not v:raise AssertionError(msg)
def near(a,b,msg):require(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7),msg)
def load_file(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m);return m
def load_frozen(directory):
    name='_process_gate_audit_frozen';spec=importlib.util.spec_from_file_location(name,directory/'__init__.py',submodule_search_locations=[str(directory)])
    m=importlib.util.module_from_spec(spec);sys.modules[name]=m;spec.loader.exec_module(m)
    return {k:importlib.import_module(name+'.'+k) for k in ('world','engine','schema','prompting','process_backend')}
def verify_artifacts(directory):
    m=read(directory/'manifest.json');checked=0
    for relative,expected in m['artifact_sha256'].items():
        p=(directory/relative).resolve();require(p.is_relative_to(directory.resolve()),'artifact path outside case')
        require(sha(p)==expected,'artifact hash differs: '+str(p));checked+=1
    return m,checked

def quantiles(values):
    values=sorted(values)
    def at(p):
        x=(len(values)-1)*p;lo=math.floor(x);hi=math.ceil(x)
        return values[lo]+(values[hi]-values[lo])*(x-lo)
    return {'n':len(values),'p50':at(.5),'p95':at(.95),'max':values[-1]} if values else {'n':0,'p50':None,'p95':None,'max':None}

def interval_peak(intervals):
    events=[]
    for start,end in intervals:
        require(math.isfinite(start) and math.isfinite(end) and end>=start,'invalid concurrency interval')
        if end>start:events.extend(((start,1),(end,-1)))
    active=peak=0
    for _,change in sorted(events):
        active+=change;require(active>=0,'negative concurrency');peak=max(peak,active)
    require(active==0,'unclosed concurrency');return peak

def sampled_motion(initial,trajectory):
    """Euclidean endpoint displacement and sampled polyline lower bound."""
    times=[r['time'] for r in trajectory]
    require(times==sorted(set(times)) and times and times[0]>0,'trajectory sampling order')
    result={}
    for host,start in initial.items():
        points=[start]+[row['bodies'][host][:2] for row in trajectory]
        require(all(len(p)==2 and all(math.isfinite(v) for v in p) for p in points),'nonfinite physical positions')
        result[host]={'endpoint_displacement_m':math.dist(start,points[-1]),
            'sampled_chord_sum_lower_bound_m':sum(math.dist(a,b) for a,b in zip(points,points[1:]))}
    return {'sampling_seconds':1,'initial_time_seconds':0,'last_sample_seconds':times[-1],
        'scope':'1 Hz pose chords plus initial pose; lower bound on traveled path, not exact physical path length',
        'hosts':result,'total_sampled_chord_sum_lower_bound_m':sum(r['sampled_chord_sum_lower_bound_m'] for r in result.values())}

def by_id(values,kind):
    result={r['request_id']:r for r in values};require(len(result)==len(values),'duplicate '+kind);return result

def audit_case(directory,frozen,tokenizer,panel,deriver):
    m,checked=verify_artifacts(directory);e=directory/'episode';result=read(e/'result.json');metrics=read(e/'metrics.json')
    require(m['status']==result['status']==metrics['status']=='completed' and result['failure'] is None,'case failed')
    require(result==m['results'] and result['metrics']==metrics,'terminal manifest metrics mismatch')
    require(not result['unknown_server_work'],'unknown server work')
    genome=read(directory/'genome.json');bank=read(directory/'completion_bank.json');config=bank['serving_configuration']
    require(digest(genome)==m['genome_sha256']==bank['genome_sha256'] and config['genome']==genome,'genome binding')
    installation=read(directory/'installation_verification.json')
    require(installation['status']=='verified_local_process_and_file_provenance' and installation['installation']==read(directory/'installation.json') and installation['installation_sha256']==sha(directory/'installation.json'),'retained installation receipt')
    require(all(installation['installation'][k]==config[k] for k in ('model','model_revision','tokenizer_revision')),'installation model/tokenizer pins')
    require(bank['world']==m['world'] and bank['source_journal_sha256']==sha(e/'inference.jsonl')==result['journal_sha256'],'bank lineage')
    raw=rows(e/'raw_records.jsonl');life=rows(e/'lifecycle_records.jsonl');events=rows(e/'events.jsonl');logs=rows(e/'completions.jsonl');network=rows(e/'network.jsonl')
    raw_by=by_id(raw,'raw');log_by=by_id(logs,'collection');sub_by=by_id([r for r in events if r['kind']=='request_submitted'],'submission')
    attempts=by_id([r for r in events if r['kind']=='request_attempted'],'attempt')
    dispatch={};seals={}
    for payload in panel.chain(e/'inference.jsonl'):
        v=payload['value'];require(v['event'] in ('dispatch','completion'),'historical journal event changed')
        target=dispatch if v['event']=='dispatch' else seals
        require(v['ticket'] not in target,'duplicate journal record');target[v['ticket']]=v
    dby={v['request_id']:v for v in dispatch.values()};ids=set(raw_by)
    require(ids==set(log_by)==set(sub_by)==set(dby)==set(bank['requests']),'request ID exact joins')
    require(set(dispatch)==set(seals),'unsealed requests');require(len(ids)==len(raw)==m['model_calls']==result['model_calls']==metrics['model_requests']==metrics['decision_requests'],'request accounting')
    require(len(ids)<=12*m['world']['bodies'],'team request cap')
    require(metrics['physics_steps']==1800 and metrics['unfinished_requests']==0 and metrics['structural_violations']==0,'physics/settlement invariants')
    for key in ('execution_errors','infrastructure_errors','policy_errors'):require(not metrics[key],key)
    grouped=collections.defaultdict(list)
    for row in life:
        if row.get('request_id'):grouped[row['request_id']].append(row)
    require(set(grouped)==ids,'lifecycle join')
    counter=frozen['prompting'].RuntimePromptCounter(tokenizer,genome,config['tokenizer_revision'])
    token_totals=collections.Counter();counts=collections.Counter();proposed=collections.Counter();service=[];queue=[];end2end=[];parent_queue=[];startup_ipc=[];completion_ipc=[];intervals=[];observed={};observed_delays=[]
    request_details=[];is_process=m['mode']=='live-process';histories=collections.defaultdict(list)
    if is_process:
        for row in life:
            if row['event']=='submitted' and row.get('mode')=='live':
                context=raw_by[row['request_id']]['context'];require(context['agent']['id']==row['actor'] and digest(context)==row['context_sha256'],'parent actor context')
                histories[row['actor']].append((row['request_id'],context))
    for rid,r in raw_by.items():
        d=dby[rid];s=seals[d['ticket']];b=bank['requests'][rid];c=log_by[rid];context=r['context'];h=digest(context);response=s['response']
        require(r['server_request'] and r['status']=='completed' and s['error'] is None and response is not None,'HTTP/transport failure')
        require(r['kind']=='runtime' and r['origin']=='vllm','unexpected model-work kind')
        require(set(context)=={'time','agent','host','map','neighbors','observations','tasks','assertions','sent'},'unexpected actor-context surface')
        require(context==d['context'] and h==d['context_sha256']==b['context_sha256']==sub_by[rid]['context_hash'],'private context hashes')
        near(context['time'],d['submitted_sim_time'],'context timestamp');near(context['time'],sub_by[rid]['time'],'submit timestamp')
        if rid in attempts:require(attempts[rid]['context_hash']==h,'attempt context hash')
        require(b['completion']==response and b['error'] is None and b['available_sim_time']==s['available_sim_time'],'immutable bank seal')
        require(hashlib.sha256(r['request_body'].encode()).hexdigest()==r['request_body_sha256'] and json.loads(r['request_body'])==r['request'],'HTTP body digest')
        request=r['request'];contract=r['request_contract']
        require(request['messages']==frozen['prompting'].runtime_messages(genome,context),'actual private prompt differs')
        require(request['response_format']['json_schema']['schema']==frozen['schema'].private_plan_v4_schema(context,genome),'context-dependent grammar differs')
        require(contract==response['request_contract'] and contract['revision']=='private_plan_v4' and contract['context']==context and contract['context_sha256']==h and contract['genome_sha256']==digest(genome),'request contract')
        require(contract['duration_choices']=={'short':30,'medium':60,'long':90} and contract['min_validity']==30 and contract['max_validity']==90,'validity contract')
        require({k:request[k] for k in ('model','max_tokens','temperature','top_p','top_k','chat_template_kwargs','seed')}=={'model':config['model'],'max_tokens':192,'temperature':.7,'top_p':.8,'top_k':20,'chat_template_kwargs':{'enable_thinking':False},'seed':config['seed']+int(rid.split('-')[-1])},'sampler pin')
        actual_prompt=counter(context);require(actual_prompt==r['local_prompt_tokens']==r['prompt_tokens']<=3904,'exact prompt/server token agreement')
        require(r['response']['choices'][0]['message']['content']==response['raw']==c['raw'],'raw output seal/collection')
        for field in ('prompt_tokens','completion_tokens'):
            require(r[field]==r['response']['usage'][field]==response[field]==c[field],'token join '+field);token_totals[field]+=r[field]
        require(r['completion_tokens']<=192,'output cap')
        rawtext=response['raw'];validation_error=None
        try:frozen['schema'].compile_plan_v4_for_context(rawtext,context,genome)
        except frozen['schema'].InvalidPlan as error:validation_error=str(error)
        require(r['contract_valid']==(validation_error is None) and r['contract_error']==validation_error,'independent validator outcome')
        try:frozen['schema'].compile_private_plan_v4(rawtext,context);malformed=False
        except frozen['schema'].InvalidPlan:malformed=True
        require(malformed==r['malformed'],'wire syntax/shape validation')
        trunc=r['response']['choices'][0]['finish_reason']=='length';require(trunc==r['truncated'],'truncation reconciliation')
        counts['validator_rejected']+=validation_error is not None;counts['wire_shape_rejected']+=malformed;counts['truncated']+=trunc
        try:
            value=json.loads(rawtext)
            if isinstance(value,dict):proposed.update(x.get('op','<missing>') for x in value.get('steps',[]) if isinstance(x,dict))
        except (ValueError,TypeError):counts['unparseable_json']+=1
        entries=grouped[rid];wal=[v for v in entries if v['event']=='dispatch_intent'];require(len(wal)==1 and wal[0]['request']==request and wal[0]['request_body']==r['request_body'] and hashlib.sha256(wal[0]['request_body'].encode()).hexdigest()==r['request_body_sha256'],'durable pre-HTTP request body')
        require(r['start_wall']<=r['dispatch_wall']<=wal[0]['monotonic']<=r['end_wall'],'worker causal dispatch sequence')
        near(r['queue_inclusive_seconds'],r['end_wall']-r['start_wall'],'worker end-to-end')
        service.append(r['end_wall']-r['dispatch_wall']);queue.append(r['dispatch_wall']-r['start_wall']);intervals.append((r['dispatch_wall'],r['end_wall']))
        near(s['available_sim_time'],max(d['minimum_ready_sim_time'],response['completed_monotonic']-d['wall_origin']),'physical availability')
        near(c['wall_seconds'],response['latency_seconds'],'collected latency');end2end.append(response['latency_seconds'])
        submitted=[v for v in entries if v['event']=='submitted' and 'model' in v]
        require(len(submitted)==1 and submitted[0]['monotonic']==r['start_wall'],'worker submission clock')
        require(submitted[0]['model']==config['model'] and submitted[0]['model_revision']==config['model_revision'] and submitted[0]['tokenizer_revision']==config['tokenizer_revision'],'worker version pins')
        if is_process:
            actor=context['agent']['id'];require(r['process_actor']==actor and r['process_generation']==0,'worker ownership/generation')
            ipc=[v for v in entries if v['event']=='ipc_completed'];clock=[v for v in entries if v['event']=='worker_completion_clock'];require(len(ipc)==len(clock)==1,'IPC completion clock')
            ipc=ipc[0];clock=clock[0];history=histories[actor];index=next(i for i,(key,_) in enumerate(history) if key==rid)
            require(ipc['private_history_count']==index+1 and ipc['private_history_sha256']==digest([value for _,value in history[:index+1]]),'actor-private child history')
            require(ipc['pid']==r['process_pid'] and ipc['actor']==actor and clock['actor']==actor,'IPC actor identity')
            near(clock['worker_completed_monotonic'],r['end_wall'],'worker completion raw clock');near(clock['parent_available_monotonic'],response['completed_monotonic'],'parent completion availability')
            near(ipc['end_to_end_seconds'],response['latency_seconds'],'IPC latency');near(response['latency_seconds'],response['completed_monotonic']-r['parent_submit_monotonic'],'actual parent latency')
            require(wal[0]['parent_received_monotonic']<=r['end_wall']<=r['parent_received_monotonic']<=response['completed_monotonic'],'parent persisted WAL/raw before final response')
            parent_queue.append(r['worker_queue_seconds']);startup_ipc.append(r['start_wall']-r['parent_submit_monotonic']-r['worker_queue_seconds']);completion_ipc.append(response['completed_monotonic']-r['end_wall'])
        else:near(response['completed_monotonic'],r['end_wall'],'direct completion clock')
        observed[rid]=deriver.observed_record(b,c,180.,.1)
        earliest=round(math.ceil((s['available_sim_time']-1e-10)/.1)*.1,8)
        if c.get('ready_time') is not None and c['ready_time']!=earliest:observed_delays.append({'request':rid,'physical_first_tick':earliest,'observed_tick':c['ready_time']})
        request_details.append({'id':rid,'actor':context['agent']['id'],'context_sha256':h,'body_sha256':r['request_body_sha256'],'physical_available_sim_time':s['available_sim_time'],'observed_time':c.get('ready_time'),'terminal_only':bool(c.get('terminal_or_inactive_agent'))})
    require(counter.calls==len(raw),'local prompt rederivation count')
    for key,value in token_totals.items():require(value==metrics[key],'episode token total '+key)
    peak=interval_peak(intervals);require(peak<=2,'more than two active worker services')
    process_events=collections.Counter(v['event'] for v in life)
    starts=[v for v in life if v['event']=='actor_started'];ready=[v for v in life if v['event']=='actor_ready'];closes=[v for v in life if v['event']=='actor_closed']
    if is_process:
        actors={r['context']['agent']['id'] for r in raw}
        require(len(starts)==len(ready)==len(closes)==len(actors)==m['world']['bodies'],'actor lifecycle counts')
        require({v['actor'] for v in starts}==actors and len({v['pid'] for v in starts})==len(actors),'distinct child PIDs')
        for start in starts:
            a=start['actor'];rd=next(v for v in ready if v['actor']==a);close=next(v for v in closes if v['actor']==a)
            require(rd['private_history_count']==0 and rd['generation']==start['generation']==0 and rd['pid']==start['pid']==close['pid'] and close['exitcode']==0,'actor startup/cleanup')
            require(all(r['process_pid']==start['pid'] for r in raw if r['process_actor']==a),'stable actor PID')
        allowed={'submitted','actor_started','actor_ready','ipc_dispatch','dispatch_intent','ipc_completed','worker_completion_clock','actor_closed'}
        require(set(process_events)<=allowed and result['peak_dispatch_active']==2,'worker failure/restart or dispatcher bound')
    else:require(set(process_events)=={'submitted','dispatch_intent'},'direct lifecycle changed')
    # Score is independently rederived from actual bytes, deliveries and truth.
    world=frozen['world'].development_world(**m['world']);tasks=[vars(t) for t in world.tasks]
    motion=sampled_motion({b.id:[b.x,b.y] for b in world.bodies},rows(e/'trajectories.jsonl'))
    completed,service_receipt=panel.recompute_service(events,network,world,tasks,genome)
    numerator=sum(t['weight'] for t in tasks if t['id'] in completed);denominator=sum(t['weight'] for t in tasks)
    require(metrics['issued_tasks']==len(tasks)==16 and metrics['valid_tasks']==len(completed),'task counts');require(metrics['weighted_numerator']==numerator and metrics['weighted_denominator']==denominator,'weighted task counts');near(metrics['completion'],numerator/denominator,'completion ratio')
    ledger=panel.chain(e/'ledger.jsonl');n=m['world']['bodies']
    require(all(p['credits']==2*n and len(p['data']['credits'])==2*n for p in ledger),'credit supply')
    require(all(collections.Counter(c['host'] for c in p['data']['credits'] if c['state']!='F').get(h,0)<=p['host_capacity'] for p in ledger for h in [b.id for b in world.bodies]),'host credit cap')
    require(collections.Counter(c['state'] for c in ledger[-1]['data']['credits'])==metrics['credits'] or all(collections.Counter(c['state'] for c in ledger[-1]['data']['credits'])[k]==v for k,v in metrics['credits'].items()),'terminal credits')
    require(not any(v['kind'] in ('child_started','role_changed','agent_retired','host_failed') for v in events),'nonconstant occupancy requires revised audit')
    near(metrics['charged_fraction'],.5,'charged occupancy');near(metrics['role_switch_descriptor'],0,'switch descriptor')
    admitted=[v for v in events if v['kind']=='plan_admitted']
    for v in admitted:require(v['plan']==frozen['schema'].compile_plan_v4_for_context(seals[dby[v['request_id']]['ticket']]['response']['raw'],dby[v['request_id']]['context'],genome),'admitted proposal')
    require(sum(v['kind']=='plan_rejected' for v in events)==metrics['plan_rejections'],'rejection event count')
    require(metrics['late_plans']==sum(v['kind']=='plan_rejected' and v['reason']=='late plan' for v in events),'late rejection count')
    # Replay known outputs at observed collection ticks. Strict backend validates
    # every reconstructed causal context before releasing the archived output.
    base=frozen['process_backend'].RecordedBackend(observed)
    engine=frozen['engine'].Engine(world,base,genome=genome,context_token_counter=frozen['prompting'].RuntimePromptCounter(tokenizer,genome,config['tokenizer_revision']))
    try:replay_metrics=engine.run()
    finally:engine.close()
    checks={}
    for field,actual,expected in [('events',engine.events[1:],events[1:]),('completions',engine.requests_log,logs),('trajectory',engine.trajectory,rows(e/'trajectories.jsonl')),('network',engine.network.events,network)]:
        require(actual==expected,'frozen causal re-execution differs: '+directory.name+' '+field)
        checks[field]={'rows':len(expected),'sha256':digest(expected),'exact_value_equality':True,'exclusion':'initialize transport metadata only' if field=='events' else None}
    for key in ('completion','valid_tasks','radio_bytes','physics_steps','prompt_tokens','completion_tokens','plan_rejections','late_plans','decision_requests'):require(replay_metrics[key]==metrics[key],'replay domain metric '+key)
    telemetry=read(e/'telemetry_summary.json');cost=panel.telemetry(e,telemetry);samples=rows(e/'telemetry.jsonl')
    require(telemetry==result['telemetry'] and telemetry['energy_method']=='nvml_counter_delta','telemetry method/result')
    require(telemetry['peak_vram_bytes']==max(v['memory_used_bytes'] for v in samples),'sampled memory peak')
    require([v['sim_steps'] for v in samples]==sorted(v['sim_steps'] for v in samples) and samples[0]['sim_steps']==0 and samples[-1]['sim_steps']==1800,'telemetry physical overlap')
    require(cost['gpu_uuid']==installation['installation']['gpu_uuid'],'metered installation GPU identity')
    cost['installation_sha256']=installation['installation_sha256']
    cost['peak_vram_bytes']=telemetry['peak_vram_bytes'];cost['energy_method']=telemetry['energy_method']
    operations=collections.Counter(v['op'] for v in events if v['kind']=='primitive_executed')
    return {'case':directory.name,'path':str(directory),'manifest_sha256':sha(directory/'manifest.json'),'status':'passed',
        'mode':'process' if is_process else 'direct','bodies':n,'seed':m['world']['seed'],'requests':len(raw),'valid_tasks':len(completed),'completion':numerator/denominator,
        'gpu_seconds':cost['gpu_seconds'],'gpu_energy_joules':cost['gpu_energy_joules'],'verified_artifacts':checked,'source_sha256':{Path(k).name:v for k,v in m['source_sha256'].items()},'runner_sha256':m['runner_sha256'],
        'tokens':dict(token_totals),'request_validation':dict(counts),'admitted_plans':len(admitted),'plan_rejections':metrics['plan_rejections'],'late_plans':metrics['late_plans'],'proposed_primitives':dict(proposed),'executed_primitives':dict(operations),
        'physics_steps':metrics['physics_steps'],'sampled_motion':motion,'service_evidence':service_receipt,'weighted_numerator':numerator,'weighted_denominator':denominator,'cost':cost,
        'latency_seconds':{'worker_service':quantiles(service),'worker_queue':quantiles(queue),'parent_end_to_end':quantiles(end2end),'process_global_queue':quantiles(parent_queue),'process_startup_and_dispatch_ipc_excluding_queue':quantiles(startup_ipc),'process_completion_ipc':quantiles(completion_ipc)},
        'observed_worker_service_peak':peak,'lifecycle_counts':dict(process_events),'raw_context_body_usage_wal_joins':len(raw),'private_child_history_joins':len(raw) if is_process else 0,'causal_reexecution':checks,'observation_delays':observed_delays,
        'request_join_sha256':digest(sorted(request_details,key=lambda v:v['id']))}

def audit(root):
    panel=load_file('_process_panel_audit',ROOT/'analysis/audit_panel_integration.py');deriver=load_file('_process_observed_deriver',ROOT/'scripts/derive_observational_bank.py')
    manifests=[read(root/name/'manifest.json') for name in CASES];source=Path(manifests[0]['immutable_source_bundle']);capture=read(source/'capture.json')
    actual={p.name:sha(p) for p in (source/'gprme').glob('*.py')};require(actual==capture['sha256'] and capture['status']=='verified_immutable_source','frozen capture drift')
    require(all({Path(k).name:v for k,v in m['source_sha256'].items()}==actual for m in manifests),'live runtime source differs')
    for name,m in zip(CASES,manifests):require({p.name:sha(p) for p in (root/name/'source_snapshot').glob('*.py')}==actual,'retained per-run source differs')
    frozen=load_frozen(source/'gprme');configuration=read(root/CASES[0]/'completion_bank.json')['serving_configuration']
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(configuration['tokenizer_path'],revision=configuration['tokenizer_revision'],local_files_only=True)
    cases=[]
    for name in CASES:
        case=audit_case(root/name,frozen,tokenizer,panel,deriver);cases.append(case);print(name+' audit passed',flush=True)
    windows=sorted((r['cost']['start'],r['cost']['end']) for r in cases);require(all(a[1]<=b[0] for a,b in zip(windows,windows[1:])),'GPU allocation windows overlap')
    require(len({r['cost']['gpu_uuid'] for r in cases})==1,'physical GPU changed')
    require(len({r['cost']['installation_sha256'] for r in cases})==1,'installation changed')
    configs=[read(root/name/'completion_bank.json')['serving_configuration'] for name in CASES]
    require(all({k:v for k,v in c.items() if k!='seed'}=={k:v for k,v in configs[0].items() if k!='seed'} for c in configs),'shared model/tokenizer/genome/endpoint configuration')
    gate=read(root/CASES[0]/'gate.json');require(sum(r['requests'] for r in cases)<=gate['maximum_live_http_attempts'],'predeclared HTTP ceiling')
    replay=[]
    for name in ('replay-n4-attempt0','replay-n8-attempt0','replay-n8-observed-attempt0'):
        m,n=verify_artifacts(root/name);require(m['model_calls']==0,'recorded replay made model call')
        expected='failed' if name=='replay-n8-attempt0' else 'passed';require(m['status']==expected,'historical replay status altered')
        if expected=='passed':require(m['terminal_state_equal'] and m['results']['direct']['state_sha256']==m['results']['process']['state_sha256'],'recorded exact terminal equality')
        replay.append({'case':name,'path':str(root/name),'manifest_sha256':sha(root/name/'manifest.json'),'status':m['status'],'terminal_state_equal':m['terminal_state_equal'],'model_calls':0,'verified_artifacts':n,'wall_seconds_including_adapter_setup':sum(r['wall_seconds_including_adapter_setup'] for r in m['results'].values()),'gpu_energy_joules':None,'energy_scope':'no telemetry collected for CPU-only recorded replay; not an assumed zero'})
    declaration=read(ROOT/'configs/process_replay_observation_repair_v1.json');derived=read(root/'derived-n8-observed-v1/completion_bank.json')
    require(derived==deriver.derive(root/'direct-n8-attempt0',declaration),'observational bank derivation')
    for bodies,rep in ((4,'replay-n4-attempt0'),(8,'replay-n8-observed-attempt0')):
        process=read(root/f'process-n{bodies}-attempt0/manifest.json');direct=root/f'direct-n{bodies}-attempt0'
        require(process['paired_direct_manifest_sha256']==sha(direct/'manifest.json') and process['replay_manifest_sha256']==sha(root/rep/'manifest.json'),'live process gate predecessor binding')
    projection=('mode','bodies','seed','requests','valid_tasks','completion','gpu_seconds','gpu_energy_joules')
    return {'schema':'process_fidelity_v4_independent_audit_v1','status':'passed','confirmatory':False,'model_calls_by_auditor':0,'publication_cases':[{k:c[k] for k in projection} for c in cases],
        'cases':cases,'recorded_replays':replay,'total_live_costs':{'requests':sum(c['requests'] for c in cases),'prompt_tokens':sum(c['tokens']['prompt_tokens'] for c in cases),'completion_tokens':sum(c['tokens']['completion_tokens'] for c in cases),'gpu_seconds':sum(c['gpu_seconds'] for c in cases),'gpu_energy_joules':sum(c['gpu_energy_joules'] for c in cases),'peak_vram_bytes':max(c['cost']['peak_vram_bytes'] for c in cases)},
        'provenance':{'auditor_path':str(Path(__file__).resolve()),'auditor_sha256':sha(__file__),'panel_auditor_sha256':sha(ROOT/'analysis/audit_panel_integration.py'),'deriver_sha256':sha(ROOT/'scripts/derive_observational_bank.py'),'frozen_capture_path':str(source/'capture.json'),'frozen_capture_sha256':sha(source/'capture.json'),'source_inventory_sha256':digest(actual),'derived_bank_sha256':sha(root/'derived-n8-observed-v1/completion_bank.json'),'repair_declaration_sha256':sha(ROOT/'configs/process_replay_observation_repair_v1.json')},
        'scope':['Four prospectively declared development cases; one healthy world at each size. No efficacy, stochastic trajectory equivalence, or noninferiority claim.',
        'Record/hash/schema/token/WAL/history/concurrency/energy and gateway-score arithmetic independently recomputed. Causal actor contexts and full traces additionally re-executed with the same frozen enforcer and observed collection times; this is not independent physics validation.',
        'Original failed physical-time N8 replay retained. Derived observed-time replay changes eligibility only; original contexts, outputs, costs, and physical timestamps remain unchanged.',
        'Historical physical-availability forks are causal counterfactuals, not necessarily exact observed-parent continuations. Future main-source receipt and process fixes were absent from all four frozen live cases.',
        'GPU allocation intervals include worker startup, IPC, and drain; exclude prior server/environment/tokenizer setup and idle gaps. Board-counter energy is selected-device energy, not host electricity or utilization-active time.',
        'Two overlapping worker service intervals is directly audited; server internal scheduling/utilization is not inferred. Durable WAL content/ACK ordering is source-bound; disk fsync duration is not independently timestamped.']}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--root',type=Path,default=ROOT/'work/process_fidelity_v4');p.add_argument('--out',type=Path,default=ROOT/'data/manifests/process_fidelity_v4_audit.json');args=p.parse_args()
    result=audit(args.root.resolve());args.out.parent.mkdir(parents=True,exist_ok=True);tmp=args.out.with_suffix('.tmp');tmp.write_text(json.dumps(result,indent=2,sort_keys=True,allow_nan=False)+'\n');tmp.replace(args.out)
    print(json.dumps({'status':result['status'],'output':str(args.out),'totals':result['total_live_costs']}))
if __name__=='__main__':main()
