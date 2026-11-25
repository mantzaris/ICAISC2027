"""A stronger age-discounted likelihood comparator, distinct from original BED-LLM."""
import torch
from src.model import AGE_BINS


def tempered_belief(generated, episode, model, half_life=8):
    candidates=generated>0
    received_ids={o['id'] for o in episode.policy_view()['observations']}
    rows=[o for o in episode.observations if o.observation_id in received_ids and o.value is not None]
    if not rows:
        result=candidates.float()
        return result/result.sum(), {'retained':int(result.sum().item()),'empty_filter':False,'tempered':True}
    ages=torch.tensor([episode.epoch-o.acquisition_tick/episode.config.tick_scale for o in rows],device='cuda')
    bins=(ages[:,None]-torch.tensor(AGE_BINS,device='cuda')[None]).abs().argmin(1)
    sources=torch.tensor([o.source for o in rows],device='cuda')
    values=torch.tensor([o.value for o in rows],device='cuda')
    tables=model.table[bins,sources]
    observed=tables.gather(-1,values[:,None,None,None].expand(-1,2,7,1)).squeeze(-1)
    weight=torch.exp2(-ages/half_life)
    log_weight=(weight[:,None,None]*observed.clamp_min(1e-6).log()).sum(0)
    log_weight=log_weight.masked_fill(~candidates,-torch.inf)
    result=log_weight.flatten().softmax(0).reshape(2,7)
    return result, {'retained':int(candidates.sum().item()),'empty_filter':False,
                    'tempered':True,'half_life':half_life}
