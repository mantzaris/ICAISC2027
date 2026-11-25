"""Frozen same-history provenance probes, separate from rollout performance."""
import copy
import gzip
import json
from pathlib import Path
import torch
from src.config import Scenario
from src.simulator import Episode, World
from src.model import GenerativeModel
from src.memory import parse_belief, memory_record
from src.acquisition import choose, decision_belief

def main():
    root=Path(__file__).resolve().parents[1]
    (root/'results').mkdir(parents=True,exist_ok=True)
    model=GenerativeModel(root,max_sequences=48);model.build_likelihood_table('numeric')
    pending=[]
    for path in sorted((root/'runs/eval_primary').glob('*_attributed/agent.jsonl.gz')):
        summary=json.loads((path.parent/'summary.json').read_text())
        if not 30000<=summary['world_seed']%100000<30012: continue
        with gzip.open(path,'rt') as stream: rows=[json.loads(line) for line in stream]
        cfg=Scenario(**summary['config'])
        for offset in (4,12,20):
            epoch=summary['event_epoch']+offset
            e=Episode(World(summary['world_seed'],summary['regime'],cfg),'attributed')
            for old in rows[:epoch]:
                e.epoch=old['epoch'];e.receive()
                if old['action']>=0: e.request(old['action'],old['trace']['forecast_one'][old['action']],old['forecast_id'])
                e.previous_note=old['revision']
                e.previous_belief=torch.tensor(old['base_belief'],device='cuda')
            e.epoch=epoch;e.receive()
            for method in ('attributed','aggregate','shuffled'):
                other=copy.copy(e);other.method=method
                pending.append((other,offset))
    output=[]
    for start in range(0,len(pending),48):
        batch=pending[start:start+48]
        generations=model.generate_beliefs([e for e,_ in batch])
        for (e,offset),generation in zip(batch,generations):
            error=None
            try:
                base,_,_=parse_belief(generation['text'],e)
                if generation['finish_reason']=='length': raise ValueError('Output hit the generation limit')
            except (ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
                base=e.previous_belief;error=str(exc)
            belief,rho=decision_belief(e,base)
            action,trace=choose(e,belief,model.likelihoods(e))
            if error is not None: action=-1
            truth=e.world.evaluator(e.epoch)['true_state']
            probability=belief[1].sum()
            output.append({'seed':e.world.seed,'regime':e.world.regime,'epoch':e.epoch,'offset':offset,'method':e.method,
                'view':e.policy_view(),'memory':memory_record(e),'generation':generation,'parse_error':error,
                'belief':belief.tolist(),'action':action,'trace':trace,'true_state':truth,
                'brier':float((probability-truth).square().item())})
        print(json.dumps({'probes_complete':len(output),'total':len(pending)}),flush=True)
    assert len(output)==432
    with gzip.open(root/'results/same_history_probes.jsonl.gz','wt') as stream:
        for row in output: stream.write(json.dumps(row)+'\n')

if __name__=='__main__': main()
