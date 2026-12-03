#!/usr/bin/env python3
"""Independent private-knowledge, physical-wire, support and selector audit."""
from collections import Counter
from itertools import combinations
import hashlib
import importlib.util
import json
import math
import os
from pathlib import Path

ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
spec=importlib.util.spec_from_file_location('service_audit',Path(__file__).with_name('analyze_compact_study_v2.py'))
helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
canonical=helper.canonical;digest=helper.digest;require=helper.require;near=helper.near


def eligible(o,t,at):
    return t['release']<=o['acquired']<=at<=t['deadline'] and at-o['acquired']<=t['max_age']+1e-9 and o['modality']==t['modality'] and math.hypot(o['x']-t['x'],o['y']-t['y'])<=2


def scores(records,tasks,at):
    counts=[len({o['sensor'] for o in records if eligible(o,t,at)}) for t in tasks]
    scale=math.lcm(*(t['sources'] for t in tasks)) if tasks else 1
    return (sum(t['weight'] for t,n in zip(tasks,counts) if n>=t['sources']),
            sum(t['weight']*min(n,t['sources'])*(scale//t['sources']) for t,n in zip(tasks,counts)))


def oracle(pool,tasks,at,limit,kind):
    candidates=[]
    for n in range(min(limit,len(pool))+1):
        for subset in combinations(pool,n):
            w,h=scores(subset,tasks,at);ids=tuple(sorted(o['id'] for o in subset))
            key=(-w,-h,n,ids) if kind=='joint' else (-h,n,ids)
            candidates.append((key,ids))
    return list(min(candidates)[1])


def greedy_oracle(pool,tasks,at,limit):
    chosen=[];remaining=list(pool)
    while remaining and len(chosen)<limit:
        w,h=scores(chosen,tasks,at)
        ranked=[]
        for item in remaining:
            nw,nh=scores(chosen+[item],tasks,at)
            ranked.append(((-(nh-h),-(nw-w),-item['acquired'],item['id']),item))
        key,item=min(ranked,key=lambda p:p[0])
        if key[0]>=0:break
        chosen.append(item);remaining.remove(item)
    return sorted(o['id'] for o in chosen)


def audit_physical(events,network,world,genome):
    completed,service=helper.recompute_service(events,network,world,[vars(t) for t in world.tasks],genome)
    fields=('id','sensor','host','acquired','x','y','value','modality','quality')
    obs={e['id']:{k:e[k] for k in fields} for e in events if e['kind']=='observation'}
    wires={e['message']:e for e in events if e['kind']=='resilience_wire' and e['message'] is not None}
    queued={e['message']:e for e in network if e['kind']=='message_queued'}
    delivered={e['message']:e for e in network if e['kind']=='message_delivered'}
    require(set(wires)==set(queued),'wire/queue inventory mismatch')
    known={h.id:{} for h in world.bodies}
    tasks={t.id:vars(t) for t in world.tasks}
    task_known={h.id:{} for h in world.bodies}
    for o in obs.values():known[o['host']][o['id']]=o['acquired']
    # Deliveries are processed chronologically; send-time possession is checked
    # against earliest actual acquisition/delivery, never against global stores.
    for mid,event in sorted(delivered.items(),key=lambda item:(item[1]['time'],item[0])):
        w=wires[mid];q=queued[mid]
        require(event['time']>=w['time'] and q['time']==w['time'],'noncausal wire')
        require(event['sender']==w['sender'] and event['receiver']==w['receiver'],'wire identity')
        payload=w['payload']
        transmitted_tasks=payload['tasks'] if payload['kind']=='tasks' else [payload['task']] if payload['kind']=='request' else []
        for task in transmitted_tasks:
            require(tasks.get(task['id'])==task,'altered/nonphysical task')
            require((w['sender']==task['gateway'] and task['release']<=w['time']<=task['deadline']) or task_known.get(w['sender'],{}).get(task['id'],math.inf)<=w['time'],'sender lacked prior private task')
            if w['receiver'] in task_known:task_known[w['receiver']][task['id']]=min(task_known[w['receiver']].get(task['id'],math.inf),event['time'])
        if payload['kind']=='evidence':
            for o in payload['observations']:
                require(obs.get(o['id'])==o,'altered/nonphysical evidence')
                require(known[w['sender']].get(o['id'],math.inf)<=w['time'],'sender lacked prior private evidence')
                if w['receiver'] in known:
                    previous=known[w['receiver']].get(o['id'],math.inf)
                    known[w['receiver']][o['id']]=min(previous,event['time'])
    # Include queued/lost messages: possession must hold even when delivery fails.
    for w in wires.values():
        payload=w['payload']
        transmitted_tasks=payload['tasks'] if payload['kind']=='tasks' else [payload['task']] if payload['kind']=='request' else []
        for task in transmitted_tasks:
            require(tasks.get(task['id'])==task,'queued task changed')
            require((w['sender']==task['gateway'] and task['release']<=w['time']<=task['deadline']) or task_known.get(w['sender'],{}).get(task['id'],math.inf)<=w['time'],'queued sender lacked private task')
        if w['payload']['kind']=='evidence':
            for o in w['payload']['observations']:
                require(obs.get(o['id'])==o and known[w['sender']].get(o['id'],math.inf)<=w['time'],'unauthorized failed/queued evidence transmission')
    counts=Counter();selections=[]
    for e in events:
        if e['kind']!='resilience_selection':continue
        r=e['receipt'];at=e['time'];host='h'+e['agent'][1:];available=r['available_observations'];by={o['id']:o for o in available}
        require(all(tasks.get(t['id'])==t and task_known[host].get(t['id'],math.inf)<=at for t in r['tasks']),'selector task lacked causal private delivery')
        require(len(by)==len(available),'duplicate private observation ID')
        require(all(obs.get(o['id'])==o and known[host].get(o['id'],math.inf)<=at for o in available),'candidate lacked causal private acquisition/delivery')
        require(set(by)=={oid for oid,when in known[host].items() if when<=at},'private store omitted available records')
        groups={}
        for o in available:
            matched=tuple(t['id'] for t in r['tasks'] if eligible(o,t,at))
            if not matched:continue
            key=(o['sensor'],matched)
            if key not in groups or (-o['acquired'],o['id'])<(-groups[key]['acquired'],groups[key]['id']):groups[key]=o
        def pool_key(o):
            ts=[t for t in r['tasks'] if eligible(o,t,at)]
            return (min(t['deadline'] for t in ts),-sum(t['weight'] for t in ts),-o['acquired'],o['sensor'],o['id'])
        expected_pool=sorted(groups.values(),key=pool_key)[:12]
        require(r['candidate_ids']==[o['id'] for o in expected_pool],'common pool construction differs')
        pool=[by[i] for i in r['candidate_ids']];chosen=[by[i] for i in r['selected_ids']]
        require(len(pool)<=12 and len(chosen)<=r['limit'],'selection bounds')
        require(all(any(eligible(o,t,at) for t in r['tasks']) for o in pool),'ineligible candidate')
        if r['arm']=='evidence_sets':require(r['selected_ids']==oracle(pool,r['tasks'],at,r['limit'],'joint'),'joint independent optimum mismatch')
        if r['arm']=='greedy_coverage':require(r['selected_ids']==greedy_oracle(pool,r['tasks'],at,r['limit']),'greedy independent optimum mismatch')
        if r['arm']=='exact_fractional':require(r['selected_ids']==oracle(pool,r['tasks'],at,r['limit'],'fractional'),'fractional independent optimum mismatch')
        require(set(r['final_ids'])<=set(r['selected_ids']),'projection added an observation')
        opt=[by[i] for i in oracle(pool,r['tasks'],at,r['limit'],'joint')]
        frac=[by[i] for i in oracle(pool,r['tasks'],at,r['limit'],'fractional')]
        advantage=scores(opt,r['tasks'],at)[0]>scores(frac,r['tasks'],at)[0]
        counts.update(views=1,record_pressure=len(pool)>r['limit'],joint_advantage_opportunities=advantage,
                      two_source_complete_candidates=sum(t['sources']>=2 and len({o['sensor'] for o in pool if eligible(o,t,at)})>=t['sources'] for t in r['tasks']))
        selections.append({'agent':e['agent'],'time':at,'arm':r['arm'],'candidate_records':len(pool),'selected_records':len(chosen),'joint_advantage':advantage,'selected_complete_weight':scores(chosen,r['tasks'],at)[0],'selected_ids':r['selected_ids']})
    requests=[e for e in events if e['kind']=='request_attempted']
    require(len(requests)<=1 and len(requests)==len(selections),'single decision/selection mismatch')
    closed=[e for e in events if e['kind']=='decision_dispatch_permanently_closed']
    if closed:
        require(len(closed)==1 and closed[0]['pending_requests']==0,'invalid settled-tail barrier')
        require(all(e['time']<=closed[0]['time'] for e in requests),'dispatch after permanent closure')
    return {'completed':completed,'service':service,'counts':dict(counts),'selections':selections}
