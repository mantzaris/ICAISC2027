"""CUDA cluster resampling for paired episode-weighted estimands."""
import torch
from study.common import tensor

def cluster_interval(values,groups,seed=451,draws=10000):
    x=tensor(values)
    names=sorted(set(groups));mapping={name:i for i,name in enumerate(names)}
    if len(names)<2:raise ValueError("Need at least two independent analysis blocks")
    index=tensor([mapping[name] for name in groups],dtype=torch.long)
    sums=torch.zeros(len(names),device="cuda",dtype=torch.float64).scatter_add_(0,index,x)
    counts=torch.bincount(index,minlength=len(names)).to(torch.float64)
    generator=torch.Generator(device="cuda").manual_seed(seed)
    samples=torch.randint(len(names),(draws,len(names)),generator=generator,device="cuda")
    means=sums[samples].sum(1)/counts[samples].sum(1)
    q=torch.quantile(means,tensor([.025,.975]))
    return {"mean":float(x.mean()),"lower":float(q[0]),"upper":float(q[1]),
            "n_episodes":len(values),"n_clusters":len(names),"draws":draws,"seed":seed}

def paired(rows,method,reference,condition=None,regime=None,seed=451,draws=10000,block28=False):
    left={r["id"]:r for r in rows if r["method"]==method
          and (condition is None or r["condition"]==condition)
          and (regime is None or r["regime"]==regime)}
    right={r["id"]:r for r in rows if r["method"]==reference}
    if not left or set(left)-set(right):raise ValueError("Empty or unmatched paired comparison")
    ids=sorted(left);groups=[];differences=[]
    for key in ids:
        a,b=left[key],right[key]
        if a["truth"]!=b["truth"] or a["group"]!=b["group"]:
            raise ValueError("Pair does not share the same world and outcome")
        group=a["group"]
        if block28:
            if not group.startswith("fortnight_"):raise ValueError("28-day sensitivity is native-real only")
            group="block28_"+str(int(group.split("_")[1])//2)
        groups.append(group);differences.append(a["brier"]-b["brier"])
    result=cluster_interval(differences,groups,seed,draws)
    result.update(method=method,reference=reference,condition=condition,regime=regime,
                  mean_method=float(tensor([left[k]["brier"] for k in ids]).mean()),
                  mean_reference=float(tensor([right[k]["brier"] for k in ids]).mean()))
    return result

def randomization_p(values,groups,seed=654,draws=10000,threshold=0.):
    """Secondary one-sided sign randomization; cluster symmetry is an assumption."""
    x=tensor(values)-threshold
    names=sorted(set(groups));mapping={name:i for i,name in enumerate(names)}
    index=tensor([mapping[g] for g in groups],dtype=torch.long)
    sums=torch.zeros(len(names),device="cuda",dtype=torch.float64).scatter_add_(0,index,x)
    generator=torch.Generator(device="cuda").manual_seed(seed)
    signs=torch.randint(2,(draws,len(names)),device="cuda",generator=generator)*2-1
    null=(signs*sums[None,:]).sum(1)/len(x)
    return float((1+(null<=x.mean()).sum())/(draws+1))

def holm(pvalues):
    if not pvalues:return []
    p=tensor(pvalues);ordered,indices=p.sort()
    corrected=(ordered*torch.arange(len(p),0,-1,device="cuda")).cummax(0).values.clamp_max(1.)
    result=torch.empty_like(corrected);result[indices]=corrected
    return result.tolist()

def classify(interval,threshold):
    if interval["upper"]<threshold:return "supported"
    if interval["lower"]>threshold:return "target_ruled_out"
    return "inconclusive"
