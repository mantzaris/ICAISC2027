"""Descriptive trace diagnostics. They do not redefine the primary populations."""
import argparse
from collections import Counter
import gzip
import json
import torch
from study.common import ROOT,tensor,write_json,digest

def choices(scores,feasible,costs,delays):
    # Every row has four actions. Batch Pareto dominance and preferences on CUDA.
    objective=torch.cat((-scores[:,:,None],costs,delays[:,:,None]),dim=2)
    dominates=(objective[:,:,None,:]<=objective[:,None,:,:]+1e-12).all(-1)
    dominates &= (objective[:,:,None,:]<objective[:,None,:,:]-1e-12).any(-1)
    dominates &= feasible[:,:,None]
    frontier=feasible&~dominates.any(1)
    ratio=scores/(costs@tensor([1.,.5,2.]))
    utility=torch.where(frontier,ratio,tensor(-float("inf")))
    return torch.where(frontier.any(1)&(utility.max(1).values>1e-12),utility.argmax(1),-1)

def analyze(tag):
    folder=ROOT/"runs"/tag
    if not (folder/"complete.json").exists():raise ValueError("Only complete runs are analyzed")
    reasons=Counter();modes=Counter();confidences=Counter();rows=[];curves={};paths={};examples=[]
    collection_epochs={};malformed_example=None
    for path in sorted(folder.glob("*.json.gz")):
        with gzip.open(path,"rt") as stream:data=json.load(stream)
        summary=data["summary"];method=summary["method"]
        if method=="full" and malformed_example is None:
            for index,generation in enumerate(data["generations"]):
                if generation["finish_reason"]!="stop":continue
                try:json.loads(generation["text"])
                except json.JSONDecodeError as error:
                    malformed_example={"record_file":str(path.relative_to(ROOT)),
                        "record_sha256":digest(path.read_bytes()),"episode":summary["id"],
                        "generation_index":index,"finish_reason":generation["finish_reason"],
                        "output_tokens":generation["output_tokens"],"parser_error":str(error),
                        "text":generation["text"],
                        "selection":"First filename-ordered Full episode with a stop-terminated unparsable generation; first such generation in that episode. No target or loss filter. Post-hoc format diagnostic."}
                    break
        paths[(summary["id"],method)]=[r["action"] for r in data["records"]]
        requested=[r["epoch"] for r in data["records"] if r["action"]>=0]
        collection_epochs.setdefault(method,[]).append((requested[0],requested[-1]) if requested else (12,12))
        key=(method,summary["condition"])
        curves.setdefault(key,[]).append(([r["numeric"]["target_probability"] for r in data["records"]],summary["truth"]))
        for record in data["records"]:
            event=record["intervention"]
            if event:
                reasons[(method,event["reason"])]+=1
                if event["accepted"] and event["reason"]=="knowledge_updated":
                    modes[(method,event["proposal"]["predicate"])]+=1
                    confidences[(method,str(event["proposal"]["confidence"]))]+=1
            if method=="full":
                n=record["numeric"]
                rows.append({"gain":n["gain"],"score":n["score"],"verification":n["verification"],
                    "feasible":n["feasible"],"delays":data["options"]["delays"],"action":record["action"],
                    "knowledge":bool(record["knowledge"]),"condition":summary["condition"]})
                # Fixed deterministic selection of examples, independent of outcome/benefit.
                if event and event["accepted"] and len(examples)<3:
                    examples.append({"episode":summary["id"],"epoch":record["epoch"],
                                     "intervention":event,"numeric":n,"action":record["action"]})
    diagnostic={}
    if rows:
        gain=tensor([r["gain"] for r in rows]);score=tensor([r["score"] for r in rows])
        feasible=tensor([r["feasible"] for r in rows],dtype=torch.bool)
        costs=tensor([[1,1,0],[2,1,0],[3,2,0],[4,2,1]])[None,:,:].expand(len(rows),-1,-1)
        delays=tensor([r["delays"] for r in rows]);verification=tensor([r["verification"] for r in rows])
        base=choices(gain,feasible,costs,delays);full=choices(score,feasible,costs,delays)
        actual=tensor([r["action"] for r in rows],dtype=torch.long)
        if not torch.equal(full,actual):raise AssertionError("Recorded action disagrees with numerical reranking")
        active=tensor([r["knowledge"] for r in rows],dtype=torch.bool)
        diagnostic={"full_decisions":len(rows),"decisions_with_knowledge":int(active.sum()),
                    "score_changed_from_information_gain":int(((score-gain).abs().max(1).values>1e-10).sum()),
                    "same_state_choice_changed_by_term":int((base!=full).sum()),
                    "negative_feasible_verification_values":int(((verification < -1e-10)&feasible).sum()),
                    "maximum_absolute_verification":float(verification.abs().max())}
    curves_out={}
    for (method,condition),values in curves.items():
        p=tensor([x[0] for x in values]);truth=tensor([x[1] for x in values])[:,None]
        correct=((p>=.9)&truth.bool())|((p<=.1)&~truth.bool())
        sustained=correct.flip(1).long().cumprod(1).bool().flip(1)
        first=torch.where(sustained.any(1),sustained.long().argmax(1),12)
        wrong=((p>=.9)&~truth.bool())|((p<=.1)&truth.bool())
        curves_out[method+"/"+condition]={"brier_by_epoch":((p-truth)**2).mean(0).tolist(),
            "mean_epoch_of_sustained_correct_confidence_censored_12":float(first.double().mean()),
            "ever_wrong_confident_fraction":float(wrong.any(1).double().mean())}
    paired_paths=[]
    for (world,method),actions in paths.items():
        if method=="full" and (world,"eig") in paths:paired_paths.append(actions!=paths[(world,"eig")])
    path_comparisons={}
    for reference in sorted({method for _,method in paths if method!="full"}):
        comparisons=[actions!=paths[(world,reference)] for (world,method),actions in paths.items()
                     if method=="full" and (world,reference) in paths]
        path_comparisons[reference]={"paired_episodes":len(comparisons),"different_paths":sum(comparisons)}
    timing={}
    for method,values in collection_epochs.items():
        epochs=tensor(values,dtype=torch.long)
        timing[method]={"episodes":len(values),
            "first_request_epoch_counts_including_none_at_12":torch.bincount(epochs[:,0],minlength=13).tolist(),
            "last_request_epoch_counts_including_none_at_12":torch.bincount(epochs[:,1],minlength=13).tolist(),
            "episodes_with_requests_only_before_epoch_3":int((epochs[:,1]<3).sum())}
    output={"tag":tag,"same_history_diagnostic":diagnostic,
            "full_vs_zero_actual_paths_differ":sum(paired_paths),"full_vs_zero_paired_paths":len(paired_paths),
            "full_vs_method_actual_paths":path_comparisons,"collection_timing_by_method":timing,
            "path_timing_scope":"Descriptive diagnostics added after primary results were inspected. Path agreement and timing are not a randomized mediation analysis or a new confirmatory claim.",
            "intervention_outcomes":{m:{reason:n for (method,reason),n in reasons.items() if method==m}
                                     for m in sorted({m for m,r in reasons})},
            "accepted_predicates":{m:{predicate:n for (method,predicate),n in modes.items() if method==m}
                                     for m in sorted({m for m,p in modes})},
            "accepted_proposal_confidence_counts":{m:{confidence:n for (method,confidence),n in confidences.items() if method==m}
                                                     for m in sorted({m for m,c in confidences})},
            "confidence_count_scope":"Post-hoc diagnostic of model actuation. These are accepted proposal counts, including repeated reviews, not independent observations or calibrated probabilities.",
            "first_stop_terminated_malformed_full_generation":malformed_example,
            "curves":curves_out,"deterministically_selected_examples":examples}
    write_json(ROOT/"results"/(tag+"_mechanisms.json"),output)
    print(json.dumps({"tag":tag,**diagnostic},indent=2))

if __name__=="__main__":
    parser=argparse.ArgumentParser();parser.add_argument("tag");analyze(parser.parse_args().tag)
