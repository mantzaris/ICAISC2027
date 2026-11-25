"""CUDA-only inference over independent paired worlds."""
import torch
from src.metrics import sustained_recovery

DEVICE = 'cuda'

def tensor(values):
    if not torch.cuda.is_available():
        raise RuntimeError('Statistical analysis requires CUDA')
    return torch.tensor(values, dtype=torch.float64, device=DEVICE)

def mean_interval(values, seed=7382, samples=10000, alpha=.05):
    x=values if isinstance(values,torch.Tensor) else tensor(values)
    if not x.is_cuda: raise RuntimeError('CUDA required')
    g=torch.Generator(device=DEVICE).manual_seed(seed)
    index=torch.randint(len(x),(samples,len(x)),device=DEVICE,generator=g)
    boot=x[index].mean(1)
    interval=torch.quantile(boot,tensor([alpha/2,1-alpha/2]),dim=0)
    return x.mean(0),interval,boot

def paired_effect(a,b,seed=7382,alpha=.05):
    a,b=tensor(a),tensor(b)
    if a.shape!=b.shape: raise ValueError('Paired shapes differ')
    mean,interval,boot=mean_interval(a-b,seed=seed,alpha=alpha)
    # Sign-flip randomization is secondary to the bootstrap effect interval.
    g=torch.Generator(device=DEVICE).manual_seed(seed+1)
    sign=torch.randint(2,(20000,len(a)),device=DEVICE,generator=g)*2-1
    perm=((a-b)[None]*sign).mean(1)
    p=(1+(perm.abs()>=mean.abs()).sum())/(len(perm)+1)
    _,_,joint_boot=mean_interval(torch.stack((a,b),dim=1),seed=seed,alpha=alpha)
    relative=(joint_boot[:,1]-joint_boot[:,0])/joint_boot[:,1].clamp_min(1e-12)
    relative_ci=torch.quantile(relative,tensor([alpha/2,1-alpha/2]))
    return {'n':len(a),'difference':mean.item(),'low':interval[0].item(),'high':interval[1].item(),
            'mean_a':a.mean().item(),'mean_b':b.mean().item(),'p_two_sided':p.item(),
            'relative_reduction':((b.mean()-a.mean())/b.mean().clamp_min(1e-12)).item(),
            'relative_low':relative_ci[0].item(),'relative_high':relative_ci[1].item()}

def holm(p_values):
    p=tensor(p_values)
    order=p.argsort()
    adjusted=torch.cummax(p[order]*torch.arange(len(p),0,-1,device=DEVICE),0).values.clamp_max(1)
    result=torch.empty_like(p)
    result[order]=adjusted
    return result.tolist()

