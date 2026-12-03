"""Capability effects, selection and complete matrices; original v1 untouched."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json

import numpy as np

from operator_models.common import digest, now, require_runpod, write_json
from operator_models.models import action_order
from operator_models.statistics import holm
from methods import unbiased_response_error
from study import aggregate, configuration, csv_write, paths, require_lock


def comparison(rows, first, second, metric, method_key="method", unit_keys=("stratum","cluster","profile","snapshot","seed")):
    first_rows={tuple(row.get(k) for k in unit_keys):row for row in rows if row.get(method_key)==first}
    second_rows={tuple(row.get(k) for k in unit_keys):row for row in rows if row.get(method_key)==second}
    if set(first_rows)!=set(second_rows):raise RuntimeError("Unpaired comparison inventory")
    units=defaultdict(list)
    for key,row in first_rows.items():
        # A/B share a synthetic world; never count them as independent worlds.
        cluster=row.get("cluster",row.get("cluster_id"))
        units[cluster].append(float(row[metric])-float(second_rows[key][metric]))
    return infer(np.array([np.mean(v) for v in units.values()]))


def infer(values):
    values=np.asarray(values,float)
    if not len(values):return dict(estimate=None,lower=None,upper=None,p_value=1.0,clusters=0)
    rng=np.random.default_rng(731092)
    index=rng.integers(len(values),size=(configuration()["bootstrap_replicates"],len(values)))
    draws=values[index].mean(1)
    point=float(values.mean())
    lower,upper=np.quantile(draws,[.025,.975])
    centered=draws-draws.mean()
    p=(1+np.sum(centered<=point))/(len(draws)+1)
    return dict(estimate=point,lower=float(lower),upper=float(upper),p_value=float(p),clusters=len(values))


def judge_rows(root,phase,role):
    records=json.loads((root/f"{phase}_{role}.json").read_text())
    output=[]
    for r in records:
        if "condition" not in r:continue
        judgement=r["judgement"]
        success=r["coverage"] and not r["numerical_issues"] and r["judge_valid"] and judgement["supported"] and not judgement["abstain"]
        output.append(dict(judge=role,trace_id=r["trace_id"],cluster_id=r["cluster_id"],stratum=r["stratum"],
            condition=r["condition"],operator_method=r.get("operator_method","P"),eligible=r["eligible"],coverage=r["coverage"],valid=r["valid"],fallback=r["fallback"],
            numerical_supported=not r["numerical_issues"],success=success,failed=not success,
            causal_subject="causal_subject" in judgement["issues"],wrong_units="wrong_units" in judgement["issues"],
            judge_valid=r["judge_valid"],judge_abstain=judgement["abstain"]))
    return output


def precision(episodes):
    output=[]
    compact=aggregate(episodes,["cluster","stratum","profile","method"],["miss_fraction","unfinished","mean_sampled_delay"])
    for method in sorted({r["method"] for r in compact}):
        for profile in sorted({r["profile"] for r in compact} - {"nominal"}):
            for metric in ("miss_fraction","mean_sampled_delay"):
                left={ (r["cluster"],r["stratum"]):r[metric] for r in compact if r["method"]==method and r["profile"]==profile}
                right={ (r["cluster"],r["stratum"]):r[metric] for r in compact if r["method"]==method and r["profile"]=="nominal"}
                clusters=defaultdict(list)
                for key in left:clusters[key[0]].append((left[key],right[key]))
                pairs=np.array([np.mean(v,axis=0) for v in clusters.values()])
                difference=pairs[:,0]-pairs[:,1]
                paired=float(difference.var(ddof=1))
                independent=float(pairs[:,0].var(ddof=1)+pairs[:,1].var(ddof=1))
                output.append(dict(method=method,profile=profile,metric=metric,clusters=len(pairs),
                    paired_variance=paired,independent_variance=independent,
                    variance_ratio=independent/paired if paired>1e-14 else None,
                    **{f"effect_{k}":v for k,v in infer(difference).items() if k in ("estimate","lower","upper")}))
    return output


def response_features(p):
    p=np.asarray(p)
    return np.concatenate((p.sum(-1),p.sum(-2).cumsum(-1)[...,:3]),axis=-1)


def reference_analysis():
    root,results=paths()
    packet=json.loads((root/"confirmation_reference_predictions.json").read_text())
    draws=json.loads((root/"confirmation_reference_draws.json").read_text())
    by_id=defaultdict(list)
    for row in draws:by_id[row["trace_id"]].append(row)
    pairs=defaultdict(dict)
    for index,record in enumerate(packet["records"]):pairs[record["pair_id"]][record["endpoint"]]=(index,record)
    weights=np.array([.5/8]*8+[.5/3]*3)
    metrics=[]
    for method,probabilities in packet["predictions"].items():
        probabilities=np.asarray(probabilities)
        for pair_id,entries in pairs.items():
            features=[]
            ces=[]
            p=[]
            for endpoint in (0,1):
                index,record=entries[endpoint]
                action_ids=[a["id"] for a in action_order(record["record"]["observation"])]
                outcomes=by_id[record["id"]]
                sample=np.zeros((len(outcomes),8,4))
                for i,row in enumerate(outcomes):sample[i,action_ids.index(row["action"]),(1,2,4,8).index(row["delay"])]=1
                features.append(response_features(sample))
                p.append(probabilities[index])
                ces.append(float(-(sample.mean(0)*np.log(np.maximum(probabilities[index],1e-8))).sum()))
            delta=response_features(p[1])-response_features(p[0])
            plugin=float(((delta-(features[1].mean(0)-features[0].mean(0)))**2*weights).sum())
            corrected=unbiased_response_error(delta,*features,weights)
            metrics.append(dict(method=method,pair_id=pair_id,cluster=entries[0][1]["cluster_id"],
                stratum=entries[0][1]["stratum"],plugin_error=plugin,unbiased_error=corrected,ce=float(np.mean(ces))))
    summaries=[]
    rng=np.random.default_rng(88093)
    for method in packet["predictions"]:
        rows=[r for r in metrics if r["method"]==method]
        clusters=aggregate(rows,["cluster"],["plugin_error","unbiased_error","ce"])
        for metric in ("plugin_error","unbiased_error","ce"):
            values=np.array([r[metric] for r in clusters])
            index=rng.integers(len(values),size=(configuration()["bootstrap_replicates"],len(values)))
            draws=values[index].mean(1)
            if metric=="unbiased_error" and len(values)>2:
                se=values.std(ddof=1)/np.sqrt(len(values))
                seb=values[index].std(1,ddof=1)/np.sqrt(len(values))
                pivot=(draws-values.mean())/np.maximum(seb,1e-12)
                q=np.quantile(pivot,[.025,.975])
                lo,hi=values.mean()-q[1]*se,values.mean()-q[0]*se
            else:lo,hi=np.quantile(draws,[.025,.975])
            summaries.append(dict(method=method,metric=metric,estimate=float(values.mean()),lower=float(lo),upper=float(hi),clusters=len(values),pairs=len(rows)))
    csv_write(results/"reference_pairs.csv",metrics)
    csv_write(results/"reference_summary.csv",summaries)
    return summaries


def main(phase):
    root,results=paths()
    if phase=="confirmation":require_lock()
    snapshots=json.loads((root/f"{phase}_snapshots.json").read_text())
    episodes=json.loads((root/f"{phase}_episodes.json").read_text())
    interfaces=json.loads((root/f"{phase}_interface.json").read_text())
    audits=[row for role in ("auditor_1","auditor_2") for row in judge_rows(root,phase,role)]
    csv_write(results/f"{phase}_audit_cases.csv",audits)
    audit_summaries=aggregate([r for r in audits if r["eligible"]],["judge","condition"],
        ["coverage","valid","fallback","numerical_supported","success","failed","causal_subject","wrong_units"])
    csv_write(results/f"{phase}_audit_summary.csv",audit_summaries)
    csv_write(results/f"{phase}_audit_by_operator.csv",aggregate([r for r in audits if r["eligible"]],
        ["judge","condition","operator_method"],["coverage","numerical_supported","success","failed"]))
    control=comparison(snapshots,"project_P","P","delay_error")
    simple=comparison(snapshots,"project_P","override_P","kl_to_native")
    interface=comparison([r for r in interfaces if r["method"]!="wire_validation"],"canonical_P","P","reorder_error",unit_keys=("stratum","cluster","snapshot"))
    if phase=="confirmation":
        trace_choice=require_lock()["selection"]["trace_condition"]
    else:
        rendering=json.loads((results/f"{phase}_rendering.json").read_text())["conditions"]
        candidates=("atomic","cards","guarded","free512")
        rates={condition:min(r["success"] for r in audit_summaries if r["condition"]==condition) for condition in candidates}
        trace_choice=sorted(candidates,key=lambda c:(-rates[c],rendering[c]["calls"],c))[0]
    semantics={}
    gates={}
    for role in ("auditor_1","auditor_2"):
        subset=[r for r in audits if r["judge"]==role and r["eligible"]]
        semantics[role]=comparison(subset,trace_choice,"free512","failed",method_key="condition",unit_keys=("trace_id",))
        gates[role]=json.loads((results/f"{phase}_{role}.json").read_text())["pipeline_calibration_gate"]
    pvalues={"configuration_control":simple["p_value"],"trace_delivery":max(s["p_value"] for s in semantics.values()),"interface_repeatability":interface["p_value"]}
    adjusted=holm(pvalues)
    eligible_cards=[r for r in audits if r["condition"]==trace_choice and r["eligible"]]
    coverage=float(np.mean([r["coverage"] for r in eligible_cards])) if eligible_cards else 0
    support=float(np.mean([r["numerical_supported"] for r in eligible_cards])) if eligible_cards else 0
    controlled_rows=[r for r in snapshots if r["method"]=="project_P"]
    wire=[r for r in interfaces if r["method"]=="wire_validation"]
    report=dict(phase=phase,timestamp=now(),configuration_comparison=simple,requested_delay_vs_native=control,distortion_vs_simple_override=simple,
        interface_comparison=interface,trace_comparisons=semantics,auditor_calibration=gates,holm_adjusted_p=adjusted,
        controls=dict(mean_delay_error=float(np.mean([r["delay_error"] for r in controlled_rows])),
            maximum_delay_error=max(r["delay_error"] for r in controlled_rows),maximum_policy_exceedance=max(r["stale_exceedance"] for r in controlled_rows)),
        trace=dict(selected_condition=trace_choice,eligible=len(eligible_cards)//2,coverage=coverage,numerical_support=support),
        integration=dict(faults=len(wire)*5,detected=sum(sum(r[k] for k in ("future_crew","hidden_outcome","duplicate_action","bad_profile","bad_schema")) for r in wire),
            maximum_transport_error=max(r["transport_error"] for r in interfaces if "transport_error" in r),
            maximum_canonical_reorder_error=max(r["reorder_error"] for r in interfaces if r["method"]=="canonical_P")),
        episode_count=len(episodes),exact_replays=sum(r["replay_ok"] for r in episodes),
        limitations=["Targets define synthetic operators, not human behavioral truth or trainee learning.",
            "Projection and canonicalization enforce declared structure; conformance alone is not a novel learning result.",
            "Deterministic cards are an explicit strong baseline; guarded delivery may fall back to them.",
            "A/B share a simulator core; JSON conformance is not government integration.",
            "The reference sample is small; estimator validation is restricted to declared artificial cases."])
    report["supported"]={
        "configuration_control":simple["upper"]<0 and adjusted["configuration_control"]<.05 and report["controls"]["maximum_delay_error"]<=.05 and report["controls"]["maximum_policy_exceedance"]<=.01,
        "trace_delivery":all(gates.values()) and all(s["upper"]<0 for s in semantics.values()) and adjusted["trace_delivery"]<.05 and coverage>=.9 and support>=.95,
        "interface_repeatability":interface["upper"]<0 and adjusted["interface_repeatability"]<.05 and report["integration"]["maximum_canonical_reorder_error"]<=1e-5 and report["integration"]["faults"]==report["integration"]["detected"]}
    csv_write(results/f"{phase}_precision.csv",precision(episodes))
    # All capability/condition means are retained even if not selected for a headline.
    csv_write(results/f"{phase}_capability_means.csv",aggregate(snapshots,["method","profile"],
        ["delay_error","stale_exceedance","entropy","kl_to_native","seconds_per_prediction"]))
    if phase=="confirmation":report["fresh_reference"]=reference_analysis()
    write_json(results/f"{phase}_summary.json",report)
    write_json(root/f"{phase}_summary.json",report)
    print(json.dumps(report,indent=2),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("phase",choices=["development","confirmation"])
    args=parser.parse_args()
    require_runpod()
    main(args.phase)
