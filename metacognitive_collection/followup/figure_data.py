"""CUDA-derived figure tables and prespecified case selection for the follow-up."""
import gzip
import hashlib
import json
import shutil
from collections import defaultdict
from pathlib import Path

import pandas as pd
import torch

from analysis.statistics import tensor, mean_interval
from followup.data import RealData
from followup.report import write_csv
from followup.run import ROOT

RESULTS=ROOT/'followup/results/evaluation'
OUT=ROOT/'followup/figures/data'
CORE=('bed_recent','feedback','paced','segmented')


def interval(values):
    mean,ci,_=mean_interval(tensor(values),seed=91823,samples=4000)
    return {'n':len(values),'mean':mean.item(),'low':ci[0].item(),'high':ci[1].item()}


def curve(rows, x, fields, unit='world'):
    groups=defaultdict(list)
    for r in rows: groups[(r['method'],r[x])].append(r)
    output=[]
    for (method,point),records in sorted(groups.items()):
        for field in fields:
            if unit=='world': values=[r[field] for r in records]
            else:
                by_unit=defaultdict(list)
                for r in records: by_unit[r[unit]].append(r[field])
                values=[tensor(v).mean().item() for v in by_unit.values()]
            output.append({'method':method,x:point,'metric':field,'unit':unit,**interval(values)})
    return output


def paired_case(rows, mode):
    left={r['seed']:r for r in rows if r['method']=='segmented'}
    right={r['seed']:r for r in rows if r['method']=='bed_recent'}
    seeds=sorted(left)
    metric='post_brier' if mode=='synthetic' else 'after_warmup_brier'
    difference=tensor([left[s][metric]-right[s][metric] for s in seeds])
    median=torch.quantile(difference,.5)
    selected=int((difference-median).abs().argmin().item())
    worst=int(difference.argmax().item())
    return [(seeds[i],difference[i].item()) for i in (selected,worst)]


def trace(run,seed,regime,real_data):
    result={'run':run,'seed':seed,'regime':regime,'arms':{}}
    for method in CORE:
        folder=ROOT/'followup/runs'/run/f'{regime}_{seed}_{method}'
        arm={'summary':json.loads((folder/'summary.json').read_text())}
        for name in ('agent','evaluation'):
            with gzip.open(folder/f'{name}.jsonl.gz','rt') as stream:
                arm[name]=[json.loads(line) for line in stream]
        result['arms'][method]=arm
    summary=result['arms']['segmented']['summary']
    if summary['domain']=='real':
        start,stop=summary['window']['start_row'],summary['window']['stop_row']
        result['native_encoded']=real_data.encoded[start:stop].tolist()
        result['native_values']=real_data.raw[start:stop].tolist()
        result['timestamps']=[str(v) for v in real_data.times.iloc[start:stop]]
    return result


def decision_example(record):
    arm=record['arms']['segmented']
    onset=arm['summary']['event_epoch']
    candidates=[r for r in arm['agent'] if r['epoch']>=onset and r['action']==3]
    row=candidates[0] if candidates else arm['agent'][min(onset+12,len(arm['agent'])-1)]
    trace=row['trace'];text=['# Reproducible follow-up decision example','',
        f"Prespecified median-effect synthetic drift world {record['seed']}, epoch {row['epoch']}. The displayed onset is evaluator metadata and is not supplied to the policy.",'',
        f"Executed rule: `{trace['selection_rule']}`. Selected source: {'ABCD'[row['action']] if row['action']>=0 else 'wait'}.",'',
        f"Remaining energy/bandwidth/active allowance: {row['view']['remaining']}. Pacing credit: {trace.get('pacing_credit')}. Released/used checks: {trace.get('released_checks')}/{trace.get('used_checks')}.",'',
        '| Source | State information | Diagnostic information | Score | Hard feasible | Paced feasible | Why / why not |',
        '| --- | ---: | ---: | ---: | --- | --- | --- |']
    for s,name in enumerate('ABCD'):
        if row['action']==s: reason=trace['selection_rule']
        elif not trace['hard_feasible'][s]: reason='Hard availability, timing, duplicate, or budget constraint'
        elif not trace['feasible'][s]: reason='Pacing credit, check release, or protected verification resources'
        elif trace['check_due']: reason='Released verification takes precedence over information ranking'
        else: reason='Lower feasible information score'
        text.append(f"| {name} | {trace['world_gain'][s]:.6f} | {trace['diagnostic_gain'][s]:.6f} | {trace['score'][s]:.6f} | {trace['hard_feasible'][s]} | {trace['feasible'][s]} | {reason} |")
    text+=['',f"Generated revision (a recorded model output, not proof of internal reasoning): {row['revision']}",'',
           'The full prompt, retained reports, generated response, hypothesis summary, numerical trace, and evaluator record accompany this example. Constraint overrides explain why the highest hypothetical information score need not be selected.']
    target=ROOT/'followup/results/decision_example.md'
    target.write_text('\n'.join(text)+'\n')


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    episodes=pd.read_parquet(RESULTS/'episodes.parquet').to_dict('records')
    steps=pd.read_parquet(RESULTS/'steps.parquet').to_dict('records')
    lookup={(r['run'],r['seed'],r['method']):r for r in episodes}
    for r in steps:
        e=lookup[(r['run'],r['seed'],r['method'])]
        r['date']=e.get('date')
        r['issued_check']=float(r['action']==3)
        r['issued_request']=float(r['action']>=0)
    for name in ('summary','synthetic_effects','specificity_guards','native_real_effects',
                 'component_effects','stress_effects','real_sensitivity'):
        shutil.copy2(RESULTS/f'{name}.csv',OUT/f'{name}.csv')
    primary=[r for r in steps if r['condition']=='synthetic_primary' and r['method'] in CORE]
    corrupt=[r for r in primary if r['regime'] in ('drift','false_reports')]
    write_csv(OUT/'synthetic_time.csv',curve([r for r in corrupt if -10<=r['relative_epoch']<36],
              'relative_epoch',('brier',)))
    write_csv(OUT/'synthetic_budget.csv',curve(corrupt,'epoch',('energy_remaining','issued_check','issued_request','held')))
    native=[r for r in steps if r['condition']=='real_native']
    write_csv(OUT/'real_time.csv',curve(native,'epoch',('brier',),'date'))
    dates=defaultdict(list)
    for r in episodes:
        if r['domain']=='real': dates[(r['condition'],r['date'],r['method'])].append(r)
    date_table=[]
    for (condition,date,method),rows in sorted(dates.items()):
        date_table.append({'condition':condition,'date':date,'method':method,'windows':len(rows),
                           'brier':tensor([r['after_warmup_brier'] for r in rows]).mean().item()})
    write_csv(OUT/'real_dates.csv',date_table)
    real_means=[]
    for condition in ('real_native','real_drift','real_reversal'):
        for method in CORE:
            values=[r['brier'] for r in date_table if r['condition']==condition and r['method']==method]
            real_means.append({'condition':condition,'method':method,**interval(values)})
    write_csv(OUT/'real_means.csv',real_means)
    repeated=defaultdict(list)
    for r in steps:
        if r['condition']=='repeated' and r['regime'] in ('drift','false_reports') and 0<=r['relative_epoch']<200:
            cycle=int(r['relative_epoch']//40)
            if r['relative_epoch']%40<24: repeated[(r['method'],r['seed'],cycle)].append(r['brier'])
    repeated_rows=[{'method':m,'seed':s,'cycle':c+1,'brier':tensor(v).mean().item()}
                   for (m,s,c),v in repeated.items()]
    write_csv(OUT/'repeated_cycles.csv',curve(repeated_rows,'cycle',('brier',)))
    validity=[]
    for method in sorted({r['method'] for r in episodes}):
        rows=[r for r in episodes if r['method']==method]
        calls=int(tensor([r['generation_calls'] for r in rows]).sum().item())
        invalid=int(tensor([r['invalid_outputs'] for r in rows]).sum().item())
        validity.append({'method':method,'episodes':len(rows),'generations':calls,'invalid':invalid,
                         'invalid_fraction':invalid/calls,'allocated_seconds':tensor([r['allocated_batch_seconds'] for r in rows]).mean().item(),
                         'policy_seconds':tensor([r['policy_wall_seconds'] for r in rows]).mean().item()})
    write_csv(OUT/'validity.csv',validity)
    real_data=RealData()
    synthetic=[r for r in episodes if r['condition']=='synthetic_primary' and r['regime']=='drift' and r['seed']%3==0]
    selected,_=paired_case(synthetic,'synthetic')
    native_rows=[r for r in episodes if r['condition']=='real_native' and r['natural_state_transitions']>0]
    median,worst=paired_case(native_rows,'real')
    selections={}
    for name,run,regime,case in (
        ('synthetic_median','evaluation_primary_v1','drift',selected),
        ('real_median','evaluation_real_native_v1','real_native',median),
        ('real_worst','evaluation_real_native_v1','real_native',worst)):
        seed,effect=case
        record=trace(run,seed,regime,real_data)
        if name=='synthetic_median': decision_example(record)
        record['selection']={'name':name,'segmented_minus_recent':effect,
                             'rule':json.loads((ROOT/'followup/protocol.json').read_text())['illustrations']['synthetic' if name.startswith('synthetic') else 'real']}
        (OUT/f'{name}.json').write_text(json.dumps(record,indent=2)+'\n')
        selections[name]={'seed':seed,'effect':effect}
    (OUT/'case_selection.json').write_text(json.dumps(selections,indent=2)+'\n')
    for name in ('calibration.json','split_manifest.json'):
        shutil.copy2(ROOT/'followup/data'/name,OUT/name)
    manifest={'statistical_device':'CUDA','script_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'protocol_sha256':hashlib.sha256((ROOT/'followup/protocol.json').read_bytes()).hexdigest(),
              'inputs':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in (RESULTS/'episodes.parquet',RESULTS/'steps.parquet')},
              'outputs':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in OUT.iterdir() if p.is_file() and p.name!='manifest.json'}}
    (OUT/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
    print(json.dumps({'status':'figure data complete','cases':selections}),flush=True)


if __name__=='__main__': main()
