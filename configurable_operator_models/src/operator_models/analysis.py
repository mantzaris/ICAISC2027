"""Registered analyses and compact, independently plottable numerical tables."""
from __future__ import annotations

from collections import defaultdict
import csv
import datetime as dt
import json
from pathlib import Path
import sqlite3

import numpy as np
import torch

from .common import digest, evidence_root, file_hash, now, write_json
from .data import classify, historical_world, registry
from .evaluation import ALL_METHODS, definitions, test_worlds
from .labeling import load_labels
from .models import joint_ce, response_error, response_features
from .protocol import project_root, require_test
from .statistics import (fidelity_contrasts, holm, interval, lower_test, nested_reference_bootstrap,
                         paired_cluster_bootstrap, wilson)


def save_table(name, rows):
    root = project_root()/"results/tables"
    root.mkdir(exist_ok=True)
    path = root/f"{name}.csv"
    if not rows:
        raise ValueError(f"No rows for {name}; retain missing stage explicitly")
    columns = list(dict.fromkeys(k for row in rows for k in row))
    with path.open("w", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)
    return dict(file=str(path.relative_to(project_root())), sha256=file_hash(path), rows=len(rows), columns=columns)


def read_table(name):
    with (project_root()/"results/tables"/f"{name}.csv").open() as stream:
        return list(csv.DictReader(stream))


def scalar_ci(values, clusters, seed, replicates=5000):
    rows = [dict(cluster=c, value=float(v)) for c,v in zip(clusters, values)]
    result = paired_cluster_bootstrap(rows, "cluster", ["value"], seed, replicates)
    return dict(estimate=float(result["point"][0]), **interval(result["draws"][:,0]), clusters=result["clusters"])


def predictive_analysis(config, bstar):
    root = evidence_root()/"evaluation"
    tables = dict(fidelity=[], pair_metrics=[], seed_sensitivity=[], configuration_curves=[], delay_cdf=[], contrasts=[])
    tests = {}
    for stage, stratum in (("test_A","S_A"),("test_B","S_B"),("test_H","H_A"),("sensitivity","S_A_alternative")):
        if stage == "sensitivity":
            pairs, q, samples = load_labels(stage)
            original = np.load(root/"test_A_predictions.npz")
            prior_pairs = json.loads((root/"test_A_predictions.json").read_text())["pairs"]
            lookup = {p["pair_id"]:i for i,p in enumerate(prior_pairs)}
            predictions = original["predictions"][:,:, [lookup[p["pair_id"]] for p in pairs]]
        else:
            archive = np.load(root/f"{stage}_predictions.npz")
            predictions, q, samples = archive["predictions"], archive["q"], archive["samples"]
            pairs = json.loads((root/f"{stage}_predictions.json").read_text())["pairs"]
        methods = list(ALL_METHODS)
        ix = np.array([i for i,p in enumerate(pairs) if p["primary"]])
        clusters = [pairs[i]["cluster_id"] for i in ix]
        boot = nested_reference_bootstrap(predictions[:,:,ix], samples[ix], clusters,
                    config["bootstrap_replicates"], config["bootstrap_seed"])
        np.savez_compressed(root/f"{stage}_bootstrap.npz", **{k:v for k,v in boot.items() if isinstance(v,np.ndarray)})
        tests[stratum] = dict(clusters=boot["clusters"], pairs=boot["pairs"], samples_per_member=boot["reference_samples"],
                    H1=fidelity_contrasts(boot,methods,"D",0.85),
                    Hprev=fidelity_contrasts(boot,methods,bstar,0.90),
                    Hmix=fidelity_contrasts(boot,methods,"P_syn",0.90))
        for hypothesis in ("H1","Hprev","Hmix"):
            for component in ("response_error","fidelity_guard"):
                r = tests[stratum][hypothesis][component]
                tables["contrasts"].append(dict(stratum=stratum,hypothesis=hypothesis,component=component,
                    comparator=tests[stratum][hypothesis]["comparator"],**r))
        teacher = torch.as_tensor(q,dtype=torch.float64)
        for m, method in enumerate(methods):
            value = torch.as_tensor(predictions[m],dtype=torch.float64)
            error = torch.stack([response_error(p,teacher) for p in value]).numpy()
            ce = torch.stack([joint_ce(p,teacher).mean(-1) for p in value]).numpy()
            action_tv = (value.sum(-1)-teacher.sum(-1)).abs().sum(-1).mean(-1).numpy()/2
            cdf_error = (value.sum(-2).cumsum(-1)[...,:3]-teacher.sum(-2).cumsum(-1)[...,:3]).abs().mean((-1,-2)).numpy()
            entropy = -(value.clamp_min(1e-8).log()*value).sum((-1,-2)).mean(-1).numpy()
            for metric, points, draws in (("response_error",boot["point_error"],boot["error_draws"]),
                                         ("ce",boot["point_ce"],boot["ce_draws"])):
                tables["fidelity"].append(dict(stratum=stratum,method=method,metric=metric,estimate=float(points[m]),
                                               **interval(draws[m]),clusters=boot["clusters"],pairs=len(ix)))
            for metric, values in (("action_tv",action_tv),("delay_cdf_mae",cdf_error),("joint_entropy",entropy)):
                tables["fidelity"].append(dict(stratum=stratum,method=method,metric=metric,
                    **scalar_ci(values.mean(0)[ix],clusters,config["bootstrap_seed"],config["bootstrap_replicates"]),pairs=len(ix)))
            for i,pair in enumerate(pairs):
                tables["pair_metrics"].append(dict(stratum=stratum,method=method,pair_id=pair["pair_id"],
                    cluster_id=pair["cluster_id"],axis=pair["axis"],primary=int(pair["primary"]),situation=pair["situation"],
                    response_error=float(error[:,i].mean()),ce=float(ce[:,i].mean()),action_tv=float(action_tv[:,i].mean()),
                    delay_cdf_mae=float(cdf_error[:,i].mean())))
            for seed_index in range(3):
                tables["seed_sensitivity"].append(dict(stratum=stratum,method=method,seed=config["student_seeds"][seed_index],
                    duplicated_deterministic_baseline=int(method in ("R","BT")),
                    response_error=float(error[seed_index,ix].mean()),ce=float(ce[seed_index,ix].mean())))
        # Test/retest variation is displayed, never subtracted from model errors.
        if samples.shape[-1] == 16:
            halves = []
            for part in (samples[:,:,:8],samples[:,:,8:]):
                frequencies = np.eye(32)[part].mean(-2).reshape(-1,2,8,4)
                halves.append(torch.as_tensor(frequencies))
            floor = response_error(*halves).numpy()
            tables["fidelity"].append(dict(stratum=stratum,method="T_split",metric="response_error",
                **scalar_ci(floor[ix],clusters,config["bootstrap_seed"],config["bootstrap_replicates"]),pairs=len(ix)))
        # Curve intervals describe cluster variation, not new hypothesis tests.
        if stratum in ("S_A","S_B"):
            for method, probabilities in [(m,predictions[i].mean(0)) for i,m in enumerate(methods)]+[("T",q)]:
                buckets = defaultdict(list)
                cdf_buckets = defaultdict(list)
                for i,pair in enumerate(pairs):
                    if not pair["primary"]:
                        continue
                    for endpoint,obs in enumerate(pair["observations"]):
                        value = obs["profile"][pair["axis"]]
                        assignments = [j for j,a in enumerate(__import__("operator_models.models",fromlist=["action_order"]).action_order(obs)) if a["kind"]=="assign"]
                        assignment = probabilities[i,endpoint,assignments].sum() if assignments else 0.0
                        buckets[(pair["axis"],value)].append((pair["cluster_id"],assignment))
                        if pair["axis"]=="latency" and endpoint==1:
                            cdf = probabilities[i,endpoint].sum(0).cumsum()
                            for delay,prob in zip((1,2,4,8),cdf):
                                cdf_buckets[delay].append((pair["cluster_id"],prob))
                for (axis,value),rows in buckets.items():
                    tables["configuration_curves"].append(dict(stratum=stratum,method=method,axis=axis,value=value,
                        **scalar_ci([r[1] for r in rows],[r[0] for r in rows],config["bootstrap_seed"],config["bootstrap_replicates"])))
                for delay,rows in cdf_buckets.items():
                    tables["delay_cdf"].append(dict(stratum=stratum,method=method,delay=delay,
                        **scalar_ci([r[1] for r in rows],[r[0] for r in rows],config["bootstrap_seed"],config["bootstrap_replicates"])))
    return tests,tables


def operational_analysis(config):
    root = evidence_root()/"evaluation"
    episodes = json.loads((root/"compact.json").read_text())["episodes"] + json.loads((root/"reference.json").read_text())["episodes"]
    raw = [dict(r) for r in episodes]
    output, contrasts = [], []
    rng = np.random.default_rng(config["bootstrap_seed"])
    for stratum in ("S_A","S_B","H_A"):
        rows = [r for r in episodes if r["stratum"]==stratum]
        clusters = sorted({r["cluster_id"] for r in rows})
        grouped = defaultdict(list)
        for r in rows:
            grouped[(r["method"],r["cluster_id"],r["profile"])].append(r)
        profiles = ["nominal","distracted","novice_slow","reduced_information_priority"]
        for method in (*ALL_METHODS,"T"):
            for profile in profiles:
                for metric in ("miss_fraction","weighted_unfinished","idle_fraction","proposal_violations","mean_visible_queue","unfinished","execution_repairs"):
                    values = [np.mean([r[metric] for r in grouped[method,c,profile]]) for c in clusters]
                    output.append(dict(stratum=stratum,method=method,profile=profile,metric=metric,
                        **scalar_ci(values,clusters,config["bootstrap_seed"],config["bootstrap_replicates"])))
        selected = rng.integers(len(clusters),size=(config["bootstrap_replicates"],len(clusters)))
        # Resample the two complete reference replicates within each selected world.
        rep = rng.integers(2,size=(*selected.shape,2))
        for profile in profiles[1:]:
            reference = np.array([[next(r["miss_fraction"] for r in grouped["T",c,profile] if r["replicate"]==j)-
                                   next(r["miss_fraction"] for r in grouped["T",c,"nominal"] if r["replicate"]==j)
                                   for j in range(2)] for c in clusters])
            teacher_delta = reference.mean(1)
            ref_draws = np.take_along_axis(reference[selected],rep,axis=-1).mean(-1)
            for method in (*ALL_METHODS,"T"):
                delta = np.array([np.mean([r["miss_fraction"] for r in grouped[method,c,profile]])-
                                  np.mean([r["miss_fraction"] for r in grouped[method,c,"nominal"]]) for c in clusters])
                for metric,point,draws in (("miss_profile_effect",delta.mean(),delta[selected].mean(1)),
                    ("reference_effect_absolute_error",np.abs(delta-teacher_delta).mean(),np.abs(delta[selected]-ref_draws).mean(1)),
                    ("reference_effect_bias",(delta-teacher_delta).mean(),(delta[selected]-ref_draws).mean(1))):
                    if method=="T" and metric!="miss_profile_effect":
                        continue
                    if method=="T":
                        draws=ref_draws.mean(1)
                    contrasts.append(dict(stratum=stratum,method=method,profile=profile,metric=metric,estimate=float(point),
                                          **interval(draws),clusters=len(clusters)))
    return dict(episodes=raw,outcomes=output,operational_contrasts=contrasts)


def stratified_trace_bootstrap(rows, config):
    rng = np.random.default_rng(config["bootstrap_seed"])
    draws = np.zeros(config["bootstrap_replicates"])
    point = 0.0
    for stratum in ("S_A","S_B","H_A"):
        selected = [r for r in rows if r["stratum"]==stratum]
        if not selected:
            continue
        result = paired_cluster_bootstrap(selected,"cluster_id",["difference"],int(rng.integers(2**31)),config["bootstrap_replicates"])
        weight = len(selected)/len(rows)
        draws += weight*result["draws"][:,0]
        point += weight*float(result["point"][0])
    return point,draws


def trace_analysis(config):
    from .audit import numerical_issues
    root = evidence_root()/"audit"
    rendered = json.loads((root/"rendered.json").read_text())
    calibration, case_tables, rates, challenges, tests = {}, [], [], [], {}
    lookup = {}
    for role in ("auditor_1","auditor_2"):
        calibration[role] = json.loads((project_root()/"results/manifests"/f"{role}_final.json").read_text())
        records = json.loads((root/f"{role}_final.json").read_text())
        for row in records:
            if "truth" in row:
                challenges.append(dict(judge=role,case_id=row["id"],truth=row["truth"],valid=int(row["valid"]),
                    supported=int(row["result"]["supported"]),abstain=int(row["result"]["abstain"]),issues="|".join(row["result"]["issues"])))
                continue
            covered = row["coverage"] and row["valid"] and not row["result"]["abstain"]
            failed = not covered or not row["result"]["supported"] or bool(row["numerical_issues"])
            claims = (row["packet"].get("explanation") or {}).get("claims",[])
            unsupported = 0
            for claim in claims:
                packet = dict(row["packet"],explanation=dict(abstain=False,claims=[claim]))
                unsupported += bool(numerical_issues(packet))
            r = dict(judge=role,trace_id=row["trace_id"],stratum=row["stratum"],cluster_id=row["cluster_id"],condition=row["condition"],
                eligible=int(row["eligible"]),coverage=int(covered),renderer_coverage=int(row["coverage"]),failed=int(failed),
                judge_supported=int(row["result"]["supported"]),judge_abstain=int(row["result"]["abstain"]),
                judge_valid=int(row["valid"]),claims=len(claims),numerically_unsupported_claims=unsupported,
                numerical_failure=int(bool(row["numerical_issues"])))
            case_tables.append(r)
            lookup[role,row["trace_id"],row["condition"]]=r
        paired = []
        for tid in sorted({r["trace_id"] for r in case_tables if r["judge"]==role and r["eligible"]}):
            a,b = lookup[role,tid,"record"],lookup[role,tid,"ledger"]
            paired.append(dict(stratum=a["stratum"],cluster_id=a["cluster_id"],difference=b["failed"]-a["failed"]))
        if paired:
            point,draws = stratified_trace_bootstrap(paired,config)
            test = lower_test(point,draws,config["metrics"]["H2_failure_difference"])
        else:
            test = dict(estimate=None,lower=None,upper=None,p_value=1.0,decision="inconclusive",threshold=-0.1)
        tests[role] = dict(effect=test,eligible=len(paired))
        for stratum in ("all","S_A","S_B","H_A"):
            for condition in ("record","ledger"):
                rows = [r for r in case_tables if r["judge"]==role and r["eligible"] and r["condition"]==condition and (stratum=="all" or r["stratum"]==stratum)]
                count=len(rows)
                claims=sum(r["claims"] for r in rows)
                coverage=sum(r["coverage"] for r in rows)/count if count else 0.0
                failure=sum(r["failed"] for r in rows)/count if count else 1.0
                rates.append(dict(judge=role,stratum=stratum,condition=condition,eligible=count,coverage=coverage,
                    failure=failure,renderer_coverage=sum(r["renderer_coverage"] for r in rows)/count if count else 0.0,
                    claims=claims,numerical_unsupported_claim_rate=sum(r["numerically_unsupported_claims"] for r in rows)/claims if claims else None,
                    unsupported_case_rate_among_covered=sum(r["failed"] and r["coverage"] for r in rows)/sum(r["coverage"] for r in rows) if any(r["coverage"] for r in rows) else None))
        ledger_rate=next(r for r in rates if r["judge"]==role and r["stratum"]=="all" and r["condition"]=="ledger")
        tests[role]["coverage_gate"]=ledger_rate["coverage"]>=config["metrics"]["H2_minimum_coverage"]
    selected=json.loads((root/"selected_traces.json").read_text())
    replay=[dict(trace_id=r["id"],stratum=r["stratum"],cluster_id=r["cluster_id"],eligible=int(r["eligible"]),
                 prediction_error=r["prediction_replay_max_error"],ledger_error=r["ledger_replay_max_error"]) for r in selected]
    replay_gate=all(max(r["prediction_error"],r["ledger_error"])<=config["metrics"]["replay_tolerance"] for r in replay)
    eligibility=sum(r["eligible"] for r in selected)
    h2=dict(judges=tests,calibration=calibration,eligible=eligibility,numerical_replay_gate=replay_gate,
            p_value=max(t["effect"]["p_value"] for t in tests.values()),
            gates_pass=eligibility>=config["metrics"]["H2_minimum_eligible"] and replay_gate and
                       all(c["gate"] for c in calibration.values()) and all(t["coverage_gate"] for t in tests.values()))
    disagreement=[]
    for row in rendered:
        a,b=(lookup[role,row["trace_id"],row["condition"]] for role in ("auditor_1","auditor_2"))
        disagreement.append(dict(trace_id=row["trace_id"],stratum=row["stratum"],cluster_id=row["cluster_id"],
            condition=row["condition"],eligible=int(row["eligible"]),
            semantic_disagreement=int((a["judge_supported"],a["judge_abstain"],a["judge_valid"])!=(b["judge_supported"],b["judge_abstain"],b["judge_valid"])),
            failed_case_disagreement=int(a["failed"]!=b["failed"])))
    return h2,dict(audit_cases=case_tables,audit_rates=rates,audit_challenges=challenges,trace_replay=replay,audit_disagreement=disagreement)


def efficiency_analysis(config):
    root=evidence_root()
    timings=[json.loads(p.read_text()) for p in sorted((root/"timing").glob("*.json"))]
    tidy=[{k:v for k,v in r.items() if k!="episode_ids"} for r in timings]
    for r in tidy:
        r["episodes_per_second"]=r["episodes"]/(r["episode_seconds"] if r["mode"]=="batch1" else r["full_pipeline_seconds"])
        r["basis"]="online complete episode including P ledger" if r["mode"]=="batch1" else "batch of four including replay and archival pipeline"
    ratios=[]
    for block in range(5):
        teacher=next(r for r in timings if r["method"]=="T" and r["mode"]=="batch1" and r["block"]==block)
        proposed=[r for r in timings if r["method"]=="P" and r["mode"]=="batch1" and r["block"]==block]
        if len(proposed)!=3:
            raise RuntimeError("Missing timed training seed")
        ratios.append(teacher["episode_seconds"]/np.mean([r["episode_seconds"] for r in proposed]))
    rng=np.random.default_rng(config["bootstrap_seed"])
    logs=np.log(ratios)
    sampled=rng.integers(5,size=(config["bootstrap_replicates"],5))
    draws=np.log(config["metrics"]["H3_speedup"])-logs[sampled].mean(1)
    h3=lower_test(np.log(config["metrics"]["H3_speedup"])-logs.mean(),draws)
    h3.update(speedup=float(np.exp(logs.mean())),speedup_lower=float(np.exp(np.quantile(logs[sampled].mean(1),.025))),
              speedup_upper=float(np.exp(np.quantile(logs[sampled].mean(1),.975))),blocks=5,block_ratios=ratios,
              basis="five matched batch-one blocks, three episode strata per block; P includes all intervention construction",
              valid=all(r["timing_valid"] for r in timings if r["method"] in ("P","T") and r["mode"]=="batch1"))
    with sqlite3.connect(root/"generations/calls.sqlite") as db:
        calls=[dict(zip(("stage","calls","input_tokens","output_tokens","summed_request_seconds"),r))
               for r in db.execute("SELECT stage,count(*),sum(input_tokens),sum(output_tokens),sum(seconds) FROM calls GROUP BY stage")]
    selection=json.loads((root/"training/selection.json").read_text())
    stage=json.loads((root/"stage_teacher_labels.json").read_text())
    fitting=(sum(t["fit"].get("seconds",0) for m in selection["methods"].values() for t in m.get("trials",[]))+
        sum(r.get("seconds",0) for m in selection["methods"].values() for r in m.get("final",[])))
    # All teacher labels and all comparator tuning are conservatively charged.
    offline=stage["server_wall_seconds"]+fitting
    online={}
    for method in (*ALL_METHODS,"T"):
        subset=[r for r in tidy if r["method"]==method and r["mode"]=="batch1"]
        online[method]=float(np.mean([r["episode_seconds"]/r["episodes"] for r in subset]))
    difference=online["T"]-online["P"]
    amortization=[dict(episodes=int(n),direct_seconds=float(n*online["T"]),
                       proposed_seconds=float(offline+n*online["P"]),offline_seconds=offline)
                  for n in np.unique(np.round(np.geomspace(1,100000,60)).astype(int))]
    costs=dict(incremental_offline_seconds=offline,offline_basis="all shared label service wall time plus all fitted-model optimization time",
               online_seconds=online,break_even_episodes=float(offline/difference) if difference>0 else None,
               dollar_estimate=None,dollar_reason="Actual invoice rate was not supplied; no dollar savings inferred.",
               calls=sum(r["calls"] for r in calls),calls_by_stage=calls,
               measured_episode_replay_cpu_core_hours=sum(r.get("process_cpu_seconds",0) for r in timings)/3600,
               cpu_scope="Complete-episode, replay and archival pipeline process CPU; excludes independent inference-server hosting. Earlier acquisition/label-preparation CPU was not separately instrumented.")
    return h3,costs,dict(timing=tidy,amortization=amortization,call_counts=calls)


def demand_analysis(config,data_config):
    root=evidence_root()
    days,hours,families,interarrivals=[],[],[],[]
    for split in ("train","development","test"):
        all_rows=[]
        for day in registry(data_config)["splits"][split]:
            records=json.loads((root/"data"/split/day/"records.json").read_text())
            summary=json.loads((root/"data"/split/day/"summary.json").read_text())
            kept=min(data_config["window"]["max_requests"],len(records))
            days.append(dict(split=split,day=day,population_count=summary["population_count"],downloaded=len(records),
                retained_for_simulation=kept,extraction_fraction=len(records)/max(1,summary["population_count"]),
                simulation_fraction=kept/max(1,len(records)),capped=int(summary["capped"]),eligible=int(summary["eligible"]),
                missing_borough=summary["missing"]["borough"]))
            times=np.array([(dt.datetime.fromisoformat(r["created_date"])-dt.datetime.fromisoformat(day)).total_seconds()/60 for r in records])
            for value in np.diff(times):
                interarrivals.append(dict(track=f"observed_{split}",minutes=float(value)))
            all_rows.extend(records)
        for hour in range(24):
            hours.append(dict(track=f"observed_{split}",hour=hour,proportion=sum(int(r["created_date"][11:13])==hour for r in all_rows)/len(all_rows),n=len(all_rows)))
        for family in ("drainage","tree","debris"):
            families.append(dict(track=f"observed_{split}",family=family,proportion=sum(classify(r,data_config)==family for r in all_rows)/len(all_rows),n=len(all_rows)))
    synthetic,_=test_worlds(config,data_config)
    # Only mixed worlds assess generator composition; designed pure-family stress
    # strata are intentionally not a forecast of the observed category mixture.
    requests=[r for w in synthetic if w.situation=="mixed" for r in w.requests]
    for hour in range(24):
        hours.append(dict(track="generated_mixed",hour=hour,proportion=sum(min(23,int(r.arrival/100*24))==hour for r in requests)/len(requests),n=len(requests)))
    for family in ("drainage","tree","debris"):
        families.append(dict(track="generated_mixed",family=family,proportion=sum(r.family==family for r in requests)/len(requests),n=len(requests)))
    for world in synthetic:
        if world.situation=="mixed":
            for value in np.diff([r.arrival/100*1440 for r in world.requests]):
                interarrivals.append(dict(track="generated_mixed",minutes=float(value)))
    cdf=[]
    for track in sorted({r["track"] for r in interarrivals}):
        values=[r["minutes"] for r in interarrivals if r["track"]==track]
        for probability in np.linspace(0,1,101):
            cdf.append(dict(track=track,probability=float(probability),minutes=float(np.quantile(values,probability)),n=len(values)))
    return dict(data_days=days,demand_hours=hours,demand_families=families,demand_interarrival_cdf=cdf)


def analyze(config,data_config):
    freeze=require_test(config)
    selection=json.loads((evidence_root()/"training/selection.json").read_text())
    fidelity,tables=predictive_analysis(config,selection["bstar"])
    tables.update(operational_analysis(config))
    h2,trace_tables=trace_analysis(config)
    tables.update(trace_tables)
    h3,costs,cost_tables=efficiency_analysis(config)
    tables.update(cost_tables)
    tables.update(demand_analysis(config,data_config))
    hmix=fidelity["H_A"]["Hmix"]
    adjusted=holm(dict(H2=h2["p_value"],H3=h3["p_value"],Hmix=hmix["conjunction_p"]))
    decisions=dict(H1_A=fidelity["S_A"]["H1"]["supported"],Hprev_A=fidelity["S_A"]["Hprev"]["supported"],
                   H1_B=fidelity["S_B"]["H1"]["supported"],Hprev_B=fidelity["S_B"]["Hprev"]["supported"],
                   Hmix=hmix["supported"] and adjusted["Hmix"]<.05,
                   H2=h2["gates_pass"] and all(r["effect"]["decision"]=="supported" for r in h2["judges"].values()) and adjusted["H2"]<.05,
                   H3=h3["valid"] and h3["decision"]=="supported" and adjusted["H3"]<.05)
    decisions["stronger_headline_A"]=decisions["H1_A"] and decisions["Hprev_A"]
    report=dict(timestamp=now(),protocol_hash=freeze["protocol_hash"],source_commit=freeze["source_commit"],bstar=selection["bstar"],
                fidelity=fidelity,H2=h2,H3=h3,Hmix=hmix,holm_adjusted_p=adjusted,decisions=decisions,costs=costs,
                interpretation="Agreement with frozen synthetic operators and consequences in declared simulations; no human or operational validation.")
    manifests={name:save_table(name,rows) for name,rows in tables.items()}
    write_json(project_root()/"results/summary.json",report)
    write_json(project_root()/"results/manifests/analysis.json",dict(protocol_hash=freeze["protocol_hash"],source_commit=freeze["source_commit"],
               bootstrap_replicates=config["bootstrap_replicates"],tables=manifests,summary_sha256=file_hash(project_root()/"results/summary.json")))
    print(json.dumps(dict(decisions=decisions,bstar=selection["bstar"],holm=adjusted),indent=2),flush=True)
