"""Produce compact, auditable tables from immutable run records (CUDA reductions)."""
import argparse
import csv
import gzip
import hashlib
import json
from pathlib import Path
import pandas as pd
import torch
from .statistics import tensor, sustained_recovery

def read_lines(path):
    with gzip.open(path,'rt') as stream:
        return [json.loads(line) for line in stream]

def extract_run(root,run_id,condition=None):
    folder=root/'runs'/run_id
    manifest=json.loads((folder/'manifest.json').read_text())
    completion=json.loads((folder/'complete.json').read_text())
    if manifest['arguments']['phase']!='development':
        protocol=json.loads((root/'preregistration.json').read_text())
        task=next(t for t in protocol['schedule'] if t['run_id']==run_id)
        from src.config import Scenario, REGIMES
        if manifest['source_sha256']!=protocol['source_sha256']:
            raise ValueError(f'{run_id}: source differs from frozen protocol')
        if manifest['config']!=Scenario(**task['config']).to_dict():
            raise ValueError(f'{run_id}: configuration differs from frozen protocol')
        for field in ('seeds','methods','bed_threshold'):
            if manifest['arguments'][field]!=task[field]: raise ValueError(f'{run_id}: {field} differs from freeze')
        if manifest['arguments']['regimes']!=task.get('regimes',','.join(REGIMES)) or manifest['arguments']['batch_episodes']!=protocol['batch_size']:
            raise ValueError(f'{run_id}: coverage or batching differs from freeze')
        snapshot_hash=hashlib.sha256()
        for source in sorted((folder/'source_snapshot').glob('*.py')):
            snapshot_hash.update(source.name.encode());snapshot_hash.update(source.read_bytes())
        if snapshot_hash.hexdigest()!=protocol['source_sha256']: raise ValueError(f'{run_id}: source snapshot mismatch')
        for relative,digest in protocol['model_file_sha256'].items():
            if hashlib.sha256((root/relative).read_bytes()).hexdigest()!=digest: raise ValueError('Frozen model resource changed')
    condition=condition or run_id
    summaries,steps,forecasts=[],[],[]
    hashes={}
    for p in [folder/'manifest.json',folder/'complete.json',*sorted((folder/'source_snapshot').glob('*.py'))]:
        hashes[str(p.relative_to(root))]=hashlib.sha256(p.read_bytes()).hexdigest()
    for path in sorted(folder.glob('*/summary.json')):
        summary=json.loads(path.read_text())
        agent=read_lines(path.parent/'agent.jsonl.gz')
        evaluation=read_lines(path.parent/'evaluation.jsonl.gz')
        if len(agent)!=len(evaluation) or len(agent)!=summary['horizon']:
            raise ValueError(f'Incomplete episode: {path}')
        loss=tensor([r['brier'] for r in evaluation])
        onset=summary['event_epoch']
        post=loss[onset:onset+24]
        recovery,censor=sustained_recovery(loss,onset)
        common={'run_id':run_id,'condition':condition,'regime':summary['regime'],
                'method':summary['method'],'seed':summary['world_seed']}
        ids=set()
        for a,v in zip(agent,evaluation):
            if a['epoch']!=v['epoch']: raise ValueError('Epoch mismatch')
            b=tensor(a['belief'])
            cause=b.sum(0)
            step={**common,'epoch':a['epoch'],'onset':onset,'relative_epoch':a['epoch']-onset,
                  'true_state':v['true_state'],'probability_one':v['probability_one'],'brier':v['brier'],
                  'action':a['action'],'gate':a['trace']['gate'],'control_gate':a['trace'].get('control_gate',a['trace']['gate']),
                  'selection_rule':a['trace'].get('selection_rule','legacy'), 'reopening':a.get('reopening',0),
                  'fault_probability':cause[2:6].sum().item(),
                  'world_change_probability':cause[1].item(),'unresolved_probability':cause[-1].item(),
                  'remaining_energy':a['view']['remaining'][0],'remaining_bandwidth':a['view']['remaining'][1],
                  'remaining_active':a['view']['remaining'][2],'invalid':a['parse_error'] is not None,
                  'energy_spent_before':summary['config']['energy']*summary['config']['budget_scale']-a['view']['remaining'][0],
                  'bandwidth_spent_before':summary['config']['bandwidth']*summary['config']['budget_scale']-a['view']['remaining'][1],
                  'generated':a['generation']['text'] is not None,
                  'prompt_tokens':a['generation']['prompt_tokens'],'output_tokens':a['generation']['output_tokens'],
                  'allocated_inference_seconds':a['generation']['batch_seconds']/a['generation']['batch_size']}
            feedback=(a['baseline_filter'] or {}).get('feedback') or {}
            step['common_error']=feedback.get('common_error',0)
            step['effective_half_life']=feedback.get('effective_half_life',summary['config']['bed_half_life'])
            for s in range(4):
                step[f'residual_{s}']=a['trace']['source_excess_error'][s]
            steps.append(step)
            for observation in a['view']['observations']:
                if observation['id'] in ids: continue
                ids.add(observation['id'])
                if observation['reading'] is not None:
                    forecasts.append({**common,**observation})
        local=steps[-len(agent):]
        fp=tensor([s['fault_probability'] for s in local])[onset:onset+24]
        pp=tensor([s['probability_one'] for s in local])[onset:onset+24]
        zz=tensor([s['true_state'] for s in local])[onset:onset+24]
        confidence_wrong=((pp>=.9)&(zz==0))|((pp<=.1)&(zz==1))
        row={**common,'horizon':len(loss),'onset':onset,'post_brier':post.mean().item(),
             'pre_brier':loss[:onset].mean().item(),'mean_brier':loss.mean().item(),
             'recovery_time':recovery,'censor':censor,
             'restricted_recovery_35':min(recovery if recovery is not None else 35,35),
             'false_fault_fraction':(fp>=.5).double().mean().item() if summary['regime'] in ('stable','world_change') else None,
             'confident_wrong_fraction':confidence_wrong.double().mean().item(),
             'unresolved_probability':tensor([s['unresolved_probability'] for s in local])[onset:onset+24].mean().item(),
             'invalid_outputs':summary['invalid_outputs'],'generation_calls':int(tensor([s['generated'] for s in local]).sum().item()),
             'output_tokens':tensor([s['output_tokens'] for s in local]).sum().item(),
             'allocated_inference_seconds':summary['allocated_batch_seconds'],
             'energy_spent':summary['resources_spent'][0],'bandwidth_spent':summary['resources_spent'][1],
             'active_spent':summary['resources_spent'][2],'diagnostic_count':summary['diagnostic_count'],
             'first_post_diagnostic_delay':summary['first_post_diagnostic_delay'],
             'budget_scale':summary['config']['budget_scale'],'missing':summary['config']['missing'],
             'mean_gate':tensor([s['gate'] for s in local]).mean().item(),
             'active_gate_fraction':(tensor([s['gate'] for s in local])>summary['config']['diagnostic_floor']+1e-4).double().mean().item(),
             'mean_reopening':tensor([s['reopening'] for s in local]).mean().item(),
             'diagnostic_dependence':summary['config']['diagnostic_dependence'],'belief_period':summary['config']['belief_period'],
             'empty_filters':int(tensor([bool(a['baseline_filter'] and a['baseline_filter'].get('empty_filter')) for a in agent]).sum().item())}
        for s,count in enumerate(summary['source_counts']): row[f'count_{s}']=count
        if summary['config']['repeated']:
            for cycle in range(5):
                start=onset+40*cycle
                row[f'cycle_{cycle+1}_brier']=loss[start:start+24].mean().item()
        summaries.append(row)
        for name in ('summary.json','agent.jsonl.gz','evaluation.jsonl.gz'):
            hashes[str((path.parent/name).relative_to(root))]=hashlib.sha256((path.parent/name).read_bytes()).hexdigest()
    expected=len(__import__('src.runner',fromlist=['parse_seeds']).parse_seeds(manifest['arguments']['seeds']))*len(manifest['arguments']['regimes'].split(','))*len(manifest['arguments']['methods'].split(','))
    if len(summaries)!=expected or completion['episodes']!=expected:
        raise ValueError(f'{run_id}: expected {expected} complete episodes, found {len(summaries)}')
    from src.config import REGIMES
    from src.runner import parse_seeds
    expected_keys={(regime,seed+REGIMES.index(regime)*100000,method)
                   for seed in parse_seeds(manifest['arguments']['seeds'])
                   for regime in manifest['arguments']['regimes'].split(',')
                   for method in manifest['arguments']['methods'].split(',')}
    observed_keys={(r['regime'],r['seed'],r['method']) for r in summaries}
    if observed_keys!=expected_keys: raise ValueError(f'Incorrect world/method coverage: {run_id}')
    telemetry=[]
    if (folder/'telemetry.jsonl').exists():
        telemetry=[json.loads(s) for s in (folder/'telemetry.jsonl').read_text().splitlines()]
        hashes[str((folder/'telemetry.jsonl').relative_to(root))]=hashlib.sha256((folder/'telemetry.jsonl').read_bytes()).hexdigest()
    energy=None
    if len(telemetry)>1:
        energy=torch.trapezoid(tensor([s['watts'] for s in telemetry]),tensor([s['unix'] for s in telemetry])).item()
    audit={'run_id':run_id,'condition':condition,'episodes':len(summaries),'steps':len(steps),
           'manifest':manifest,'gross_gpu_joules':energy,'file_sha256':hashes}
    return summaries,steps,forecasts,audit

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--catalog',required=True)
    parser.add_argument('--destination',default='results')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    catalog=json.loads(Path(args.catalog).read_text())
    summaries,steps,forecasts,audits=[],[],[],[]
    for item in catalog:
        a,b,c,d=extract_run(root,item['run_id'],item.get('condition'))
        summaries+=a;steps+=b;forecasts+=c;audits.append(d)
        print(json.dumps({'extracted':item['run_id'],'episodes':len(a)}),flush=True)
    output=root/args.destination
    output.mkdir(parents=True,exist_ok=True)
    for name,rows in [('episodes',summaries),('steps',steps),('sensor_forecasts',forecasts)]:
        pd.DataFrame(rows).to_parquet(output/f'{name}.parquet',index=False)
    (output/'audit_manifest.json').write_text(json.dumps(audits,indent=2)+'\n')
    checks={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in output.glob('*.parquet')}
    probe=output/'same_history_probes.jsonl.gz'
    if probe.exists(): checks[probe.name]=hashlib.sha256(probe.read_bytes()).hexdigest()
    (output/'checksums.json').write_text(json.dumps(checks,indent=2)+'\n')

if __name__=='__main__': main()
