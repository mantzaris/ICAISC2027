"""Transparent scenario model, not a fitted human fatigue scale."""
import torch
from study.common import tensor

FEATURES = ("operations", "report_words", "mode_changes", "rejected_reviews")
METHODS = ("sensor_mixture", "all_review", "fixed_one", "entropy_review", "myopic_review", "selective_value")
REFERENCES = ("all_review", "fixed_one", "entropy_review")
DOMAINS = ("synthetic", "semi_native")
SCENARIOS = {
    "unit_linear": dict(a=1., b=1., c=1., q=1.),
    "unit_convex": dict(a=1., b=1., c=1., q=2.),
    "high_rejection": dict(a=1., b=1., c=8., q=1.),
    "operations_only": dict(a=0., b=0., c=0., q=1.),
}


def load(features, a=1., b=1., c=1., q=1.):
    x=tensor(features)
    coefficients=tensor([1.,a/25.,b,c])
    if bool((coefficients < 0).any()) or q < 1:
        raise ValueError("Nonnegative costs and q>=1 required")
    return (x*coefficients).sum(-1).pow(q)


def accumulation_factor(cases=32, rho=.95, eta=.1):
    if cases < 0 or not 0 <= rho <= 1 or eta < 0:
        raise ValueError("Invalid accumulation parameters")
    k=torch.arange(cases+1,device="cuda",dtype=torch.float64)
    recoverable=torch.cat((tensor([0.]),tensor(rho).pow(torch.arange(cases,device="cuda",dtype=torch.float64)).cumsum(0)))
    return recoverable+eta*k


def linear_boundary(delta, a=1., b=1.):
    """delta is selective minus fixed-one: O, W, S, V."""
    d=tensor(delta)
    denominator=d[...,3]
    return torch.where(denominator > 0,
        -(d[...,0]+a*d[...,1]/25+b*d[...,2])/denominator,
        tensor(float("nan")))


def bootstrap_means(values, groups, draws=20000, seed=96217):
    """Paired episode-weighted cluster resampling; columns stay paired."""
    x=tensor(values)
    if x.ndim==1:x=x[:,None]
    names=sorted(set(groups))
    if len(names)<2:raise ValueError("At least two clusters required")
    mapping={name:i for i,name in enumerate(names)}
    index=tensor([mapping[g] for g in groups],dtype=torch.long)
    sums=torch.zeros((len(names),x.shape[1]),device="cuda",dtype=torch.float64).index_add_(0,index,x)
    counts=torch.bincount(index,minlength=len(names)).double()
    rng=torch.Generator(device="cuda").manual_seed(seed)
    samples=[]
    for start in range(0,draws,1000):
        indices=torch.randint(len(names),(min(1000,draws-start),len(names)),device="cuda",generator=rng)
        samples.append(sums[indices].sum(1)/counts[indices].sum(1)[:,None])
    return x.mean(0),torch.cat(samples,0)
