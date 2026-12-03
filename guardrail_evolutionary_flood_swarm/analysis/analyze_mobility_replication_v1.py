#!/usr/bin/env python3
"""Complete-stage readout of the separately frozen execution-aware evidence study."""
import argparse
from collections import Counter,defaultdict
import importlib.util
import json
import math
import os
from pathlib import Path
from statistics import fmean,stdev,NormalDist
import sys
import time

ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
spec=importlib.util.spec_from_file_location('physical_resilience_audit',Path(__file__).with_name('audit_evidence_resilience_v1.py'))
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
helper=audit.helper;read=helper.read;sha=helper.sha;require=helper.require;near=helper.near;digest=helper.digest


def base_audit_row(cfg,row,result,root):
    from gprme.evidence_resilience import world_from_scenario
    from gprme.fixed_llm_tuning import verify_artifacts
    from gprme.request_evidence import reconcile_request_evidence
    payload=result['metrics'];metrics=payload['metrics'];directory=Path(payload['directory'])
    require(payload['row']==row,'result row changed');verify_artifacts(directory,payload['artifacts'])
    record=cfg['world_registry']['worlds'][row['world_id']];policy=cfg['policies'][row['policy_key']]
    require(payload['policy_sha256']==digest(policy) and payload['world_record_sha256']==digest(record),'input binding differs')
    world=world_from_scenario(record);events=helper.rows(directory/'events.jsonl.gz');network=helper.rows(directory/'network_events.jsonl.gz')
    physical=audit.audit_physical(events,network,world,policy['genome']);completed=physical['completed']
    numerator=sum(t.weight for t in world.tasks if t.id in completed);denominator=sum(t.weight for t in world.tasks)
    require(metrics['weighted_numerator']==numerator and metrics['weighted_denominator']==denominator,'score arithmetic differs')
    near(metrics['completion'],numerator/denominator,'weighted completion')
    require(metrics['structural_violations']==0 and metrics['physics_steps']==round(world.horizon/world.dt),'physical tick or invariant failure')
    require(metrics['status'] in ('completed','policy_failed'),'nonpolicy failure cannot be scored')
    act=helper.activity(events,directory/'ledger.jsonl',world.horizon,bodies=len(world.bodies))
    near(metrics['charged_fraction'],act['charged_credit_seconds']/(act['credit_supply']*world.horizon),'charged capacity')
    generative=row['controller']=='generative'
    dispatch,seals,collections=helper.journal(directory,generative=generative)
    require(len(dispatch)<=1 and len(dispatch)==metrics['decision_requests'],'single decision differs')
    receipts=[e['receipt'] for e in events if e['kind']=='resilience_selection']
    contexts=[d['context'] for d in dispatch.values()]
    require(len(receipts)==len(contexts),'selection/journal count differs')
    if contexts:
        view=contexts[0];r=receipts[0];base=r['base_view'];arm=row['condition']
        require(digest(view)==r['output_context_sha256'] and [o['id'] for o in view['observations']]==r['final_ids'],'actual context differs')
        require(r['arm']==arm and r['limit']==record['record_cap'],'selector declaration differs')
        if arm in ('no_observations','no_retrieval'):require(not view['observations'],'observation removal failed')
        if arm in ('observations_only','no_retrieval'):require(not view['assertions'] and not view['sent'],'auxiliary removal failed')
        if not r.get('projection',{}).get('removed_records'):
            if arm not in ('observations_only','no_retrieval'):require(view['assertions']==base['assertions'] and view['sent']==base['sent'],'auxiliary stores changed')
            if arm in ('current','observations_only'):require(view['observations']==base['observations'],'current observations changed')
        require(view['upload_opportunity']['record_budget']==record['record_cap'],'public upload contract differs')
    raw=helper.rows(directory/'raw_records.jsonl.gz');lifecycle=helper.rows(directory/'lifecycle_records.jsonl.gz')
    usage=reconcile_request_evidence(raw,lifecycle)
    require(usage['complete'] and not usage['unresolved_request_ids'],'unsettled model usage')
    calls=[r for r in raw if r.get('server_request')]
    require(len(calls)==result['costs']['requests']==metrics['model_requests'] and len(calls)<=1,'physical call count differs')
    require(generative or not calls,'conventional case made a model request')
    for field,key in [('prompt_tokens','input_tokens'),('completion_tokens','output_tokens')]:
        require(sum(r[field] for r in calls)==usage[key]==result['costs'][key],'token cost differs')
    for item in calls:
        require(item['context']==contexts[0] and item['prompt_tokens']<=3904 and item['completion_tokens']<=row['output_cap'],'actual model context/token cap')
    settlement=read(directory/'settlement.json');require(not settlement['cleanup_errors'] and not settlement['unknown_usage_request_ids'],'unresolved settlement')
    telemetry=settlement['telemetry'];energy=None
    if telemetry is not None:
        samples=helper.rows(directory/'telemetry.jsonl.gz');times=[r['wall_seconds'] for r in samples]
        require(times==sorted(set(times)) and all(r['gpu_uuid']==cfg['worker_contract']['gpu_uuid'] for r in samples),'telemetry identity/order')
        near(result['costs']['gpu_seconds'],telemetry['wall_end']-telemetry['wall_start'],'GPU allocation interval')
        counters=[r['total_energy_mj'] for r in samples if r.get('total_energy_mj') is not None]
        if telemetry.get('gpu_energy_joules') is not None:
            require(len(counters)>=2 and counters==sorted(counters),'GPU energy counter unavailable/reset')
            energy=(counters[-1]-counters[0])/1000;near(energy,telemetry['gpu_energy_joules'],'measured board energy')
        require(all(telemetry['wall_start']<=r['start_wall']<=r['end_wall']<=telemetry['wall_end'] for r in calls),'request outside allocation')
    else:require(not calls and result['costs']['gpu_seconds']==0,'missing GPU allocation')
    reasons=Counter(e.get('reason','unknown') for e in events if e['kind']=='plan_rejected')
    return dict(row,completion=numerator/denominator,weighted_numerator=numerator,weighted_denominator=denominator,
        valid_tasks=len(completed),completed_two_source_tasks=sum(t.sources>=2 and t.id in completed for t in world.tasks),
        counts=physical['counts'],selection=physical['selections'],status=metrics['status'],plan_rejections=dict(reasons),
        admitted_plans=sum(e['kind']=='plan_admitted' for e in events),
        final_selected_ids=receipts[0]['final_ids'] if receipts else [],
        selected_complete_weight=physical['selections'][0]['selected_complete_weight'] if receipts else 0,
        prompt_tokens=sum(x['prompt_tokens'] for x in calls),
        request_seconds=sum(x['queue_inclusive_seconds'] for x in calls),
        selector_seconds=sum(r['selector_wall_seconds'] for r in receipts),
        radio_bytes=metrics['radio_bytes'],structural_violations=metrics['structural_violations'],
        charged_fraction=metrics['charged_fraction'],role_switch_descriptor=metrics['role_switch_descriptor'],
        projection_trimmed=any(r.get('projection',{}).get('removed_records') for r in receipts),
        costs=result['costs'],measured_gpu_energy_joules=energy,directory=str(directory),
        result_path=str(root/'jobs'/result['job_key']/'result.json'),result_sha256=sha(root/'jobs'/result['job_key']/'result.json'),
        completed_tasks=completed)


def paired(a,b,scope,seed_offset=0):
    import numpy as np
    require(set(a)==set(b) and len(a)>1,'incomplete paired worlds')
    worlds=sorted(a);diff=np.array([a[w]-b[w] for w in worlds]);rng=np.random.default_rng(scope['bootstrap_seed']+seed_offset)
    boot=diff[rng.integers(0,len(diff),size=(scope['bootstrap_draws'],len(diff)))].mean(axis=1)
    return {'worlds':worlds,'world_differences':diff.tolist(),'mean':float(diff.mean()),
            'ci95_percentile':np.quantile(boot,[.025,.975],method='linear').tolist(),
            'one_sided_95_lower':float(np.quantile(boot,.05,method='linear')),
            'one_sided_97_5_lower':float(np.quantile(boot,.025,method='linear')),
            'positive':int((diff>0).sum()),'zero':int((diff==0).sum()),'negative':int((diff<0).sum()),
            'independent_unit':'world, with nested regimes/repetitions averaged first',
            'interval_scope':'Approximate bootstrap over the fixed designed world generator; not a field-population interval.'}



def audit_row(cfg,row,result,root):
    r=base_audit_row(cfg,row,result,root)
    from itertools import combinations
    from gprme.evidence_resilience import world_from_scenario
    d=Path(r['directory']);events=helper.rows(d/'events.jsonl.gz');net=helper.rows(d/'network_events.jsonl.gz')
    world_record=cfg['world_registry']['worlds'][row['world_id']];world=world_from_scenario(world_record)
    receipts=[e['receipt'] for e in events if e['kind']=='resilience_selection']
    require(len(receipts)==1,'single physical decision required')
    receipt=receipts[0];by={o['id']:o for o in receipt['available_observations']};pool=[by[i] for i in receipt['candidate_ids']]
    joint=audit.oracle(pool,receipt['tasks'],receipt['time'],receipt['limit'],'joint')
    require(receipt['joint_ids']==joint,'base joint selector differs')
    def mask(ids):
        return [t['id'] for t in receipt['tasks'] if len({by[i]['sensor'] for i in ids if audit.eligible(by[i],t,receipt['time'])})>=t['sources']]
    target=mask(joint);possible=[]
    for n in range(len(joint)+1):
        for ids in combinations(joint,n):
            if mask(ids)==target:
                possible.append((n,len(helper.canonical([by[i] for i in ids]).encode()),ids))
    minimal=list(min(possible)[2])
    expected=joint if row['condition']=='evidence_sets' else minimal
    require(receipt['selected_ids']==expected,'independent minimum witness differs')
    require(receipt['joint_complete_mask']==target and mask(expected)==target,'complete-task mask changed')
    require(receipt['final_ids']==expected,'prompt projection changed structural test')
    # Independently check the serialized physical evidence message cost.
    wires={e['message']:e for e in events if e['kind']=='resilience_wire' and e['message'] is not None}
    queues={e['message']:e for e in net if e['kind']=='message_queued'}
    for mid,w in wires.items():
        size=len(helper.canonical({'sender':w['sender'],'receiver':w['receiver'],'payload':w['payload']}).encode())
        count=math.ceil(size/480)
        require(queues[mid]['fragments']==count and queues[mid]['bytes']==size+32*count,'physical message cost differs')
    # Service events debit the actual token bucket; no instantaneous large send.
    bucket={};last={};seen=set();serviced=0
    for item in net:
        if item['kind']!='packet_serviced':continue
        sender=item['sender'];at=item['time'];tick=round(at/world.dt)
        value=bucket.get(sender,0.);previous=last.get(sender,0)
        for t in range(previous+1,tick+1):
            rate=world_record['uplink']['bytes_per_second'] if sender in ('h6','h7') and t*world.dt>=12.-1e-8 else 2048.
            value=min(512.,value+rate*world.dt)
        require(value+1e-7>=item['bytes'],'radio service exceeded physical capacity')
        value-=item['bytes'];bucket[sender]=value;last[sender]=tick;serviced+=item['bytes']
        pair=(item['message'],item['fragment']);require(pair not in seen,'fragment served twice');seen.add(pair)
        w=wires[item['message']];require(at>=w['time'] and at<=w['expiry'],'served fragment before creation/after expiry')
    require(serviced==r['radio_bytes'],'physical radio-byte census differs')
    raw=helper.rows(d/'raw_records.jsonl.gz');calls=[x for x in raw if x.get('server_request')]
    dispatch,seals,collections=helper.journal(d,generative=row['controller']=='generative')
    for item in calls:
        c=item['context'];ids=sorted(o['id'] for o in c['observations'])
        refs={('e'+str(i) if row['encoding']=='compact' else oid):oid for i,oid in enumerate(ids)}
        binding={'revision':'request_scoped_refs_v1','request_id':item['request_id'],'context_sha256':digest(c),'encoding':row['encoding'],'references':refs}
        require(item['binding']==binding,'reference binding altered or stale')
        inv={v:k for k,v in refs.items()}
        def enc(value):
            if isinstance(value,str):return inv.get(value,value)
            if isinstance(value,list):return [enc(v) for v in value]
            if isinstance(value,dict):return {k:enc(v) for k,v in value.items()}
            return value
        wire=enc(c);require(item['wire_context']==wire,'wire view changed semantics/private data')
        request=item['request'];require(json.loads(request['messages'][1]['content'])==wire,'actual model received another view')
        require(request['max_tokens']==row['output_cap'],'output limit differs')
        require(request['seed']==row['job']['generation_seed']+1,'model seed differs')
        require(__import__('hashlib').sha256(item['request_body'].encode()).hexdigest()==item['request_body_sha256'] and json.loads(item['request_body'])==request,'actual request body differs')
        text=item['response']['choices'][0]['message']['content'];decoded=item['decoded_raw']
        if item['contract_valid']:
            proposal=json.loads(text)
            def ref(x):
                require(x=='$sample' or x in refs,'wire action used nonvisible evidence')
                return refs.get(x,x)
            proposal['requires']=[ref(x) for x in proposal['requires']]
            for step in proposal['steps']:
                start={'inspect':0,'transmit':1,'spawn':2}.get(step['op'])
                if start is not None:step['args']=step['args'][:start]+[ref(x) for x in step['args'][start:]]
            if 'reflection' in proposal:proposal['reflection']['evidence_ids']=[ref(x) for x in proposal['reflection']['evidence_ids']]
            require(helper.canonical(proposal)==decoded,'translation changed generated action')
        else:require(decoded=='INVALID_REQUEST_SCOPED_PLAN','invalid proposal was repaired')
        seal=next(iter(seals.values()));require(seal['response']['raw']==decoded,'journal differs from decoded proposal')
        require(seal['response']['request_contract']['transport_binding']==binding,'journal lost scope binding')
    upload=[v for mid,v in queues.items() if wires[mid]['time']>=12 and wires[mid]['receiver']=='g0' and wires[mid]['payload']['kind']=='evidence']
    context=next(iter(dispatch.values()))['context']; host=context['host']['id']
    limits={'speed_limit_m_s':0.5,'acceleration_limit_m_s2':0.25,'turn_rate_limit_rad_s':1.0,
        'body_radius_m':0.25,'minimum_center_separation_m':0.5,'move_arrival_radius_m':0.25,
        'sensing_radius_m':2.0,'sample_period_s':1.0,'current_speed_m_s':0.0}
    require(context['host']['mobility']==limits,'incorrect physical capabilities in actual context')
    require(receipt['base_view']['host']['mobility']==limits,'capabilities were not available before projection')
    for item in calls:
        text=item['request']['messages'][0]['content']
        require('Allow queue delay and travel at 0.5 m/s.' not in text,'old constant-speed instruction persisted')
        require('Current speed zero does not mean immobile.' in text and 'minimum_center_separation_m' in text and 'distance/speed_limit_m_s' in text,'missing truthful mobility instruction')
        from gprme.mobility_serving import SYSTEM
        require(text==SYSTEM+helper.canonical(cfg['policies'][row['policy_key']]['genome']),'actual system prompt changed')
    trajectories=helper.rows(d/'trajectory.jsonl.gz');origin=context['host']['position']
    displacement=max(math.dist(origin,x['bodies'][host][:2]) for x in trajectories)
    ops=[]
    for item in calls:
        try:ops.extend(step['op'] for step in json.loads(item['decoded_raw'])['steps'])
        except (ValueError,KeyError,TypeError):pass
    r.update(mobility_interface_verified=True,action_sequence=ops,maximum_displacement_m=displacement)
    r.update(regime=world_record['regime'],record_cap=world_record['record_cap'],pressure=world_record['pressure'],
        complete_mask=target,joint_ids=joint,minimal_ids=minimal,prunable_records=len(joint)-len(minimal),
        selected_records=len(expected),joint_partial_score=audit.scores([by[i] for i in joint],receipt['tasks'],receipt['time'])[1],
        selected_partial_score=audit.scores([by[i] for i in expected],receipt['tasks'],receipt['time'])[1],
        upload_bytes=sum(q['bytes'] for q in upload),upload_fragments=sum(q['fragments'] for q in upload),
        output_tokens=sum(x['completion_tokens'] for x in calls),
        truncated=sum(x['truncated'] for x in calls),wire_response=[x['response']['choices'][0]['message']['content'] for x in calls],
        completion_times=[v['time'] for v in r['completed_tasks'].values()])
    return r


def means(records,phase,variant,controller='generative',field='completion'):
    grouped=defaultdict(list)
    for r in records:
        if (r['phase'],r['variant'],r['controller'])==(phase,variant,controller):grouped[str(r['world_seed'])].append(r[field])
    return {w:fmean(v) for w,v in sorted(grouped.items())}


def summarize(records,scope,stage):
    summary={}
    for phase,controller,variant in sorted({(r['phase'],r['controller'],r['variant']) for r in records}):
        group=[r for r in records if (r['phase'],r['controller'],r['variant'])==(phase,controller,variant)]
        summary['|'.join((phase,controller,variant))]={'episodes':len(group),
            **{field:fmean(means(records,phase,variant,controller,field).values()) for field in ('completion','output_tokens','prompt_tokens','request_seconds','upload_bytes','upload_fragments')},
            'truncated':sum(r['truncated'] for r in group),'admitted':sum(r['admitted_plans']>0 for r in group)}
    compact=paired(means(records,'primary','certificate_compact'),means(records,'primary','complete_compact'),scope,0)
    literal=None  # Not part of this prospectively limited replication.
    conventional=paired(means(records,'primary','certificate_compact','conventional'),means(records,'primary','complete_compact','conventional'),scope,2)
    get=lambda p,v,f='completion':means(records,p,v,field=f)
    tokens_l=get('generous','complete_literal','output_tokens');tokens_c=get('generous','complete_compact','output_tokens')
    savings={w:1-tokens_c[w]/tokens_l[w] for w in tokens_l};zero={w:0. for w in savings}
    reduction=paired(savings,zero,scope,3)
    service_encoding=paired(get('generous','complete_compact'),get('generous','complete_literal'),scope,4)
    latency=paired(get('generous','complete_literal','request_seconds'),get('generous','complete_compact','request_seconds'),scope,5)
    generous={}
    for variant in ('complete_compact','certificate_compact'):
        gen=fmean(get('generous',variant).values());ref=fmean(means(records,'generous',variant,'conventional').values())
        generous[variant]={'generative':gen,'conventional':ref,'ratio':gen/ref if ref else None}
    control={'not_repeated':['cap2','cap6','priority','primary_literal']}
    group=[r for r in records if r['phase']=='primary' and r['controller']=='generative']
    exposure=sum(r['prunable_records']>0 for r in group)/len(group)
    live=[r for r in records if r['controller']=='generative'];admission=sum(r['admitted_plans']>0 for r in live)/len(live)
    useful=all(v['ratio'] is not None and v['ratio']>=.8 for v in generous.values())
    result={'summary':summary,'primary_compact_contrast':compact,'primary_literal_contrast':literal,
        'conventional_radio_contrast':conventional,'encoding_token_reduction':reduction,
        'encoding_generous_service_difference':service_encoding,'encoding_latency_saving_seconds':latency,
        'generous_service':generous,'controls':control,'mechanism_exposure':exposure,'admitted_fraction':admission}
    if stage=='pilot':
        result['pilot_gate']={'passed':exposure>=.8 and admission>=.90 and useful,
            'exposure':exposure,'admission':admission,'useful_generous_service':useful,
            'scope':'Feasibility only; primary superiority is not a launch gate.'}
    else:
        result['hypothesis_decisions']={
            'H1_compact_certificate_gain_over_0_05':compact['one_sided_95_lower']>.05 and exposure>=.8 and useful,
            'H2_compact_output_saving_over_0_20_without_service_loss':compact['one_sided_95_lower']>.05 and exposure>=.8 and reduction['one_sided_95_lower']>.20 and service_encoding['one_sided_95_lower']>-.05 and useful,
            'generous_usefulness_gate':useful,
            'truthful_mobility_interface':all(r['mobility_interface_verified'] for r in records)}
    return result


def analyze(bundle):
    manifest=read(bundle/'bundle.json');cfg=read(bundle/'configuration.json');matrix=read(bundle/'matrix.json');freeze=read(bundle/'freeze.json');root=Path(cfg['run_root'])
    require((root/'study_complete.json').exists(),'entire stage must close before readout')
    closure=read(root/'study_complete.json');require(closure['status']=='all_prespecified_rows_closed' and len(closure['results'])==len(matrix['rows']),'incomplete stage')
    for key,name in [('configuration','configuration.json'),('matrix','matrix.json'),('freeze','freeze.json')]:require(sha(bundle/name)==manifest[key]['sha256'],'changed frozen artifact')
    sys.path.insert(0,str(bundle/'source'))
    from gprme.mobility_study import validate_freeze
    from gprme.jobs import JobSpec
    from gprme.aggregate import checked
    validate_freeze(cfg,freeze,matrix);scope=checked(cfg['protocol']);records=[]
    for row in matrix['rows']:
        spec=JobSpec(**dict(row['job'],protocol_hash=freeze['protocol_hash']));p=root/'jobs'/spec.key
        result=read(p/'result.json');require(read(p/'complete.json')['result_sha256']==sha(p/'result.json'),'job result changed')
        records.append(audit_row(cfg,row,result,root))
    costs={k:sum(r['costs'].get(k,0.) for r in records) for k in ('requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
    energy=[r['measured_gpu_energy_joules'] for r in records if r['controller']=='generative']
    costs['gpu_energy_joules']=sum(energy) if all(x is not None for x in energy) else None
    require(costs['requests']==closure['costs']['requests'],'call census differs');near(costs['gpu_seconds'],closure['costs']['gpu_seconds'],'GPU census')
    return {'schema':'gprme.mobility_replication_results.v1','status':'all_declared_rows_independently_audited','stage':cfg['stage'],
        'original_confirmatory':False,'new_training_transitions':0,'records':records,'physical_costs':costs,
        'freeze_sha256':sha(bundle/'freeze.json'),'source_commit':cfg['source_commit'],'auditor_sha256':sha(__file__),**summarize(records,scope,cfg['stage'])}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--out',required=True);a=p.parse_args();start=time.monotonic()
    result=analyze(Path(a.bundle));out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({'status':result['status'],'stage':result['stage'],'rows':len(result['records']),'sha256':sha(out),'audit_seconds':time.monotonic()-start}))
