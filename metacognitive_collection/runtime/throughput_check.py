"""Development-only throughput check; no held-out worlds are generated."""
import gzip
import argparse
import json
from pathlib import Path
from types import SimpleNamespace
from dataclasses import replace
from src.config import Scenario
from src.model import GenerativeModel
from src.simulator import Episode, World

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--capacity',type=int,default=48)
    capacity=parser.parse_args().capacity
    root=Path(__file__).resolve().parents[1]
    model=GenerativeModel(root,max_sequences=capacity)
    episodes=[]
    for path in sorted((root/'runs/dev_core_v5').glob('*/agent.jsonl.gz'))[:capacity]:
        with gzip.open(path,'rt') as stream:
            rows=[json.loads(line) for line in stream]
        row=rows[32]
        summary=json.loads((path.parent/'summary.json').read_text())
        # Reconstruct from already-observed development decisions.
        e=Episode(World(summary['world_seed'],summary['regime'],Scenario()),summary['method'])
        for old in rows[:32]:
            e.epoch=old['epoch'];e.receive()
            if old['action']>=0:
                e.request(old['action'],old['trace']['forecast_one'][old['action']],old['forecast_id'])
            e.previous_note=old['revision']
        e.epoch=32;e.receive();episodes.append(e)
    model.generate_beliefs(episodes[:1])
    records=[]
    for repeat in range(2):
        for size in sorted(set((1,8,32,48,capacity))):
            output=model.generate_beliefs(episodes[:size])
            records.append({'batch_size':size,'repeat':repeat,'seconds':output[0]['batch_seconds'],
                            'output_tokens':sum(o['output_tokens'] for o in output),
                            'prompt_tokens':sum(o['prompt_tokens'] for o in output)})
            print(json.dumps(records[-1]),flush=True)
    suffix='' if capacity==48 else f'_{capacity}'
    (root/f'runtime/throughput_check{suffix}.json').write_text(json.dumps(records,indent=2)+'\n')

if __name__=='__main__': main()
