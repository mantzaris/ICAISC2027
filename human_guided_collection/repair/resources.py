"""Time-weighted device telemetry; not per-arm savings or CPU acceleration."""
import json
import torch
from study.common import ROOT,tensor,now,digest,write_json
from .freeze import verify


if __name__=="__main__":
    p=verify();path=ROOT/".runtime/repair_gpu.jsonl"
    samples=[json.loads(line) for line in path.read_text().splitlines() if line.strip()]
    t=tensor([s["unix"] for s in samples]);dt=t[1:]-t[:-1];duration=dt.sum()
    averages={}
    for key in ("utilization","power_watts","memory_mib"):
        v=tensor([s[key] for s in samples]);averages[key]=float(((v[1:]+v[:-1])*.5*dt).sum()/duration)
    calls=tokens=0
    for model in ("primary","secondary"):
        records=json.loads((ROOT/"runs/repair"/f"editor_evaluation_{model}.json").read_text())
        calls+=sum(not r["generation"].get("served_from_cache",False) for r in records.values())
        tokens+=sum(r["generation"]["output_tokens"] for r in records.values() if not r["generation"].get("served_from_cache",False))
    audit=json.loads((ROOT/"repair/results/record_audit.json").read_text())
    result=dict(completed_utc=now(),protocol_sha256=digest(p),start_utc=samples[0]["utc"],end_utc=samples[-1]["utc"],
        samples=len(samples),observed_minutes=float(duration/60),maximum_gap_seconds=float(dt.max()),
        means=averages,peak_memory_mib=float(tensor([s["memory_mib"] for s in samples]).max()),
        device_kwh=averages["power_watts"]*float(duration)/3600000,fresh_generations=calls,fresh_output_tokens=tokens,
        rollouts=audit["rollouts"],decisions=audit["decisions"],telemetry_sha256=digest(path.read_bytes()),
        scope="Third-stage evaluation generation, numerical runs, analysis, full replay/audit and brief concurrent development-interface/figure work. Includes pre-scoring correction idle time. Excludes initial development. Device power is not wall-plug power; shared precomputation prevents per-arm GPU-savings claims.")
    write_json(ROOT/"repair/results/gpu_telemetry.json",result);print(json.dumps(result),flush=True)
