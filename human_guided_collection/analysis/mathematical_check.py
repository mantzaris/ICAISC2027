"""A constructive negative-contraction case under the bounded knowledge update."""
import json
import torch
from study.common import ROOT,tensor,write_json
from study.numerics import beliefs,acquisition

# Hypotheses: (Z=0,nominal), (Z=0,fault), (Z=1,nominal), (Z=1,fault).
# The annotation favors a polarity fault; marginal target probability stays .5.
prior=tensor([.45,.05,.45,.05])
posterior=beliefs(prior,tensor([0,0,0,0]),tensor([[-2,2,-2,2]]))
candidate=tensor([[.1,.9,.9,.1],[.1,.1,.9,.9],[.5,.5,.5,.5]])
rho=tensor(2.).sigmoid()
result=acquisition(posterior,candidate,tensor([0,0,1,1]),(4*rho*(1-rho)).reshape(1),.5)
assert abs(float(result["group_disagreement"][0]))<1e-12
assert float(result["group_contraction"][0,0])<0
assert float(result["gain"][0])>0
assert abs(float(result["verification"][1]))<1e-12
assert abs(float(result["gain"][2]))<1e-12
record={"description":"Same marginal target belief, opposed polarity hypotheses; a disputed sensor can expose disagreement.",
        "hypotheses":["0/nominal","0/fault","1/nominal","1/fault"],
        "actions":["polarity-sensitive","independent-target","uninformative"],
        "prior":prior.tolist(),"full_and_removed":posterior.tolist(),
        "information_gain":result["gain"].tolist(),"group_contraction":result["group_contraction"].tolist(),
        "weighted_verification":result["verification"].tolist(),"score":result["score"].tolist(),
        "device":str(posterior.device),"pass":True}
write_json(ROOT/"results/mathematical_diagnostic.json",record)
print(json.dumps(record,indent=2))
