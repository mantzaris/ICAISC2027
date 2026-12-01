"""A fail-closed freeze gate. This module does not create a preregistration."""
from __future__ import annotations

from pathlib import Path
from .search import canonical_hash


class ProtocolNotReady(ValueError):
    pass


def require_frozen(protocol):
    """Validate freeze record before allowing any confirmatory job.

    Hashes protect accidental drift, not malicious attestations. The upstream
    research operator must supply measured evidence for each gate. No file is
    frozen by merely changing the draft status string.
    """
    failures = []
    if protocol.get("status") != "frozen":
        failures.append("protocol is not frozen")
    claimed = protocol.get("protocol_hash")
    body = {k: v for k, v in protocol.items() if k != "protocol_hash"}
    if claimed != canonical_hash(body):
        failures.append("protocol hash does not match contents")
    gates = ("correctness", "pilot", "method_feasibility", "power_assessment", "analysis_validation",
             "figure_selection", "external_data", "baselines", "fidelity_adapters", "cost_accounting")
    evidence = protocol.get("gates", {})
    for name in gates:
        value = evidence.get(name, {})
        if value.get("passed") is not True or not _hash(value.get("evidence_sha256")):
            failures.append("missing measured gate: " + name)
    pilot = protocol.get("pilot", {})
    if pilot.get("mixed_completed_requests", 0) < 1000 or set(pilot.get("episode_body_counts", [])) != {8, 16, 24}:
        failures.append("mixed serving/episode pilot incomplete")
    if pilot.get("real_model") is not True or pilot.get("concurrent_physics") is not True or pilot.get("failure_burst") is not True:
        failures.append("pilot requires actual model, concurrent physics, and failure burst")
    for key in ("source_commit", "model_revision", "tokenizer_revision", "environment_digest",
                "split_manifest_sha256", "analysis_sha256", "figure_selection_sha256", "run_matrix_sha256"):
        if not protocol.get(key):
            failures.append("missing pinned artifact: " + key)
    if not protocol.get("comparator_selection") or not protocol.get("archive_bin_edges"):
        failures.append("missing development selections or pilot bins")
    if not protocol.get("cost_limits"):
        failures.append("missing measured execution limits")
    if failures:
        raise ProtocolNotReady("; ".join(failures))
    return claimed


def _hash(value):
    return isinstance(value, str) and len(value) == 64 and all(c in "0123456789abcdef" for c in value)


def validate_workload(draft):
    total = 0
    for row in draft["llm_workload_rows"]:
        product = 1
        for factor in row["factors"].values():
            product *= factor
        if product != row["estimated_requests"]:
            raise ValueError("workload arithmetic mismatch: " + row["id"])
        total += product
    if total != draft["estimated_request_subtotal"]:
        raise ValueError("workload subtotal mismatch")
    if total + draft["reserve_requests"] != draft["planning_request_envelope"]:
        raise ValueError("reserve mismatch")
    return total
