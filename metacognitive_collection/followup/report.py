"""CUDA paired follow-up analyses, with recording-date units for real data."""
import argparse
import csv
import gzip
import hashlib
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd
import torch

from analysis.statistics import tensor, mean_interval, paired_effect, holm
from followup.data import RealData
from followup.run import ROOT, specs_for


def write_csv(path, rows):
    if not rows: return
    fields = list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields, lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)


def extract(tasks, output):
    data = RealData()
    episodes, steps, audit = [], [], []
    for task in tasks:
        folder = ROOT/'followup/runs'/task['run_id']
        manifest = json.loads((folder/'manifest.json').read_text())
        assert manifest['task'] == task
        complete = json.loads((folder/'complete.json').read_text())
        specs = specs_for(task, data)
        expected = {(1700000+s['window_id'] if isinstance(s,dict) else s, r, m) for s,r,m in specs}
        observed = set(); hashes = {}
        for path in sorted(folder.glob('*/summary.json')):
            summary = json.loads(path.read_text())
            key = (summary['world_seed'], summary['regime'], summary['method'])
            assert key in expected and key not in observed
            observed.add(key)
            name = path.parent.name
            for p in (path, path.parent/'agent.jsonl.gz', path.parent/'evaluation.jsonl.gz'):
                hashes[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
            with gzip.open(path.parent/'agent.jsonl.gz','rt') as stream:
                agent = [json.loads(line) for line in stream]
            with gzip.open(path.parent/'evaluation.jsonl.gz','rt') as stream:
                evaluation = [json.loads(line) for line in stream]
            assert len(agent) == len(evaluation) == summary['horizon']
            assert [a['epoch'] for a in agent] == list(range(summary['horizon']))
            recorded_loss=tensor([r['brier'] for r in evaluation])
            recomputed=(tensor([r['probability_one'] for r in evaluation])-tensor([r['true_state'] for r in evaluation])).square()
            assert (recorded_loss-recomputed).abs().max().item()<2e-6
            onset=summary['event_epoch']
            assert abs(recorded_loss[onset:onset+24].mean().item()-summary['post_brier'])<2e-6
            generated = [a['generation'] for a in agent if a['generation']['text'] is not None]
            assert len(generated)==(summary['horizon']+summary['config']['belief_period']-1)//summary['config']['belief_period']
            assert sum(a['parse_error'] is not None for a in agent)==summary['invalid_outputs']
            row = {'run': task['run_id'], 'condition': task.get('condition',task['run_id']),
                   'seed': summary['world_seed'], 'method': summary['method'], 'regime': summary['regime'],
                   'domain': summary['domain'], 'horizon': summary['horizon'],
                   **{k:summary[k] for k in ('post_brier','late_brier','followup_brier','mean_brier','after_warmup_brier',
                       'invalid_outputs','diagnostic_count','first_post_diagnostic_delay','natural_state_transitions','policy_wall_seconds')},
                   'nonrecovery': int(summary['recovery_time'] is None),
                   'restricted_recovery_35': summary['recovery_time'] if summary['recovery_time'] is not None else 35,
                   'allocated_batch_seconds': summary['allocated_batch_seconds'],
                   'energy_spent': summary['resources_spent'][0], 'bandwidth_spent': summary['resources_spent'][1],
                   'generation_calls': len(generated),
                   'prompt_tokens': int(tensor([g['prompt_tokens'] for g in generated]).sum().item()),
                   'output_tokens': int(tensor([g['output_tokens'] for g in generated]).sum().item())}
            if 'window' in summary:
                row.update(date=summary['window']['date'], block=summary['window']['block'], window_id=summary['window']['window_id'])
            episodes.append(row)
            for a, ev in zip(agent,evaluation):
                step = {'run':task['run_id'],'condition':row['condition'],'seed':row['seed'],'method':row['method'],
                        'regime':row['regime'],'domain':row['domain'],'epoch':a['epoch'],
                        'relative_epoch':a['epoch']-summary['event_epoch'],'brier':ev['brier'],
                        'probability_one':ev['probability_one'],'true_state':ev['true_state'],'action':a['action'],
                        'energy_remaining':a['view']['remaining'][0],
                        'active_remaining':a['view']['remaining'][2],
                        'held':bool((a['baseline_filter'] or {}).get('held_without_new_evidence',False)),
                        'invalid':a['parse_error'] is not None}
                steps.append(step)
        assert observed == expected and len(observed) == complete['episodes']
        for p in (folder/'manifest.json',folder/'complete.json',folder/'telemetry.jsonl',*sorted((folder/'source_snapshot').glob('*.py'))):
            hashes[str(p.relative_to(ROOT))] = hashlib.sha256(p.read_bytes()).hexdigest()
        readings = [json.loads(line) for line in (folder/'telemetry.jsonl').read_text().splitlines()]
        valid = [r for r in readings if r.get('watts') is not None]
        if len(valid)>1:
            times=tensor([r['unix'] for r in valid]); power=tensor([r['watts'] for r in valid])
            energy=torch.trapezoid(power,times).item()
        else: energy=None
        audit.append({'run':task['run_id'],'episodes':len(observed),'manifest':manifest,'sha256':hashes,'gross_gpu_joules':energy})
    output.mkdir(parents=True,exist_ok=True)
    pd.DataFrame(episodes).to_parquet(output/'episodes.parquet',index=False)
    pd.DataFrame(steps).to_parquet(output/'steps.parquet',index=False)
    (output/'audit.json').write_text(json.dumps(audit,indent=2)+'\n')
    return episodes,steps,audit


def paired(rows, a, b, metric, regimes=None, alpha=.05, unit='world'):
    rows=[r for r in rows if regimes is None or r['regime'] in regimes]
    def values(method):
        records=[r for r in rows if r['method']==method]
        if unit=='world': return {(r['regime'],r['seed']):r[metric] for r in records}
        groups=defaultdict(list)
        for r in records: groups[r[unit]].append(r[metric])
        return {key:tensor(v).mean().item() for key,v in groups.items()}
    left,right=values(a),values(b)
    assert left.keys()==right.keys() and left
    keys=sorted(left)
    return {'method_a':a,'method_b':b,'metric':metric,'unit':unit,'regimes':'+'.join(regimes or sorted({r['regime'] for r in rows})),
            'alpha':alpha,**paired_effect([left[k] for k in keys],[right[k] for k in keys],seed=91823,alpha=alpha)}


def summaries(episodes):
    groups=defaultdict(list)
    for r in episodes: groups[(r['condition'],r['regime'],r['method'])].append(r)
    result=[]
    for (condition,regime,method),rows in sorted(groups.items()):
        for metric in ('post_brier','late_brier','after_warmup_brier','mean_brier','nonrecovery',
                       'diagnostic_count','energy_spent','allocated_batch_seconds','invalid_outputs'):
            mean,ci,_=mean_interval(tensor([r[metric] for r in rows]),seed=91823,samples=4000)
            result.append({'condition':condition,'regime':regime,'method':method,'metric':metric,
                           'n':len(rows),'mean':mean.item(),'low':ci[0].item(),'high':ci[1].item()})
    return result


def evaluate(episodes,steps,audit,out):
    primary=[r for r in episodes if r['condition']=='synthetic_primary']
    contrasts=[(a,b) for a in ('paced','segmented') for b in ('bed_recent','feedback')]
    corrupt=('drift','false_reports')
    effects=[paired(primary,a,b,metric,corrupt,alpha=.05/8) for a,b in contrasts for metric in ('post_brier','late_brier')]
    for r,p in zip(effects,holm([r['p_two_sided'] for r in effects])): r['holm_p']=p
    # Eight one-sided guards: upper 99.375%, from two-sided 98.75% intervals.
    guards=[paired(primary,a,b,'post_brier',[regime],alpha=2*.05/8) for a,b in contrasts for regime in ('stable','world_change')]
    for r in guards: r.update(margin=.02,passes=r['high']<.02)
    native=[r for r in episodes if r['condition']=='real_native']
    real=[paired(native,a,b,'after_warmup_brier',alpha=.05/4,unit='date') for a,b in contrasts]
    for r,p in zip(real,holm([r['p_two_sided'] for r in real])): r['holm_p']=p
    sensitivity=[paired(native,a,b,'after_warmup_brier',alpha=.05,unit=unit) for a,b in contrasts for unit in ('world','block')]
    controls=[r for r in episodes if r['condition']=='ablation']
    pairs=[('paced','paced_no_hold'),('paced','paced_no_pacing'),('segmented','segmented_uniform'),
           ('segmented','segmented_single'),('segmented','segmented_static'),('segmented','segmented_unpaced')]
    components=[paired(controls,a,b,metric,corrupt) for a,b in pairs for metric in ('post_brier','late_brier')]
    stress=[]
    for condition in sorted({r['condition'] for r in episodes}-{'synthetic_primary','ablation','real_native'}):
        rows=[r for r in episodes if r['condition']==condition]
        real_domain=rows[0]['domain']=='real'
        for a,b in contrasts:
            result=paired(rows,a,b,'after_warmup_brier' if real_domain else 'post_brier',
                          None if real_domain else corrupt,unit='date' if real_domain else 'world')
            stress.append(dict(condition=condition,**result))
    success={}
    for method in ('paced','segmented'):
        own=[r for r in effects if r['method_a']==method]
        own_guards=[r for r in guards if r['method_a']==method]
        synthetic=all(r['high']<0 for r in own) and all(r['relative_reduction']>=.1 for r in own if r['metric']=='post_brier') and all(r['passes'] for r in own_guards)
        real_success=all(r['high']<0 for r in real if r['method_a']==method)
        success[method]={'synthetic_success':synthetic,'native_real_success':real_success,'joint_success':synthetic and real_success}
    for name,rows in [('synthetic_effects',effects),('specificity_guards',guards),('native_real_effects',real),
                       ('real_sensitivity',sensitivity),('component_effects',components),('stress_effects',stress)]:
        write_csv(out/(name+'.csv'),rows)
    claim={'success':success,'synthetic_effects':effects,'guards':guards,'native_real_effects':real,
           'episodes':len(episodes),'decisions':len(steps),
           'generations':int(tensor([r['generation_calls'] for r in episodes]).sum().item()),
           'invalid_generations':int(tensor([r['invalid_outputs'] for r in episodes]).sum().item()),
           'scope':'Separate post-first-study follow-up; success criteria frozen before its held-out runs.'}
    (out/'claims.json').write_text(json.dumps(claim,indent=2)+'\n')
    print(json.dumps({'episodes':len(episodes),'success':success},indent=2))


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--schedule',required=True)
    parser.add_argument('--output',required=True);parser.add_argument('--evaluation',action='store_true')
    args=parser.parse_args()
    tasks=json.loads(Path(args.schedule).read_text())
    out=Path(args.output)
    episodes,steps,audit=extract(tasks,out)
    table=summaries(episodes);write_csv(out/'summary.csv',table)
    if args.evaluation: evaluate(episodes,steps,audit,out)
    else:
        print(json.dumps([r for r in table if r['metric'] in ('post_brier','late_brier','after_warmup_brier')],indent=2))
    checks={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in out.iterdir() if p.is_file() and p.name!='checksums.json'}
    (out/'checksums.json').write_text(json.dumps(checks,indent=2)+'\n')


if __name__=='__main__': main()
