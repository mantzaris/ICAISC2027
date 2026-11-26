"""Replay follow-up decisions from saved generations, including real recordings."""
import argparse
import gzip
import hashlib
import json
import time
from pathlib import Path

import torch
from transformers import AutoTokenizer

from src.config import Scenario
from src.model import AGE_BINS
from src.simulator import World
from followup.data import RealData, RealWorld
from followup.model import FollowupModel
from followup.policies import FollowupEpisode, Options, step
from followup.run import ROOT, code_hashes, specs_for


def close(left,right,label,tolerance=1e-5):
    a,b=torch.as_tensor(left,device='cuda',dtype=torch.float64),torch.as_tensor(right,device='cuda',dtype=torch.float64)
    assert a.shape==b.shape,(label,a.shape,b.shape)
    delta=(a-b).abs().max().item() if a.numel() else 0.
    if delta>tolerance: raise AssertionError(f'{label}: {delta}')
    return delta


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--schedule',default='followup/configs/evaluation.json')
    parser.add_argument('--output',default='followup/results/replay.json')
    args=parser.parse_args()
    tasks=json.loads(Path(args.schedule).read_text())
    data=RealData()
    model=FollowupModel.__new__(FollowupModel)
    model.tokenizer=AutoTokenizer.from_pretrained((ROOT/'.runtime/model_path.txt').read_text().strip())
    model.calibration=json.loads((ROOT/'followup/data/calibration.json').read_text())
    totals={'episodes':0,'decisions':0,'prompt_checks':0,'invalid_outputs':0,'max_numeric_difference':0.,
            'absolute_numeric_tolerance':1e-5,'actions_and_prompt_hashes':'exact',
            'history_replay':'Verified forecast arrays, then reused exact logged committed decimals for future prompt bytes.',
            'scope':'Recorded-generation replay of the separate follow-up, including real and semi-synthetic inputs.'}
    start=time.time()
    for task in tasks:
        folder=ROOT/'followup/runs'/task['run_id']
        manifest=json.loads((folder/'manifest.json').read_text())
        assert manifest['task']==task
        if manifest['code_hashes']!=code_hashes(): raise RuntimeError('Replay implementation differs from run snapshot')
        expected={(1700000+s['window_id'] if isinstance(s,dict) else s,r,m) for s,r,m in specs_for(task,data)}
        observed=set()
        likelihood=json.loads((ROOT/manifest['likelihood']['path']).read_text())
        p=torch.tensor(likelihood['probabilities'],device='cuda').reshape(len(AGE_BINS),4,2,7).clamp(1e-6,1-1e-6)
        model.table=torch.stack((1-p,p),-1)
        for path in sorted(folder.glob('*/agent.jsonl.gz')):
            summary=json.loads((path.parent/'summary.json').read_text())
            key=(summary['world_seed'],summary['regime'],summary['method'])
            assert key in expected and key not in observed
            observed.add(key)
            config=Scenario(**summary['config'])
            if summary['domain']=='real': world=RealWorld(summary['window'],summary['regime'],config,data)
            else: world=World(summary['world_seed'],summary['regime'],config)
            e=FollowupEpisode(world,summary['method'],Options(**task.get('options',{})))
            with gzip.open(path,'rt') as stream, gzip.open(path.parent/'evaluation.jsonl.gz','rt') as eval_stream:
                lines=list(stream);eval_lines=list(eval_stream)
                assert len(lines)==len(eval_lines)==config.horizon
                for epoch,(line,eval_line) in enumerate(zip(lines,eval_lines)):
                    old=json.loads(line); truth=json.loads(eval_line)
                    assert old['epoch']==truth['epoch']==epoch
                    e.epoch=old['epoch'];e.receive()
                    assert e.policy_view()==old['view'],f'{path}: public view'
                    generation=old['generation']
                    if generation['text'] is not None:
                        prompt=model.chat(model.messages(e))
                        assert hashlib.sha256(prompt.encode()).hexdigest()==generation['prompt_sha256'],f'{path}: prompt'
                        totals['prompt_checks']+=1
                    new,probability=step(e,model,generation)
                    assert new['parse_error']==old['parse_error']
                    assert new['action']==old['action'],f'{path}:{e.epoch}: action'
                    assert new['revision']==old['revision'] and new['evidence']==old['evidence']
                    for key in ('belief','base_belief','reopening'):
                        totals['max_numeric_difference']=max(totals['max_numeric_difference'],close(new[key],old[key],key))
                    for key,value in new['trace'].items():
                        if isinstance(value,str): assert value==old['trace'][key],key
                        else:
                            totals['max_numeric_difference']=max(totals['max_numeric_difference'],close(value,old['trace'][key],f'{path.parent.name}:{e.epoch}:{key}'))
                    actual_truth=e.world.evaluator(e.epoch)
                    assert actual_truth['true_state']==truth['true_state']
                    close(probability,truth['probability_one'],'state probability')
                    close((probability-actual_truth['true_state']).square(),truth['brier'],'Brier')
                    # Verify recomputed forecasts above, then replay the exact committed
                    # decimals so harmless FP32 roundoff cannot alter prompt bytes.
                    if new['action']>=0: e.request(new['action'],old['trace']['forecast_one'][new['action']],old['forecast_id'])
                    assert bool((e.resources>=-1e-6).all().item())
                    totals['invalid_outputs']+=new['parse_error'] is not None
                    totals['decisions']+=1
            close(e.initial_resources-e.resources,summary['resources_spent'],'spent resources')
            totals['episodes']+=1
        assert observed==expected
        print(json.dumps({'replayed':task['run_id'],**totals}),flush=True)
    if all(task['phase']=='evaluation' for task in tasks):
        expected=json.loads((ROOT/'followup/protocol.json').read_text())['expected']
        assert totals['episodes']==expected['episodes'] and totals['decisions']==expected['decisions']
        assert totals['prompt_checks']==expected['generations']
    totals.update(status='passed',elapsed_seconds=time.time()-start)
    target=Path(args.output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(json.dumps(totals,indent=2)+'\n')


if __name__=='__main__': main()
