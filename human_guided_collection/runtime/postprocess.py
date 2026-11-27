"""Analyze and replay the completed registry, retaining independent evidence."""
import json
import subprocess
import sys
from study.common import ROOT, check_deadline, write_json, now


def main():
    if not (ROOT / "runtime/evaluation_queue_complete.json").exists():
        raise RuntimeError("The complete evaluation queue must finish before final analysis")
    tasks = [
        ["runtime/reconcile_sources.py"],
        ["analysis/evaluate.py"],
        ["analysis/secondary.py"],
        ["analysis/audit.py"],
        ["analysis/mechanisms.py", "evaluation_main_synthetic"],
        ["analysis/mechanisms.py", "evaluation_main_real"],
        ["analysis/mechanisms.py", "evaluation_secondary_synthetic"],
        ["analysis/mechanisms.py", "evaluation_secondary_real"],
        ["analysis/annotation_audit.py", "evaluation_main_synthetic"],
        ["analysis/telemetry.py"],
        ["analysis/manuscript_tables.py"],
        ["analysis/figures.py"],
        ["analysis/network_figures.py"],
        ["runtime/replay_queue.py"],
        ["analysis/report.py"],
    ]
    completed = []
    for index, task in enumerate(tasks):
        check_deadline(reserve_minutes=60)
        print("POSTPROCESS", task, now(), flush=True)
        with (ROOT / ".runtime" / ("postprocess_" + str(index) + ".log")).open("w") as stream:
            subprocess.run([sys.executable, *task], cwd=ROOT, stdout=stream,
                           stderr=subprocess.STDOUT, check=True)
        completed.append(task)
        write_json(ROOT / "runtime/postprocess_checkpoint.json", {"updated_utc": now(), "completed": completed})
    write_json(ROOT / "runtime/postprocess_complete.json", {"completed_utc": now(), "tasks": completed})


if __name__ == "__main__":
    main()
