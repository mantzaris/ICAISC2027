"""Account for all attempts and retained resources without changing any test."""
from collections import Counter,defaultdict
import json
from pathlib import Path
import sqlite3
import subprocess

from operator_models.common import digest,evidence_root,now,require_runpod,write_json
from operator_models.protocol import project_root

require_runpod()
root=evidence_root()
with sqlite3.connect(root/"generations/calls.sqlite") as db:
    entries=db.execute("SELECT id,stage,status,input_tokens,output_tokens,seconds FROM calls").fetchall()
groups=defaultdict(Counter)
for call_id,stage,status,input_tokens,output_tokens,seconds in entries:
    group=groups[stage]
    group["attempts"]+=1
    group[status]+=1
    group["input_tokens"]+=input_tokens or 0
    group["output_tokens"]+=output_tokens or 0
    group["summed_request_seconds"]+=seconds or 0
    group["schema_retry_attempts"]+=int(call_id.endswith(":attempt1"))
    path=root/"generations"/stage/(digest(call_id)+".json")
    if not path.exists():
        group["missing_raw_record"]+=1
        continue
    record=json.loads(path.read_text())
    group["http_"+str(record.get("http_status","transport_failure"))]+=1
    if "response" in record:
        for choice in record["response"].get("choices",[]):
            group["finish_"+str(choice.get("finish_reason"))]+=1
stages=[json.loads(p.read_text()) for p in sorted([*root.glob("stage_*.json"),*(root/"stage_history").glob("*.json")])]
label_failures=defaultdict(Counter)
for path in (root/"labels").glob("*/*/manifest.json"):
    record=json.loads(path.read_text())
    stage=path.parent.parent.name
    label_failures[stage][record["status"]]+=1
    for key in ("expected","completed","invalid"):
        label_failures[stage][key]+=record.get("measurements",{}).get(key,0)
def size(path):
    if not path.exists():
        return 0
    return int(subprocess.run(["du","-s","-B1",str(path)],check=True,capture_output=True,text=True).stdout.split()[0])
report=dict(timestamp=now(),attempts=len(entries),calls_by_stage={k:dict(v) for k,v in groups.items()},
    label_shards={k:dict(v) for k,v in label_failures.items()},managed_servers=stages,
    managed_server_wall_seconds=sum(r.get("server_wall_seconds",0) for r in stages),
    storage_bytes=dict(evidence=size(root),archives=size(Path("/workspace/operator_models_archives")),
                       checkout=size(project_root()),redownloadable_model_cache=size(Path("/workspace/operator_models_cache"))),
    storage_basis="Allocated bytes from du -s -B1; cache symlinks/hardlinks are not counted as duplicate model weights.",
    disk=subprocess.run(["df","-h","/workspace"],capture_output=True,text=True).stdout,
    limitations=["Summed request durations overlap under concurrency and are not billed GPU hours.",
                 "Managed-server wall time covers recorded wrapper invocations; initial manual setup/pilot loading is separate.",
                 "Actual invoice rate is unavailable, so monetary savings are not computed."],
    scientific_effects_unchanged=True)
write_json(project_root()/"results/manifests/resources.json",report)
print(json.dumps(report,indent=2),flush=True)
