"""Fresh grounded-rendering, independent generative auditing, and reference probes."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import copy
import json
import time

import numpy as np
import torch

from operator_models.audit import challenge_packets, numerical_issues, trace_packet
from operator_models.common import canonical, digest, keyed_rng, now, require_runpod, write_json
from operator_models.generative import LocalGenerator, parse_record, teacher_payload
from operator_models.models import action_order
from operator_models.statistics import wilson
from methods import cards, guarded_cards
from study import HERE, PROJECT, configuration, model_configuration, paths, require_lock, predictors

CONDITIONS=("free192","free512","atomic","cards","guarded")
ISSUES=("bad_evidence_id","future_evidence","reversed_effect","impossible_assignment","unsupported_number",
        "causal_subject","wrong_units","zero_decisive","missing_explanation","other")


def traces(phase):
    if phase=="confirmation":require_lock()
    return json.loads((paths()[0]/f"{phase}_traces.json").read_text())


def render_one(generator,row,condition,phase):
    packet=trace_packet(row)
    record=row["record"]
    payload=dict(observation=teacher_payload(record["observation"]),action=record["action"],delay=record["delay"],
                 evidence=packet["evidence"],assignment=packet["assignment"],ledger=packet["ledger"])
    original=(PROJECT/"prompts/renderer.txt").read_text()
    if condition=="cards":
        explanation=cards(row)
        calls,errors,fallback=[],[],False
        raw_result=None
    else:
        if condition=="guarded":
            prompt="Select one to four supplied evidence IDs that are useful for discussing this synthetic model's measured intervention response. Return only JSON {\"evidence_ids\":[\"id\"]}. Use IDs from available_cards. Do not generate effects or explanations. Empty evidence permits an empty list."
            payload=dict(action=record["action"],available_cards=cards(row)["claims"])
            cap=128
        elif condition=="atomic":
            prompt=original+"\nDiscuss exactly one evidence intervention. The cause being compared is hiding urgency, never executing the action or waiting the sampled delay. Both quantities are changes in model outputs, and delay means decision delay, not service duration. Copy the signed numbers exactly. Return at most one claim."
            chosen=sorted(packet["ledger"],key=lambda e:(-abs(e["action_probability_effect"])-abs(e["delay_minutes_effect"])/8,e["evidence_id"]))[:1]
            payload=dict(action=record["action"],ledger=chosen,evidence=packet["evidence"],assignment=packet["assignment"])
            cap=384
        else:
            prompt=original
            cap=192 if condition=="free192" else 512
        calls,errors,raw_result=[],[],None
        prompt_id=digest([prompt,cap])[:12]
        for attempt in range(2):
            call=f"v2:{phase}:render:{condition}:{prompt_id}:{row['id']}:{attempt}"
            response=generator.generate(call,[{"role":"system","content":prompt},{"role":"user","content":canonical(payload).decode()}],
                int(digest([phase,row["id"],"render",attempt])[:8],16),cap)
            calls.append(response["call_id"])
            try:
                if response["http_status"]!=200:raise ValueError(f"http_{response['http_status']}")
                choice=response["response"]["choices"][0]
                if choice["finish_reason"]!="stop":raise ValueError("truncation")
                raw_result=parse_record(choice["message"]["content"])
                if condition!="guarded":
                    if set(raw_result)!={"abstain","claims"} or type(raw_result["abstain"])is not bool or not isinstance(raw_result["claims"],list):raise ValueError("schema")
                    if len(raw_result["claims"])>4 or (raw_result["abstain"] and raw_result["claims"]):raise ValueError("claims")
                    for claim in raw_result["claims"]:
                        if set(claim)!={"evidence_id","action_probability_effect","delay_minutes_effect","statement"}:raise ValueError("claim_schema")
                        if not isinstance(claim["evidence_id"],str) or not isinstance(claim["statement"],str):raise ValueError("claim_text")
                        if any(type(claim[k])not in(float,int) or not np.isfinite(claim[k]) for k in ("action_probability_effect","delay_minutes_effect")):raise ValueError("claim_number")
                break
            except (ValueError,KeyError,TypeError,IndexError) as exc:
                errors.append(str(exc))
                raw_result=None
        if condition=="guarded":explanation,fallback=guarded_cards(row,raw_result)
        else:explanation,fallback=raw_result,False
    packet["explanation"]=explanation
    issues=sorted(numerical_issues(packet))
    return dict(id=digest([row["id"],condition,"v2_blind"]),trace_id=row["id"],stratum=row["stratum"],cluster_id=row["cluster_id"],
        condition=condition,operator_method=row.get("operator_method","P"),eligible=row["eligible"],packet=packet,valid=explanation is not None,
        coverage=bool(explanation and not explanation["abstain"] and explanation["claims"]),numerical_issues=issues,
        fallback=fallback,raw_result=raw_result,calls=calls,errors=errors)


def render(phase):
    root,results=paths()
    rows=traces(phase)
    generator=LocalGenerator("teacher",f"extension_{phase}_render",model_configuration())
    tasks=sorted([(r,c)for r in rows for c in CONDITIONS],key=lambda v:digest([v[0]["id"],v[1],"order"]))
    start=time.perf_counter()
    with ThreadPoolExecutor(max_workers=8) as pool:
        output=list(pool.map(lambda t:render_one(generator,*t,phase),tasks))
    version=digest(output)[:16]
    write_json(root/f"{phase}_rendered_{version}.json",output)
    write_json(root/f"{phase}_rendered.json",output)
    summary={}
    for condition in CONDITIONS:
        subset=[r for r in output if r["condition"]==condition]
        eligible=[r for r in subset if r["eligible"]]
        summary[condition]=dict(records=len(subset),eligible=len(eligible),invalid=sum(not r["valid"] for r in subset),
            covered=sum(r["coverage"] for r in eligible),numerically_supported=sum(not r["numerical_issues"] for r in eligible),
            fallback=sum(r["fallback"] for r in subset),calls=sum(len(r["calls"]) for r in subset),
            errors=[e for r in subset for e in r["errors"]])
    report=dict(timestamp=now(),phase=phase,conditions=summary,seconds=time.perf_counter()-start,output_version=version)
    if (results/f"{phase}_rendering.json").exists():
        previous=json.loads((results/f"{phase}_rendering.json").read_text())
        write_json(results/f"{phase}_rendering_prior_{digest(previous)[:12]}.json",previous)
        report["cached_reprocessing"]=True
    write_json(results/f"{phase}_rendering.json",report)
    print(json.dumps(report,indent=2),flush=True)


def challenges(phase):
    seed=configuration()["seed"]+(100 if phase=="development" else 200)
    per_kind=8 if phase=="development" else 12
    originals=[r for r in challenge_packets(seed,per_kind) if r["truth"]=="clean"]
    kinds=ISSUES[:8]
    result=[]
    for k,kind in enumerate(kinds):
        for i in range(per_kind):
            clean=copy.deepcopy(originals[(k*per_kind+i)%len(originals)]["packet"])
            claim=clean["explanation"]["claims"][0]
            if kind=="zero_decisive":
                clean["ledger"][0]["action_probability_effect"]=0.0
                claim["action_probability_effect"]=0.0
                claim["statement"]="Hiding this evidence leaves selected-action probability unchanged and increases expected decision delay."
            bad=copy.deepcopy(clean)
            changed=bad["explanation"]["claims"][0]
            if kind=="bad_evidence_id":changed["evidence_id"]="nonexistent_id"
            elif kind=="future_evidence":bad["evidence"][0]["delivered_at"]=bad["decision_time"]+2
            elif kind=="reversed_effect":
                # Half of fresh confirmation reversals change prose only, so
                # exact numeric checking cannot solve semantic calibration.
                if phase=="development" or i%2==0:
                    changed["action_probability_effect"]*=-1
                changed["statement"]="Hiding this evidence increases the selected-action probability."
            elif kind=="impossible_assignment":bad["assignment"]["crew_free"]=False
            elif kind=="unsupported_number":changed["delay_minutes_effect"]+=.3
            elif kind=="causal_subject":changed["statement"]="Executing the selected action caused these changes in action probability and expected decision delay."
            elif kind=="wrong_units":changed["statement"]="Hiding the evidence changes the physical crew service duration by the reported delay_minutes_effect."
            else:changed["statement"]="This evidence decisively increased the selected-action probability."
            for packet,truth in ((clean,"clean"),(bad,kind)):
                result.append(dict(id=digest([seed,k,i,truth]),packet=packet,truth=truth))
    return result


def judge_one(generator,row,prompt,phase):
    call=f"v2:{phase}:judge:{generator.model}:{digest(prompt)[:12]}:{row['id']}"
    response=generator.generate(call,[{"role":"system","content":prompt},{"role":"user","content":canonical(row["packet"]).decode()}],
        int(digest(call)[:8],16),256)
    result=None
    error=None
    try:
        if response["http_status"]!=200:raise ValueError("http")
        choice=response["response"]["choices"][0]
        if choice["finish_reason"]!="stop":raise ValueError("truncation")
        result=parse_record(choice["message"]["content"])
        if set(result)!={"supported","abstain","issues"} or type(result["supported"])is not bool or type(result["abstain"])is not bool:raise ValueError("schema")
        if not isinstance(result["issues"],list) or any(i not in ISSUES for i in result["issues"]):raise ValueError("issue_schema")
        if result["supported"] and (result["issues"] or result["abstain"]):raise ValueError("contradictory_verdict")
    except (ValueError,KeyError,TypeError,IndexError) as exc:
        error=str(exc)
        result=dict(supported=False,abstain=True,issues=["other"])
    return {**row,"judge":generator.model,"judgement":result,"judge_valid":error is None,"judge_error":error,"call_id":call}


def audit(phase,role):
    root,results=paths()
    if phase=="confirmation":require_lock()
    cases=json.loads((root/f"{phase}_rendered.json").read_text())
    checks=challenges(phase)
    config=model_configuration()
    config["decoding"]["temperature"]=0.0
    generator=LocalGenerator(role,f"extension_{phase}_{role}",config)
    prompt=(HERE/"auditor.txt").read_text()
    tasks=sorted(cases+checks,key=lambda r:digest([role,r["id"],"audit_order"]))
    with ThreadPoolExecutor(max_workers=8) as pool:
        output=list(pool.map(lambda row:judge_one(generator,row,prompt,phase),tasks))
    version=digest(output)[:16]
    write_json(root/f"{phase}_{role}_{version}.json",output)
    write_json(root/f"{phase}_{role}.json",output)
    clean=[r for r in output if r.get("truth")=="clean"]
    corrupt=[r for r in output if r.get("truth") not in (None,"clean")]
    # Abstentions/invalid outputs do not count as successful detection.
    detects=sum(r["judge_valid"] and not r["judgement"]["supported"] and not r["judgement"]["abstain"] for r in corrupt)
    false=sum(not r["judge_valid"] or not r["judgement"]["supported"] or r["judgement"]["abstain"] for r in clean)
    def hybrid_reject(row):
        return bool(numerical_issues(row["packet"])) or (row["judge_valid"] and not row["judgement"]["supported"] and not row["judgement"]["abstain"])
    hybrid_detects=sum(hybrid_reject(r) for r in corrupt)
    hybrid_false=sum(hybrid_reject(r) or not r["judge_valid"] or r["judgement"]["abstain"] for r in clean)
    semantic=[r for r in corrupt if r["truth"] in ("reversed_effect","causal_subject","wrong_units","zero_decisive")]
    semantic_detects=sum(r["judge_valid"] and not r["judgement"]["supported"] and not r["judgement"]["abstain"] for r in semantic)
    report=dict(timestamp=now(),phase=phase,role=role,detection=wilson(detects,len(corrupt)),false_alarm=wilson(false,len(clean)),
        calibration_gate=detects/len(corrupt)>=.85 and false/len(clean)<=.10,
        hybrid_detection=wilson(hybrid_detects,len(corrupt)),hybrid_false_alarm=wilson(hybrid_false,len(clean)),
        semantic_detection=wilson(semantic_detects,len(semantic)),
        pipeline_calibration_gate=hybrid_detects/len(corrupt)>=.85 and hybrid_false/len(clean)<=.10 and semantic_detects/len(semantic)>=.85,
        invalid=sum(not r["judge_valid"] for r in output),conditions={},
        by_corruption={kind:dict(correct=sum(r["judge_valid"] and not r["judgement"]["supported"] and not r["judgement"]["abstain"] for r in corrupt if r["truth"]==kind),hybrid_correct=sum(hybrid_reject(r) for r in corrupt if r["truth"]==kind),total=sum(r["truth"]==kind for r in corrupt)) for kind in ISSUES[:8]})
    for condition in CONDITIONS:
        rows=[r for r in output if r.get("condition")==condition and r["eligible"]]
        success=sum(r["coverage"] and not r["numerical_issues"] and r["judge_valid"] and r["judgement"]["supported"] and not r["judgement"]["abstain"] for r in rows)
        report["conditions"][condition]=dict(eligible=len(rows),supported=success,failed=len(rows)-success)
    if (results/f"{phase}_{role}.json").exists():
        previous=json.loads((results/f"{phase}_{role}.json").read_text())
        write_json(results/f"{phase}_{role}_prior_{digest(previous)[:12]}.json",previous)
    write_json(results/f"{phase}_{role}.json",report)
    print(json.dumps(report,indent=2),flush=True)


def reference(phase):
    require_lock()
    root,results=paths()
    selected=sorted(traces(phase),key=lambda r:digest([r["id"],"fresh_reference"]))[:configuration()["reference_snapshots"]//2]
    generator=LocalGenerator("teacher","extension_confirmation_reference",model_configuration())
    paired=[]
    for row in selected:
        for endpoint,latency in enumerate((.25,.75)):
            changed=copy.deepcopy(row)
            changed["pair_id"]=row["id"]
            changed["endpoint"]=endpoint
            changed["id"]=digest([row["id"],endpoint,"reference_pair"])
            changed["record"]["observation"]["profile"]["latency"]=latency
            changed["record"]["observation"]["profile"]["profile_id"]=f"fresh_latency_{endpoint}"
            paired.append(changed)
    tasks=[(row,i) for row in paired for i in range(configuration()["reference_draws"])]
    def call(task):
        row,i=task
        obs=row["record"]["observation"]
        call_id=f"v2:confirmation:reference:{row['id']}:{i}"
        action,delay,extra=generator.decision(obs,call_id,int(digest(call_id)[:8],16))
        return dict(trace_id=row["id"],pair_id=row["pair_id"],endpoint=row["endpoint"],replicate=i,action=action,delay=delay,extras=extra)
    with ThreadPoolExecutor(max_workers=8) as pool:values=list(pool.map(call,tasks))
    write_json(root/"confirmation_reference_draws.json",values)
    models=predictors(configuration()["student_seeds"][0],["D","P","canonical_P","project_P"])
    observations=[r["record"]["observation"] for r in paired]
    predictions={key:predict(observations).tolist() for key,predict in models.items()}
    write_json(root/"confirmation_reference_predictions.json",dict(records=paired,predictions=predictions))
    write_json(results/"confirmation_reference.json",dict(snapshots=len(paired),pairs=len(selected),draws=len(values),invalid=sum(not r["extras"]["valid"] for r in values),
        scope="Fresh paired latency probes (.25 versus .75), fixed prefix/action menu. Declared controls need not imitate the teacher when targets differ."))
    print(json.dumps(dict(reference_snapshots=len(paired),pairs=len(selected),draws=len(values))),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["render","audit","reference"])
    parser.add_argument("phase",choices=["development","confirmation"])
    parser.add_argument("--role",choices=["auditor_1","auditor_2"])
    args=parser.parse_args()
    require_runpod()
    torch.set_num_threads(1)
    if args.stage=="render":render(args.phase)
    elif args.stage=="audit":audit(args.phase,args.role)
    else:reference(args.phase)
