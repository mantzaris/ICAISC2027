"""Finish fixed follow-up analyses, replay and independent checks after the queue."""
import argparse
import json
import os
import subprocess
import sys
import time
from study.common import ROOT, now, write_json, check_deadline


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--wait", action="store_true"); args = parser.parse_args()
    (ROOT / ".runtime/followup_postprocess.pid").write_text(str(os.getpid()))
    while not (ROOT / "followup/queue_complete.json").exists():
        if not args.wait: raise RuntimeError("Evaluation queue is incomplete")
        check_deadline(reserve_minutes=100)
        write_json(ROOT / "followup/postprocess_checkpoint.json", dict(updated_utc=now(), active="waiting_for_fixed_evaluation", completed=[]))
        time.sleep(15)
    tags = list(json.loads((ROOT / "followup/protocol.json").read_text())["runs"])
    steps = [("final_analysis", ["-m", "followup.analyze", *tags, "--final"]),
             ("raw_reconstruction", ["-m", "followup.raw_reconstruction"]),
             ("full_replay", ["-m", "followup.replay", *tags]),
             ("independent_audit", ["-m", "followup.audit"]),
             ("figures_and_tables", ["-m", "followup.plots"]),
             ("development_networks", ["-m", "followup.network_figures"]),
             ("compute_accounting", ["-m", "followup.telemetry"])]
    completed = []
    for name, command in steps:
        check_deadline(reserve_minutes=45)
        write_json(ROOT / "followup/postprocess_checkpoint.json", dict(updated_utc=now(), active=name, completed=completed))
        with (ROOT / ".runtime" / ("followup_postprocess_" + name + ".log")).open("w") as log:
            outcome = subprocess.run([sys.executable, *command], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if outcome.returncode:
            write_json(ROOT / "followup/postprocess_checkpoint.json", dict(updated_utc=now(), active=name, completed=completed, failed_returncode=outcome.returncode))
            raise RuntimeError("Postprocessing failed: " + name)
        completed.append(name); print("COMPLETED", name, now(), flush=True)
    write_json(ROOT / "followup/postprocess_complete.json", dict(completed_utc=now(), phases=completed, runs=tags))
    write_json(ROOT / "followup/postprocess_checkpoint.json", dict(updated_utc=now(), active=None, completed=completed))
