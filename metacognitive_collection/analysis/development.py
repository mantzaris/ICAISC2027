"""Summarize development runs on CUDA; never select from evaluation runs."""
import argparse
import gzip
import json
from collections import defaultdict
from pathlib import Path
import torch

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('run_id')
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    folder=root/'runs'/args.run_id
    manifest=json.loads((folder/'manifest.json').read_text())
    assert manifest['arguments']['phase']=='development'
    groups=defaultdict(list)
    for path in sorted(folder.glob('*/summary.json')):
        row=json.loads(path.read_text())
        groups[(row['regime'],row['method'])].append(row)
    results=[]
    for (regime,method),rows in groups.items():
        numeric=torch.tensor([[r['post_brier'],r['invalid_outputs'],r['diagnostic_count'],r['wait_count'],r['allocated_batch_seconds']]+r['source_counts'] for r in rows],device='cuda')
        mean=numeric.mean(0).tolist()
        results.append(dict(regime=regime,method=method,n=len(rows),post_brier=mean[0],invalid=mean[1],diagnostics=mean[2],waits=mean[3],seconds=mean[4],source_counts=mean[5:]))
    report={'run_id':args.run_id,'groups':results}
    print(json.dumps(report,indent=2),flush=True)
    target=root/'development'/f'{args.run_id}.json'
    target.parent.mkdir(exist_ok=True)
    target.write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': main()
