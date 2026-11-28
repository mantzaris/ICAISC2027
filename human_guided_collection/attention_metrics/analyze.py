"""Extract all specified diagnostics, then estimate the full exploratory family."""
import gzip
import json
import time
import torch
from study.common import ROOT, digest, now, tensor, write_json
from repair.freeze import verify as verify_original
from repair.run import inputs
from repair.numerics import grids, tables
from repair.analyze import interval
from analysis.statistics import randomization_p, holm
from .freeze import verify
from .metrics import METRICS, METHODS, REFERENCES, DOMAINS, sequence_metrics, deletion_metrics

OUT = ROOT / "attention_metrics/results"


def extract(tag, original, locked):
    spec = original["runs"][tag]
    # Use the existing native cache; reconstruction must not mutate archived inventory.
    signature = digest((ROOT / "repair/data.py").read_bytes())[:12]
    if not (ROOT / "data/processed" / ("repair_evaluation_" + signature + ".pt")).exists():
        raise ValueError("Restore the audited original native cache before extraction")
    cs, interpretations, confusion = inputs(original, spec)
    cases = {c.key:c for c in cs}
    # Formatting/serialization only; numerical metrics below run on CUDA.
    values = torch.stack([c.values for c in cs]).tolist()
    sensor_values = dict(zip([c.key for c in cs], values))
    selected_methods = set(METHODS) & set(spec["methods"])
    manifest_path = ROOT / "repair/results" / (tag + "_manifest.json")
    manifest = json.loads(manifest_path.read_text())
    if manifest["protocol_sha256"] != digest(original):
        raise ValueError("Wrong original protocol")
    output = ROOT / "runs/attention_metrics" / (tag + ".jsonl.gz")
    output.parent.mkdir(parents=True, exist_ok=True)
    rows_out = []; maximum_error = 0.; repeated_actions = 0; seen = set()
    with gzip.open(output.with_suffix(".gz.tmp"), "wt", encoding="utf-8") as stream:
        for number, chunk in enumerate(manifest["chunks"]):
            path = ROOT / chunk["path"]
            raw = path.read_bytes()
            if digest(raw) != chunk["sha256"]:
                raise ValueError("Input chunk changed: " + str(path))
            data = json.loads(raw)
            if data["protocol_sha256"] != digest(original):
                raise ValueError("Wrong chunk protocol")
            rows = [r for r in data["rows"] if r["method"] in selected_methods]
            snapshots = {cases[key].snapshot.key:cases[key].snapshot for key in data["cases"]}
            names = list(snapshots); positions = {key:i for i,key in enumerate(names)}
            table = tables(torch.stack([snapshots[k].base for k in names]), confusion)
            actions = []; results = []; before = []; after = []; words = []; faithful = []; batch = []
            for r in rows:
                identity = (r["id"], r["method"])
                if identity in seen: raise ValueError("Duplicate episode/controller")
                seen.add(identity)
                c = cases[r["id"]]
                if (r["domain"], r["group"], r["truth"], r["structure"]) != (c.snapshot.domain, c.group, c.snapshot.truth, c.structure):
                    raise ValueError("World mismatch")
                batch.append(positions[c.snapshot.key])
                words.append([len(d["text"].split()) for d in c.reports])
                faithful.append([d["faithful_to_structure"] for d in c.reports])
                a = [-1]*4; result = [-1]*4; pre = [0.]*4; post = [0.]*4
                state = [0]*6; taken = []; stopped = False
                if len(r["history"]) > 4: raise ValueError("History exceeds horizon")
                for tick, h in enumerate(r["history"]):
                    if stopped or h["tick"] != tick or h["state"] != state:
                        raise ValueError("Malformed history")
                    a[tick] = h["action"]
                    if a[tick] < 0:
                        stopped = True
                        continue
                    if not 0 <= a[tick] < 6: raise ValueError("Invalid action")
                    taken.append(a[tick]); result[tick] = h["result"]
                    if state[a[tick]]: repeated_actions += 1
                    if a[tick] >= 4:
                        report = c.reports[a[tick]-4]
                        if (h["report_id"], h["report_sha256"]) != (report["id"], report["sha256"]):
                            raise ValueError("Report provenance mismatch")
                        expected = interpretations[c.key][a[tick]-4]
                    else:
                        expected = sensor_values[c.key][a[tick]]
                    if h["result"] != expected: raise ValueError("Acquisition result mismatch")
                    state[a[tick]] = h["result"]+1
                    if h["next_state"] != state: raise ValueError("Incorrect state transition")
                    pre[tick] = h["probability"]
                    post[tick] = r["history"][tick+1]["probability"] if tick+1 < len(r["history"]) else r["probability"]
                if state != r["final_state"]: raise ValueError("Incorrect final state")
                if sum(x>=4 for x in taken) != r["reviews"] or len(taken) != r["ticks"]:
                    raise ValueError("Incorrect recorded counts")
                actions.append(a); results.append(result); before.append(pre); after.append(post)
            states = [r["final_state"] for r in rows]
            metrics = sequence_metrics(actions, results, before, after, words, faithful, states, [r["structure"] for r in rows])
            deletion, probabilities = deletion_metrics(table["probability"], batch, states, [r["truth"] for r in rows], grids()["weights"])
            metrics.update(deletion)
            error = float((probabilities - tensor([r["probability"] for r in rows])).abs().max())
            maximum_error = max(maximum_error, error)
            if error > 1e-12: raise ValueError("Terminal posterior mismatch")
            # Audit intermediate forecasts too; this validates the movement metric.
            tb = []; ti = []; tp = []
            for b, r in zip(batch, rows):
                for h in r["history"]:
                    tb.append(b); ti.append(h["state_index"]); tp.append(h["probability"])
            trace_error = float((table["probability"][tensor(tb, dtype=torch.long), tensor(ti, dtype=torch.long)] - tensor(tp)).abs().max())
            maximum_error = max(maximum_error, trace_error)
            if trace_error > 1e-12: raise ValueError("Intermediate forecast mismatch")
            columns = list(METRICS) + ["adverse_loss_mass"]
            values_out = torch.stack([metrics[k] for k in columns], -1).tolist()
            for r, vals in zip(rows, values_out):
                record = {k:r[k] for k in ("id", "method", "group", "domain", "truth", "structure", "brier")}
                record.update(dict(zip(columns, vals)))
                rows_out.append(record)
                stream.write(json.dumps(record, separators=(",", ":"), allow_nan=False) + "\n")
            write_json(OUT / "checkpoint.json", dict(updated_utc=now(), phase="extract", tag=tag,
                chunks_completed=number+1, chunks_total=len(manifest["chunks"]), rows=len(rows_out)))
    output.with_suffix(".gz.tmp").replace(output)
    if repeated_actions: raise ValueError("Constraint violation: repeated acquisitions")
    expected_pairs = {(c.key, method) for c in cs for method in selected_methods}
    if seen != expected_pairs: raise ValueError("Incomplete pair coverage")
    evidence = dict(tag=tag, input_manifest_sha256=digest(manifest_path.read_bytes()),
        input_chunks=len(manifest["chunks"]), rows=len(rows_out), methods=sorted(selected_methods),
        maximum_probability_error=maximum_error, repeated_actions=repeated_actions,
        output=str(output.relative_to(ROOT)), output_bytes=output.stat().st_size,
        output_sha256=digest(output.read_bytes()), analysis_protocol_sha256=digest(locked), completed_utc=now())
    write_json(OUT / (tag + "_extraction.json"), evidence)
    print(json.dumps(evidence), flush=True)
    return rows_out, evidence


def summarize(rows):
    summary = {}
    for domain in DOMAINS:
        summary[domain] = {}
        for method in sorted({r["method"] for r in rows}):
            selected = [r for r in rows if r["domain"]==domain and r["method"]==method]
            keys = list(METRICS) + ["brier", "adverse_loss_mass"]
            data = tensor([[r[k] for k in keys] for r in selected])
            mean = data.mean(0).tolist()
            result = dict(zip(keys, mean))
            result.update(episodes=len(selected), clusters=len({r["group"] for r in selected}))
            result["per_review_rates"] = {k:result[k]/result["reviews"] if result["reviews"] else None
                for k in ("rejected_reviews", "misleading_reviews", "adverse_reports")}
            summary[domain][method] = result
    return summary


def contrast(rows, domain, reference, metric, p, block28=False):
    a = {r["id"]:r for r in rows if r["domain"]==domain and r["method"]=="selective_value"}
    b = {r["id"]:r for r in rows if r["domain"]==domain and r["method"]==reference}
    if not a or set(a) != set(b): raise ValueError("Unpaired diagnostic")
    values = []; groups = []; av = []; bv = []
    for key in sorted(a):
        x, y = a[key], b[key]
        if (x["group"],x["truth"]) != (y["group"],y["truth"]): raise ValueError("Pair mismatch")
        values.append(x[metric]-y[metric]); av.append(x[metric]); bv.append(y[metric])
        groups.append("block28_" + str(int(x["group"].split("_")[1])//2) if block28 else x["group"])
    ci = interval(values, groups, alpha=.05, seed=p["bootstrap_seed"], draws=p["draws"])
    amean, bmean = float(tensor(av).mean()), float(tensor(bv).mean())
    result = dict(domain=domain, reference=reference, metric=metric, interval=ci,
        mean_selective=amean, mean_reference=bmean, relative_reduction=(bmean-amean)/bmean if bmean else None)
    if not block28:
        result["p_one_sided"] = randomization_p(values, groups, seed=p["randomization_seed"], draws=p["draws"])
    return result


def main():
    started = time.monotonic(); p = verify(); original = verify_original()
    torch.set_num_threads(4)
    torch.cuda.reset_peak_memory_stats()
    all_rows = {}; extractions = []
    for tag in original["runs"]:
        all_rows[tag], audit = extract(tag, original, p)
        extractions.append(audit)
    summary = {tag:summarize(rows) for tag,rows in all_rows.items()}
    original_results = json.loads((ROOT / "repair/results/final.json").read_text())
    max_brier_error = 0.
    for tag in summary:
        for domain in DOMAINS:
            for method, values in summary[tag][domain].items():
                old = original_results["summary"][tag][domain][method]
                max_brier_error = max(max_brier_error, abs(values["brier"]-old["brier"]))
                if values["reviews"] != old["reviews"] or values["episodes"] != old["episodes"]:
                    raise ValueError("Original outcome summary changed")
    if max_brier_error > 1e-12: raise ValueError("Brier reproduction failed")
    primary = all_rows["repair_primary"]
    contrasts = []
    for domain in DOMAINS:
        for reference in REFERENCES:
            for metric in METRICS:
                contrasts.append(contrast(primary, domain, reference, metric, p))
                write_json(OUT / "checkpoint.json", dict(updated_utc=now(), phase="inference", completed=len(contrasts), total=54))
    if len(contrasts) != p["family_size"]: raise ValueError("Family incomplete")
    for item, adjusted in zip(contrasts, holm([c["p_one_sided"] for c in contrasts])):
        item.update(p_holm=adjusted, supported_reduction=adjusted < .05 and item["interval"]["upper"] < 0)
    sensitivity = [contrast(primary, "semi_native", reference, metric, p, block28=True)
        for reference in REFERENCES for metric in METRICS]
    reference = {(r["id"],r["method"]):r for r in primary}
    phi_error = 0.
    for r in all_rows["repair_secondary"]:
        b = reference[(r["id"],r["method"])]
        phi_error = max(phi_error, max(abs(r[k]-b[k]) for k in METRICS))
    result = dict(completed_utc=now(), status=p["status"], analysis_protocol_sha256=digest(p),
        original_protocol_sha256=digest(original), family_size=len(contrasts), summary=summary,
        contrasts=contrasts, native_28day=sensitivity, extractions=extractions,
        checks=dict(original_brier_maximum_error=max_brier_error, phi_pairs=len(all_rows["repair_secondary"]),
            phi_metric_maximum_difference=phi_error, repeated_actions=sum(e["repeated_actions"] for e in extractions)),
        resources=dict(device=torch.cuda.get_device_name(), torch_version=torch.__version__,
            peak_cuda_bytes=torch.cuda.max_memory_allocated(), seconds=time.monotonic()-started),
        limitations="Post-hoc, correlated simulated diagnostics; no human workload/fatigue, display clutter, reading time or causal review-deletion inference. Native no-review matches sensor-only. Original failed joint primary claim remains unchanged.")
    write_json(OUT / "final.json", result)
    write_json(OUT / "checkpoint.json", dict(updated_utc=now(), phase="completed", rows=sum(len(r) for r in all_rows.values()),
        final_sha256=digest((OUT / "final.json").read_bytes())))
    print(json.dumps(dict(completed_utc=result["completed_utc"], checks=result["checks"], resources=result["resources"])), flush=True)


if __name__ == "__main__":
    main()
