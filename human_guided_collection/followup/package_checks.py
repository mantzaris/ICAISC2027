"""Require completed fixed-sample evidence before packaging the revised paper."""
import hashlib
import json
from pathlib import Path
from runtime.publication_tables import publication_hash

ROOT = Path(__file__).resolve().parents[1]


def completed_followup_evidence():
    names = ("protocol.json", "queue_complete.json", "postprocess_complete.json", "results/final.json",
             "results/replay_all.json", "results/record_audit.json", "results/raw_reconstruction.json",
             "results/interface_validation.json", "results/publication_figures.json", "results/gpu_telemetry.json")
    values = {}
    for name in names:
        path = ROOT / "followup" / name
        if not path.exists(): raise ValueError("Follow-up is incomplete: " + name)
        values[name] = json.loads(path.read_text())
    protocol = values["protocol.json"]; expected = set(protocol["runs"])
    original_bytes = (ROOT / "protocol.json").read_bytes()
    if hashlib.sha256(original_bytes).hexdigest() != protocol["original_protocol_sha256"]:
        raise ValueError("Referenced first-stage protocol changed")
    for name, checksum in json.loads(original_bytes)["analysis_hashes"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != checksum:
            raise ValueError("Transitive statistical helper changed: " + name)
    signature = hashlib.sha256(json.dumps(protocol, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()).hexdigest()
    for name in ("queue_complete.json", "postprocess_complete.json", "results/record_audit.json"):
        if set(values[name]["runs"]) != expected: raise ValueError("Incomplete follow-up coverage: " + name)
    replay = values["results/replay_all.json"]; audit = values["results/record_audit.json"]
    if {r["tag"] for r in replay["runs"]} != expected: raise ValueError("Incomplete follow-up replay")
    for name in ("results/replay_all.json", "results/record_audit.json", "results/raw_reconstruction.json", "results/interface_validation.json"):
        if not values[name]["pass"]: raise ValueError("Failed follow-up check: " + name)
    if (replay["rollouts"], replay["decisions"]) != (audit["rollouts"], audit["decisions"]):
        raise ValueError("Replay/audit coverage differs")
    if any(values[name]["protocol_sha256"] != signature for name in ("results/final.json", "results/record_audit.json")):
        raise ValueError("Follow-up analysis refers to a different protocol")
    claims = values["results/final.json"]["primary"]
    if {c["claim"] for c in claims} != {c["id"] for c in protocol["primary_comparisons"]}:
        raise ValueError("Primary family is incomplete")
    for name, expected_hash in {**protocol["source_hashes"], **protocol["resource_hashes"]}.items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected_hash:
            raise ValueError("Frozen source/resource changed: " + name)
    for name, expected_hash in values["results/interface_validation.json"]["source_hashes"].items():
        if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != expected_hash:
            raise ValueError("Human workbench changed after validation: " + name)
    publication = values["results/publication_figures.json"]
    if hashlib.sha256((ROOT / "followup/plots.py").read_bytes()).hexdigest() != publication["script_sha256"]:
        raise ValueError("Publication renderer changed after the final render")
    for name, expected_hash in {**publication["source_artifacts"], **publication["artifacts"]}.items():
        if publication_hash(ROOT, name) != expected_hash:
            raise ValueError("Publication input/output changed: " + name)
    if values["results/gpu_telemetry.json"]["rollouts"] != replay["rollouts"]:
        raise ValueError("GPU accounting does not cover the complete follow-up")
    return dict(protocol_sha256=signature, registered_runs=len(expected), audited_and_replayed_rollouts=replay["rollouts"],
                audited_and_replayed_decisions=replay["decisions"], maximum_replay_error=replay["maximum_error"],
                fresh_nli_pair_checks=audit["unique_nli_pairs"], native_raw_reconstruction_cases=values["results/raw_reconstruction.json"]["cases"],
                interface_validation="Functional development demonstration only; no participant evaluation.")
