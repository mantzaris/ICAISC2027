"""Additional descriptive real-transition audit; never changes primary claims."""
import json
from collections import defaultdict
from pathlib import Path

import pandas as pd
import torch

from analysis.statistics import tensor
from followup.report import write_csv

ROOT=Path(__file__).resolve().parents[1]


def main():
    out=ROOT/'followup/results/evaluation'
    episodes=pd.read_parquet(out/'episodes.parquet')
    episodes=episodes[episodes.condition=='real_native'].to_dict('records')
    steps=pd.read_parquet(out/'steps.parquet')
    steps=steps[steps.condition=='real_native']
    groups={(int(seed),method):frame.sort_values('epoch') for (seed,method),frame in steps.groupby(['seed','method'])}
    windows=[]
    for episode in episodes:
        frame=groups[(episode['seed'],episode['method'])]
        truth=tensor(frame.true_state.tolist());p=tensor(frame.probability_one.tolist())
        changed=bool((truth[16:]!=truth[15:-1]).any().item())
        confident=((p>=.9)&(truth==0))|((p<=.1)&(truth==1))
        windows.append({'seed':episode['seed'],'date':episode['date'],'method':episode['method'],
                        'group':'transition_after_warmup' if changed else 'no_transition_after_warmup',
                        'brier':episode['after_warmup_brier'],
                        'confident_error_fraction':confident[16:].double().mean().item()})
    by_date=defaultdict(list)
    for r in windows: by_date[(r['group'],r['date'],r['method'])].append(r)
    dates=[]
    for (group,date,method),rows in sorted(by_date.items()):
        dates.append({'group':group,'date':date,'method':method,'windows':len(rows),
                      'brier':tensor([r['brier'] for r in rows]).mean().item(),
                      'confident_error_fraction':tensor([r['confident_error_fraction'] for r in rows]).mean().item()})
    summary=[]
    for group in ('transition_after_warmup','no_transition_after_warmup'):
        for method in ('bed_recent','feedback','paced','segmented'):
            rows=[r for r in dates if r['group']==group and r['method']==method]
            if not rows: continue
            summary.append({'group':group,'method':method,'recording_dates':len(rows),
                            'windows':sum(r['windows'] for r in rows),
                            'equal_date_brier':tensor([r['brier'] for r in rows]).mean().item(),
                            'equal_date_confident_error_fraction':tensor([r['confident_error_fraction'] for r in rows]).mean().item()})
    # Separate folder keeps the prespecified evaluation checksums immutable.
    target=ROOT/'followup/results/real_transition_diagnostic';target.mkdir(exist_ok=True)
    write_csv(target/'windows.csv',windows);write_csv(target/'dates.csv',dates);write_csv(target/'summary.csv',summary)
    (target/'scope.json').write_text(json.dumps({'scope':'Additional descriptive diagnostic, outside the frozen confirmatory families.',
        'planned_utc':'2026-11-26T02:04:00+00:00',
        'rule':'Native windows grouped by any ground-truth occupancy transition at epochs 16--63; average windows within date, then dates equally.',
        'limitations':'Outcome-defined descriptive subgroups; few dates and one room. No significance claim or change to primary success criteria.',
        'statistical_device':'CUDA'},indent=2)+'\n')
    print(json.dumps(summary,indent=2))


if __name__=='__main__': main()
