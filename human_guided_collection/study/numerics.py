"""Inspectably tensorized Bayesian scoring. All numerical arrays are CUDA."""
import torch

def entropy(p):
    return -(p*p.clamp_min(1e-15).log2()).sum(-1)

def js(p,q):
    m=(p+q)*.5
    return entropy(m)-.5*(entropy(p)+entropy(q))

def target_distribution(p, target):
    # p [...,H], target [H] in {0,1}.
    one=(p*target).sum(-1)
    return torch.stack((1-one,one),dim=-1)

def beliefs(prior, log_evidence, factors):
    """Full and leave-one-provenance-group-out posteriors, [G+1,H]."""
    total=factors.sum(0)
    branches=torch.cat((total[None,:],total[None,:]-factors),dim=0)
    return (prior.clamp_min(1e-15).log()[None,:]+log_evidence[None,:]+branches).softmax(-1)

def acquisition(posterior, likelihood_one, target, weights, coefficient):
    """posterior [G+1,H], likelihood_one [A,H]; marginalize nuisance causes."""
    likelihood=torch.stack((1-likelihood_one,likelihood_one),dim=-1)
    joint=posterior[:,None,:,None]*likelihood[None,:,:,:]  # branch,action,hypothesis,outcome
    predictive=joint.sum(2)
    conditional=joint/predictive[:,:,None,:].clamp_min(1e-15)
    z_one=(conditional*target[None,None,:,None]).sum(2)
    after=torch.stack((1-z_one,z_one),dim=-1)  # branch,action,outcome,target
    before=target_distribution(posterior,target)
    gain=entropy(before[0])-(predictive[0]*entropy(after[0])).sum(-1)
    if len(weights):
        disagreement=js(before[0:1],before[1:])
        pooled=.5*(predictive[0:1]+predictive[1:])
        contraction=disagreement[:,None]-(pooled*js(after[0:1],after[1:])).sum(-1)
        verification=(weights[:,None]*contraction).sum(0)/weights.sum().clamp_min(1.)
    else:
        disagreement=posterior.new_zeros(0)
        contraction=posterior.new_zeros((0,len(likelihood_one)))
        verification=gain.new_zeros(gain.shape)
    score=gain+coefficient*verification
    return {"gain":gain,"verification":verification,"score":score,
            "forecast_one":predictive[0,:,1],"target_probability":before[0,1],
            "group_disagreement":disagreement,"group_contraction":contraction,
            "branch_target_probability":before[:,1]}

def pareto(score, costs, delay, feasible):
    """Strict dominance; larger score and smaller resources/delay preferred."""
    objectives=torch.cat((-score[:,None],costs,delay[:,None]),dim=1)
    dominates=(objectives[:,None,:]<=objectives[None,:,:]+1e-12).all(-1)
    strict=(objectives[:,None,:]<objectives[None,:,:]-1e-12).any(-1)
    dominates=dominates & strict & feasible[:,None]
    return feasible & ~dominates.any(0)

def paired_interval(differences, seed=451, draws=10000):
    """Independent-cluster means must be supplied by the caller."""
    if differences.ndim!=1 or len(differences)<2:
        raise ValueError("At least two independent cluster differences are required")
    generator=torch.Generator(device=differences.device).manual_seed(seed)
    ids=torch.randint(len(differences),(draws,len(differences)),generator=generator,device=differences.device)
    means=differences[ids].mean(1)
    quantiles=torch.quantile(means,torch.tensor([.025,.975],device=differences.device,dtype=differences.dtype))
    return {"mean":float(differences.mean()),"lower":float(quantiles[0]),
            "upper":float(quantiles[1]),"n_clusters":len(differences)}
