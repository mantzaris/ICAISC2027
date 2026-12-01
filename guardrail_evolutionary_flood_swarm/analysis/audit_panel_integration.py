#!/usr/bin/env python3
"""Independent terminal evidence audit; never runs a model, engine or probe."""
import argparse,collections,gzip,hashlib,importlib,importlib.util,json,math,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def canonical(value):return json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(value):return hashlib.sha256(canonical(value).encode()).hexdigest()
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def rows(path):
    path=Path(path);names=('events','requests_log','trajectory','network_events','model_raw','model_lifecycle','telemetry')
    manifest=path.parent/'record_manifest.json'
    if manifest.exists() and path.name.endswith('.jsonl') and path.name[:-6] in names:
        value=read(manifest);suffix={"jsonl":".jsonl","gzip_members_v1":".jsonl.gz"}[value['format']]
        require(value=={'schema':1,'format':value['format'],'streams':{name:name+suffix for name in names}},'invalid explicit stream layout')
        path=path.parent/value['streams'][path.name[:-6]]
    opener=gzip.open if path.suffix=='.gz' else open
    with opener(path,'rt') as stream:return [json.loads(line) for line in stream]

def require(condition,message):
    if not condition:raise AssertionError(message)
def near(a,b,message):require(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-7),message)
def load_frozen(directory):
    name='_panel_audit_frozen';spec=importlib.util.spec_from_file_location(name,directory/'__init__.py',submodule_search_locations=[str(directory)])
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module;spec.loader.exec_module(module)
    return {part:importlib.import_module(name+'.'+part) for part in ('world','snapshot','schema')}
def chain(path):
    result=[];previous='0'*64
    for index,row in enumerate(rows(path)):
        p=row['payload'];require(p['sequence']==index and p['previous_hash']==previous and digest(p)==row['sha256'],'invalid journal chain '+str(path))
        previous=row['sha256'];result.append(p)
    return result

def telemetry(directory,summary):
    values=rows(directory/'telemetry.jsonl')
    require(values and all(v['gpu_uuid']==summary['gpu_uuid'] for v in values),'telemetry identity')
    times=[v['wall_seconds'] for v in values];require(times==sorted(set(times)),'telemetry order')
    require(summary['wall_start']<=times[0]<=times[-1]<=summary['wall_end'],'telemetry boundaries')
    near(summary['allocated_gpu_seconds'],summary['wall_end']-summary['wall_start'],'GPU allocation')
    counters=[v['total_energy_mj'] for v in values if v.get('total_energy_mj') is not None]
    require(len(counters)>=2 and counters==sorted(counters),'energy counter unavailable/reset')
    energy=(counters[-1]-counters[0])/1000
    near(energy,summary['gpu_energy_joules'],'board energy')
    return {'start':summary['wall_start'],'end':summary['wall_end'],'gpu_seconds':summary['allocated_gpu_seconds'],
            'gpu_energy_joules':energy,'gpu_uuid':summary['gpu_uuid'],'samples':len(values)}

def recompute_service(events,network,world,tasks,genome):
    """Reconstruct evidence messages by exact bytes/order and score gateway arrivals."""
    observations={};hosts={'a'+str(i):'h'+str(i) for i in range(8)};resolved={};sent={}
    fresh=genome['message_priorities'].index('fresh_evidence')+1
    queued=collections.defaultdict(list)
    for row in network:
        if row['kind']=='message_queued':queued[(row['time'],row['sender'],row['receiver'],row['priority'],row['bytes'])].append(row)
    fields=('id','sensor','host','acquired','x','y','value','modality','quality')
    for event in events:
        if event['kind']=='child_started':hosts[event['agent']]=event['host']
        elif event['kind']=='observation':
            require(event['id'] not in observations,'duplicate trusted acquisition')
            require(event['sensor']=='s'+event['host'][1:],'sensor/host identity')
            observations[event['id']]={key:event[key] for key in fields}
        elif event['kind']=='plan_reference_resolved':resolved[(event['agent'],event['time'])]=event['observation']
        elif event['kind']=='primitive_executed' and event['op']=='transmit':
            peer,*ids=event['args'];ids=[resolved[(event['agent'],event['time'])] if value=='$sample' else value for value in ids]
            require(all(value in observations for value in ids),'transmission lacks prior trusted acquisition')
            source=hosts[event['agent']];payload={'sender':source,'receiver':peer,'payload':{'kind':'evidence','observations':[observations[value] for value in ids]}}
            size=len(canonical(payload).encode());size+=32*math.ceil(size/480)
            key=(event['time'],source,peer,fresh,size);matches=queued.get(key,[])
            require(len(matches)==1,'ambiguous or missing physical evidence queue join '+str(key))
            message=matches.pop()['message'];require(message not in sent,'duplicate evidence message');sent[message]=ids
    require(not any(queue for key,queue in queued.items() if key[1].startswith('h') and key[3]==fresh),'unmatched evidence queue')
    gateway={name:{} for name in world.gateways};completed={};delivered=set()
    for event in network:
        if event['kind']!='message_delivered':continue
        require(event['message'] not in delivered,'duplicate delivery');delivered.add(event['message'])
        if event['message'] not in sent or event['receiver'] not in gateway:continue
        held=gateway[event['receiver']];held.update((oid,observations[oid]) for oid in sent[event['message']]);now=event['time']
        for task in tasks:
            if task['id'] in completed or task['gateway']!=event['receiver'] or not task['release']<=now<=task['deadline']+1e-9:continue
            valid=[]
            for observation in held.values():
                truth=.4+.15*math.sin(observation['x']/9+observation['acquired']/60)+.1*math.cos(observation['y']/8-observation['acquired']/45)
                if (task['release']<=observation['acquired']<=now and now-observation['acquired']<=task['max_age']+1e-9
                    and observation['modality']==task['modality'] and math.dist([observation['x'],observation['y']],[task['x'],task['y']])<=2
                    and abs(observation['value']-truth)<=.06):valid.append(observation)
            if len({o['sensor'] for o in valid})>=task['sources']:completed[task['id']]={'time':now,'observations':sorted(o['id'] for o in valid)}
    reported={e['task']:{'time':e['time'],'observations':sorted(e['observations'])} for e in events if e['kind']=='valid_task'}
    require(reported==completed,'independent gateway score differs from recorded valid tasks')
    return completed,{'trusted_acquisitions':len(observations),'joined_evidence_transmissions':len(sent),
                      'delivered_evidence_messages':sum(mid in delivered for mid in sent)}

def activity(events,ledger,horizon):
    """Tick-inclusive live-agent arithmetic; constant-occupancy panel verified."""
    payloads=chain(ledger);initial=next((i for i,p in enumerate(payloads) if p['action']=='acknowledge:initial:a7'),None)
    if initial is None:
        require(payloads[0]['action']=='branch_restore','unrecognized branch ledger');initial=0
    require(all(sum(c['state']!='F' for c in p['data']['credits'])==8 for p in payloads[initial:]),'nonconstant occupancy requires an extended event-time audit')
    require(all(p['credits']==16 for p in payloads),'credit supply changed')
    alive={'a'+str(i):'h'+str(i) for i in range(8)};live=8*horizon;changes=0
    for e in events:
        remaining=horizon-e['time']+.1
        if e['kind']=='child_started':
            require(e['agent'] not in alive,'duplicate active agent');alive[e['agent']]=e['host'];live+=remaining
        elif e['kind']=='host_failed':
            dead=[a for a,h in alive.items() if h==e['host']]
            for a in dead:del alive[a]
            live-=len(dead)*remaining
        elif e['kind']=='agent_retired':
            require(e['agent'] in alive,'duplicate retirement');del alive[e['agent']];live-=remaining
        elif e['kind']=='role_changed':changes+=1
    return {'charged_credit_seconds':8*horizon,'credit_supply':16,'live_agent_seconds':live,'role_changes':changes}

def journal_records(directory,*,include_collections=False):
    dispatch={};seals={};collections={}
    for payload in chain(directory/'inference_journal.jsonl'):
        row=payload['value'];event=row['event'];ticket=row['ticket']
        require(event in ('dispatch','completion','collection'),'unknown inference journal event')
        if event=='dispatch':
            require(ticket not in dispatch,'duplicate inference dispatch');dispatch[ticket]=row
        elif event=='completion':
            require(ticket in dispatch and ticket not in seals,'completion without dispatch or duplicate seal');seals[ticket]=row
        else:
            key=(ticket,row['observer'])
            require(ticket in seals and key not in collections,'collection before seal or duplicate observer receipt')
            require(isinstance(row['observer'],str) and bool(row['observer']),'invalid observer identifier')
            require(row['phase'] in ('ordinary_controller_collection','terminal_drain'),'unknown collection phase')
            require(type(row['tick']) is int and row['tick']>=0 and type(row['actor_alive']) is bool,'invalid collection tick/actor state')
            require(math.isfinite(row['time']) and row['time']>=0,'invalid collection time')
            near(row['dt'],.1,'registered collection timestep');near(row['time'],row['tick']*row['dt'],'collection tick/time')
            near(row['causal_available_sim_time'],seals[ticket]['available_sim_time'],'collection causal availability changed')
            if row['phase']=='ordinary_controller_collection':
                require(row['actor_alive'] and row['time']+1e-8>=seals[ticket]['available_sim_time'],'noncausal/inactive ordinary collection')
                expected=row['time']
            else:expected=max(seals[ticket]['available_sim_time'],round(row['time']+row['dt'],8))
            near(row['observational_replay_available_sim_time'],expected,'observation receipt eligibility')
            collections[key]=row
    require(set(dispatch)==set(seals),'unsealed inference; unknown work cannot pass')
    for ticket,seal in seals.items():
        require(seal['error'] is None and seal['response'] is not None,'inference failure')
        d=dispatch[ticket];require(digest(d['context'])==d['context_sha256'],'dispatch context hash')
        timing=d.get('timing')
        if timing is not None:
            require(timing['timing_mode'] in ('calibrated','zero_latency_diagnostic'),'unknown virtual timing mode')
            require(timing['context_sha256']==d['context_sha256'] and timing['request_id']==d['request_id'],'timing dispatch identity')
            if timing['timing_mode']=='calibrated':
                require(isinstance(timing['kernel_sha256'],str) and len(timing['kernel_sha256'])==64,'unpinned calibrated kernel')
                expected=round(math.ceil((timing['raw_completion_sim_time']-1e-10)/.1)*.1,8)
            else:
                require(timing['kernel_sha256'] is None,'zero diagnostic mislabeled calibrated');expected=d['submitted_sim_time']
            near(timing['available_sim_time'],expected,'assigned virtual availability')
        elif d['generative']:
            expected=max(d['minimum_ready_sim_time'],seal['response']['completed_monotonic']-d['wall_origin'])
        else:
            # Non-generative replay has an externally pinned bank clock; its
            # producer source/lineage must be verified by the enclosing audit.
            require(seal['available_sim_time']>=d['minimum_ready_sim_time'],'replay before submission');expected=seal['available_sim_time']
        near(seal['available_sim_time'],expected,'causal simulation availability')
        if 'physical_completed_monotonic' in seal and seal['response']['completed_monotonic'] is not None:
            near(seal['physical_completed_monotonic'],seal['response']['completed_monotonic'],'physical completion timestamp')
        if collections:require((ticket,d['owner']) in collections,'missing owner collection receipt in receipt-version journal')
    return (dispatch,seals,collections) if include_collections else (dispatch,seals)

def audit_stage(directory,world,tasks,genome,frozen,parent=None,role=None):
    metrics=read(directory/'metrics.json');m=metrics['ordinary_metrics'];settlement=read(directory/'settlement.json')
    require(m['status']=='completed' and not settlement['error'] and not settlement['cleanup_errors'] and not settlement['unknown_usage_request_ids'],'stage failed/unsettled')
    require(m['unfinished_requests']==0 and m['structural_violations']==0,'unfinished/invariant violation')
    events=rows(directory/'events.jsonl');network=rows(directory/'network_events.jsonl');raw=rows(directory/'model_raw.jsonl');logs=rows(directory/'requests_log.jsonl')
    if parent:
        doc,state=parent;cut=state['engine']['now'];horizon=cut+30
        for field,filename in [('events','events.jsonl'),('requests_log','requests_log.jsonl'),('trajectory','trajectory.jsonl'),('network_events','network_events.jsonl')]:
            expected=state['network']['events'] if field=='network_events' else state['engine'][field]
            require(rows(directory/filename)[:doc['log_offsets'][field]]==expected,'snapshot log prefix differs '+field)
        dj=directory.parent;owned_prefix=role+':'+directory.name
    else:cut=0;horizon=180;dj=directory;owned_prefix=role
    require(m['physics_steps']==round(horizon/.1),'physics horizon')
    complete,service=recompute_service(events,network,world,tasks,genome)
    numerator=sum(t['weight'] for t in tasks if t['id'] in complete);denominator=sum(t['weight'] for t in tasks)
    require(m['weighted_numerator']==numerator and m['weighted_denominator']==denominator and m['valid_tasks']==len(complete),'ordinary score arithmetic')
    near(m['completion'],numerator/denominator,'completion ratio')
    if parent:
        ledger_head=rows(directory/'ledger.jsonl')[0]['payload'];require(ledger_head['data']==state['ledger']['data'],'restored ledger data differs')
        require(ledger_head['ancestry']['parent_snapshot_sha256']==digest(doc) and ledger_head['ancestry']['parent_journal_sequence']==state['ledger']['journal_sequence'],'restored ledger ancestry')
    act=activity(events,directory/'ledger.jsonl',horizon);near(m['charged_fraction'],act['charged_credit_seconds']/(16*horizon),'occupancy descriptor')
    near(m['role_switch_descriptor'],10*act['role_changes']/act['live_agent_seconds'],'switch descriptor')
    dispatch,seals,collections=journal_records(dj,include_collections=True);evidence=settlement['pending_inference'];owned=set(evidence['owned']);inherited=set(evidence['inherited'])
    if parent:require(evidence.get('inherited_clock')!='owner_observation','observational replay is not causal recovery evidence')
    require(all(ticket.startswith(owned_prefix+':') for ticket in owned),'wrong physical owner')
    require(len(raw)==len(owned)==settlement['costs']['requests']==m['model_requests'],'physical request counts')
    raw_by_id={r['request_id']:r for r in raw};require(len(raw_by_id)==len(raw),'duplicate owned request ID')
    usage={'input_tokens':0,'output_tokens':0}
    for r in raw:
        ticket=owned_prefix+':'+r['request_id'];require(ticket in owned and r['server_request'] and r['status']=='completed','missing/failed owned call')
        require(hashlib.sha256(r['request_body'].encode()).hexdigest()==r['request_body_sha256'],'exact request body hash')
        request=json.loads(r['request_body']);require(request==r['request'],'body/request map differs')
        require(json.loads(request['messages'][1]['content'])==r['context']==dispatch[ticket]['context'],'private context join')
        require(r['response']['choices'][0]['message']['content']==seals[ticket]['response']['raw'],'response seal differs')
        require(r['local_prompt_tokens']<=3904 and r['completion_tokens']<=192,'token cap')
        for key,rawkey in [('input_tokens','prompt_tokens'),('output_tokens','completion_tokens')]:
            require(r[rawkey]==r['response']['usage'][rawkey]==seals[ticket]['response'][rawkey],'usage differs');usage[key]+=r[rawkey]
    for event in events:
        if event['kind']=='plan_admitted':
            owner=role if not parent or event['time']<=cut else owned_prefix if event['request_id'] in raw_by_id else role
            ticket=owner+':'+event['request_id']
            response=seals[ticket]['response'];revision=(response.get('request_contract') or {}).get('revision','private_plan_v3')
            require(revision in ('private_plan_v3','private_plan_v4'),'unknown private plan revision')
            compiler=(frozen['schema'].compile_plan_v4_for_context if revision=='private_plan_v4' else frozen['schema'].compile_plan_for_context)
            decoded=compiler(response['raw'],dispatch[ticket]['context'],genome)
            require(decoded==event['plan'],'admitted plan differs from independent frozen-context compilation')
    for kind in ('owned','inherited'):
        for ticket,reference in evidence[kind].items():
            expected={'dispatch_sha256':digest(dispatch[ticket]),'completion_sha256':digest(seals[ticket])}
            if 'owner_collection_sha256' in reference:
                receipt=collections.get((ticket,dispatch[ticket]['owner']))
                expected['owner_collection_sha256']=digest(receipt) if receipt is not None else None
            require(reference==expected,'journal evidence hashes')
    for key in usage:require(usage[key]==settlement['costs'][key],'physical usage settlement')
    inherited_details=[]
    if parent:
        pending={a['pending']['reference']['ticket']:a for a in state['agents'].values() if a['pending'] is not None}
        require(set(pending)==inherited,'inherited set differs from exact snapshot')
        require(not {dispatch[t]['request_id'] for t in inherited}&set(raw_by_id),'inherited request reissued')
        require(m['decision_requests']==state['engine']['requests']+len(owned),'branch decision counter')
        require(m['inherited_decision_requests']==state['engine']['requests'],'inherited counter provenance')
        later=logs[doc['log_offsets']['requests_log']:];later_by_id={r['request_id']:r for r in later}
        require(len(later)==len(later_by_id)==len(inherited)+len(owned),'completion debit once per branch')
        for ticket,agent in pending.items():
            d,s=dispatch[ticket],seals[ticket];reference=agent['pending']['reference']
            require(reference['dispatch_sha256']==digest(d) and d['context']==agent['state']['pending_context'],'inherited submitted private context')
            row=later_by_id[d['request_id']];require(row['raw']==s['response']['raw'],'inherited output changed')
            if row.get('ready_time') is not None:
                expected_ready=max(cut+.1,math.ceil((s['available_sim_time']-1e-9)*10)/10)
                near(row['ready_time'],expected_ready,'inherited original availability tick')
            else:require(not agent['state']['alive'] or s['available_sim_time']>horizon,'active available inherited response not collected')
            for key in ('prompt_tokens','completion_tokens'):require(row[key]==s['response'][key],'inherited usage debit')
            inherited_details.append({'ticket':ticket,'available_sim_time':s['available_sim_time'],'branch_ready_time':row.get('ready_time'),'terminal_only':bool(row.get('terminal_or_inactive_agent'))})
        for metric,key in [('prompt_tokens','input_tokens'),('completion_tokens','output_tokens')]:
            expected=state['engine'][metric]+usage[key]+sum(seals[t]['response'][metric] for t in inherited)
            require(m[metric]==expected,'counterfactual usage includes pending exactly once')
    else:
        require(not inherited and m['decision_requests']==len(raw),'ordinary dispatch ownership')
        require(m['prompt_tokens']==usage['input_tokens'] and m['completion_tokens']==usage['output_tokens'],'ordinary usage')
    meter=telemetry(directory,settlement['telemetry']);near(meter['gpu_seconds'],settlement['costs']['gpu_seconds'],'allocation cost')
    require(all(meter['start']<=r['start_wall']<=r['end_wall']<=meter['end'] for r in raw),'request outside stage telemetry')
    result={'directory':str(directory),'horizon':horizon,'continuation_start':cut,'physical_requests':len(raw),**usage,
        'completion':numerator/denominator,'valid_tasks':len(complete),'task_weight':denominator,'task_bank_sha256':digest(tasks),
        'activity':act,'telemetry':meter,'service_reconstruction':service,'inherited_pending':inherited_details,
        'physical_owned_tickets':len(owned),'completed_task_ids':sorted(complete),'reported_cpu_seconds':settlement['costs']['cpu_seconds']}
    if parent:
        bp=metrics['probe_metrics'];spec=bp['probe_task_ids'];probe_tasks=[t for t in tasks if t['id'] in spec]
        weight=sum(t['weight'] for t in probe_tasks);score=sum(t['weight'] for t in probe_tasks if t['id'] in complete)/weight
        require(bp['probe_weight']==weight and bp['completed_probe_ids']==[t['id'] for t in probe_tasks if t['id'] in complete],'probe fixed denominator')
        near(bp['completion'],score,'probe score');result['probe_completion']=score;result['probe_weight']=weight
        require(bp['ordinary_tasks_preserved']==[t.id for t in state['world'].tasks],'ordinary tasks removed from fork')
        for key,value in bp['inherited_counters'].items():near(value,state['engine'][key],'inherited meter '+key)
        for key,value in [('requests',m['decision_requests']),('prompt_tokens',m['prompt_tokens']),('completion_tokens',m['completion_tokens']),('inference_energy',m['inference_energy_normalized']),('charged_integral',act['charged_credit_seconds']),('live_seconds',act['live_agent_seconds']),('role_changes',act['role_changes'])]:
            near(bp['counter_deltas'][key],value-bp['inherited_counters'][key],'counter delta '+key)
    return result

def audit(root):
    manifest=read(root/'manifest.json');require(not manifest['fixture'],'actual model integration required')
    final=read(root/'result.json');require(final['status']=='completed_real_mutation_four_episode_four_fork_integration','panel not terminal complete')
    require(digest(manifest['source'])==manifest['source_digest']==final['source_digest'],'source digest')
    for name,expected in manifest['source'].items():
        path=root/'source'/name.removeprefix('src/') if name.startswith('src/') else root/Path(name).name if name.startswith('scripts/') else ROOT/name
        require(sha(path)==expected,'frozen/declared source differs '+name)
    frozen=load_frozen(root/'source/gprme');config=manifest['configuration'];genome=read(root/'genome.json');gh=digest(genome)
    require(gh==final['genome_sha256'] and digest(config)==final['configuration_sha256'],'genome/configuration binding')
    require(sha(root/'installation.json')==manifest['installation']['installation_sha256'],'installation binding')
    require(config==read(ROOT/'configs/integration_development.json'),'prospective configuration differs')
    candidate=next((root/'evaluation').glob('candidate-*'));ev=read(candidate/'evaluation.json');decl=read(candidate/'candidate.json')
    require(decl['genome']==genome and decl['configuration']==config,'candidate declaration')
    for name,value in ev['artifacts'].items():require(sha(candidate/name)==value['sha256'] and (candidate/name).stat().st_size==value['bytes'],'candidate artifact checksum '+name)
    proposal=read(root/'proposal.json');mut=rows(root/'mutation_journal/terminal.jsonl');require(len(mut)==1 and mut[0]['server_request'],'exactly one physical mutation')
    parent=json.loads(mut[0]['request']['messages'][1]['content'])['parent'];child=json.loads(mut[0]['raw_completion'])
    require(child==genome and digest(parent)==mut[0]['parent_hash'],'mutation parent/output binding')
    require(hashlib.sha256(mut[0]['request_body'].encode()).hexdigest()==mut[0]['request_body_sha256'],'mutation body hash')
    life=rows(root/'mutation_journal/lifecycle.jsonl');dispatches=[r for r in life if r['event']=='dispatch_intent'];terminal=[r for r in life if r['event']=='terminal']
    require(len(dispatches)==len(terminal)==1 and dispatches[0]['attempt_id']==mut[0]['attempt_id'],'mutation WAL attempt')
    require(terminal[0]['record']==mut[0] and terminal[0]['record_sha256']==digest(mut[0]),'mutation durable terminal value')
    require(dispatches[0]['request_body']==mut[0]['request_body'] and dispatches[0]['request_body_sha256']==mut[0]['request_body_sha256'],'mutation durable dispatch body')
    for key,rawkey in [('input_tokens','prompt_tokens'),('output_tokens','completion_tokens')]:
        require(final['mutation_costs'][key]==mut[0][rawkey]==mut[0]['response']['usage'][rawkey],'mutation usage settlement')
    mutation_summary=read(root/'mutation_telemetry_summary.json')
    # Mutation meter uses its dedicated raw filename.
    vals=rows(root/'mutation_telemetry.jsonl');energy=(vals[-1]['total_energy_mj']-vals[0]['total_energy_mj'])/1000
    near(energy,mutation_summary['gpu_energy_joules'],'mutation energy');near(mutation_summary['wall_end']-mutation_summary['wall_start'],final['mutation_costs']['gpu_seconds'],'mutation allocation')
    require(mutation_summary['wall_start']<=mut[0]['start_wall']<=mut[0]['end_wall']<=mutation_summary['wall_end'],'mutation telemetry covers request')
    all_stages=[];ordinary=[];probes=[]
    for role in ('healthy','partition','fault','mixed'):
        scenario=config['worlds'][config['panel'][role]];world=frozen['world'].development_world(scenario['seed'],8,scenario['regime']);tasks=[vars(t) for t in world.tasks]
        stage=audit_stage(candidate/role,world,tasks,genome,frozen,role=role);stage['role']=role;ordinary.append(stage);all_stages.append(stage)
        if role not in ('partition','mixed'):continue
        path=candidate/role/'snapshot.json';snapshot=frozen['snapshot'].EngineSnapshot(path.read_bytes());doc=snapshot.validate();state=frozen['snapshot'].decode(doc['state'])
        require(doc['genome_sha256']==gh and doc['backend_contract']['backend']['genome_sha256']==gh,'snapshot genome')
        require(doc['backend_contract']['backend']['revision']=='private_plan_v3','frozen contract revision')
        require(state['engine']['now']==(60 if role=='partition' else 120),'registered snapshot selector')
        require([vars(t) for t in state['world'].tasks]==tasks,'snapshot ordinary task bank')
        for i,entry in enumerate(config['probes'][role]):
            directory=candidate/role/f'probe-{i}';bm=read(directory/'metrics.json')['probe_metrics'];cut={'start':60 if role=='partition' else 120,'end':(60 if role=='partition' else 120)+30.,'x':entry['cut_x'],'rule':'transmission_only; preserve pre-cut in-flight fate'}
            spec={'id':entry['id'],'snapshot_time':60 if role=='partition' else 120,'horizon':30.,'tasks':entry['tasks'],'cut':cut}
            require(bm['parent_snapshot_sha256']==snapshot.sha256 and bm['specification_sha256']==digest(spec) and bm['task_bank_sha256']==digest(entry['tasks']) and bm['cut_sha256']==digest(cut),'probe bank/cut/parent binding')
            interventions=[e for e in rows(directory/'events.jsonl') if e['kind']=='probe_intervention'];require(len(interventions)==1 and interventions[0]['parent_snapshot_sha256']==snapshot.sha256 and interventions[0]['cut']==cut,'actual fork intervention')
            branch=audit_stage(directory,world,tasks+entry['tasks'],genome,frozen,parent=(doc,state),role=role);branch.update(role=role,cut_id=i,parent_snapshot_sha256=snapshot.sha256)
            all_stages.append(branch);probes.append(branch)
    require(len(ordinary)==len(probes)==4,'four ordinary/four probe requirement')
    values=sorted(s['probe_completion'] for s in probes);quality=sum(s['completion'] for s in ordinary)/4;recovery=values[0]+.3*(values[1]-values[0])
    rho=sum(s['activity']['charged_credit_seconds']/(16*180) for s in ordinary)/4;switch=10*sum(s['activity']['role_changes'] for s in ordinary)/sum(s['activity']['live_agent_seconds'] for s in ordinary)
    descriptors={'quality':quality,'rho':rho,'recovery':recovery,'switch':switch,'gpu_seconds':sum(s['telemetry']['gpu_seconds'] for s in all_stages)}
    for key,value in descriptors.items():near(value,final['descriptors'][key],'descriptor '+key);near(value,ev['descriptors'][key],'evaluation descriptor '+key)
    windows=[('mutation',mutation_summary['wall_start'],mutation_summary['wall_end'])]+[(str(s['directory']),s['telemetry']['start'],s['telemetry']['end']) for s in all_stages]
    windows.sort(key=lambda row:row[1]);require(all(a[2]<=b[1] for a,b in zip(windows,windows[1:])),'GPU allocation windows overlap')
    total={'requests':sum(s['physical_requests'] for s in all_stages),'input_tokens':sum(s['input_tokens'] for s in all_stages),'output_tokens':sum(s['output_tokens'] for s in all_stages),'gpu_seconds':descriptors['gpu_seconds']}
    for key,value in total.items():near(value,final['evaluations'][0]['costs'][key],'total cost '+key)
    require(sha(candidate/'evaluation.json')==final['evaluations'][0]['evaluation_sha256'],'evaluation result hash')
    job=next((root/'evaluation/jobs').iterdir());j=read(job/'result.json');complete=read(job/'complete.json')
    require(j['metrics']==ev,'JobStore result differs from actual evidence')
    require(complete['result_sha256']==sha(job/'result.json') and complete['job_key']==j['job_key']==job.name==digest(read(job/'spec.json')),'JobStore completion seal')
    require(j['attempt']==decl['attempt'] and j['outcome']=='completed' and j['policy_failure'] is None,'JobStore attempt ownership')
    for key,value in total.items():near(j['costs'][key],value,'JobStore cost '+key)
    require(all(stage['telemetry']['gpu_uuid']==mutation_summary['gpu_uuid']==manifest['installation']['installation']['gpu_uuid'] for stage in all_stages),'cross-stage GPU identity')
    return {'schema':1,'status':'completed_independent_real_panel_audit','confirmatory':False,'raw_directory':str(root),
        'analysis_sha256':sha(Path(__file__)),'manifest_sha256':sha(root/'manifest.json'),'result_sha256':sha(root/'result.json'),
        'source_commit':manifest['source_commit'],'source_digest':manifest['source_digest'],'genome_sha256':gh,
        'mutation':{'actual_model_requests':1,'identity_output':child==parent,'changed_fields':[k for k in parent if parent[k]!=child[k]],'input_tokens':mut[0]['prompt_tokens'],'output_tokens':mut[0]['completion_tokens'],'gpu_seconds':final['mutation_costs']['gpu_seconds'],'gpu_energy_joules':energy,'request_body_sha256':mut[0]['request_body_sha256']},
        'ordinary':ordinary,'probes':probes,'recomputed_descriptors':descriptors,'physical_rollout_costs':total,
        'total_model_requests_including_mutation':total['requests']+1,'total_allocated_gpu_seconds':total['gpu_seconds']+final['mutation_costs']['gpu_seconds'],
        'total_gpu_energy_joules':energy+sum(s['telemetry']['gpu_energy_joules'] for s in all_stages),'telemetry_windows_nonoverlapping':True,
        'limitations':['One charged real mutation was the identical parent; this is adapter integration, not demonstrated useful mutation or search.','No Search.run/archive update or empirical descriptor edges are established by this direct mutation-plus-evaluator driver.','Independent gateway scoring reconstructs exact evidence queue joins and recorded delivery events; it does not independently rerun continuous contact physics or packet loss.','The constant8-credit occupancy of this candidate is independently verified from every ledger state; nonconstant occupancy deliberately fails this auditor until event-time support is extended.','CPU process-time counters are retained reported measurements; they cannot be independently reconstructed from token/telemetry streams.','All scores remain zero, and no efficacy or confirmatory claim follows.']}

def main():
    p=argparse.ArgumentParser();p.add_argument('--panel',type=Path,required=True);p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    result=audit(args.panel.resolve())
    with args.out.open('x') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({k:result[k] for k in ('status','mutation','recomputed_descriptors','physical_rollout_costs','total_model_requests_including_mutation','total_allocated_gpu_seconds')},indent=2))
if __name__=='__main__':main()
