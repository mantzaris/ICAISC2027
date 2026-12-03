#!/usr/bin/env python3
"""Complete-stage independent readout of the prospectively frozen relay study."""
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


def audit_row(cfg,row,result,root):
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
        require(item['context']==contexts[0] and item['prompt_tokens']<=3904 and item['completion_tokens']<=192,'actual model context/token cap')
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


def means(records,predicate):
    grouped=defaultdict(list)
    for r in records:
        if predicate(r):grouped[r['world_seed']].append(r['completion'])
    return {str(w):fmean(v) for w,v in sorted(grouped.items())}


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


def summarize(records,scope,stage):
    from gprme.evidence_resilience import ARMS
    summary={}
    for key in sorted({(r['phase'],r['controller'],r['condition']) for r in records}):
        group=[r for r in records if (r['phase'],r['controller'],r['condition'])==key]
        wm=means(group,lambda r:True)
        summary['|'.join(key)]={'episodes':len(group),'mean_completion':fmean(wm.values()),'world_means':wm,
          'requests':sum(r['costs']['requests'] for r in group),'counts':dict(sum((Counter(r['counts']) for r in group),Counter()))}
    get=lambda arm,phase='primary',faults=True:means(records,lambda r:r['controller']=='generative' and r['phase']==phase and r['condition']==arm and (not faults or r['regime']!='healthy'))
    result={'summary':summary}
    if stage=='pilot':
        joint=[r for r in records if r['condition']=='evidence_sets'];n=len(joint)
        exposure=sum(r['counts'].get('joint_advantage_opportunities',0)>0 and r['counts'].get('record_pressure',0)>0 and r['counts'].get('two_source_complete_candidates',0)>0 for r in joint)/n
        admission=sum(r['admitted_plans']>0 for r in records)/len(records)
        realized=sum(r['weighted_numerator']>=r['selected_complete_weight']>0 for r in joint)/n
        checks={'joint_exercise_fraction':exposure,'admitted_plan_fraction':admission,'joint_complete_upload_fraction':realized}
        passed=exposure>=scope['pilot']['minimum_joint_exercise_fraction'] and admission>=scope['pilot']['minimum_admitted_plan_fraction'] and realized>=scope['pilot']['minimum_joint_complete_upload_fraction']
        deviations=[]
        for comparator in ('exact_fractional','greedy_coverage'):
            a=means(joint,lambda r:r['regime']!='healthy');b=means(records,lambda r:r['condition']==comparator and r['regime']!='healthy')
            values=[a[k]-b[k] for k in a];deviations.append(stdev(values))
        sd=max(.1,*deviations);power=NormalDist().cdf((.12-.05)*math.sqrt(24)/sd-NormalDist().inv_cdf(.975))
        result['pilot_gate']={'passed':passed,**checks,'scope':'Development feasibility only; no held-out result.',
                             'prospective_sensitivity':{'assumed_true_difference':.12,'minimum_difference':.05,'planned_worlds':24,'paired_sd_with_0_10_floor':sd,'normal_approximate_power_per_primary_contrast':power,'warning':'Six pilot worlds and one model realization per regime cannot establish a reliable power estimate. No adequacy claim or held-out sample expansion follows.'}}
        return result
    joint=[r for r in records if r['phase']=='primary' and r['controller']=='generative' and r['condition']=='evidence_sets' and r['regime']!='healthy']
    exposed=sum(r['counts'].get('joint_advantage_opportunities',0)>0 and r['counts'].get('record_pressure',0)>0 and r['counts'].get('two_source_complete_candidates',0)>0 for r in joint)
    gate=exposed/len(joint)>=scope['hypotheses']['H1']['exercise_gate']
    contrasts={a:paired(get('evidence_sets'),get(a),scope,i) for i,a in enumerate(ARMS) if a!='evidence_sets'}
    h1=gate and all(contrasts[a]['one_sided_97_5_lower']>.05 for a in ('exact_fractional','greedy_coverage'))
    healthy=means(records,lambda r:r['phase']=='primary' and r['controller']=='generative' and r['condition']=='evidence_sets' and r['regime']=='healthy')
    retention=paired(get('evidence_sets'),healthy,scope,20)
    nonbinding=paired(get('evidence_sets','nonbinding'),get('exact_fractional','nonbinding'),scope,21)
    by={}
    for r in records:
        if r['phase']=='nonbinding' and r['controller']=='generative':by[(r['world_seed'],r['generation_repeat'],r['condition'])]=r
    structural_same=all(by[(seed,rep,'evidence_sets')]['final_selected_ids']==by[(seed,rep,'exact_fractional')]['final_selected_ids'] for seed,rep,arm in by if arm=='evidence_sets')
    no_share=[r for r in records if r['phase']=='no_sharing']
    h3=structural_same and nonbinding['ci95_percentile'][0]>-.05 and nonbinding['ci95_percentile'][1]<.05
    # Secondary comparisons are fixed before held-out access. Their intervals
    # are descriptive and do not enter or replace the primary decision rule.
    base={arm:get(arm) for arm in ('current','observations_only','no_observations','no_retrieval')}
    secondary={}
    for i,(name,left,right) in enumerate([
        ('observation_effect_with_auxiliary','current','no_observations'),
        ('observation_effect_without_auxiliary','observations_only','no_retrieval'),
        ('auxiliary_effect_with_observations','current','observations_only'),
        ('auxiliary_effect_without_observations','no_observations','no_retrieval')]):
        secondary[name]=paired(base[left],base[right],scope,30+i)
    interaction_a={w:base['current'][w]-base['no_observations'][w] for w in base['current']}
    interaction_b={w:base['observations_only'][w]-base['no_retrieval'][w] for w in base['current']}
    secondary['factorial_interaction']=paired(interaction_a,interaction_b,scope,34)
    for i,arm in enumerate(('exact_fractional','greedy_coverage')):
        secondary['broad_joint_minus_'+arm]=paired(get('evidence_sets','broad'),get(arm,'broad'),scope,40+i)
    for i,arm in enumerate(ARMS):
        cpu=means(records,lambda r:r['phase']=='primary' and r['controller']=='conventional' and r['regime']!='healthy' and r['condition']==arm)
        secondary['generative_minus_conventional_'+arm]=paired(get(arm),cpu,scope,50+i)
    for i,regime in enumerate(('host_failure','partition')):
        disturbed=means(records,lambda r:r['phase']=='primary' and r['controller']=='generative' and r['condition']=='evidence_sets' and r['regime']==regime)
        secondary[regime+'_minus_healthy']=paired(disturbed,healthy,scope,60+i)
    result.update(secondary_contrasts=secondary,primary_contrasts=contrasts,retention=retention,nonbinding=nonbinding,
        hypothesis_decisions={'H1_supported':h1,'exercise_gate_passed':gate,'primary_exposed_views':exposed,'primary_joint_views':len(joint),
         'H2_supported':retention['one_sided_95_lower']>-.05,'H3_supported':h3,'nonbinding_structural_choices_identical':structural_same,
         'sharing_control_passed':all(r['counts'].get('two_source_complete_candidates',0)==0 and r['completed_two_source_tasks']==0 for r in no_share)})
    return result


def analyze(bundle):
    manifest=read(bundle/'bundle.json');cfg=read(bundle/'configuration.json');matrix=read(bundle/'matrix.json');freeze=read(bundle/'freeze.json');root=Path(cfg['run_root'])
    require((root/'study_complete.json').exists(),'entire declared stage must close before outcome readout')
    closure=read(root/'study_complete.json');require(closure['status']=='all_prespecified_rows_closed' and len(closure['results'])==len(matrix['rows']),'incomplete stage')
    for key,name in [('configuration','configuration.json'),('matrix','matrix.json'),('freeze','freeze.json')]:require(sha(bundle/name)==manifest[key]['sha256'],'frozen artifact changed')
    sys.path.insert(0,str(bundle/'source'))
    from gprme.resilience_study import validate_freeze
    from gprme.jobs import JobSpec
    from gprme.aggregate import checked
    validate_freeze(cfg,freeze,matrix);scope=checked(cfg['protocol']);records=[]
    for row in matrix['rows']:
        spec=JobSpec(**dict(row['job'],protocol_hash=freeze['protocol_hash']));path=root/'jobs'/spec.key
        result=read(path/'result.json');complete=read(path/'complete.json');require(complete['result_sha256']==sha(path/'result.json'),'job result changed')
        record=audit_row(cfg,row,result,root);record['regime']=cfg['world_registry']['worlds'][row['world_id']]['regime'];records.append(record)
    costs={k:sum(r['costs'].get(k,0.) for r in records) for k in ('requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
    energies=[r['measured_gpu_energy_joules'] for r in records if r['controller']=='generative']
    costs.update(gpu_energy_joules=sum(energies) if all(e is not None for e in energies) else None,
                 known_gpu_energy_joules=sum(e for e in energies if e is not None),unavailable_energy_windows=sum(e is None for e in energies))
    require(costs['requests']==closure['costs']['requests'],'stage request census differs');near(costs['gpu_seconds'],closure['costs']['gpu_seconds'],'stage GPU census')
    return {'schema':'gprme.evidence_resilience_results.v1','status':'all_declared_rows_independently_audited','stage':cfg['stage'],
            'original_confirmatory':False,'new_training_transitions':0,'records':records,'physical_costs':costs,
            'freeze_sha256':sha(bundle/'freeze.json'),'source_commit':cfg['source_commit'],
            'auditor_sha256':sha(__file__),**summarize(records,scope,cfg['stage'])}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--out',required=True);a=p.parse_args();start=time.monotonic()
    result=analyze(Path(a.bundle));out=Path(a.out);out.parent.mkdir(parents=True,exist_ok=True)
    with out.open('x') as stream:json.dump(result,stream,indent=2);stream.write('\n')
    print(json.dumps({'status':result['status'],'stage':result['stage'],'rows':len(result['records']),'sha256':sha(out),'audit_seconds':time.monotonic()-start}))
