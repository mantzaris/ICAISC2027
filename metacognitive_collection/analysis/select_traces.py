"""Apply the prospectively fixed median-effect and worst-effect illustration rules."""
import gzip
import hashlib
import json
from pathlib import Path
import pandas as pd
import torch
from .statistics import tensor

def main():
    root=Path(__file__).resolve().parents[1]
    frame=pd.read_parquet(root/'results/episodes.parquet')
    frame=frame[(frame.condition=='primary')&(frame.regime=='drift')&(frame.seed%3==0)]
    p=frame.pivot(index='seed',columns='method',values='post_brier').sort_index()
    effect=tensor(p.feedback.tolist())-tensor(p.bed_recent.tolist())
    median=torch.quantile(effect,.5)
    selections={'representative':int(p.index[(effect-median).abs().argmin().item()]),
                'worst_effect':int(p.index[effect.argmax().item()])}
    for name,seed in selections.items():
        arms={}
        for method in ('feedback','bed_recent'):
            folder=root/'runs/eval_primary'/f'drift_{seed}_{method}'
            with gzip.open(folder/'agent.jsonl.gz','rt') as stream: rows=[json.loads(line) for line in stream]
            with gzip.open(folder/'evaluation.jsonl.gz','rt') as stream: truth=[json.loads(line) for line in stream]
            arms[method]={'agent':rows,'evaluation':truth,'summary':json.loads((folder/'summary.json').read_text())}
        onset=arms['feedback']['summary']['event_epoch']
        rows=arms['feedback']['agent']
        diagnostics=[r['epoch'] for r in rows if r['epoch']>=onset and r['action']==3]
        epoch=diagnostics[0] if diagnostics else onset+int(tensor([r['trace']['source_excess_error'] for r in rows[onset:onset+24]]).max(1).values.argmax().item())
        result={'rule':'Drift, faulty fast source A; nearest median paired feedback-minus-bed_recent post-event Brier; seed breaks ties. Worst effect is largest difference in the same stratum.',
                'seed':seed,'onset':onset,'decisive_epoch':epoch,'median_effect':median.item(),
                'paired_effect':effect[list(p.index).index(seed)].item(),'arms':arms}
        (root/'figures/data'/f'{name}_trace.json').write_text(json.dumps(result,indent=2)+'\n')

if __name__=='__main__': main()
