"""Summarize physical GPU telemetry on CUDA; no per-arm attribution."""
import datetime as dt
import json
import torch
from study.common import ROOT, tensor, write_json, now


def timestamp(value):
    return dt.datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp()


def summarize(samples, start, end):
    selected = [s for s in samples if start <= s["unix"] <= end]
    if len(selected) < 2:
        return {"samples": len(selected), "available": False}
    a = tensor([[s[k] for k in ("unix", "gpu_util_percent", "gpu_memory_mib", "power_watts", "temperature_c")]
                for s in selected])
    intervals = a[1:, 0] - a[:-1, 0]
    valid = (intervals > 0) & (intervals <= 30)
    seconds = torch.where(valid, intervals, 0.)
    averages = (a[1:, 1:] + a[:-1, 1:]) / 2
    weighted = (averages * seconds[:, None]).sum(0) / seconds.sum()
    energy = (averages[:, 2] * seconds).sum() / 3_600_000
    return {"available": True, "samples": len(selected),
            "window_seconds": end - start, "observed_interval_seconds": float(seconds.sum()),
            "gaps_over_30_seconds": int((intervals > 30).sum()),
            "time_weighted_utilization_percent": float(weighted[0]),
            "time_weighted_memory_mib": float(weighted[1]),
            "time_weighted_power_watts": float(weighted[2]),
            "maximum_memory_mib": float(a[:, 2].max()),
            "maximum_temperature_c": float(a[:, 4].max()),
            "observed_gpu_energy_kwh": float(energy)}


def main():
    protocol = json.loads((ROOT / "protocol.json").read_text())
    completion = json.loads((ROOT / "runtime/evaluation_queue_complete.json").read_text())
    samples = [json.loads(line) for line in (ROOT / ".runtime/gpu_monitor.jsonl").read_text().splitlines()]
    runs = {}
    earliest = None
    for tag in protocol["registered_runs"]:
        folder = ROOT / "runs" / tag
        config = json.loads((folder / "configuration.json").read_text())
        complete = json.loads((folder / "complete.json").read_text())
        start, end = timestamp(config["started_utc"]), timestamp(complete["completed_utc"])
        earliest = start if earliest is None else min(earliest, start)
        runs[tag] = summarize(samples, start, end)
    output = {"analyzed_utc": now(),
              "scope": "Physical GPU samples during the evaluation workflow, including model loading, numerical control, gaps and occasional concurrent workbench/replay checks. Not wall-plug energy or an isolated per-arm measurement. Intervals exceeding 30 seconds are excluded from energy integration and reported as gaps.",
              "evaluation_workflow": summarize(samples, earliest, timestamp(completion["completed_utc"])),
              "runs": runs}
    write_json(ROOT / "results/gpu_telemetry.json", output)
    print(json.dumps(output["evaluation_workflow"], indent=2))


if __name__ == "__main__":
    main()
