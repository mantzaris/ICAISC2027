"""Execute the immutable evaluation registry, preserving every completed batch."""
import datetime as dt
import json
import subprocess
import sys
import time
from study.common import ROOT,write_json,now,check_deadline
from study.run import source_hashes,resource_hashes

def command(arguments):
    result=[sys.executable,"-m","study.run"]
    for key,value in arguments.items():
        flag="--"+key.replace("_","-")
        if isinstance(value,bool):
            if value:result.append(flag)
        else:result.extend((flag,str(value)))
    return result

def main():
    protocol=json.loads((ROOT/"protocol.json").read_text())
    if protocol["source_hashes"]!=source_hashes() or protocol["resource_hashes"]!=resource_hashes():
        raise RuntimeError("Frozen inputs changed")
    completed=[]
    for tag,args in protocol["registered_runs"].items():
        check_deadline()
        remaining=(dt.datetime.fromisoformat(protocol["deadline_utc"].replace("Z","+00:00"))-
                   dt.datetime.now(dt.timezone.utc)).total_seconds()-5400
        started=time.monotonic()
        print("START",tag,now(),flush=True)
        with (ROOT/".runtime"/(tag+".log")).open("a") as log:
            run=subprocess.run(command(args),cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,
                               timeout=max(1,remaining))
        if run.returncode:raise RuntimeError("Evaluation stopped: "+tag)
        if not (ROOT/"runs"/tag/"complete.json").exists():raise RuntimeError("Missing completion marker: "+tag)
        completed.append(tag)
        write_json(ROOT/"runtime/evaluation_queue_checkpoint.json",{"updated_utc":now(),
            "completed":completed,"total_runs":len(protocol["registered_runs"]),
            "last_run_seconds":time.monotonic()-started})
        print("COMPLETE",tag,now(),flush=True)
        if tag==protocol["primary_runs"]["real"]:
            with (ROOT/".runtime/primary_analysis.log").open("w") as log:
                subprocess.run([sys.executable,"analysis/evaluate.py"],cwd=ROOT,stdout=log,
                               stderr=subprocess.STDOUT,check=True)
    write_json(ROOT/"runtime/evaluation_queue_complete.json",{"completed_utc":now(),"runs":completed})

if __name__=="__main__":main()
