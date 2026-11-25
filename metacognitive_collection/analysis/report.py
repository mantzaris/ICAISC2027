"""World-paired statistical reports and plotting tables; reductions use CUDA."""
import csv
import json
from collections import defaultdict
from pathlib import Path
import pandas as pd
import torch
from .statistics import tensor, mean_interval, paired_effect, holm

MAIN_METHODS=['raw','aggregate','attributed','prose','shuffled','fixed','bed','bed_cost','bed_soft','bed_recent','gate_only','proposed','feedback']
PLOT_METHODS=['feedback','proposed','attributed','aggregate','bed_cost','bed_recent']
REGIMES=['stable','world_change','drift','false_reports']
CORRUPT=['drift','false_reports']


def write_csv(path,rows):
    if not rows: raise ValueError(f'Empty result table: {path}')
    fields=list(dict.fromkeys(key for row in rows for key in row))
    with path.open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=fields)
        writer.writeheader();writer.writerows(rows)


def subset(rows,**criteria):
    return [r for r in rows if all(r[k] in v if isinstance(v,(tuple,list,set)) else r[k]==v for k,v in criteria.items())]


def paired(rows,a,b,regimes=CORRUPT,metric='post_brier',alpha=.05):
    left={(r['regime'],r['seed']):r[metric] for r in rows if r['method']==a and r['regime'] in regimes}
    right={(r['regime'],r['seed']):r[metric] for r in rows if r['method']==b and r['regime'] in regimes}
    if left.keys()!=right.keys() or not left: raise ValueError(f'Unpaired coverage: {a}, {b}')
    keys=sorted(left)
    result=paired_effect([left[k] for k in keys],[right[k] for k in keys],alpha=alpha)
    return {'method_a':a,'method_b':b,'metric':metric,'regimes':'+'.join(regimes),'alpha':alpha,**result}


def aggregate(rows,keys,metrics):
    groups=defaultdict(list)
    for row in rows: groups[tuple(row[k] for k in keys)].append(row)
    result=[]
    for group,records in sorted(groups.items()):
        for metric in metrics:
            values=[r[metric] for r in records]
            if any(v is None or (isinstance(v,float) and not __import__('math').isfinite(v)) for v in values): continue
            mean,ci,_=mean_interval(tensor(values),samples=4000)
            result.append({**dict(zip(keys,group)),'metric':metric,'n':len(values),
                           'mean':mean.item(),'low':ci[0].item(),'high':ci[1].item()})
    return result


def primary_tables(episodes,steps,out):
    primary=subset(episodes,condition='primary')
    pairs=[('attributed','aggregate'),('proposed','attributed'),('feedback','bed_cost'),('feedback','bed_recent'),('feedback','proposed')]
    effects=[paired(primary,a,b,alpha=.05/5) for a,b in pairs]
    adjusted=holm([r['p_two_sided'] for r in effects])
    for row,p in zip(effects,adjusted): row['holm_p']=p
    write_csv(out/'confirmatory_effects.csv',effects)
    guards=[paired(primary,a,b,regimes=[regime],alpha=.05/5) for a,b in pairs for regime in ('stable','world_change')]
    # Two-sided 99% intervals give an upper 99.5% bound: Bonferroni for ten one-sided guards.
    for row in guards:
        row['noninferiority_margin']=.02
        row['guard_passes']=row['high']<.02
    write_csv(out/'specificity_guards.csv',guards)
    summaries=aggregate(primary,['method','regime'],['post_brier','pre_brier','confident_wrong_fraction',
        'false_fault_fraction','unresolved_probability','energy_spent','bandwidth_spent','diagnostic_count',
        'allocated_inference_seconds','invalid_outputs','generation_calls','output_tokens','restricted_recovery_35'])
    write_csv(out/'primary_summary.csv',summaries)
    trajectories=[]
    for regime in REGIMES:
        for method in PLOT_METHODS:
            groups=defaultdict(dict)
            for row in steps:
                if row['condition']=='primary' and row['regime']==regime and row['method']==method:
                    groups[row['seed']][row['relative_epoch']]=row['brier']
            times=list(range(-16,36))
            if not groups: raise ValueError('Missing primary trajectory')
            x=tensor([[g[t] for t in times] for _,g in sorted(groups.items())])
            mean,ci,_=mean_interval(x,samples=4000)
            for i,t in enumerate(times):
                trajectories.append({'regime':regime,'method':method,'relative_epoch':t,'n':len(x),
                                     'mean':mean[i].item(),'low':ci[0,i].item(),'high':ci[1,i].item()})
    write_csv(out/'primary_trajectories.csv',trajectories)
    recovery=[]
    for method in ['feedback','proposed','attributed','bed_cost','bed_recent']:
        records=subset(primary,method=method,regime=CORRUPT)
        values=[r['recovery_time'] if __import__('math').isfinite(r['recovery_time']) else 1000 for r in records]
        time=tensor(values)
        survival=(time[:,None]>torch.arange(36,device='cuda')[None]).double()
        mean,ci,_=mean_interval(survival,samples=4000)
        for t in range(36):
            recovery.append({'method':method,'epoch':t,'n':len(records),'mean':mean[t].item(),
                             'low':ci[0,t].item(),'high':ci[1,t].item(),'at_risk':int((time>=t).sum().item())})
    write_csv(out/'recovery.csv',recovery)
    return effects,guards


def other_tables(episodes,out):
    primary=subset(episodes,condition='primary')
    forest=[paired(primary,a,b) for a,b in [('attributed','aggregate'),('attributed','prose'),('attributed','shuffled'),
        ('gate_only','attributed'),('proposed','gate_only')]]
    ablations=subset(episodes,condition='ablation')
    forest += [paired(ablations,'proposed',b) for b in ['no_reopen','no_reserve','fixed_alarm','no_diagnostic','no_age','no_centering']]
    forest += [paired(ablations,'feedback',b) for b in ['fb_no_source','fb_no_common','fb_shuffled']]
    for row in forest: row['source_condition']='primary' if row['method_b'] in MAIN_METHODS else 'ablation'
    write_csv(out/'ablation_effects.csv',forest)
    conditions=sorted({r['condition'] for r in episodes if r['condition'] not in ('primary','ablation')})
    stress=[]
    for condition in conditions:
        rows=subset(episodes,condition=condition)
        for method in sorted({r['method'] for r in rows}):
            stress.append({'condition':condition,**paired(rows,method,'bed_recent')})
    write_csv(out/'stress_effects.csv',stress)
    stress_rows=subset(episodes,condition=conditions)
    summaries=aggregate(stress_rows,['condition','method','regime'],['post_brier','false_fault_fraction',
        'confident_wrong_fraction','unresolved_probability','energy_spent','diagnostic_count','restricted_recovery_35'])
    write_csv(out/'stress_summary.csv',summaries)
    pooled=aggregate(subset(stress_rows,regime=CORRUPT),['condition','method'],['post_brier','unresolved_probability',
        'energy_spent','diagnostic_count','restricted_recovery_35'])
    write_csv(out/'stress_corruption_summary.csv',pooled)
    repeated=[]
    for method in ['feedback','proposed','attributed','bed_cost','bed_recent']:
        rows=subset(episodes,condition='repeated',method=method,regime=CORRUPT)
        x=tensor([[r[f'cycle_{cycle}_brier'] for cycle in range(1,6)] for r in rows])
        mean,ci,_=mean_interval(x,samples=4000)
        for cycle in range(5): repeated.append({'method':method,'cycle':cycle+1,'n':len(rows),
            'mean':mean[cycle].item(),'low':ci[0,cycle].item(),'high':ci[1,cycle].item()})
    write_csv(out/'repeated_exposures.csv',repeated)
    tradeoffs=[]
    for method in MAIN_METHODS:
        records=subset(primary,method=method,regime=CORRUPT)
        tradeoffs += aggregate(records,['method'],['post_brier','allocated_inference_seconds','energy_spent','diagnostic_count'])
    write_csv(out/'inference_tradeoffs.csv',tradeoffs)
    checks=[]
    for label,regimes in [('Corruption',CORRUPT),('Stable',['stable']),('Genuine change',['world_change'])]:
        for method in ['feedback','proposed','attributed','bed_cost','bed_recent']:
            records=subset(primary,method=method,regime=regimes)
            lag=[min(r['first_post_diagnostic_delay'],35) if __import__('math').isfinite(r['first_post_diagnostic_delay']) else 35 for r in records]
            counts=tensor([r['diagnostic_count'] for r in records]);delays=tensor(lag)
            count,ci,_=mean_interval(counts,samples=4000)
            delay,di,_=mean_interval(delays,samples=4000)
            checks.append({'stratum':label,'method':method,'n':len(records),'count':count.item(),'count_low':ci[0].item(),'count_high':ci[1].item(),
                           'restricted_delay':delay.item(),'delay_low':di[0].item(),'delay_high':di[1].item()})
    write_csv(out/'diagnostic_usage.csv',checks)


def main():
    root=Path(__file__).resolve().parents[1]
    episodes=pd.read_parquet(root/'results/episodes.parquet').to_dict('records')
    steps=pd.read_parquet(root/'results/steps.parquet').to_dict('records')
    out=root/'figures/data';out.mkdir(parents=True,exist_ok=True)
    effects,guards=primary_tables(episodes,steps,out)
    other_tables(episodes,out)
    claims={'confirmatory':effects,'specificity_guards':guards,
            'memory_15_percent_supported':effects[0]['relative_low']>=.15,
            'all_specificity_guards_pass':all(g['guard_passes'] for g in guards),
            'feedback_specificity_guards_pass':all(g['guard_passes'] for g in guards if g['method_a']=='feedback'),
            'n_episodes':len(episodes),'n_steps':len(steps),'generated_calls':int(tensor([r['generated'] for r in steps]).sum().item()),
            'invalid_calls':int(tensor([r['invalid'] for r in steps]).sum().item())}
    (root/'results/claims.json').write_text(json.dumps(claims,indent=2)+'\n')
    print(json.dumps(claims,indent=2),flush=True)

if __name__=='__main__': main()
