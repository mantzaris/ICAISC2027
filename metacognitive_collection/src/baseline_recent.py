"""A stronger age-discounted likelihood comparator, distinct from original BED-LLM."""
import torch
from src.model import AGE_BINS
from src.acquisition import monitor

FEEDBACK_METHODS=('feedback','fb_no_source','fb_no_common','fb_shuffled')

def feedback_weights(episode,ages,sources,half_life):
    residuals,_=monitor(episode)
    if episode.method=='fb_shuffled':
        import hashlib
        shift=1+int(hashlib.sha256(f'feedback:{episode.world.seed}'.encode()).hexdigest()[:8],16)%3
        residuals=residuals.roll(shift)
    common=residuals[:3].median()
    if episode.method=='fb_no_common':
        common=torch.zeros_like(common)
    isolated=(residuals-common).clamp_min(0)
    beta=0 if episode.method=='fb_no_source' else episode.config.feedback_beta
    gamma=0 if episode.method=='fb_no_common' else episode.config.feedback_gamma
    effective_half_life=half_life/(1+gamma*common)
    weight=torch.exp2(-ages/effective_half_life)/(1+beta*isolated[sources])
    return weight,{'common_error':common.item(),'isolated_error':isolated.tolist(),
                   'effective_half_life':effective_half_life.item(),'beta':beta,'gamma':gamma}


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
    feedback=None
    if episode.method in FEEDBACK_METHODS:
        weight,feedback=feedback_weights(episode,ages,sources,half_life)
    else:
        weight=torch.exp2(-ages/half_life)
    log_weight=(weight[:,None,None]*observed.clamp_min(1e-6).log()).sum(0)
    log_weight=log_weight.masked_fill(~candidates,-torch.inf)
    result=log_weight.flatten().softmax(0).reshape(2,7)
    return result, {'retained':int(candidates.sum().item()),'empty_filter':False,
                    'tempered':True,'half_life':half_life,'feedback':feedback}
