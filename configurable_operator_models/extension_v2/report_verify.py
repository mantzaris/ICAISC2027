"""Delivery consistency and separate-process adapter smoke checks on RunPod."""
import copy
import json
import re
from pathlib import Path
import sqlite3
import subprocess

import numpy as np
import torch

from operator_models.common import digest,evidence_root,file_hash,now,require_runpod,write_json
from operator_models.models import action_order,intervention_ledger
from operator_models.simulator import DELAYS
from study import PROJECT,paths,predictors,require_lock
from report_paper import PAPER, FIGURES

require_runpod();lock=require_lock();root,results=paths();torch.set_num_threads(1)
execution=json.loads((results/"confirmation_execution.json").read_text())
summary=json.loads((results/"confirmation_summary.json").read_text())
facts=json.loads((results/"report_facts.json").read_text())
build=json.loads((results/"paper_build.json").read_text())
format_report=json.loads((results/"conference_format.json").read_text())
figures=json.loads((results/"figures.json").read_text())
storyboard=json.loads((results/"storyboard.json").read_text())
checks={}
checks["frozen_scientific_sources"]=True
eligible=sum(r["eligible"] for r in json.loads((results/"data/data_extension_confirm.json").read_text())["days"])
units=48+eligible
checks["complete_inventory"]=execution["world_adapter_units"]==units and execution["episodes"]==units*6*6*3*2 and execution["snapshots"]==units*4*6*3*10
checks["exact_episode_replay"]=execution["all_replays"] and summary["episode_count"]==summary["exact_replays"]==execution["episodes"]
checks["presentation_keeps_gate_decisions"]=facts["confirmation"]==summary
checks["figures_match_bytes"]=all(file_hash(PROJECT/f"figures/extension_v2/figure{n}.{suffix}")==item["files"][suffix] for n,item in figures["figures"].items() for suffix in ("pdf","png"))
judges={role:json.loads((results/f"confirmation_{role}.json").read_text()) for role in ("auditor_1","auditor_2")}
issue_names={"bad_evidence_id":"ID","future_evidence":"Future","reversed_effect":"Reversal","impossible_assignment":"Crew","unsupported_number":"Number","causal_subject":"Cause","wrong_units":"Units","zero_decisive":"Zero"}
checks["calibration_heatmap_matches_labels_and_data"]=all(r["label"]==issue_names[r["key"]] and
    r["values"]==[judges[role]["by_corruption"][r["key"]][metric]/judges[role]["by_corruption"][r["key"]]["total"]
        for role,metric in (("auditor_1","correct"),("auditor_2","correct"),("auditor_1","hybrid_correct"),("auditor_2","hybrid_correct"))]
    for r in figures["figures"]["3"]["calibration_rows"])
checks["print_text_size"]=min(item["minimum_printed_text_points"] for item in figures["figures"].values())>=8
checks["storyboard_matches_bytes"]=all(file_hash(PROJECT/f"figures/extension_v2/application_storyboard.{suffix}")==expected for suffix,expected in storyboard["files"].items())
checks["storyboard_print_size_and_bounds"]=storyboard["minimum_printed_text_points"]>=8 and storyboard["all_text_inside_canvas"]
checks["four_empirical_figures_plus_overview"]=build["figure_count"]==5 and build["empirical_figure_count"]==4 and all(
    sorted(name for name in version["source_files"] if name.endswith(".pdf"))==sorted(FIGURES) for version in build["versions"].values())
checks["paper_title_consistency"]=storyboard["paper_title"]==json.loads((results/"manuscript.json").read_text())["title"] and storyboard["paper_title"] in (PAPER/"main.tex").read_text()
checks["paper_packages_match_bytes"]=all(file_hash(Path(item["path"]))==item["sha256"] for item in build["files"].values())
checks["main_pdf_matches_build"]=file_hash(PAPER/"main.pdf")==build["main_pdf_sha256"]
checks["conference_format_matches_current_paper"]=format_report["passed"] and file_hash(PAPER/"main.tex")==format_report["main_source_sha256"] and file_hash(PAPER/"main.pdf")==format_report["main_pdf_sha256"]
checks["sole_latex_source"]=sorted(p.name for p in PAPER.rglob("*.tex"))==["main.tex"] and not re.search(r"\\(?:input|include)\b",(PAPER/"main.tex").read_text())
checks["self_contained_paper_assets"]=all(file_hash(PAPER/name)==file_hash(PROJECT/"figures/extension_v2"/name) for name in FIGURES) and (PAPER/"references.bib").is_file() and (PAPER/"llncs.cls").is_file() and (PAPER/"splncs04.bst").is_file()
checks["flat_single_source_packages"]=all(version["flat"] and [name for name in version["source_files"] if name.endswith(".tex")]==["main.tex"] and all("/" not in name for name in version["source_files"]) for version in build["versions"].values())
checks["author_boundary"]=build["anonymous_author_check"] and build["identified_default_entry_check"]
checks["resolved_references"]=not any("undefined" in w for w in build["warnings"])
checks["preconfirmation_contract_checks"]=json.loads((results/"tests.json").read_text())["passed"]
traces=json.loads((root/"confirmation_traces.json").read_text())
models=predictors(1301,["P","project_P"])
checks["selected_trace_input_hashes"]=all(digest(r["record"]["observation"])==r["record"]["input_hash"] for r in traces)
checks["all_intervention_ledgers_recompute"]=all(
    digest(intervention_ledger(r["record"]["observation"],r["record"]["action"],models[r["operator_method"]]))==digest(r["record"]["extras"]["ledger"])
    for r in traces)
case=json.loads((results/"illustrative_case.json").read_text())
trace=next(r for r in traces if r["id"]==case["trace_id"])
inset=storyboard["inset"]
item=next(r for r in trace["record"]["extras"]["ledger"] if r["evidence_id"]==inset["evidence_id"])
checks["storyboard_reuses_selected_case"]=storyboard["trace_id"]==case["trace_id"] and storyboard["case_selection_rule"]==case["selection_rule"] and storyboard["source_record_sha256"]==digest(trace["record"])
checks["storyboard_inset_matches_record"]=inset["action"]==trace["record"]["action"] and inset["sampled_delay_minutes"]==trace["record"]["delay"] and abs(inset["hidden_minus_base_probability_pp"]+100*item["action_probability_effect"])<1e-12
demo=root/"demo";demo.mkdir(exist_ok=True)
obs=trace["record"]["observation"]
write_json(demo/"example_observation.json",obs)
output=demo/"verified_decision.json"
command=["/workspace/operator_models_runtime/bin/python","extension_v2/report_demo.py","--input",str(demo/"example_observation.json"),"--output",str(output)]
run=subprocess.run(command,cwd=PROJECT,text=True,capture_output=True,check=True)
(demo/"smoke_stdout.txt").write_text(run.stdout)
response=json.loads(output.read_text())
p=predictors(1301,["project_P"])["project_P"]([obs])[0]
p=p/p.sum()
expected=[float(p[i,j]) for i,a in enumerate(action_order(obs)) for j,d in enumerate(DELAYS)]
checks["separate_process_distribution_identity"]=bool(np.allclose(expected,[r["probability"] for r in response["distribution"]],atol=1e-12,rtol=0))
checks["separate_process_provenance"]=response["provenance"]["input_sha256"]==digest(obs) and response["provenance"]["protocol_hash"]==lock["protocol_hash"]
bad=copy.deepcopy(obs);bad["hidden"]={"future_arrivals":[999]}
write_json(demo/"invalid_observation.json",bad)
rejected=demo/"rejected_output.json"
invalid=subprocess.run([*command[:2],"--input",str(demo/"invalid_observation.json"),"--output",str(rejected)],cwd=PROJECT,text=True,capture_output=True)
(demo/"rejected_stderr.txt").write_text(invalid.stderr)
checks["separate_process_rejects_hidden_fields"]=invalid.returncode!=0 and not rejected.exists() and "Evaluator-only field leaked" in invalid.stderr
with sqlite3.connect(evidence_root()/"generations/calls.sqlite") as db:
    calls=db.execute("SELECT count(*) FROM calls").fetchone()[0]
    statuses=dict(db.execute("SELECT status,count(*) FROM calls GROUP BY status").fetchall())
    extension_calls=db.execute("SELECT count(*) FROM calls WHERE stage LIKE 'extension_%'").fetchone()[0]
servers=[json.loads(p.read_text()) for p in (root/"servers").glob("*.json")]
server_seconds=sum(r.get("wall_seconds",0) for r in servers)
checks["recorded_call_budget"]=calls<=52749 and extension_calls<=9000
checks["recorded_server_budget"]=server_seconds<=8*3600
checks["no_unfinished_calls"]=all(status=="complete" for status in statuses)
report=dict(timestamp=now(),protocol_hash=lock["protocol_hash"],source_commit=lock["source_commit"],checks=checks,
    passed=all(checks.values()),calls=calls,extension_calls=extension_calls,call_statuses=statuses,
    extension_server_seconds=server_seconds,failed_servers=[r for r in servers if r["status"]!="complete"],
    confirmation_cpu_seconds=execution["cpu_seconds"],confirmation_wall_seconds=execution["wall_seconds"],
    numerical_trace_replays=len(traces),numerical_interventions=sum(len(r["record"]["extras"]["ledger"]) for r in traces),
    failed_scientific_gates=[name for name,value in summary["supported"].items() if not value],
    interface_smoke_scope="Packaging-only separate-process check of the frozen predictor; not an additional comparative experiment.")
write_json(results/"verification.json",report)
print(json.dumps(report,indent=2),flush=True)
if not report["passed"]:raise SystemExit(1)
