"""Checkpointed fixed-sample runs, with compact summaries and complete ledgers."""
import argparse
import json
import time
from study.common import ROOT, now, write_json, digest, check_deadline
from .data import synthetic, native_snapshots, cases
from .engine import evaluate
from .freeze import verify


def inputs(protocol, spec):
    snapshots = synthetic("evaluation", protocol["synthetic_evaluation_contexts"]) + native_snapshots("evaluation")
    cs = cases(snapshots, report_truth=spec["actual_report_truth"])
    model = spec.get("model", "primary")
    confusion = json.loads((ROOT / "repair" / f"editor_development_{model}_summary.json").read_text())["confusion"]
    if spec["editor"] == "exact_text":
        interpretations = {c.key: [r["declared_bit"] for r in c.reports] for c in cs}
    else:
        records = json.loads((ROOT / "runs/repair" / f"editor_evaluation_{model}.json").read_text())
        interpretations = {c.key: [records[c.key + f":r{t}"]["output"] for t in range(2)] for c in cs}
    return cs, interpretations, confusion


def run(tag, protocol):
    spec = protocol["runs"][tag]; cs, interpretations, confusion = inputs(protocol, spec)
    selection = json.loads((ROOT / "repair/selection.json").read_text())
    settings = {k: selection[k] for k in ("fixed_topic", "entropy_threshold")}
    directory = ROOT / "runs/repair" / tag; directory.mkdir(parents=True, exist_ok=True)
    started = time.time(); chunks = []
    # Cases stay in complete four-structure clusters. Each chunk is atomically saved.
    for start in range(0, len(cs), 128):
        check_deadline(); subset = cs[start:start + 128]; path = directory / f"chunk_{start:06d}.json"
        if path.exists():
            data = json.loads(path.read_text())
            if data["protocol_sha256"] != digest(protocol): raise ValueError("Stale run chunk")
        else:
            rows = evaluate(subset, interpretations, confusion, selection["review_cost"], settings, spec["methods"])
            data = dict(protocol_sha256=digest(protocol), cases=[c.key for c in subset], rows=rows)
            write_json(path, data)
        chunks.append(dict(path=str(path.relative_to(ROOT)), sha256=digest(path.read_bytes()), cases=len(subset), rows=len(data["rows"])))
        write_json(ROOT / "repair/run_checkpoint.json", dict(updated_utc=now(), tag=tag,
            completed_cases=start + len(subset), total_cases=len(cs), chunks=len(chunks)))
    manifest = dict(tag=tag, completed_utc=now(), protocol_sha256=digest(protocol), cases=len(cs),
        rollouts=sum(c["rows"] for c in chunks), methods=spec["methods"], seconds=time.time() - started, chunks=chunks)
    write_json(directory / "manifest.json", manifest)
    write_json(ROOT / "repair/results" / (tag + "_manifest.json"), manifest)
    return manifest


def load_rows(tag):
    directory = ROOT / "runs/repair" / tag
    manifest = json.loads((directory / "manifest.json").read_text())
    result = []
    for chunk in manifest["chunks"]:
        path = ROOT / chunk["path"]
        if digest(path.read_bytes()) != chunk["sha256"]: raise ValueError("Run chunk changed")
        result.extend(json.loads(path.read_text())["rows"])
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--tag"); args = parser.parse_args()
    protocol = verify(); tags = [args.tag] if args.tag else list(protocol["runs"])
    completed = []
    for tag in tags:
        print(json.dumps(run(tag, protocol)), flush=True); completed.append(tag)
    if set(completed) == set(protocol["runs"]):
        write_json(ROOT / "repair/queue_complete.json", dict(completed_utc=now(), protocol_sha256=digest(protocol), runs=completed))
