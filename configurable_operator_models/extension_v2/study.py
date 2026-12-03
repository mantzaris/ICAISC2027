"""Bounded capability exploration and locked fresh confirmation; RunPod only."""
from __future__ import annotations

import argparse
from collections import defaultdict
import copy
import csv
from dataclasses import asdict, replace
import json
import itertools
from pathlib import Path
import sqlite3
import time

import numpy as np
import torch
import yaml

from operator_models.common import canonical, digest, evidence_root, file_hash, keyed_rng, now, require_runpod, write_json
from operator_models.data import acquire, historical_world, registry
from operator_models.design import calibrated_world
from operator_models.evaluation import predictor, write_gzip, read_gzip
from operator_models.models import action_order, intervention_ledger, sample_distribution
from operator_models.pilot import exploration_operator
from operator_models.protocol import require_test
from operator_models.simulator import Profile, rollout
from methods import (canonical_observation, controlled, distribution_metrics, stale_mask,
                     targets, validate_wire, wire_roundtrip, wrap)

PROJECT = Path(__file__).resolve().parents[1]
HERE = Path(__file__).resolve().parent


def paths():
    require_runpod()
    root = evidence_root()/"extension_v2"
    results = PROJECT/"results/extension_v2"
    root.mkdir(exist_ok=True)
    results.mkdir(exist_ok=True)
    return root, results


def configuration():
    return json.loads((HERE/"protocol.json").read_text())


def original_configuration():
    return yaml.safe_load((PROJECT/"configs/protocol.yaml").read_text())


def model_configuration():
    config = original_configuration()
    extension = configuration()
    config["resources"]["total_calls_max"] = min(extension["global_calls_max"], extension["original_calls"]+extension["additional_calls_max"])
    return config


def profiles():
    return [
        Profile("nominal", information_loss=0.1),
        Profile("novice_slow", proficiency=0.1, latency=0.85, information_loss=0.1),
        Profile("careful", proficiency=1.0, latency=0.5, policy="verify_stale", information_loss=0.1),
        Profile("low_information", information_loss=0.5),
        Profile("quick", latency=0.0, information_loss=0.1),
        Profile("deliberative", latency=1.0, information_loss=0.1),
        Profile("urgent", priority=1.0, latency=0.25, information_loss=0.1),
        Profile("age_priority", priority=0.0, latency=0.25, information_loss=0.1),
        Profile("distracted", distraction=1.0, latency=0.5, information_loss=0.1),
        Profile("undistracted", distraction=0.0, latency=0.5, information_loss=0.1),
        Profile("careless_policy", proficiency=0.0, latency=0.5, policy="verify_stale", information_loss=0.1),
        Profile("fast_policy", proficiency=0.75, latency=0.0, policy="verify_stale", information_loss=0.1),
    ]


def source_files():
    return {str(p.relative_to(PROJECT)): file_hash(p) for p in sorted(HERE.glob("*"))
            if p.suffix in (".py", ".json", ".md", ".txt") and not p.name.startswith("report")}


def require_lock():
    root, _ = paths()
    path = root/"confirmation_lock.json"
    if not path.exists():
        raise RuntimeError("Fresh confirmation is inaccessible before its source/selection lock")
    lock = json.loads(path.read_text())
    if lock["source_files"] != source_files():
        raise RuntimeError("Extension scientific source changed after confirmation lock")
    require_test(original_configuration())
    return lock


def fresh_data_config():
    config = yaml.safe_load((PROJECT/"configs/data.yaml").read_text())
    config["seed"] = configuration()["seed"]
    config["splits"] = {"extension_confirm": dict(start="2026-10-01", end="2026-11-01", days=configuration()["confirmation_historical_days"])}
    return config


def worlds(phase):
    config = configuration()
    calibration = json.loads((PROJECT/"configs/calibration.json").read_text())
    n = config["development_synthetic_worlds" if phase == "development" else "confirmation_synthetic_worlds"]
    synthetic = []
    for i in range(n):
        world = calibrated_world(config["seed"], f"extension:{phase}:S:{i}", calibration, "mixed")
        stress = ("nominal", "burst", "slow_service")[i%3]
        if stress == "burst":
            world = replace(world, requests=tuple(replace(r, arrival=r.arrival/2, deadline=r.deadline-r.arrival/2) for r in world.requests))
        elif stress == "slow_service":
            world = replace(world, requests=tuple(replace(r, services=tuple(x*1.5 for x in r.services)) for r in world.requests))
        synthetic.append((world, stress))
    if phase == "development":
        data_config = yaml.safe_load((PROJECT/"configs/data.yaml").read_text())
        days = registry(data_config)["splits"]["development"][:config["development_historical_days"]]
        historical = [(historical_world(day,"development",data_config),"observed_arrivals") for day in days]
    else:
        require_lock()
        data_config = fresh_data_config()
        rows = acquire(data_config, "extension_confirm", paths()[1]/"data")
        historical = [(historical_world(r["day"],"extension_confirm",data_config),"observed_arrivals") for r in rows if r["eligible"]]
    return [(world, adapter, stress) for world, stress in synthetic for adapter in ("A", "B")] + [(world,"A",stress) for world,stress in historical]


def predictors(seed, selected=None):
    bases = {method:predictor(method,seed,device="cpu")[0] for method in ("R", "D", "K", "P")}
    values = {**bases, "canonical_P":wrap(bases["P"],"canonical"),
              "override_P":wrap(bases["P"],"override"),
              "project_P":wrap(bases["P"],"project"), "project_D":wrap(bases["D"],"project"),
              "delay_only_P":wrap(bases["P"],"delay_only"), "policy_only_P":wrap(bases["P"],"policy_only")}
    return {key:value for key,value in values.items() if selected is None or key in selected}


def csv_write(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    fields = sorted({key for row in rows for key in row})
    with path.open("w", newline="") as stream:
        writer=csv.DictWriter(stream,fields)
        writer.writeheader()
        writer.writerows(rows)


def aggregate(rows, keys, values):
    groups=defaultdict(list)
    for row in rows:
        groups[tuple(row[k] for k in keys)].append(row)
    result=[]
    for group, records in sorted(groups.items()):
        item=dict(zip(keys,group))
        item["n"] = len(records)
        for name in values:
            selected = [r[name] for r in records if r.get(name) is not None]
            item[name]=float(np.mean(selected)) if selected else None
        result.append(item)
    return result


def observations_for(world, adapter):
    trajectory=rollout(world,Profile("extension_explore",information_loss=0.1),exploration_operator,adapter)
    rows=sorted(trajectory["records"],key=lambda r:digest([world.world_id,adapter,r["input_hash"],"v2_snapshot"]))
    return [r["observation"] for r in rows[:4]]


def with_profile(observation, profile):
    obs=copy.deepcopy(observation)
    obs["profile"]=asdict(profile)
    obs["workload"]=min(1.0,len(obs["requests"])/12+profile.distraction/2)
    return obs


def snapshot_study(phase, inventory, chosen_profiles):
    root,results=paths()
    outfile=root/f"{phase}_snapshots.json"
    if outfile.exists():
        return json.loads(outfile.read_text())
    seeds=configuration()["student_seeds"] if phase=="confirmation" else configuration()["student_seeds"][:1]
    rows=[]
    observations=[]
    for world,adapter,stress in inventory:
        for index,base in enumerate(observations_for(world,adapter)):
            for profile in chosen_profiles:
                observations.append((world,adapter,stress,index,with_profile(base,profile)))
    for seed in seeds:
        models=predictors(seed)
        obs=[o[-1] for o in observations]
        # Bounded chunks avoid unnecessarily large encoder tensors.
        native=np.concatenate([models["P"](obs[i:i+128]) for i in range(0,len(obs),128)])
        for method,predict in models.items():
            started=time.perf_counter()
            values=np.concatenate([predict(obs[i:i+128]) for i in range(0,len(obs),128)])
            elapsed=time.perf_counter()-started
            for metadata,p,reference in zip(observations,values,native):
                world,adapter,stress,index,observation=metadata
                rows.append(dict(method=method,seed=seed,stratum=f"{world.source}_{adapter}",cluster=world.cluster_id,
                    stress=stress,snapshot=index,profile=observation["profile"]["profile_id"],
                    seconds_per_prediction=elapsed/len(obs),**distribution_metrics(observation,p,reference)))
            print(json.dumps(dict(stage="snapshots",phase=phase,seed=seed,method=method,observations=len(obs))),flush=True)
    write_json(outfile,rows)
    compact=aggregate(rows,["stratum","cluster","stress","profile","method"],
        ["delay_error","stale_exceedance","policy_applicable","kl_to_native","entropy","action_change","wait_probability","delay_mean","delay_target","stale_mass","stale_budget","seconds_per_prediction"])
    csv_write(results/f"{phase}_snapshots.csv",compact)
    return rows


def run_episode(world, adapter, stress, profile, replicate, seed, method, predict, phase):
    root,_=paths()
    eid=digest([phase,world.world_id,adapter,asdict(profile),replicate,seed,method])[:24]
    folder=root/"episodes"/phase/eid
    summary_path=folder/"summary.json"
    if summary_path.exists():
        return json.loads(summary_path.read_text())
    folder.mkdir(parents=True,exist_ok=True)
    def operator(obs,rng):
        p=np.asarray(predict([obs])[0],float)
        # Common uniforms are keyed before the profile is applied. Timing and
        # differing trajectories remain genuine consequences of the profile.
        shared=keyed_rng(world.seed,world.world_id,adapter,seed,replicate,obs["time"],"extension_common_operator")
        return sample_distribution(obs,p/p.sum(),shared)
    start=time.perf_counter()
    trajectory=rollout(world,profile,operator,adapter,replicate)
    seconds=time.perf_counter()-start
    replay=rollout(world,profile,None,adapter,replicate,saved=trajectory["records"])
    replay_ok=digest(trajectory["events"])==digest(replay["events"]) and trajectory["outcomes"]==replay["outcomes"]
    if not replay_ok:
        raise AssertionError("Extension replay failed")
    proposed=[e for e in trajectory["events"] if e["kind"]=="proposal"]
    summary=dict(episode_id=eid,phase=phase,stratum=f"{world.source}_{adapter}",cluster=world.cluster_id,
        stress=stress,profile=profile.profile_id,method=method,seed=seed,replicate=replicate,
        seconds=seconds,replay_ok=replay_ok,decisions=len(proposed),
        mean_sampled_delay=float(np.mean([e["delay"] for e in proposed])),
        assignment_rate=float(np.mean([e["action"].startswith("assign:") for e in proposed])),
        update_rate=float(np.mean([e["action"]=="update" for e in proposed])),
        wait_rate=float(np.mean([e["action"]=="wait" for e in proposed])),
        policy_violation_rate=sum(e["policy_violation"] for e in proposed)/len(proposed),**trajectory["outcomes"])
    write_gzip(folder/"trajectory.json.gz",trajectory)
    write_json(summary_path,summary)
    return summary


def episode_study(phase, inventory, chosen_profiles):
    root,results=paths()
    config=configuration()
    methods=["R","D","P","override_P","project_P","project_D"]
    seeds=config["student_seeds"] if phase=="confirmation" else config["student_seeds"][:1]
    repeats=range(config["rollout_replicates"] if phase=="confirmation" else 1)
    rows=[]
    stage_cpu_start=time.process_time()
    for seed in seeds:
        models=predictors(seed,methods)
        for method,predict in models.items():
            for world,adapter,stress in inventory:
                for profile in chosen_profiles:
                    for replicate in repeats:
                        rows.append(run_episode(world,adapter,stress,profile,replicate,seed,method,predict,phase))
                        if time.process_time()-stage_cpu_start > config["additional_cpu_hours_max"]*3600:
                            raise RuntimeError("Extension episode CPU budget reached; preserve partial inventory")
            print(json.dumps(dict(stage="episodes",phase=phase,method=method,seed=seed,completed=len(rows))),flush=True)
    write_json(root/f"{phase}_episodes.json",rows)
    values=["seconds","decisions","replay_ok","mean_sampled_delay","assignment_rate","update_rate","wait_rate",
            "policy_violation_rate","miss_fraction","unfinished","weighted_unfinished","idle_fraction","execution_repairs"]
    compact=aggregate(rows,["stratum","cluster","stress","profile","method"],values)
    csv_write(results/f"{phase}_episodes.csv",compact)
    return rows


def interface_study(phase, inventory):
    root,results=paths()
    models=predictors(configuration()["student_seeds"][0],["R","D","P","canonical_P"])
    models["canonical_D"]=wrap(models["D"],"canonical")
    rows=[]
    for world,adapter,stress in inventory:
        for index,obs in enumerate(observations_for(world,adapter)):
            transport=wire_roundtrip(obs)
            altered=copy.deepcopy(obs)
            altered["candidates"]=list(reversed(altered["candidates"]))
            for method,predict in models.items():
                values=predict([obs,transport,altered])
                rows.append(dict(cluster=world.cluster_id,stratum=f"{world.source}_{adapter}",snapshot=index,method=method,
                    transport_error=float(np.max(np.abs(values[0]-values[1]))),
                    reorder_error=float(np.max(np.abs(values[0]-values[2])))))
            faults={}
            for kind in ("future_crew","hidden_outcome","duplicate_action","bad_profile","bad_schema"):
                bad=copy.deepcopy(obs)
                if kind=="future_crew": bad["crews"][0]["time"]=bad["time"]+1
                elif kind=="hidden_outcome": bad["requests"].append({"deadline":999})
                elif kind=="duplicate_action": bad["candidates"].append(bad["candidates"][0])
                elif kind=="bad_profile": bad["profile"]["latency"]=float("nan")
                else: bad["schema_version"]=99
                try:
                    wire_roundtrip(bad)
                    faults[kind]=False
                except (ValueError,KeyError,TypeError):
                    faults[kind]=True
            rows.append(dict(cluster=world.cluster_id,stratum=f"{world.source}_{adapter}",snapshot=index,method="wire_validation",**faults))
    csv_write(results/f"{phase}_interface.csv",rows)
    write_json(root/f"{phase}_interface.json",rows)
    return rows


def select_trace_records(phase, episode_rows):
    root,results=paths()
    destination=root/f"{phase}_traces.json"
    if destination.exists():
        return json.loads(destination.read_text())
    methods=["P"] if phase=="development" else ["P","project_P"]
    models=predictors(configuration()["student_seeds"][0],methods)
    per_stratum=8 if phase=="development" else configuration()["trace_records"]//(3*len(methods))
    selected=[]
    for stratum,method in itertools.product(("S_A","S_B","H_A"),methods):
        candidates=[]
        for row in episode_rows:
            if row["method"]!=method or row["seed"]!=configuration()["student_seeds"][0] or row["replicate"]!=0 or row["stratum"]!=stratum:
                continue
            trajectory=read_gzip(root/"episodes"/phase/row["episode_id"]/"trajectory.json.gz")
            for i,record in enumerate(trajectory["records"]):
                candidates.append(dict(id=digest([phase,row["episode_id"],i,"extension_trace"]),stratum=stratum,
                    cluster_id=row["cluster"],profile=row["profile"],operator_method=method,record=record))
        # Group round robin avoids a single long trajectory dominating selection.
        groups=defaultdict(list)
        for row in candidates: groups[row["cluster_id"]].append(row)
        for group in groups.values(): group.sort(key=lambda r:r["id"])
        ordered=sorted(groups,key=lambda c:digest([phase,stratum,c,"trace_group"]))
        rows=[]
        for rank in range(max(map(len,groups.values()))):
            for key in ordered:
                if rank<len(groups[key]) and len(rows)<per_stratum: rows.append(groups[key][rank])
            if len(rows)==per_stratum: break
        selected.extend(rows)
    for row in selected:
        record=row["record"]
        record["extras"]["ledger"]=intervention_ledger(record["observation"],record["action"],models[row["operator_method"]])
        row["eligible"]=any(abs(x["action_probability_effect"])>=0.05 or abs(x["delay_minutes_effect"])>=0.25 for x in record["extras"]["ledger"])
    write_json(destination,selected)
    write_json(results/f"{phase}_trace_selection.json",dict(records=len(selected),eligible=sum(r["eligible"] for r in selected),
        ids=[r["id"] for r in selected],selection="hash/group round robin; no replacement by effect or explanation quality"))
    return selected


def select_development(snapshot_rows, episode_rows):
    root,results=paths()
    # Capability priorities fixed in PROTOCOL, not search for favorable test p-values.
    nominal=[r for r in episode_rows if r["method"]=="project_P" and r["profile"]=="nominal"]
    by_key={(r["stratum"],r["cluster"]):r for r in nominal}
    scores={}
    mandatory=["nominal","novice_slow","careful","low_information"]
    for profile in profiles():
        if profile.profile_id in mandatory: continue
        values=[]
        for row in episode_rows:
            if row["method"]!="project_P" or row["profile"]!=profile.profile_id: continue
            base=by_key[(row["stratum"],row["cluster"])]
            values.append(abs(row["mean_sampled_delay"]-base["mean_sampled_delay"])/7+abs(row["assignment_rate"]-base["assignment_rate"]))
        scores[profile.profile_id]=float(np.mean(values))
    extra=sorted(scores,key=lambda name:(-scores[name],name))[:2]
    stratum_scores={}
    for stratum in ("S_A","S_B","H_A"):
        stratum_scores[stratum]=float(np.mean([abs(r["miss_fraction"]-by_key[(r["stratum"],r["cluster"])]["miss_fraction"])
            for r in episode_rows if r["method"]=="project_P" and r["profile"]!="nominal" and r["stratum"]==stratum]))
    illustrative_stratum=sorted(stratum_scores,key=lambda k:(stratum_scores[k],k))[1]
    record=dict(timestamp=now(),profiles=mandatory+extra,profile_separation_scores=scores,
        illustrative_stratum=illustrative_stratum,illustrative_stratum_scores=stratum_scores,
        illustrative_rule="Median development stratum by absolute profile-induced miss change, then hash-first controlled confirmation trace with nonempty ledger; no effect threshold or explanation-quality filtering.",
        selected_families=["configuration_control","trace_delivery","interface_repeatability"],
        policy="Engineering conformance plus paired comparative effects; retain all other families as exploratory diagnostics.",
        comparisons=["project_P versus override_P: KL distortion at matched declared targets", "development-selected renderer versus free512: eligible failed-explanation rate", "canonical_P versus P: menu-reordering probability error"],
        note="Final renderer and showcase families are selected from complete development results at freeze; every comparison and all strong controls are retained.")
    write_json(root/"development_selection.json",record)
    write_json(results/"development_selection.json",record)
    return record


def freeze(source_commit):
    root,results=paths()
    require_test(original_configuration())
    selection=json.loads((root/"development_selection.json").read_text())
    summary=json.loads((results/"development_summary.json").read_text())
    selection["trace_condition"]=summary["trace"]["selected_condition"]
    selection["trace_selection_rule"]="Maximize the smaller development supported fraction across judges; break ties by fewer model calls, then name."
    selection["comparisons"]=["project_P versus override_P: KL distortion at matched declared timing/policy settings",
        f"{selection['trace_condition']} versus free512: eligible failed-explanation rate", "canonical_P versus P: menu-reordering probability error"]
    selection["selected_families"]=[name for name in ("configuration_control","trace_delivery","interface_repeatability") if summary["supported"][name]]
    selection["all_comparisons_retained"]=True
    checks=json.loads((results/"tests.json").read_text())
    if not checks["passed"]: raise RuntimeError("Extension checks must pass")
    # Generated renderer/auditor development records must exist before freeze.
    for filename in ("development_rendering.json","development_auditor_1.json","development_auditor_2.json","statistics_validation.json"):
        if not (results/filename).exists(): raise RuntimeError(f"Missing development stage: {filename}")
    if not json.loads((results/"statistics_validation.json").read_text())["gate_pass"]:
        raise RuntimeError("Known-probability estimator validation failed")
    record=dict(timestamp=now(),source_commit=source_commit,source_files=source_files(),selection=selection,
        data_registry=registry(fresh_data_config()),original_protocol_hash="a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f",
        checks_sha256=file_hash(results/"tests.json"),configuration=configuration(),test_accessed=False)
    record["protocol_hash"]=digest(record)
    if (root/"confirmation_lock.json").exists(): raise RuntimeError("Lock immutable")
    write_json(root/"confirmation_lock.json",record)
    write_json(results/"confirmation_lock.json",record)
    print(json.dumps(record,indent=2))


def timing_study(phase, inventory):
    root,results=paths()
    chosen=["D","P","override_P","project_P","project_D"]
    models=predictors(configuration()["student_seeds"][0],chosen)
    rows=[]
    for block in range(5):
        world,adapter,_=inventory[block%len(inventory)]
        profile=Profile("timing_nominal",information_loss=.1)
        order=sorted(chosen,key=lambda method:digest([block,method,"timing_order"]))
        for method in order:
            predict=models[method]
            def operator(obs,rng):
                p=np.asarray(predict([obs])[0],float)
                return sample_distribution(obs,p/p.sum(),rng)
            # Warm each callable before its independent timed complete episode.
            predict([observations_for(world,adapter)[0]])
            start=time.perf_counter()
            trace=rollout(world,profile,operator,adapter,block)
            rows.append(dict(block=block,method=method,seconds=time.perf_counter()-start,
                decisions=len(trace["records"]),adapter=adapter,world=world.world_id))
    csv_write(results/f"{phase}_timing.csv",rows)
    write_json(root/f"{phase}_timing.json",rows)
    return rows


def run(phase):
    root,results=paths()
    require_test(original_configuration())
    config=configuration()
    if phase=="confirmation":
        selection=require_lock()["selection"]
        chosen=[p for p in profiles() if p.profile_id in selection["profiles"]]
    else: chosen=profiles()
    start=time.perf_counter()
    cpu=time.process_time()
    inventory=worlds(phase)
    write_json(root/f"{phase}_world_inventory.json",[dict(world=asdict(w),adapter=a,stress=s) for w,a,s in inventory])
    snapshots=snapshot_study(phase,inventory,chosen)
    interfaces=interface_study(phase,inventory)
    episodes=episode_study(phase,inventory,chosen)
    traces=select_trace_records(phase,episodes)
    timing_study(phase,inventory)
    if phase=="development": select_development(snapshots,episodes)
    record=dict(status="complete",phase=phase,timestamp=now(),world_adapter_units=len(inventory),
        profiles=[p.profile_id for p in chosen],snapshots=len(snapshots),episodes=len(episodes),traces=len(traces),
        all_replays=all(r["replay_ok"] for r in episodes),wall_seconds=time.perf_counter()-start,cpu_seconds=time.process_time()-cpu)
    write_json(results/f"{phase}_execution.json",record)
    print(json.dumps(record,indent=2),flush=True)


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["development","confirmation","freeze"])
    parser.add_argument("--source-commit")
    args=parser.parse_args()
    require_runpod()
    torch.set_num_threads(1)
    if args.stage=="freeze": freeze(args.source_commit)
    else: run(args.stage)
