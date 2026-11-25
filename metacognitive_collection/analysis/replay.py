"""Replay every decision from recorded generations, without sampling the LLM again."""
import gzip
import hashlib
import json
import time
from pathlib import Path
import torch
from transformers import AutoTokenizer
from src.config import Scenario
from src.model import GenerativeModel, AGE_BINS
from src.simulator import Episode, World
from src.acquisition import choose, decision_belief
from src.memory import parse_belief, memory_record, prompt_messages
from src.baseline import filtered_belief
from src.baseline_recent import tempered_belief, FEEDBACK_METHODS

def close(a,b,label,tolerance=2e-6):
    x=torch.as_tensor(a,device='cuda',dtype=torch.float64)
    y=torch.as_tensor(b,device='cuda',dtype=torch.float64)
    error=(x-y).abs().max().item() if x.numel() else 0
    if x.shape!=y.shape or error>tolerance: raise AssertionError(f'{label}: {error}')
    return error

def main():
    root=Path(__file__).resolve().parents[1]
    catalog=json.loads((root/'configs/result_catalog.json').read_text())
    tokenizer=AutoTokenizer.from_pretrained((root/'.runtime/model_path.txt').read_text().strip())
    model=GenerativeModel.__new__(GenerativeModel)
    model.tokenizer=tokenizer
    totals={'episodes':0,'decisions':0,'prompt_checks':0,'invalid_outputs':0,'max_numeric_difference':0,
            'scope':'All frozen evaluation episodes; recorded-generation replay, not LLM resampling.'}
    started=time.time()
    for item in catalog:
        folder=root/'runs'/item['run_id']
        manifest=json.loads((folder/'manifest.json').read_text())
        data=json.loads((root/manifest['likelihood']['path']).read_text())
        p=torch.tensor(data['probabilities'],device='cuda').reshape(len(AGE_BINS),4,2,7).clamp(1e-6,1-1e-6)
        model.table=torch.stack((1-p,p),dim=-1)
        for path in sorted(folder.glob('*/agent.jsonl.gz')):
            summary=json.loads((path.parent/'summary.json').read_text())
            e=Episode(World(summary['world_seed'],summary['regime'],Scenario(**summary['config'])),summary['method'])
            with gzip.open(path,'rt') as stream:
                for line in stream:
                    row=json.loads(line);e.epoch=row['epoch'];e.receive()
                    assert e.policy_view()==row['view'], str(path)+' view'
                    assert memory_record(e)==row['memory'], str(path)+' memory'
                    output=row['generation'];error=None
                    try:
                        if output['text'] is not None:
                            prompt=model.chat(prompt_messages(e))
                            assert hashlib.sha256(prompt.encode()).hexdigest()==output['prompt_sha256']
                            totals['prompt_checks']+=1
                            base,note,evidence=parse_belief(output['text'],e)
                        else: base,note,evidence=e.previous_belief,e.previous_note,[]
                        if output['finish_reason']=='length': raise ValueError('Output hit the generation limit')
                    except (ValueError,KeyError,TypeError,json.JSONDecodeError) as exc:
                        base,note,evidence=e.previous_belief,e.previous_note,[];error=str(exc)
                    assert error==row['parse_error']
                    if error is None and e.method in ('bed_recent',)+FEEDBACK_METHODS:
                        base,_=tempered_belief(base,e,model,half_life=e.config.bed_half_life)
                    elif error is None and e.method in ('bed','bed_cost','bed_soft'):
                        base,_=filtered_belief(base,e,model,threshold=manifest['arguments']['bed_threshold'],soft=e.method=='bed_soft')
                    close(base,row['base_belief'],'base')
                    belief,rho=decision_belief(e,base)
                    close(belief,row['belief'],'belief');close(rho,row['reopening'],'rho')
                    action,trace=choose(e,belief,model.likelihoods(e))
                    if error is not None:
                        action=-1;trace['selection_rule']='invalid_output_wait';totals['invalid_outputs']+=1
                    assert action==row['action']
                    for key,value in trace.items():
                        if isinstance(value,str): assert value==row['trace'][key]
                        else:
                            delta=close(value,row['trace'][key],key)
                            totals['max_numeric_difference']=max(totals['max_numeric_difference'],delta)
                    if action>=0: e.request(action,trace['forecast_one'][action],row['forecast_id'])
                    assert bool((e.resources>=0).all().item())
                    e.previous_belief,e.previous_note=base,note
                    totals['decisions']+=1
            close(e.initial_resources-e.resources,summary['resources_spent'],'costs')
            totals['episodes']+=1
        print(json.dumps({'replayed':item['run_id'],**totals}),flush=True)
    totals.update(elapsed_seconds=time.time()-started,status='passed')
    (root/'results/replay_audit.json').write_text(json.dumps(totals,indent=2)+'\n')

if __name__=='__main__': main()
