"""One-shot JSON client for the frozen operator, packaged after protocol freeze.

This adapter exposes the already tested predictor; it adds no scientific method
or confirmation observations. Inputs, outputs and bulk traces stay outside Git.
"""
import argparse
import json
from pathlib import Path

import numpy as np
import torch

from operator_models.common import digest,require_runpod,write_json
from operator_models.evaluation import predictor
from operator_models.models import action_order,intervention_ledger,sample_distribution
from operator_models.simulator import DELAYS
from methods import cards,targets,wire_roundtrip,wrap
from study import require_lock

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument("--input",required=True,type=Path)
parser.add_argument("--output",required=True,type=Path)
parser.add_argument("--base",choices=["D","P"],default="P")
parser.add_argument("--variant",choices=["project","override","canonical"],default="project")
parser.add_argument("--model-seed",type=int,choices=[1301,1302,1303],default=1301)
parser.add_argument("--sample-seed",type=int,default=20261202)
parser.add_argument("--latency",type=float)
parser.add_argument("--proficiency",type=float)
parser.add_argument("--policy",choices=["standard","verify_stale"])
args=parser.parse_args()
require_runpod();lock=require_lock();torch.set_num_threads(1)
obs=json.loads(args.input.read_text())
for field in ("latency","proficiency","policy"):
    if getattr(args,field) is not None:obs["profile"][field]=getattr(args,field)
obs=wire_roundtrip(obs)
base,metadata=predictor(args.base,args.model_seed,device="cpu")
predict=wrap(base,args.variant)
probabilities=np.asarray(predict([obs])[0],float);probabilities/=probabilities.sum()
action,delay,_=sample_distribution(obs,probabilities,np.random.default_rng(args.sample_seed))
ledger=intervention_ledger(obs,action,predict)
record=dict(observation=obs,action=action,delay=delay,extras=dict(ledger=ledger))
result=dict(schema_version=1,action_id=action,decision_delay_minutes=delay,
    distribution=[dict(action_id=a["id"],delay_minutes=int(d),probability=float(probabilities[i,j]))
        for i,a in enumerate(action_order(obs)) for j,d in enumerate(DELAYS)],
    declared_targets=targets(obs),expected_delay_minutes=float(probabilities.sum(0)@np.asarray(DELAYS)),
    intervention_cards=cards(dict(record=record)),provenance=dict(input_sha256=digest(obs),
        checkpoint_sha256=metadata["checkpoint_sha256"],scientific_source_commit=lock["source_commit"],
        protocol_hash=lock["protocol_hash"],base=args.base,variant=args.variant,
        model_seed=args.model_seed,sample_seed=args.sample_seed),
    interpretation="Synthetic decision-model output; no estimate of human behavior or observed municipal service outcome.")
write_json(args.output,result)
print(json.dumps(dict(output=str(args.output),action=action,delay=delay,expected_delay=result["expected_delay_minutes"])),flush=True)
