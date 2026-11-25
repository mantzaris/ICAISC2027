"""Descriptive spending landmarks and forecast calibration, with CUDA reductions."""
import json
from pathlib import Path
import pandas as pd
import torch
from .statistics import tensor, mean_interval
from .report import write_csv, paired, aggregate, CORRUPT

def main():
    root=Path(__file__).resolve().parents[1];out=root/'figures/data'
    steps=pd.read_parquet(root/'results/steps.parquet')
    rows=[]
    for (method,regime,seed),frame in steps[steps.condition=='primary'].groupby(['method','regime','seed']):
        frame=frame.sort_values('epoch');frame=frame[frame.relative_epoch>=0]
        spending=tensor(frame.energy_spent_before.tolist());spending-=spending[0].clone()
        losses=tensor(frame.brier.tolist());times=tensor(frame.relative_epoch.tolist())
        for threshold in (8,16,24,32):
            eligible=torch.nonzero(spending>=threshold).flatten()
            i=int(eligible[0].item()) if len(eligible) else len(spending)-1
            rows.append({'method':method,'regime':regime,'seed':seed,'threshold':threshold,
                         'landmark_brier':losses[i].item(),'elapsed':times[i].item(),
                         'reached':int(bool(len(eligible))),'incremental_spent':spending[i].item()})
    write_csv(out/'spending_landmarks_individual.csv',rows)
    write_csv(out/'spending_landmarks.csv',aggregate(rows,['method','regime','threshold'],['landmark_brier','elapsed','reached','incremental_spent']))
    forecasts=pd.read_parquet(root/'results/sensor_forecasts.parquet')
    calibration=[]
    for method,frame in forecasts[forecasts.condition=='primary'].groupby('method'):
        q=tensor(frame.forecast_probability_one.tolist());y=tensor(frame.reading.tolist())
        bins=(q*10).long().clamp_max(9)
        for b in range(10):
            mask=bins==b
            if not bool(mask.any().item()): continue
            calibration.append({'method':method,'bin':b,'n_readings':int(mask.sum().item()),
                                'forecast_mean':q[mask].mean().item(),'outcome_mean':y[mask].mean().item(),
                                'brier':(q[mask]-y[mask]).square().mean().item()})
    write_csv(out/'sensor_calibration.csv',calibration)
    probe=root/'results/same_history_probes.jsonl.gz'
    if probe.exists():
        import gzip
        with gzip.open(probe,'rt') as stream: raw=[json.loads(line) for line in stream]
        groups={}
        for row in raw: groups.setdefault((row['method'],row['regime'],row['seed']),[]).append(row)
        compact=[]
        for (method,regime,seed),records in groups.items():
            compact.append({'method':method,'regime':regime,'seed':seed,'post_brier':tensor([r['brier'] for r in records]).mean().item()})
        write_csv(out/'same_history_effects.csv',[paired(compact,'attributed',method,regimes=['stable','world_change','drift','false_reports']) for method in ('aggregate','shuffled')])
        by_key={(r['seed'],r['offset'],r['method']):r for r in raw}
        action_rows=[]
        for method in ('aggregate','shuffled'):
            changes=[by_key[(r['seed'],r['offset'],method)]['action']!=r['action'] for r in raw if r['method']=='attributed']
            action_rows.append({'comparator':method,'histories':len(changes),'action_change_fraction':tensor(changes).mean().item()})
        write_csv(out/'same_history_actions.csv',action_rows)

if __name__=='__main__': main()
