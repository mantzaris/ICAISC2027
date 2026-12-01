#!/usr/bin/env python3
"""Closed-only independent descriptor evidence audit. Never calls a model/engine.

The first read is the whole-pilot completion marker. No per-candidate outcome is
read until all declared observations are sealed. Existing sensor/network helpers
are reused; activity, transport, jobs, costs and quantiles are reconstructed here.
"""
import argparse
import collections
from collections import Counter
import importlib
import importlib.util
import json
import math
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
from audit_panel_integration import (canonical,digest,sha,read,rows,require,near,
    chain,telemetry,recompute_service)

INDICES=[0,2,3,4,7,8,9,10,11,12,13,14,15,17,18,20,21,22,23]
ROLES=('healthy','partition','fault','mixed')


def ref(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def checked(value):
    require(set(value)=={'path','sha256'},'exact checksum reference required')
    require(sha(Path(value['path']))==value['sha256'],'artifact checksum differs '+value['path'])
    return read(Path(value['path']))

def closed_result(directory):
    path=directory/'pilot/result.json'
    require(path.is_file(),'pilot not fully closed; no stage outcomes read')
    result=read(path)
    require(result.get('status')=='completed_actual_descriptor_pilot','pilot not terminal completed')
    require(result.get('evidence_class')=='actual_model_evaluations','synthetic pilot cannot pass')
    require([r['proposal_index'] for r in result['observations']]==INDICES,'all19 original observations required before stage inspection')
    require(result['declared_evaluations']==19 and not result['costs']['unknown'],'incomplete or unknown physical work')
    return result

def frozen_modules(directory):
    inventory={p.name:sha(p) for p in sorted(directory.glob('*.py'))}
    name='_descriptor_audit_frozen_'+digest({'inventory':inventory,'directory':str(directory.resolve())})
    spec=importlib.util.spec_from_file_location(name,directory/'__init__.py',submodule_search_locations=[str(directory)])
    package=importlib.util.module_from_spec(spec);sys.modules[name]=package;spec.loader.exec_module(package)
    # Snapshot decoding must register trusted mechanism types from this same
    # captured package, without importing a type named by untrusted data.
    return {part:importlib.import_module(name+'.'+part)
            for part in ('world','snapshot','schema','prompting','mechanisms')}


def recompute_service(events,network,world,tasks,genome):
    """Join same-key queues FIFO, as frozen Network.send records call order."""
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
            require(bool(matches),'missing physical evidence queue join '+str(key))
            message=matches.pop(0)['message'];require(message not in sent,'duplicate evidence message');sent[message]=ids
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

def activity(events,ledger_path,horizon,*,parent=None,event_offset=0):
    """Reconstruct end-of-tick charged occupancy and actually live agents."""
    records=chain(ledger_path);require(records,'empty conserved ledger')
    if parent is None:
        initial=[e for e in events if e['kind']=='initialize']
        require(len(initial)==1 and initial[0]['time']==0,'exact initial event required')
        count=initial[0]['agents'];require(count==8 and initial[0]['credits']==16,'reference population changed')
        marker=next((i for i,p in enumerate(records) if p['action']=='acknowledge:initial:a7'),None)
        require(marker is not None,'initial acknowledged ledger absent')
        baseline=records[marker]['data'];changes=records[marker+1:]
        alive={'a'+str(i):'h'+str(i) for i in range(count)}
        charged_integral=live_integral=0.;role_changes=0;start=0.
    else:
        require(records[0]['action']=='branch_restore' and records[0]['data']==parent['ledger']['data'],'branch ledger baseline differs')
        baseline=records[0]['data'];changes=records[1:];start=parent['engine']['now']
        alive={aid:a['state']['host'] for aid,a in parent['agents'].items() if a['state']['alive']}
        charged_integral=parent['engine']['charged_integral'];live_integral=parent['engine']['live_seconds']
        role_changes=parent['engine']['role_changes']
    supply=records[0]['credits'];require(supply==16,'credit supply changed')
    charged=lambda data:sum(c['state']!='F' for c in data['credits'])
    initial_charged=charged(baseline);charge=initial_charged
    charged_integral+=charge*(horizon-start);live_integral+=len(alive)*(horizon-start)
    operations={op:v['agent'] for op,v in baseline['operations'].items()};agent_ops={v:k for k,v in operations.items()}
    expected=[];event_charged=[]
    for e in events[event_offset:]:
        if e['time']<=start:continue
        require(start<e['time']<=horizon,'activity outside registered interval')
        tick=round(e['time']/.1);near(e['time'],tick*.1,'activity event tick')
        remaining=horizon-e['time']+.1
        if e['kind']=='child_reserved':
            require(e['operation'] not in operations and e['agent'] not in agent_ops,'duplicate successful reservation')
            operations[e['operation']]=e['agent'];agent_ops[e['agent']]=e['operation']
            expected.append(('reserve:'+e['operation'],1));charge+=1;charged_integral+=remaining
        elif e['kind']=='child_started':
            require(e['agent'] not in alive and operations.get(e['operation'])==e['agent'],'unreserved or duplicate child')
            alive[e['agent']]=e['host'];live_integral+=remaining
        elif e['kind']=='agent_retired':
            require(e['agent'] in alive,'retiring nonlive actor')
            del alive[e['agent']];live_integral-=remaining;charged_integral-=remaining;charge-=1
            expected.append(('terminate:'+agent_ops[e['agent']],-1))
        elif e['kind']=='host_failed':
            dead=[a for a,h in alive.items() if h==e['host']]
            for aid in dead:del alive[aid]
            live_integral-=len(dead)*remaining
        elif e['kind']=='role_changed':role_changes+=1
        event_charged.append((e['time'],charge))
    actual=[];previous=baseline
    for p in changes:
        require(p['credits']==supply and len(p['data']['credits'])==supply,'credit conservation')
        states=[c['state'] for c in p['data']['credits']]
        require(set(states)<={'F','P','A','Q'},'unknown ledger state')
        by_host=Counter(c['host'] for c in p['data']['credits'] if c['state']!='F')
        require(all(v<=p['host_capacity'] for v in by_host.values()),'host capacity exceeded')
        delta=charged(p['data'])-charged(previous)
        if delta:actual.append((p['action'],delta))
        else:require(not p['action'].startswith(('reserve:','terminate:')),'unaccounted idempotent admission/release')
        previous=p['data']
    require(actual==expected,'ledger occupancy changes lack matching timed events')
    require(charged(previous)==charge,'terminal charge differs')
    return {'charged_credit_seconds':charged_integral,'credit_supply':supply,
        'live_agent_seconds':live_integral,'role_changes':role_changes,
        'charged_at_start':initial_charged,'charged_at_end':charge,'alive_at_end':len(alive),
        'timed_occupancy_changes':len(expected)}


def journal(directory):
    dispatch={};seals={};collections={}
    for payload in chain(directory/'inference_journal.jsonl'):
        row=payload['value'];ticket=row['ticket'];kind=row['event']
        if kind=='dispatch':
            require(ticket not in dispatch and ticket==row['owner']+':'+row['request_id'],'unique dispatch owner')
            require(row['generative'] is True and row.get('timing') is None,'measured wall timing only')
            require(digest(row['context'])==row['context_sha256'],'private context hash')
            dispatch[ticket]=row
        elif kind=='completion':
            require(ticket in dispatch and ticket not in seals,'unique completion after dispatch')
            seals[ticket]=row
        elif kind=='collection':
            key=(ticket,row['observer']);require(ticket in seals and key not in collections,'unique observed collection')
            near(row['dt'],.1,'collector timestep');near(row['time'],row['tick']*.1,'collector tick')
            near(row['causal_available_sim_time'],seals[ticket]['available_sim_time'],'collection causal clock')
            if row['phase']=='ordinary_controller_collection':
                require(row['actor_alive'] and row['time']+1e-8>=seals[ticket]['available_sim_time'],'causally unavailable/inactive collection')
                eligible=row['time']
            else:
                require(row['phase']=='terminal_drain','unknown collection phase')
                eligible=max(seals[ticket]['available_sim_time'],round(row['time']+.1,8))
            near(row['observational_replay_available_sim_time'],eligible,'observer availability receipt')
            collections[key]=row
        else:raise AssertionError('unknown journal event')
    require(set(dispatch)==set(seals),'unsealed physical work')
    for ticket,d in dispatch.items():
        s=seals[ticket];require((ticket,d['owner']) in collections,'owner never settled')
        if s['error']:
            require(s['response'] is None and s['error']['category'] in ('LocalPromptLimit','InvalidPlan'),
                    'nonpolicy inference failure cannot seal a completed pilot')
            finished=s['physical_completed_monotonic']
        else:
            require(s['response'] is not None,'missing response');finished=s['response']['completed_monotonic']
            near(finished,s['physical_completed_monotonic'],'physical completion stamp')
        near(s['available_sim_time'],max(d['minimum_ready_sim_time'],finished-d['wall_origin']),
             'physical completion offset availability')
    return dispatch,seals,collections


def model_records(directory,owner,dispatch,seals,genome,scenario,transport,frozen,tokenizer):
    raw=rows(directory/'model_raw.jsonl');life=rows(directory/'model_lifecycle.jsonl')
    by_id={r['request_id']:r for r in raw};require(len(raw)==len(by_id),'duplicate raw result')
    submitted={};intents={}
    for event in life:
        target=submitted if event['event']=='submitted' else intents if event['event']=='dispatch_intent' else None
        require(target is not None and event['request_id'] not in target,'unknown/duplicate transport WAL event')
        target[event['request_id']]=event
    owned={t:d for t,d in dispatch.items() if d['owner']==owner}
    require(set(submitted)==set(by_id)=={d['request_id'] for d in owned.values()},'submission/raw/owned set differs')
    require(set(intents)=={r['request_id'] for r in raw if r['server_request']},'physical intent set differs')
    usage={'requests':0,'input_tokens':0,'output_tokens':0};invalid=Counter();active_intervals=[]
    for rid,r in by_id.items():
        ticket=owner+':'+rid;d=dispatch[ticket];seal=seals[ticket];sub=submitted[rid]
        require(r['context']==d['context']==sub['context'],'private context changed')
        for key in ('model','model_revision','tokenizer_revision'):require(sub[key]==transport[key],'model/tokenizer WAL identity')
        near(sub['monotonic'],r['start_wall'],'submission clock')
        require(all(type(r[k]) in (int,float) and math.isfinite(r[k]) for k in ('start_wall','dispatch_wall','end_wall')),'nonfinite raw allocation interval')
        require(r['start_wall']<=r['dispatch_wall']<=r['end_wall'],'transport start/dispatch/end ordering')
        if r['dispatch_wall']<r['end_wall']:active_intervals.extend([(r['dispatch_wall'],1),(r['end_wall'],-1)])
        messages=frozen['prompting'].runtime_messages(genome,r['context'])
        count=len(tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False))
        require(r['local_prompt_tokens']==count,'pinned tokenizer prompt count')
        if not r['server_request']:
            require(r['status']=='request_failed' and r['failure_type']=='LocalPromptLimit' and count>3904,'unexplained local policy rejection')
            require(seal['error']['category']=='LocalPromptLimit' and not any(k in r for k in ('request','request_body','response')),'local rejection dispatched or unsealed')
            invalid['local_prompt_limit']+=1;continue
        require(r['status']=='completed' and seal['error'] is None,'unsettled/failed physical request')
        require(math.isfinite(intents[rid]['monotonic']) and r['dispatch_wall']<=intents[rid]['monotonic']<=r['end_wall'],'durable dispatch ordering')
        require(sha_bytes(r['request_body'])==r['request_body_sha256'],'exact body hash')
        expected={'model':transport['model'],'messages':messages,'max_tokens':192,'temperature':.7,'top_p':.8,'top_k':20,
            'seed':scenario['generation_seed']+int(rid.rsplit('-',1)[-1]),'chat_template_kwargs':{'enable_thinking':False},
            'response_format':{'type':'json_schema','json_schema':{'name':'local_plan','schema':frozen['schema'].private_plan_v4_schema(r['context'],genome)}}}
        exact=json.dumps(expected,separators=(',',':'),allow_nan=False)
        require(r['request_body']==exact and r['request']==expected,'exact production prompt/schema/body differs')
        require(intents[rid]['request_body']==exact and intents[rid]['request']==expected and intents[rid]['endpoint']==transport['endpoint'],'durable HTTP intent differs')
        response=r['response'];choice=response['choices'][0];usage['requests']+=1
        require(choice['message']['content']==seal['response']['raw'],'immutable response differs')
        for key,source in (('input_tokens','prompt_tokens'),('output_tokens','completion_tokens')):
            value=r[source];require(type(value) is int and value>=0 and value==response['usage'][source]==seal['response'][source],'response usage differs')
            usage[key]+=value
        require(count<=3904 and r['completion_tokens']<=192,'runtime output/prompt budget')
        require(r['truncated']==(choice['finish_reason']!='stop') and seal['response']['finish_reason']==choice['finish_reason'],'finish classification')
        contract={'revision':'private_plan_v4','context':r['context'],'context_sha256':digest(r['context']),
            'genome_sha256':digest(genome),'min_validity':30,'max_validity':90,
            'duration_choices':dict(frozen['schema'].VALIDITY_SECONDS)}
        require(r['request_contract']==seal['response']['request_contract']==contract,'private admission contract')
        try:frozen['schema'].compile_private_plan_v4(choice['message']['content'],r['context']);malformed=False
        except frozen['schema'].InvalidPlan:malformed=True
        try:frozen['schema'].compile_plan_v4_for_context(choice['message']['content'],r['context'],genome);error=None
        except frozen['schema'].InvalidPlan as caught:error=str(caught)
        require(r['malformed']==malformed and r['contract_error']==error and r['contract_valid']==(error is None),'independent parser classification')
        if malformed:invalid['malformed']+=1
        if error:invalid['contract_rejected']+=1
        if r['truncated']:invalid['truncated']+=1
        near(r['queue_inclusive_seconds'],r['end_wall']-r['start_wall'],'request allocation')
        near(seal['response']['latency_seconds'],r['queue_inclusive_seconds'],'response latency seal')
    concurrency_peak(active_intervals)
    return raw,by_id,usage,dict(invalid)


def concurrency_peak(interval_events):
    active=peak=0
    for _,delta in sorted(interval_events):
        active+=delta;require(0<=active<=2,'active transport concurrency exceeds2');peak=max(peak,active)
    require(active==0,'unclosed worker interval')
    return peak

def sha_bytes(value):
    import hashlib
    return hashlib.sha256(value.encode()).hexdigest()



def audit_telemetry(directory,summary):
    values=rows(directory/'telemetry.jsonl');require(values,'empty telemetry')
    require(all(v['gpu_uuid']==summary['gpu_uuid'] for v in values),'telemetry GPU identity')
    times=[v['wall_seconds'] for v in values]
    require(all(math.isfinite(t) for t in times) and times==sorted(set(times)),'telemetry time order')
    require(summary['wall_start']<=times[0]<=times[-1]<=summary['wall_end'],'telemetry boundaries')
    near(summary['allocated_gpu_seconds'],summary['wall_end']-summary['wall_start'],'telemetry allocation')
    require(summary['samples']==len(values),'telemetry sample count')
    for row in values:
        for key in ('memory_used_bytes','memory_total_bytes','power_mw','total_energy_mj'):
            v=row.get(key);require(v is None or (type(v) in (int,float) and math.isfinite(v) and v>=0),'invalid sampled '+key)
    memory=[v['memory_used_bytes'] for v in values if v.get('memory_used_bytes') is not None]
    capacity=[v['memory_total_bytes'] for v in values if v.get('memory_total_bytes') is not None]
    require(summary['peak_vram_bytes']==(max(memory) if memory else None) and summary['memory_samples']==len(memory),'sampled peak memory differs')
    require(summary['memory_total_bytes']==(max(capacity) if capacity else None),'sampled memory capacity differs')
    counter=[(v['wall_seconds'],v['total_energy_mj']) for v in values if v.get('total_energy_mj') is not None]
    reset=any(b[1]<a[1] for a,b in zip(counter,counter[1:]))
    require(summary['counter_samples']==len(counter) and summary['counter_reset_detected']==reset,'counter support/reset differs')
    counter_energy=(counter[-1][1]-counter[0][1])/1000 if len(counter)>=2 and not reset else None
    counter_span=[counter[0][0],counter[-1][0]] if counter_energy is not None else None
    require(summary['counter_wall_interval']==counter_span,'counter observed interval differs')
    if counter_energy is None:require(summary['counter_energy_joules'] is None,'unavailable counter fabricated')
    else:near(summary['counter_energy_joules'],counter_energy,'counter energy delta')
    power=[];power_energy=0.;covered=0.
    for a,b in zip(values,values[1:]):
        if a.get('power_mw') is not None and b.get('power_mw') is not None:
            span=b['wall_seconds']-a['wall_seconds'];power_energy+=(a['power_mw']+b['power_mw'])/2000*span;covered+=span
            power.append([a['wall_seconds'],b['wall_seconds']])
    complete=len(times)>=2 and len(power)==len(times)-1
    require(summary['power_estimate_intervals']==power and summary['power_estimate_complete_sample_span']==complete,'power coverage differs')
    if power:
        near(summary['power_estimate_joules_observed_intervals'],power_energy,'observed power integral')
        near(summary['power_estimate_covered_seconds'],covered,'observed power coverage')
    else:require(summary['power_estimate_joules_observed_intervals'] is None and summary['power_estimate_covered_seconds'] is None,'unavailable power fabricated')
    if counter_energy is not None:energy,method,span=counter_energy,'nvml_counter_delta',counter_span
    elif complete:energy,method,span=power_energy,'trapezoidal_power_estimate',[times[0],times[-1]]
    else:energy,method,span=None,'unavailable',None
    require(summary['energy_method']==method and summary['energy_wall_interval']==span,'energy provenance differs')
    if energy is None:require(summary['gpu_energy_joules'] is None,'unavailable energy fabricated')
    else:near(summary['gpu_energy_joules'],energy,'reported energy differs')
    return {'start':summary['wall_start'],'end':summary['wall_end'],'gpu_seconds':summary['allocated_gpu_seconds'],
        'gpu_energy_joules':energy,'energy_method':method,'energy_wall_interval':span,
        'gpu_uuid':summary['gpu_uuid'],'samples':len(values),'peak_vram_bytes':summary['peak_vram_bytes']}

def stage(directory,world,tasks,genome,frozen,scenario,transport,tokenizer,*,role,parent=None):
    recorded=read(directory/'metrics.json');m=recorded['ordinary_metrics'];settlement=read(directory/'settlement.json')
    require(m['status'] in ('completed','policy_failed') and m['evidence_class']=='live_development','not a terminal live policy outcome')
    require(not settlement['error'] and not settlement['cleanup_errors'] and not settlement['unknown_usage_request_ids'],'unsettled/error stage')
    require(m['unfinished_requests']==0 and m['structural_violations']==0,'unfinished or correctness failure')
    require(not m['execution_errors'] and not m['infrastructure_errors'],'nonpolicy errors')
    require((m['status']=='policy_failed')==bool(m['policy_errors']),'policy outcome classification')
    events=rows(directory/'events.jsonl');network=rows(directory/'network_events.jsonl');logs=rows(directory/'requests_log.jsonl')
    trajectory=rows(directory/'trajectory.jsonl')
    offset=log_offset=0
    if parent:
        doc,state=parent;cut=state['engine']['now'];horizon=cut+30;offset=doc['log_offsets']['events'];log_offset=doc['log_offsets']['requests_log']
        for field,filename in (('events','events.jsonl'),('requests_log','requests_log.jsonl'),('trajectory','trajectory.jsonl'),('network_events','network_events.jsonl')):
            expected=state['network']['events'] if field=='network_events' else state['engine'][field]
            require(rows(directory/filename)[:doc['log_offsets'][field]]==expected,'restored prefix differs '+field)
        ledger_head=chain(directory/'ledger.jsonl')[0]
        require(ledger_head['ancestry']['parent_snapshot_sha256']==digest(doc) and ledger_head['ancestry']['parent_journal_sequence']==state['ledger']['journal_sequence'],'branch ledger ancestry')
        owner=role+':'+directory.name;journal_directory=directory.parent
    else:
        cut=0.;horizon=180.;state=None;owner=role;journal_directory=directory
    require(m['physics_steps']==round(horizon/.1),'incomplete physics horizon')
    complete,service=recompute_service(events,network,world,tasks,genome)
    numerator=sum(t['weight'] for t in tasks if t['id'] in complete);denominator=sum(t['weight'] for t in tasks)
    require(m['weighted_numerator']==numerator and m['weighted_denominator']==denominator and m['valid_tasks']==len(complete),'fixed task score arithmetic')
    near(m['completion'],numerator/denominator,'fixed denominator completion')
    act=activity(events,directory/'ledger.jsonl',horizon,parent=state,event_offset=offset)
    near(m['charged_fraction'],act['charged_credit_seconds']/(16*horizon),'charged occupancy descriptor')
    near(m['role_switch_descriptor'],10*act['role_changes']/act['live_agent_seconds'] if act['live_agent_seconds'] else 0,'role-switch descriptor')
    require(trajectory and trajectory[-1]['time']==horizon,'full retained trajectory')
    require(sum(v for k,v in trajectory[-1]['credits'].items() if k!='F')==act['charged_at_end'],'terminal trajectory occupancy')
    dispatch,seals,collections=journal(journal_directory)
    evidence=settlement['pending_inference'];owned=set(evidence['owned']);inherited=set(evidence['inherited'])
    require(evidence['branch_id']==owner and evidence['inherited_clock']=='causal_availability','causal branch owner')
    require(owned=={t for t,d in dispatch.items() if d['owner']==owner},'owned dispatch set')
    raw,by_id,usage,invalid=model_records(directory,owner,dispatch,seals,genome,scenario,transport,frozen,tokenizer)
    require(len(owned)==len(raw),'missing local/physical attempt record')
    require(usage['requests']==settlement['costs']['requests']==m['model_requests'],'owned physical request count')
    for key in ('input_tokens','output_tokens'):require(usage[key]==settlement['costs'][key],'physical usage settlement')
    later=logs[log_offset:];later_ids={r['request_id']:r for r in later}
    require(len(later)==len(later_ids)==len(owned)+len(inherited),'response/failed debit must occur once per branch')
    for kind in ('owned','inherited'):
        for ticket,reference in evidence[kind].items():
            expected={'dispatch_sha256':digest(dispatch[ticket]),'completion_sha256':digest(seals[ticket])}
            owner_receipt=collections.get((ticket,dispatch[ticket]['owner']))
            expected['owner_collection_sha256']=digest(owner_receipt) if owner_receipt is not None else None
            require(reference==expected,'durable inference reference')
    inherited_details=[];new_sim_usage={'prompt_tokens':0,'completion_tokens':0}
    for ticket in owned|inherited:
        d,s=dispatch[ticket],seals[ticket];row=later_ids[d['request_id']]
        require((ticket,owner) in collections,'branch collection receipt missing')
        collection=collections[ticket,owner]
        if s['error']:
            require(row.get('failure',{}).get('classification')=='policy_failed','local policy error quietly dropped')
            require(row['failure']['type']==s['error']['type'],'policy failure differs from journal')
            continue
        require(row['raw']==s['response']['raw'],'metered response changed')
        for key in new_sim_usage:
            require(row[key]==s['response'][key],'response usage debit differs')
            new_sim_usage[key]+=row[key]
        if row.get('ready_time') is not None:
            near(row['ready_time'],collection['time'],'collection/log time')
        else:require(collection['phase']=='terminal_drain' and row.get('executed') is False,'terminal response executed')
    if parent:
        pending={a['pending']['reference']['ticket']:a for a in state['agents'].values() if a['pending'] is not None}
        require(set(pending)==inherited,'exact pending snapshot inheritance')
        require(not {dispatch[t]['request_id'] for t in inherited}&set(by_id),'inherited request physically resubmitted')
        require(m['decision_requests']==state['engine']['requests']+len(owned) and m['inherited_decision_requests']==state['engine']['requests'],'inherited/new admission counter')
        for ticket,a in pending.items():
            d,s=dispatch[ticket],seals[ticket]
            require(a['pending']['reference']['dispatch_sha256']==digest(d) and a['state']['pending_context']==d['context'],'inherited private submission context')
            collection=collections[ticket,owner]
            if collection['phase']=='ordinary_controller_collection':
                expected=max(cut+.1,math.ceil((s['available_sim_time']-1e-9)*10)/10)
                near(collection['time'],expected,'inherited causal availability first eligible tick')
            inherited_details.append({'ticket':ticket,'owner':d['owner'],'causal_available_sim_time':s['available_sim_time'],
                'branch_collection_time':collection['time'],'branch_collection_phase':collection['phase'],
                'physical_calls_in_branch':0,'policy_failure':s['error'] is not None})
        for key in new_sim_usage:require(m[key]==state['engine'][key]+new_sim_usage[key],'cumulative inherited usage')
    else:
        require(not inherited and m['decision_requests']==len(owned) and m['inherited_decision_requests']==0,'ordinary decision counters')
        for key in new_sim_usage:require(m[key]==new_sim_usage[key],'ordinary usage debit')
    # Every admitted plan is recompiled against exactly its submitted context.
    for e in events:
        if e['kind']!='plan_admitted':continue
        ticket=(role if not parent or e['time']<=cut else owner if e['request_id'] in by_id else role)+':'+e['request_id']
        response=seals[ticket]['response'];require(response is not None,'failed inference admitted')
        plan=frozen['schema'].compile_plan_v4_for_context(response['raw'],dispatch[ticket]['context'],genome)
        require(plan==e['plan'] and response['finish_reason']=='stop','independent admitted plan validation')
        require(plan['expires']>=e['time'],'expired plan admitted')
    meter=audit_telemetry(directory,settlement['telemetry'])
    require(meter['gpu_uuid']==transport['gpu_uuid'],'wrong metered GPU')
    near(meter['gpu_seconds'],settlement['costs']['gpu_seconds'],'physical allocation settlement')
    require(all(meter['start']<=r['start_wall']<=r['end_wall']<=meter['end'] for r in raw),'owned request outside allocation window')
    result={'directory':str(directory),'role':role,'continuation_start':cut,'horizon':horizon,
        'policy_status':m['status'],'completion':numerator/denominator,'valid_tasks':len(complete),'task_weight':denominator,
        'task_bank_sha256':digest(tasks),'completed_task_ids':sorted(complete),'activity':act,
        'physical_requests':usage['requests'],'input_tokens':usage['input_tokens'],'output_tokens':usage['output_tokens'],
        'owned_attempts':len(owned),'inherited_pending':inherited_details,'telemetry':meter,
        'service_reconstruction':service,'invalid_outputs':invalid,'reported_cpu_seconds':settlement['costs']['cpu_seconds'],
        'reported_wall_seconds':settlement['costs']['wall_seconds']}
    if parent:
        probe=recorded['probe_metrics'];probe_tasks=[t for t in tasks if t['id'] in probe['probe_task_ids']]
        weight=sum(t['weight'] for t in probe_tasks);score=sum(t['weight'] for t in probe_tasks if t['id'] in complete)/weight
        require(probe['probe_weight']==weight and probe['completed_probe_ids']==[t['id'] for t in probe_tasks if t['id'] in complete],'fixed probe denominator')
        require(probe['ordinary_tasks_preserved']==[t.id for t in state['world'].tasks],'ordinary tasks removed')
        near(probe['completion'],score,'recovery score');result.update(probe_completion=score,probe_weight=weight)
        for key,value in probe['inherited_counters'].items():near(value,state['engine'][key],'inherited counter '+key)
        for key,value in [('requests',m['decision_requests']),('prompt_tokens',m['prompt_tokens']),('completion_tokens',m['completion_tokens']),('inference_energy',m['inference_energy_normalized']),('charged_integral',act['charged_credit_seconds']),('live_seconds',act['live_agent_seconds']),('role_changes',act['role_changes'])]:
            near(probe['counter_deltas'][key],value-probe['inherited_counters'][key],'branch resource delta '+key)
    return result


def type7(values,q):
    values=sorted(values);position=(len(values)-1)*q;lo=math.floor(position);hi=math.ceil(position)
    return values[lo]+(position-lo)*(values[hi]-values[lo])

def reconstruct_edges(observations):
    edges={};collapsed=[]
    for axis in ('rho','recovery','switch'):
        values=[r['descriptors'][axis] for r in observations]
        require(all(math.isfinite(v) and 0<=v<=1 for v in values),'descriptor range')
        candidate=[type7(values,i/6) for i in range(1,6)]
        if len(set(candidate))!=5 or not min(values)<candidate[0] or not candidate[-1]<max(values):collapsed.append(axis)
        edges[axis]=candidate
    return {'status':'descriptor_edges_collapsed' if collapsed else 'measured_empirical_edges_frozen',
        'bins':6,'collapsed_axes':collapsed,'edges':None if collapsed else edges,
        'observed_marginal_quantiles':edges,'automatic_expansion_or_invented_edges':False}


def audit(directory,declaration_path,edge_path=None):
    directory=Path(directory).resolve()
    final=closed_result(directory)  # Deliberately before ANY stage/source reads.
    cfg=read(directory/'configuration.json');declaration=read(declaration_path)
    require(cfg==declaration==final['identity'],'captured configuration semantic identity')
    require(digest(cfg)==final['identity_sha256'] and Path(cfg['run_directory'])==directory,'run identity')
    require(read(directory/'pilot/physical_costs.json')==final['costs'],'final physical ledger differs from result')
    require(cfg['timing_mode']=='measured_wall_clock' and cfg['runtime_contract_revision']=='private_plan_v4','registered runtime/timing lane')
    require(cfg['eligible_proposal_indices']==INDICES and cfg['maximum_new_runtime_requests']==14592,'complete declared cohort/request ceiling')
    require(read(directory/'source_manifest.json')==cfg['source_sha256'],'captured source manifest')
    expected_modules={k.removeprefix('src/'):v for k,v in cfg['source_sha256'].items() if k.startswith('src/')}
    require({str(p.relative_to(directory/'source')):sha(p) for p in (directory/'source/gprme').glob('*.py')}==expected_modules,'entire frozen module inventory')
    require(sha(directory/'run_descriptor_search.py')==cfg['source_sha256']['scripts/run_descriptor_search.py'],'frozen launcher differs')
    docs={key:checked(cfg[key]) for key in ('protocol','readiness','resources','request_reserve','installation','local_model','serving_configuration','bank','common_bank','panel_configuration','mutation_audit')}
    require(docs['readiness']['source_sha256']==cfg['source_sha256'],'readiness source identity')
    protocol=docs['protocol'];panel=docs['panel_configuration'];transport=dict(cfg['execution_contract']['transport'],gpu_uuid=cfg['execution_contract']['gpu_uuid'])
    require(panel['execution_contract']==cfg['execution_contract'] and digest(panel)==cfg['panel_configuration_sha256'],'panel execution binding')
    require(protocol['eligible_proposal_indices']==INDICES and protocol['bins_per_axis']==6,'prospective sample/edge declaration')
    require(docs['mutation_audit']['diversity_gate_passed'] and docs['mutation_audit']['eligible_proposal_indices']==INDICES,'qualified candidate cohort')
    reserve=docs['request_reserve']['allocations'][0]
    require(reserve['id']=='descriptor_pilot_v1' and reserve['requests']==14592 and reserve['eligible_indices']==INDICES,'reserved request allocation')
    installation=read(directory/'installation_verification.json')
    require(installation['installation_sha256']==cfg['installation']['sha256']==cfg['execution_contract']['installation_sha256'],'live verified installation')
    require(installation['installation']['gpu_uuid']==transport['gpu_uuid'],'verified selected GPU')
    storage=[read(p) for p in (directory/'verification_receipts').glob('storage-*.json')]
    require(storage and any(r['admitted'] and r['free_bytes']>=r['required_free_bytes']==docs['resources']['batch_required_free_bytes'] and r['resources']==cfg['resources'] for r in storage),'fresh full-batch storage admission absent')
    frozen=frozen_modules(directory/'source/gprme')
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(docs['local_model']['local_path'],local_files_only=True,revision=transport['tokenizer_revision'])
    selected=checked({'path':str(Path(declaration_path).parent/'eligible_proposals.json'),'sha256':read(Path(declaration_path).parent/'preparation.json')['eligible_proposals']['sha256']})
    require([r['proposal_index'] for r in selected]==INDICES,'retained child ordering')
    require(len({r['genome_sha256'] for r in selected})==13==final['distinct_genomes'],'unique canonical census')
    results=[];all_stages=[];observations=[];job_keys=set();physical_tickets=set()
    for proposal,observation in zip(selected,final['observations']):
        index=proposal['proposal_index'];genome=proposal['genome'];gh=digest(genome)
        require(gh==proposal['genome_sha256']==observation['genome_sha256'],'candidate genome binding')
        frozen['schema'].compile_runtime_genome(genome,lambda text:len(tokenizer.encode(text,add_special_tokens=False)))
        job=Path(observation['job_directory']);candidate=Path(observation['candidate_directory'])
        require(job.parent==directory/'evaluation/jobs' and candidate.parent==directory/'evaluation','candidate/job escapes run')
        spec=read(job/'spec.json');terminal=read(job/'result.json');marker=checked(observation['job_complete']);ev=checked(observation['evaluation']);decl=read(candidate/'candidate.json')
        expected_spec={'method':cfg['method'],'suite':'PILOT','block':f'candidate-{index}','realization':0,
            'policy_seed':cfg['policy_seed'],'generation_seed':cfg['policy_seed'],'engine':'cpu_reference_v1',
            'timing_mode':'measured_wall_clock','genome_hash':gh,'protocol_hash':digest(panel),
            'model_revision':transport['model_revision'],'tokenizer_revision':transport['tokenizer_revision'],'source_commit':cfg['source_commit']}
        require(spec==expected_spec and digest(spec)==job.name==marker['job_key']==terminal['job_key'],'exact JobSpec seal')
        require(job.name not in job_keys,'duplicate physical job');job_keys.add(job.name)
        require(candidate.name==f'candidate-{index}-{job.name[:12]}','candidate directory identity')
        require(marker['result_sha256']==sha(job/'result.json') and terminal['metrics']==ev==read(candidate/'evaluation.json'),'JobStore result/evaluation seal')
        require(decl=={'genome':genome,'configuration':panel,'job':spec,'attempt':terminal['attempt']},'candidate declaration')
        require(terminal['outcome'] in ('completed','policy_failure') and (terminal['outcome']=='policy_failure')==bool(terminal['policy_failure']),'terminal policy classification')
        require(observation['outcome']==terminal['outcome'] and observation['policy_failure']==terminal['policy_failure'],'observation classification')
        attempts=rows(job/'attempts.jsonl')
        require([r['event'] for r in attempts]==['started','completed'] and all(r['attempt']==terminal['attempt'] for r in attempts),'no hidden retries/extra physical attempts')
        require(attempts[-1]['costs']==terminal['costs'],'attempt cost record differs')
        for name,value in ev['artifacts'].items():
            p=(candidate/name).resolve();require(candidate in p.parents,'sealed artifact escapes candidate')
            require(sha(p)==value['sha256'] and p.stat().st_size==value['bytes'],'sealed candidate artifact changed '+name)
        ordinary=[];probes=[];stages=[]
        for role in ROLES:
            scenario=panel['worlds'][panel['panel'][role]];world=frozen['world'].development_world(scenario['seed'],8,scenario['regime']);tasks=[vars(t) for t in world.tasks]
            one=stage(candidate/role,world,tasks,genome,frozen,scenario,transport,tokenizer,role=role)
            ordinary.append(one);stages.append(one)
            if role not in ('partition','mixed'):continue
            sp=candidate/role/'snapshot.json';snapshot=frozen['snapshot'].EngineSnapshot(sp.read_bytes());doc=snapshot.validate();state=frozen['snapshot'].decode(doc['state']);at=60 if role=='partition' else 120
            require(doc['genome_sha256']==gh and state['engine']['now']==at,'snapshot genome/time')
            require([vars(t) for t in state['world'].tasks]==tasks,'snapshot ordinary tasks')
            contract=doc['backend_contract'];require(contract['adapter']=='immutable_inference_journal_v2' and contract['inherited_clock']=='causal_availability','snapshot journal contract')
            inner=contract['backend'];require(inner['genome_sha256']==gh and inner['seed']==scenario['generation_seed'],'snapshot candidate/generation seed')
            require(all(inner[k]==v for k,v in cfg['execution_contract']['transport'].items()),'snapshot model transport')
            for cut_id,entry in enumerate(panel['probes'][role]):
                bd=candidate/role/f'probe-{cut_id}';bp=read(bd/'metrics.json')['probe_metrics']
                cut={'start':at,'end':at+30.,'x':entry['cut_x'],'rule':'transmission_only; preserve pre-cut in-flight fate'}
                ps={'id':entry['id'],'snapshot_time':at,'horizon':30.,'tasks':entry['tasks'],'cut':cut}
                require(bp['parent_snapshot_sha256']==snapshot.sha256 and bp['specification_sha256']==digest(ps) and bp['task_bank_sha256']==digest(entry['tasks']) and bp['cut_sha256']==digest(cut),'probe exact task/cut/snapshot identity')
                interventions=[e for e in rows(bd/'events.jsonl') if e['kind']=='probe_intervention']
                require(len(interventions)==1 and interventions[0]['parent_snapshot_sha256']==snapshot.sha256 and interventions[0]['cut']==cut,'actual registered intervention')
                branch=stage(bd,world,tasks+entry['tasks'],genome,frozen,scenario,transport,tokenizer,role=role,parent=(doc,state))
                branch.update(cut_id=cut_id,parent_snapshot_sha256=snapshot.sha256);probes.append(branch);stages.append(branch)
            d,_,_=journal(candidate/role)
            for ticket in d:
                key=(job.name,role,ticket);require(key not in physical_tickets,'physical dispatch counted twice');physical_tickets.add(key)
        # Healthy/fault journals have no inherited views or sibling branches.
        for role in ('healthy','fault'):
            for ticket in journal(candidate/role)[0]:physical_tickets.add((job.name,role,ticket))
        require(len(stages)==8 and len(ordinary)==len(probes)==4,'exact4+4 stage panel')
        desc={'quality':sum(s['completion'] for s in ordinary)/4,
            'rho':sum(s['activity']['charged_credit_seconds']/(16*180) for s in ordinary)/4,
            'recovery':type7([s['probe_completion'] for s in probes],.1),
            'switch':10*sum(s['activity']['role_changes'] for s in ordinary)/sum(s['activity']['live_agent_seconds'] for s in ordinary),
            'gpu_seconds':sum(s['telemetry']['gpu_seconds'] for s in stages)}
        for key,v in desc.items():near(v,ev['descriptors'][key],'candidate descriptor '+key);near(v,observation['descriptors'][key],'retained observation '+key)
        for recorded_stage,measured in zip(ev['episodes'],ordinary):
            require(recorded_stage['world']==panel['panel'][measured['role']],'episode order/world')
            for key,value in [('completion',measured['completion']),('charged_credit_seconds',measured['activity']['charged_credit_seconds']),('role_changes',measured['activity']['role_changes']),('live_agent_seconds',measured['activity']['live_agent_seconds']),('credit_supply',16),('horizon',180),('gpu_seconds',measured['telemetry']['gpu_seconds'])]:near(recorded_stage[key],value,'episode score '+key)
        for recorded_probe,measured in zip(ev['probes'],probes):
            require(recorded_probe['snapshot_hash']==measured['parent_snapshot_sha256'] and recorded_probe['cut_id']==measured['cut_id'],'probe score lineage')
            require(recorded_probe['world']==panel['panel'][measured['role']] and recorded_probe['horizon']==30 and recorded_probe['snapshot_seconds']==measured['continuation_start'],'probe score world/time')
            near(recorded_probe['task_weight'],measured['probe_weight'],'probe score denominator')
            near(recorded_probe['completion'],measured['probe_completion'],'retained ProbeScore');near(recorded_probe['gpu_seconds'],measured['telemetry']['gpu_seconds'],'probe physical cost')
        costs={'requests':sum(s['physical_requests'] for s in stages),'input_tokens':sum(s['input_tokens'] for s in stages),
            'output_tokens':sum(s['output_tokens'] for s in stages),'gpu_seconds':desc['gpu_seconds'],
            'cpu_seconds':sum(s['reported_cpu_seconds'] for s in stages),'wall_seconds':sum(s['reported_wall_seconds'] for s in stages)}
        for key,value in costs.items():near(value,terminal['costs'][key],'sealed candidate cost '+key)
        physical=[r for r in final['costs']['attempts'] if r['job_key']==job.name]
        require(len(physical)==1 and physical[0]['attempts']=={terminal['attempt']:terminal['costs']} and not physical[0]['unknown'] and not physical[0]['partial_stage_costs'],'once-only physical attempt ownership')
        for key in ('requests','input_tokens','output_tokens','gpu_seconds'):near(physical[0]['observed_costs'][key],costs[key],'physical attempt total '+key)
        require((terminal['outcome']=='policy_failure')==any(s['policy_status']=='policy_failed' for s in stages),'policy stage/JobStore classification')
        observations.append(dict(observation,descriptors=desc));results.append({'proposal_index':index,'genome_sha256':gh,'job_key':job.name,'costs':costs,'descriptors':desc,'ordinary':ordinary,'probes':probes})
        all_stages.extend(stages)
    require(len(all_stages)==152 and len(results)==19,'complete fixed pilot matrix')
    windows=sorted([(s['telemetry']['start'],s['telemetry']['end'],s['directory']) for s in all_stages])
    require(all(a[1]<=b[0] for a,b in zip(windows,windows[1:])),'overlapping GPU allocations')
    totals={key:sum(r['costs'][key] for r in results) for key in ('requests','input_tokens','output_tokens','gpu_seconds','cpu_seconds','wall_seconds')}
    for key in ('requests','input_tokens','output_tokens','gpu_seconds'):near(totals[key],final['costs']['observed_costs'][key],'whole-pilot cost '+key)
    require(totals['requests']<=14592,'request reservation exceeded')
    require(sum(s['owned_attempts'] for s in all_stages)==len(physical_tickets),'owned inference attempts duplicated/omitted')
    prior=final['costs']['prior_shared_mutation_qualification']
    require(prior['prior_shared_requests']==24 and prior['audit']==cfg['mutation_audit'],'prior mutation charge must remain separate')
    edge=reconstruct_edges(observations)
    if edge_path:
        recorded_edge=read(edge_path);require(recorded_edge['pilot']==ref(directory/'pilot/result.json'),'edge input result hash')
        require(recorded_edge['status']==edge['status'] and recorded_edge['edges']==edge['edges'],'empirical edge outcome differs')
        if edge['edges'] is not None:require(recorded_edge['observations']==final['observations'] and recorded_edge['bins']==6,'edge cohort/count changed')
    return {'schema':1,'status':'closed_descriptor_pilot_independently_audited','confirmatory':False,'actual_new_model_requests':0,
        'directory':str(directory),'declaration':ref(declaration_path),'captured_configuration':ref(directory/'configuration.json'),
        'configuration_semantic_equality':True,'source_manifest':ref(directory/'source_manifest.json'),
        'analysis_sha256':sha(Path(__file__)),'service_helper_sha256':sha(ROOT/'analysis/audit_panel_integration.py'),
        'result':ref(directory/'pilot/result.json'),'source_commit':cfg['source_commit'],'source_digest':digest(cfg['source_sha256']),
        'eligible_proposal_indices':INDICES,'proposal_observations':19,'distinct_canonical_children':13,'stages':152,
        'physical_costs':totals,'gpu_energy_joules':sum(s['telemetry']['gpu_energy_joules'] for s in all_stages) if all(s['telemetry']['gpu_energy_joules'] is not None for s in all_stages) else None,
        'gpu_energy_known_joules':sum(s['telemetry']['gpu_energy_joules'] for s in all_stages if s['telemetry']['gpu_energy_joules'] is not None),
        'gpu_energy_unavailable_stages':sum(s['telemetry']['gpu_energy_joules'] is None for s in all_stages),
        'energy_methods':dict(Counter(s['telemetry']['energy_method'] for s in all_stages)),
        'telemetry_windows_nonoverlapping':True,'inherited_pending_views':sum(len(s['inherited_pending']) for s in all_stages),
        'prior_shared_mutation_qualification':prior,'empirical_edge_reconstruction':edge,
        'published_edge_artifact':ref(edge_path) if edge_path else None,'candidates':results,
        'limits':['All19 proposal observations include13 canonical children; repeated generation seeds are not independent seed replicates.',
          'Independent task scoring reconstructs sensor acquisitions and exact packet queue/delivery joins, not continuous contact physics.',
          'New calls have measured wall time. Inherited results retain parent physical offsets under the registered causal counterfactual assumption, not independently measured branch completions.',
          'Reported CPU/wall process counters are reconciled but cannot be reconstructed from model or GPU telemetry.',
          'Finite edges establish exploratory operational bin feasibility only; collapsed axes remain failures without automatic expansion.',
          'No actual Search/archive performance, selected-method superiority, generalization or confirmatory claim follows.']}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--run',type=Path,required=True)
    parser.add_argument('--declaration',type=Path,default=ROOT/'data/manifests/descriptor_pilot_v1/execution.json')
    parser.add_argument('--edges',type=Path);parser.add_argument('--out',type=Path,required=True);args=parser.parse_args()
    result=audit(args.run,args.declaration,args.edges)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    with args.out.open('x') as stream:json.dump(result,stream,indent=2,allow_nan=False);stream.write('\n')
    print(json.dumps({k:result[k] for k in ('status','proposal_observations','distinct_canonical_children','stages','physical_costs','gpu_energy_joules','empirical_edge_reconstruction')},indent=2))

if __name__=='__main__':main()
