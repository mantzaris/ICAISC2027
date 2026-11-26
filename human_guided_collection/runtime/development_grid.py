"""Run the registered development grid after corrected development is complete."""
import json
import subprocess
import sys
from pathlib import Path
from study.common import ROOT,write_json,now,check_deadline

def execute(tag,arguments):
    check_deadline()
    logfile=ROOT/".runtime"/(tag+".log")
    with logfile.open("a") as log:
        result=subprocess.run([sys.executable,"-m","study.run","--tag",tag,*arguments],
                              cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,timeout=7200)
    if result.returncode:raise RuntimeError(f"Failed {tag}; see {logfile}")
    with (ROOT/".runtime"/(tag+"_summary.log")).open("w") as log:
        subprocess.run([sys.executable,"analysis/development.py",tag],cwd=ROOT,
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    print("COMPLETED",tag,now(),flush=True)

if __name__=="__main__":
    for tag in ("development_semantics_v5","development_real_v5"):
        if not (ROOT/"runs"/tag/"complete.json").exists():raise RuntimeError("Required development run incomplete: "+tag)
    completed=[]
    execute("development_masked_v7",["--analytical-likelihoods","--per-regime","8",
            "--methods","autonomous,rules,automatic,agentic,premission,full,list,display,eig","--batch","64"])
    # Rerun both endpoints as well: the exact-output cache is part of the final
    # execution protocol and makes zero-weight equality testable.
    for coefficient in (0.,.25,.5,1.):
        for domain in ("synthetic","real"):
            tag=f"development_grid_v7_{domain}_{str(coefficient).replace('.','p')}"
            execute(tag,["--domain",domain,"--methods","full,automatic,agentic",
                         "--per-regime","8","--coefficient",str(coefficient),"--batch","64","--analytical-likelihoods"])
            completed.append(tag)
            write_json(ROOT/"runtime/development_grid_checkpoint.json",{"updated_utc":now(),"completed":completed})
    # Independent-model feasibility uses development worlds, never the held-out set.
    execute("development_secondary_probe",["--model-label","secondary","--methods","full,automatic,agentic,eig",
             "--per-regime","1","--batch","32","--analytical-likelihoods"])
    write_json(ROOT/"runtime/development_grid_complete.json",{"completed_utc":now(),"runs":completed})
