"""Recover the existing plot recipe from archived RunPod outputs, once.

This only reproduces descriptive plot coordinates and error bars. It does not
run models, scenarios, data acquisition, calibration, or hypothesis tests.
Subsequent figure builds read the small committed plot_inputs.json directly.
"""
from collections import defaultdict
import csv
import json
from pathlib import Path
import tarfile

import numpy as np

from report_environment import PROJECT, digest, file_hash, now, require_lock, write_json

ARCHIVE_NAME = "capability-extension-v2-de600c784441.tar.gz"
ARCHIVE_SHA = "fb6aa85f757e7ea4bb2c21905fa7bed06107c77863a937c310428c24da3def94"
PROFILES = ["nominal", "novice_slow", "careful", "low_information", "quick", "fast_policy"]


def key(dataset, metric, filters):
    return json.dumps([dataset, metric, filters], sort_keys=True, separators=(",", ":"))


def readcsv(path):
    with path.open() as stream:
        rows = list(csv.DictReader(stream))
    for row in rows:
        for k, value in row.items():
            try:
                row[k] = float(value) if value != "" else None
            except ValueError:
                pass
    return rows


def wilson(successes, trials):
    # Exact descriptive error-bar formula from frozen statistics.py; no new test.
    z = 1.959963984540054
    p = successes / trials
    den = 1 + z*z/trials
    center = (p + z*z/(2*trials))/den
    half = z/den*np.sqrt(p*(1-p)/trials + z*z/(4*trials*trials))
    return dict(estimate=p, lower=float(center-half), upper=float(center+half), n=trials)


def main():
    lock = require_lock()
    results = PROJECT / "results/extension_v2"
    output = results / "plot_inputs.json"
    if output.exists():
        raise RuntimeError("Plot inputs already exist; retain their recorded provenance")
    archive = Path.home() / "Documents/ICAISC2027-operator-evidence" / ARCHIVE_NAME
    if file_hash(archive) != ARCHIVE_SHA:
        raise RuntimeError("Archived RunPod outputs failed their retained checksum")
    datasets, sources = {}, {}
    with tarfile.open(archive) as bundle:
        for name in ("snapshots", "episodes", "interface"):
            member = f"extension_v2/confirmation_{name}.json"
            raw = bundle.extractfile(member).read()
            datasets[name] = json.loads(raw)
            sources[member] = digest(raw)

    values = {}
    def add(dataset, metric, **filters):
        rows = datasets[dataset]
        groups = defaultdict(list)
        for row in rows:
            if all((bool(row[k]) if k == "policy_applicable" else row[k]) == v
                   for k, v in filters.items()) and row.get(metric) is not None:
                groups[row.get("cluster", row.get("cluster_id"))].append(float(row[metric]))
        units = np.asarray([np.mean(v) for v in groups.values()], float)
        # Same seed, world order and replicate count as the archived figure recipe.
        rng = np.random.default_rng(731092)
        draws = units[rng.integers(len(units), size=(lock["configuration"]["bootstrap_replicates"], len(units)))].mean(1)
        lower, upper = np.quantile(draws, [.025, .975])
        values[key(dataset, metric, filters)] = dict(estimate=float(units.mean()),
            lower=float(lower), upper=float(upper), clusters=len(units))

    targets = sorted({r["delay_target"] for r in datasets["snapshots"]})
    for method in ("P", "project_P"):
        for target in targets:
            add("snapshots", "delay_mean", method=method, delay_target=target)
    for method in ("canonical_P", "override_P", "project_P", "project_D"):
        add("snapshots", "kl_to_native", method=method)
    for method in ("P", "delay_only_P", "policy_only_P", "project_P"):
        add("snapshots", "stale_exceedance", method=method, policy_applicable=True)
    for method in ("P", "override_P", "project_P"):
        for profile in PROFILES:
            add("snapshots", "entropy", method=method, profile=profile)
    for profile in PROFILES:
        for stress in ("nominal", "burst", "slow_service", "observed_arrivals"):
            add("episodes", "miss_fraction", method="project_P", profile=profile, stress=stress)
    for method in ("R", "D", "P", "canonical_D", "canonical_P"):
        add("interface", "reorder_error", method=method)

    digest_rows = readcsv(results / "report_snapshot_digest.csv")
    matched = []
    for method in ("canonical_P", "override_P", "project_P", "project_D"):
        original = next(r for r in digest_rows if r["method"] == method and r["metric"] == "kl_to_native")
        recovered = values[key("snapshots", "kl_to_native", dict(method=method))]
        if not all(abs(original[k]-recovered[k]) < 1e-12 for k in ("estimate", "lower", "upper")):
            raise RuntimeError("Recovered plot coordinates disagree with the archived numerical digest")
        matched.append(method)

    operators = readcsv(results / "confirmation_audit_by_operator.csv")
    operator_intervals = {f"{r['judge']}|{r['operator_method']}|{r['condition']}":
        wilson(round(r["success"]*r["n"]), int(r["n"])) for r in operators}
    validation = readcsv(results / "statistics_validation.csv")
    coverage_intervals = {f"{r['method']}|{int(r['worlds'])}|{int(r['draws_per_endpoint'])}":
        wilson(round(r["coverage"]*r["experiments"]), int(r["experiments"])) for r in validation}
    table_sources = {name:file_hash(results/name) for name in (
        "report_snapshot_digest.csv", "confirmation_audit_by_operator.csv", "statistics_validation.csv")}
    write_json(output, dict(timestamp=now(), protocol_hash=lock["protocol_hash"],
        scientific_source_commit=lock["source_commit"], archive=dict(name=ARCHIVE_NAME, sha256=ARCHIVE_SHA),
        archived_members=sources, table_sources=table_sources, delay_targets=targets, summaries=values,
        operator_intervals=operator_intervals, coverage_intervals=coverage_intervals,
        numerical_digest_matches=matched, numpy_version=np.__version__,
        scope="Fixed descriptive plot recipe recovered from archived RunPod outputs; no new research runs or hypothesis decisions."))
    print(json.dumps(dict(plot_inputs=str(output), summaries=len(values), digest_matches=matched)))


if __name__ == "__main__":
    main()
