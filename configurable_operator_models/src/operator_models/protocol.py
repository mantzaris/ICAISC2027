"""Two locks: prospective design, then fitted models/Bstar before any test access."""
from __future__ import annotations

import json
from pathlib import Path

import yaml

from .common import digest, evidence_root, file_hash, now, write_json
from .design import calibrate, profile_registry


def project_root():
    return Path(__file__).resolve().parents[2]


def source_inventory(phase="design"):
    root = project_root()
    design_modules = {"common.py", "simulator.py", "models.py", "data.py", "design.py", "generative.py", "labeling.py", "training.py", "protocol.py"}
    files = {str(p.relative_to(root)): file_hash(p) for folder in ("src", "configs", "prompts")
            for p in sorted((root / folder).rglob("*"))
            if p.is_file() and p.suffix in (".py", ".yaml", ".json", ".txt")
            and (phase == "evaluation" or folder != "src" or p.name in design_modules)}
    for name in ("scripts/serve.py", "requirements-study.lock", "requirements-inference.lock"):
        files[name] = file_hash(root / name)
    return files


def prepare(config, data_config):
    root = project_root()
    for split, expected in (("train", 50), ("development", 25)):
        path = root / "results/manifests" / f"data_{split}.json"
        manifest = json.loads(path.read_text())
        if len(manifest["days"]) != expected or not all(day["eligible"] for day in manifest["days"]):
            raise RuntimeError(f"{split} data inventory incomplete/ineligible; amend before freeze")
    write_json(root / "configs/calibration.json", calibrate(data_config))
    write_json(root / "configs/profiles.json", profile_registry(config["seed"]))


def freeze(config, data_config, phase, source_commit):
    root, evidence = project_root(), evidence_root()
    if phase == "design":
        verification = json.loads((root / "results/manifests/verification.json").read_text())
        if verification["status"] != "passed":
            raise RuntimeError("RunPod checks have not passed")
        current = source_inventory()
        for path, h in verification["files"].items():
            if path in current and current[path] != h:
                raise RuntimeError(f"Untested source change: {path}")
        pilot = json.loads((root / "results/manifests/pilot.json").read_text())
        if pilot["status"] != "pilot_complete":
            raise RuntimeError("Bounded pilot incomplete")
        for role in ("auditor_1", "auditor_2"):
            result = json.loads((root / "results/manifests" / f"pilot_{role}.json").read_text())
            if result["cases"] != 40:
                raise RuntimeError("Auditor availability/calibration pilot incomplete")
            if result["invalid"] == result["cases"]:
                raise RuntimeError("Auditor has not yet produced a valid record; resolve runtime before freeze")
        models = json.loads((root / "results/manifests/preflight.json").read_text())["models"]
        record = dict(schema_version=1, phase=phase, timestamp=now(), source_commit=source_commit,
                      config=config, config_hash=digest(config), data_config_hash=digest(data_config),
                      source_files=current, models=models, test_accessed=False,
                      calibration_hash=file_hash(root / "configs/calibration.json"),
                      profile_registry_hash=file_hash(root / "configs/profiles.json"),
                      pilot_hash=file_hash(root / "results/manifests/pilot.json"))
        destination = evidence / "protocol/design.json"
    else:
        design = require_design(config)
        selection_path = evidence / "training/selection.json"
        selection = json.loads(selection_path.read_text())
        if not selection.get("bstar") or not set(("C", "D", "K", "BT", "P", "P_syn", "shuffle")).issubset(selection["methods"]):
            raise RuntimeError("Matched fitting and Bstar selection are incomplete")
        checkpoints = []
        for method, value in selection["methods"].items():
            for run in value.get("final", []):
                if file_hash(run["checkpoint"]) != run["checkpoint_sha256"]:
                    raise RuntimeError("Selected checkpoint checksum mismatch")
                checkpoints.append({"method": method, "seed": run["seed"], "path": run["checkpoint"], "sha256": run["checkpoint_sha256"]})
        record = dict(schema_version=1, phase=phase, timestamp=now(), source_commit=source_commit,
                      design_hash=design["protocol_hash"], config_hash=digest(config),
                      data_config_hash=digest(data_config), bstar=selection["bstar"],
                      selection_hash=file_hash(selection_path), checkpoints=checkpoints, test_accessed=False)
        record["evaluation_source_files"] = source_inventory("evaluation")
        destination = evidence / "protocol/freeze.json"
    record["protocol_hash"] = digest(record)
    if destination.exists():
        existing = json.loads(destination.read_text())
        # Timestamp and commit are provenance, not excuses to overwrite a lock.
        comparable = {k: v for k, v in record.items() if k not in ("timestamp", "protocol_hash", "source_commit")}
        prior = {k: v for k, v in existing.items() if k not in ("timestamp", "protocol_hash", "source_commit")}
        if prior != comparable:
            raise RuntimeError("Existing lock differs; explicit prospective amendment required")
        return existing
    write_json(destination, record)
    write_json(root / "results/manifests" / ("protocol_design.json" if phase == "design" else "protocol_freeze.json"), record)
    return record


def require_design(config):
    path = evidence_root() / "protocol/design.json"
    if not path.exists():
        raise RuntimeError("Prospective design must be frozen before production labeling/fitting")
    design = json.loads(path.read_text())
    if design["config_hash"] != digest(config):
        raise RuntimeError("Protocol configuration changed after design lock")
    if design["source_files"] != source_inventory():
        raise RuntimeError("Scientific source/configuration/prompt changed after design lock")
    return design


def require_test(config):
    design = require_design(config)
    path = evidence_root() / "protocol/freeze.json"
    if not path.exists():
        raise RuntimeError("Final model/Bstar lock required before test outcomes")
    record = json.loads(path.read_text())
    if record["design_hash"] != design["protocol_hash"]:
        raise RuntimeError("Evaluation lock and design do not match")
    if record["evaluation_source_files"] != source_inventory("evaluation"):
        raise RuntimeError("Scientific code changed after final pretest freeze")
    return record
