"""Bounded adaptive event-label graphs and force layout on CUDA."""
import torch
from .common import tensor
from .numerics import entropy

def affinity_labels(rows, steps=40, damping=.7):
    n=len(rows)
    if n<3:
        return torch.arange(n,device=rows.device)
    similarity=-(rows[:,None,:]!=rows[None,:,:]).to(torch.float64).mean(-1)
    similarity.fill_diagonal_(float(similarity.median()))
    availability=torch.zeros_like(similarity); responsibility=torch.zeros_like(similarity)
    indices=torch.arange(n,device=rows.device)
    for _ in range(steps):
        total=availability+similarity
        top=total.topk(2,dim=1)
        maximum=top.values[:,0:1].expand_as(total).clone()
        maximum[indices,top.indices[:,0]]=top.values[:,1]
        responsibility=damping*responsibility+(1-damping)*(similarity-maximum)
        positive=responsibility.clamp_min(0)
        positive[indices,indices]=responsibility.diagonal()
        new=positive.sum(0)[None,:]-positive
        diagonal=new.diagonal().clone()
        new=new.clamp_max(0)
        new[indices,indices]=diagonal
        availability=damping*availability+(1-damping)*new
    exemplars=(availability.diagonal()+responsibility.diagonal()>0).nonzero().flatten()
    if not len(exemplars):
        exemplars=(availability.diagonal()+responsibility.diagonal()).argmax().reshape(1)
    labels=similarity[:,exemplars].argmax(1)
    labels[exemplars]=torch.arange(len(exemplars),device=rows.device)
    return labels

def cluster_entropy(labels):
    counts=torch.bincount(labels,minlength=len(labels)).to(torch.float64)
    return entropy(counts/counts.sum())

def variation(a,b):
    n=max(int(a.max()),int(b.max()))+1
    joint=torch.bincount(a*n+b,minlength=n*n).reshape(n,n).to(torch.float64)
    joint/=joint.sum()
    return 2*entropy(joint.flatten())-entropy(joint.sum(0))-entropy(joint.sum(1))

def graph_from_history(observations, epoch, fixed=False):
    if not observations:
        return {"nodes":[],"edges":[],"window":0,"window_scores":[],"layout_device":"cuda"}
    earliest=min(o["acquired"] for o in observations)
    rows=torch.full((epoch-earliest+1,4),2,device="cuda",dtype=torch.long)
    # I/O index assembly only; graph distances, ranks, edges, layout are CUDA.
    for o in observations:
        if o["value"] is not None and o["arrival"]<=epoch:
            # A two-epoch age tolerance, explicit missing after that interval.
            end=min(epoch+1,o["acquired"]+3)
            if end>o["acquired"]:
                rows[o["acquired"]-earliest:end-earliest,o["source"]]=o["value"]
    candidates=[w for w in (4,8,12) if w<=len(rows)]
    if not candidates:
        candidates=[len(rows)]
    metrics=[]
    for w in candidates:
        labels=[]; ent=[]
        for end in range(w,len(rows)+1, max(1,w//2)):
            lab=affinity_labels(rows[end-w:end])
            labels.append((end,lab));ent.append(cluster_entropy(lab))
        if not labels or labels[-1][0]!=len(rows):
            lab=affinity_labels(rows[-w:]);labels.append((len(rows),lab));ent.append(cluster_entropy(lab))
        ent=torch.stack(ent)
        vis=[]
        for (ea,la),(eb,lb) in zip(labels,labels[1:]):
            overlap=w-(eb-ea)
            if overlap>=2:
                vis.append(variation(la[-overlap:],lb[:overlap]))
        metrics.append(torch.stack((ent.mean(),ent.std(unbiased=False),
                                    torch.stack(vis).mean() if vis else ent.new_tensor(0.))))
    matrix=torch.stack(metrics)
    ranks=matrix.argsort(dim=0,stable=True).argsort(dim=0,stable=True).sum(1)
    chosen=len(candidates)-1 if fixed else int(ranks.argmin())
    window=candidates[chosen]
    selected=rows[-window:]
    x=torch.nn.functional.one_hot(selected,3).reshape(window,12).to(torch.float64)
    adjacency=x.T@x
    variable=torch.arange(12,device="cuda")//3
    adjacency.masked_fill_(variable[:,None]==variable[None,:],0.)
    # Missing-value nodes are excluded; missingness still affects clustering.
    visible=(torch.arange(12,device="cuda")%3!=2)&(x.sum(0)>0)
    ids=visible.nonzero().flatten()
    direct=adjacency[ids][:,ids]
    two=adjacency@adjacency
    two.fill_diagonal_(0)
    two=two[ids][:,ids]
    n=len(ids)
    angle=torch.arange(n,device="cuda",dtype=torch.float64)*6.283185307179586/max(n,1)
    pos=torch.stack((angle.cos(),angle.sin()),dim=-1)
    norm=direct/direct.max().clamp_min(1.)
    for _ in range(40):
        delta=pos[:,None,:]-pos[None,:,:]
        dist=delta.square().sum(-1).clamp_min(.05)
        force=(delta/dist[:,:,None]*.02-delta*norm[:,:,None]*.04).sum(1)
        pos=(pos+force).clamp(-2,2)
        pos-=pos.mean(0)
    idlist=ids.tolist();positions=pos.tolist();edges=[]
    for kind,weights in (("observed",direct),("two_step",two)):
        ij=(weights.triu(1)>0).nonzero()
        for i,j in ij.tolist():
            edges.append({"source":f"s{idlist[i]//3}:{idlist[i]%3}",
                          "target":f"s{idlist[j]//3}:{idlist[j]%3}",
                          "type":kind,"weight":float(weights[i,j])})
    nodes=[{"id":f"s{k//3}:{k%3}","source":k//3,"value":k%3,
            "x":xy[0],"y":xy[1]} for k,xy in zip(idlist,positions)]
    return {"nodes":nodes,"edges":edges,"window":window,
            "window_scores":matrix.tolist(),"layout_device":"cuda"}
