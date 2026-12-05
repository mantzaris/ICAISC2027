"""Require all fixed runs, integrity checks and publication artifacts."""
import hashlib
import json
from pathlib import Path
from runtime.publication_tables import publication_hash

ROOT=Path(__file__).resolve().parents[1]


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def completed_repair_evidence(require_completion=True):
    names=("protocol.json","queue_complete.json","postprocess_complete.json","results/final.json","results/replay_all.json",
        "results/record_audit.json","results/raw_reconstruction.json","results/interface_validation.json","results/publication_figures.json",
        "results/network_figures.json","results/gpu_telemetry.json","results/semantic_diagnostic.json","amendments/pre_scoring_seed_boundary.json")
    if not require_completion:names=tuple(n for n in names if n!="postprocess_complete.json")
    values={}
    for name in names:
        path=ROOT/"repair"/name
        if not path.is_file():raise ValueError("Third stage incomplete: "+name)
        values[name]=json.loads(path.read_text())
    p=values["protocol.json"];signature=hashlib.sha256(json.dumps(p,sort_keys=True,separators=(",",":"),allow_nan=False).encode()).hexdigest()
    for n,h in {**p["source_hashes"],**p["resource_hashes"]}.items():
        if sha(ROOT/n)!=h:raise ValueError("Frozen third-stage file changed: "+n)
    for parent,key in (("protocol.json","original_protocol_sha256"),("followup/protocol.json","followup_protocol_sha256")):
        if sha(ROOT/parent)!=p[key]:raise ValueError("Earlier protocol changed")
    expected=set(p["runs"])
    for n in ("queue_complete.json","postprocess_complete.json","results/record_audit.json"):
        if n not in values:continue
        if set(values[n]["runs"])!=expected:raise ValueError("Incomplete third-stage run coverage")
    replay=values["results/replay_all.json"];audit=values["results/record_audit.json"]
    if {r["tag"] for r in replay["runs"]}!=expected:raise ValueError("Incomplete replay inventory")
    for n in ("results/replay_all.json","results/record_audit.json","results/raw_reconstruction.json","results/interface_validation.json"):
        if not values[n]["pass"]:raise ValueError("Integrity check failed: "+n)
    if (replay["rollouts"],replay["decisions"])!=(audit["rollouts"],audit["decisions"]):raise ValueError("Replay/audit counts differ")
    for n in ("results/final.json","results/replay_all.json","results/record_audit.json","results/gpu_telemetry.json"):
        if values[n]["protocol_sha256"]!=signature:raise ValueError("Wrong protocol signature")
    if {c["id"] for c in values["results/final.json"]["primary"]}!={c["id"] for c in p["primary_comparisons"]}:
        raise ValueError("Incomplete primary analysis")
    if len(values["results/final.json"]["secondary"])!=28:raise ValueError("Incomplete secondary family")
    for n,h in values["results/interface_validation.json"]["source_hashes"].items():
        if sha(ROOT/n)!=h:raise ValueError("Interface changed after validation: "+n)
    publication=values["results/publication_figures.json"]
    if sha(ROOT/"repair/plots.py")!=publication["script_sha256"]:raise ValueError("Renderer changed after final rendering")
    for n,h in {**publication["source_artifacts"],**publication["artifacts"]}.items():
        if publication_hash(ROOT, n)!=h:raise ValueError("Publication artifact changed: "+n)
    if values["results/gpu_telemetry.json"]["rollouts"]!=audit["rollouts"]:raise ValueError("Telemetry cohort differs")
    amendment=values["amendments/pre_scoring_seed_boundary.json"]
    if amendment["evaluation_chunks_before_correction"] or amendment["development_grid_maximum_change"]:
        raise ValueError("Pre-scoring correction evidence failed")
    return dict(protocol_sha256=signature,registered_runs=len(expected),audited_and_replayed_rollouts=audit["rollouts"],
        audited_and_replayed_decisions=audit["decisions"],maximum_replay_error=replay["maximum_error"],
        public_editor_inputs=audit["inputs"],fresh_nli_pairs=audit["unique_nli_pairs"],
        native_reconstructed_snapshots=values["results/raw_reconstruction.json"]["cases"],
        primary_targets_supported=sum(c["classification"]=="supported" for c in values["results/final.json"]["primary"]),
        primary_joint_supported=values["results/final.json"]["joint_primary_supported"])
