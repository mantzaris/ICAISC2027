"""CUDA accounting for the complete follow-up workflow; no speedup claim."""
import json
from study.common import ROOT, now, write_json
from analysis.telemetry import summarize, timestamp


if __name__ == "__main__":
    protocol = json.loads((ROOT / "followup/protocol.json").read_text())
    finish = json.loads((ROOT / "followup/queue_complete.json").read_text())["completed_utc"]
    samples = [json.loads(line) for line in (ROOT / ".runtime/followup_gpu.jsonl").read_text().splitlines()]
    # The dedicated monitor started immediately before launching the queue.
    start = min(s["unix"] for s in samples)
    runs = {}
    for tag in protocol["runs"]:
        folder = ROOT / "runs" / tag
        final = json.loads((folder / "complete.json").read_text())
        checkpoint = json.loads((folder / "checkpoint.json").read_text())
        runs[tag] = dict(rollouts=final["episodes"], completed_utc=final["completed_utc"],
                         fresh_generations=checkpoint["fresh_generations"], fresh_output_tokens=checkpoint["fresh_tokens"])
    output = dict(analyzed_utc=now(), evaluation_workflow=summarize(samples, start, timestamp(finish)), runs=runs,
                  rollouts=sum(r["rollouts"] for r in runs.values()),
                  fresh_generations=sum(r["fresh_generations"] for r in runs.values()),
                  fresh_output_tokens=sum(r["fresh_output_tokens"] for r in runs.values()),
                  scope="Dedicated monitor from queue launch through evaluation completion, including initialization, annotation generation, numerical control, intervening summary scans and concurrent development-interface/figure checks. Full replay is later. Device energy is not wall-plug consumption or isolated per-arm cost. No CPU/GPU speedup is measured; saved generations may be reused.")
    write_json(ROOT / "followup/results/gpu_telemetry.json", output)
    print(json.dumps(output, indent=2))
