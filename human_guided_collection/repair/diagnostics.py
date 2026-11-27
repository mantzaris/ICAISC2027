"""Descriptive interpretation-channel audit after the fixed primary analysis.

No new significance tests or parameter selection. Finite template labels support
these counts; they are not independent language-understanding samples.
"""
import json
from study.common import ROOT,now,digest,write_json
from .freeze import verify
from .data import synthetic,native_snapshots,cases


if __name__=="__main__":
    p=verify();cs=cases(synthetic("evaluation",p["synthetic_evaluation_contexts"])+native_snapshots("evaluation"))
    details=[]
    for model in ("primary","secondary"):
        records=json.loads((ROOT/"runs/repair"/f"editor_evaluation_{model}.json").read_text());templates={}
        for c in cs:
            for topic,report in enumerate(c.reports):
                r=records[c.key+f":r{topic}"];key=report["sha256"]
                if key not in templates:templates[key]=dict(text=report["text"],topic=topic,stated_bit=report["declared_bit"],
                    inputs=0,supported_proposals=0,unsupported_proposals=0,accepted_supported=0,rejected_supported=0,
                    accepted_unsupported=0,nli_entailment_min=1.,nli_entailment_max=0.)
                t=templates[key];t["inputs"]+=1;proposal=r["proposal"]
                if proposal:
                    supported=proposal["bit"]==report["declared_bit"]
                    t["supported_proposals" if supported else "unsupported_proposals"]+=1
                    if supported:t["accepted_supported" if r["output"]!=2 else "rejected_supported"]+=1
                    elif r["output"]!=2:t["accepted_unsupported"]+=1
                    score=r["nli"]["probabilities"]["entailment"]
                    t["nli_entailment_min"]=min(t["nli_entailment_min"],score)
                    t["nli_entailment_max"]=max(t["nli_entailment_max"],score)
        details.append(dict(model=model,templates=list(templates.values())))
    result=dict(completed_utc=now(),protocol_sha256=digest(p),descriptive_post_analysis=True,models=details,
        limits="Four held-out notice templates; repeated instances are not independent semantic tests. Labels concern what the notice states, not whether the notice is true.")
    write_json(ROOT/"repair/results/semantic_diagnostic.json",result);print(json.dumps(result),flush=True)
