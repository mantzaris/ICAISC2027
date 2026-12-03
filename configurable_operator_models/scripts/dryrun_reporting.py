"""Pretest integration check using ARTIFICIAL fixtures, never empirical results.

All output is isolated in a temporary external directory. No real test data,
teacher labels, fitted checkpoints, or generative endpoints are accessed.
"""
from collections import defaultdict
import copy
import importlib
import json
import os
from pathlib import Path
import shutil
import sqlite3
import subprocess
import tempfile
from unittest.mock import patch

import numpy as np
import yaml

from operator_models.common import Shard, evidence_root, require_runpod, write_json
from operator_models.protocol import project_root
from operator_models import analysis, figures, manuscript
from operator_models.evaluation import ALL_METHODS
from operator_models.data import registry
from operator_models.simulator import synthetic_world, DispatchAdapter
from operator_models.models import action_order

require_runpod()
original=project_root()
real_evidence=evidence_root()
config=yaml.safe_load((original/"configs/protocol.yaml").read_text())
config["seed"]=17
config["bootstrap_replicates"]=100
config["bootstrap_seed"]=19
source_config=yaml.safe_load((original/"configs/data.yaml").read_text())
source_config["seed"]=17
for split in source_config["splits"].values():
    split["days"]=2
with tempfile.TemporaryDirectory(prefix="operator-ARTIFICIAL-reporting-",dir="/workspace") as directory:
    temporary=Path(directory)
    project=temporary/"project"
    project.mkdir()
    evidence=temporary/"evidence"
    for folder in ("evaluation","audit","timing","training","generations"):
        (evidence/folder).mkdir(parents=True)
    for folder in ("results/manifests","configs","paper"):
        (project/folder).mkdir(parents=True)
    shutil.copytree(original/"paper",project/"paper",dirs_exist_ok=True)
    shutil.copyfile(original/"references.bib",project/"references.bib")
    calibration=json.loads((original/"configs/calibration.json").read_text())
    write_json(project/"configs/calibration.json",calibration)
    shutil.copyfile(original/"configs/profiles.json",project/"configs/profiles.json")
    freeze=dict(protocol_hash="ARTIFICIAL_FIXTURE_NOT_A_STUDY_RESULT",source_commit="fixture")
    q=np.zeros((8,2,8,4))
    q[:,:,0,0]=.5
    q[:,:,1,2]=.5
    rng=np.random.default_rng(17)
    samples=rng.choice([0,6],size=(8,2,16))
    pairs=[]
    for i in range(8):
        world=synthetic_world(17,f"artificial:{i//4}",n_requests=1)
        obs=DispatchAdapter().reset(17,world).observe()
        first,second=copy.deepcopy(obs),copy.deepcopy(obs)
        axis=("proficiency","distraction","latency","priority")[i%4]
        first["profile"][axis]=0
        second["profile"][axis]=1
        pairs.append(dict(pair_id=f"artificial:{i}",cluster_id=f"artificial:{i//4}",world_id=world.world_id,
                          primary=True,axis=axis,situation="mixed",observations=[first,second]))
    predictions=np.repeat(q[None,None],len(ALL_METHODS),axis=0)
    predictions=np.repeat(predictions,3,axis=1)
    for stage in ("test_A","test_B","test_H"):
        np.savez_compressed(evidence/"evaluation"/f"{stage}_predictions.npz",predictions=predictions,q=q,samples=samples)
        write_json(evidence/"evaluation"/f"{stage}_predictions.json",dict(pairs=pairs))
    episodes=[]
    for stratum in ("S_A","S_B","H_A"):
        for method in (*ALL_METHODS,"T"):
            for cluster in ("artificial:0","artificial:1"):
                for pi,profile in enumerate(("nominal","distracted","novice_slow","reduced_information_priority")):
                    for replicate in range(2):
                        episodes.append(dict(stratum=stratum,method=method,cluster_id=cluster,profile=profile,replicate=replicate,
                            miss_fraction=.5+.05*pi,weighted_unfinished=2.0,idle_fraction=.5,proposal_violations=0,
                            mean_visible_queue=2.0,unfinished=3,execution_repairs=0))
    write_json(evidence/"evaluation/compact.json",dict(episodes=[r for r in episodes if r["method"]!="T"]))
    write_json(evidence/"evaluation/reference.json",dict(episodes=[r for r in episodes if r["method"]=="T"]))
    rendered=[]
    selected=[]
    for i in range(12):
        stratum=("S_A","S_B","H_A")[i%3]
        selected.append(dict(id=f"fixture:{i}",stratum=stratum,cluster_id=f"fixture:{i%2}",eligible=True,
                             prediction_replay_max_error=0.0,ledger_replay_max_error=0.0))
        for condition in ("record","ledger"):
            packet=dict(decision_time=10,evidence=[dict(id="e",observed_at=1,delivered_at=2)],assignment=None,
                        ledger=[dict(evidence_id="e",action_probability_effect=.2,delay_minutes_effect=-1)],
                        explanation=dict(abstain=condition=="record",claims=[] if condition=="record" else [dict(evidence_id="e",action_probability_effect=.2,delay_minutes_effect=-1,statement="fixture")]))
            rendered.append(dict(trace_id=f"fixture:{i}",id=f"fixture:{i}:{condition}",stratum=stratum,cluster_id=f"fixture:{i%2}",
                condition=condition,eligible=True,coverage=condition=="ledger",packet=packet,
                numerical_issues=[] if condition=="ledger" else ["missing_explanation"]))
    write_json(evidence/"audit/rendered.json",rendered)
    write_json(evidence/"audit/selected_traces.json",selected)
    from operator_models.audit import ISSUES,challenge_packets
    from operator_models.statistics import wilson
    for role in ("auditor_1","auditor_2"):
        rows=[dict(r,valid=True,result=dict(abstain=False,supported=r["condition"]=="ledger",issues=[])) for r in rendered]
        rows += [dict(r,valid=True,result=dict(abstain=False,supported=r["truth"]=="clean",issues=[])) for r in challenge_packets(17,20)]
        write_json(evidence/"audit"/f"{role}_final.json",rows)
        write_json(project/"results/manifests"/f"{role}_final.json",dict(judge=role,detection=wilson(100,100),false_alarm=wilson(0,100),invalid=0,
            by_corruption={issue:wilson(20,20) for issue in ISSUES},gate=True))
    write_json(project/"results/manifests/trace_selection.json",dict(total=12,eligible=12,max_ledger_replay_error=0,max_prediction_replay_error=0))
    for method in (*ALL_METHODS,"T"):
        seeds=config["student_seeds"] if method not in ("T","R","BT") else [0]
        for seed in seeds:
            for mode in ("batch1","batch4"):
                for block in range(5):
                    seconds=30 if method=="T" else .3
                    write_json(evidence/"timing"/f"{method}_{seed}_{mode}_{block}.json",dict(method=method,seed=seed,mode=mode,block=block,
                        episodes=3,full_pipeline_seconds=seconds*1.2,episode_seconds=seconds,ledger_seconds=.1 if method=="P" else 0,
                        prediction_seconds=seconds*.5,timing_valid=True,episode_ids=["fixture"]*3))
    with sqlite3.connect(evidence/"generations/calls.sqlite") as db:
        db.execute("CREATE TABLE calls (stage TEXT,input_tokens INTEGER,output_tokens INTEGER,seconds REAL)")
        db.execute("INSERT INTO calls VALUES ('ARTIFICIAL_FIXTURE',1,1,1)")
    write_json(evidence/"stage_teacher_labels.json",dict(server_wall_seconds=10))
    write_json(evidence/"training/selection.json",dict(bstar="D",methods={}))
    for split,days in registry(source_config)["splits"].items():
        for day in days:
            mapping=source_config["mapping"][0]
            rows=[dict(unique_key=f"ARTIFICIAL_{i}",created_date=f"{day}T{i:02d}:00:00",complaint_type=mapping["category"],descriptor=mapping["descriptors"][0],borough="BRONX") for i in range(12)]
            write_json(evidence/"data"/split/day/"records.json",rows)
            write_json(evidence/"data"/split/day/"summary.json",dict(population_count=12,capped=False,eligible=True,missing=dict(borough=0)))
    modules=[analysis,figures,manuscript,importlib.import_module("operator_models.evaluation")]
    managers=[patch.dict(os.environ,OPERATOR_EVIDENCE=str(evidence))]
    for module in modules:
        managers += [patch.object(module,"project_root",lambda:project),patch.object(module,"require_test",lambda config:freeze)]
    managers += [patch.object(analysis,"load_labels",lambda stage:(pairs,q,samples[:,:,:8]))]
    try:
        for manager in managers:
            manager.start()
        analysis.analyze(config,source_config)
        figures.build_figures(config)
        manuscript.generate(config)
        paper=project/"paper"
        for filename in ("llncs.cls","splncs04.bst"):
            shutil.copyfile(paper/"template"/filename,paper/filename)
        result=subprocess.run(["latexmk","-pdf","-interaction=nonstopmode","-halt-on-error","main.tex"],cwd=paper,capture_output=True,text=True)
        (real_evidence/"ARTIFICIAL-reporting-dryrun.log").write_text(result.stdout+result.stderr)
        if result.returncode:
            raise RuntimeError("Artificial-only reporting compilation failed; no empirical artifacts produced")
        assert not json.loads((project/"results/summary.json").read_text())["decisions"]["H1_A"]
        assert not json.loads((project/"results/summary.json").read_text())["decisions"]["H2"]  # only 12 eligible
        write_json(original/"results/manifests/reporting_dryrun.json",dict(status="passed",execution_host="RunPod",
            evidence="Artificial distributions, timestamps, audit verdicts and timings in a deleted temporary directory; NOT empirical study results.",
            checks=["cluster analysis","all four figure functions","claim and manuscript generation","clean LaTeX compilation","minimum-eligibility gate","identical-model improvement rejection"],test_accessed=False))
    finally:
        for manager in reversed(managers):
            manager.stop()
print("ARTIFICIAL reporting integration passed; temporary fixture outputs deleted.")
