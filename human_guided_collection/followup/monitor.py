"""Separate GPU telemetry for the prospective follow-up evaluation queue."""
import datetime as dt
import json
import os
import signal
import subprocess
import time
from study.common import ROOT, now

running = True
def stop(signum, frame):
    global running
    running = False
signal.signal(signal.SIGTERM, stop)
signal.signal(signal.SIGINT, stop)

if __name__ == "__main__":
    deadline = dt.datetime.fromisoformat("2026-11-27T22:13:07+00:00").timestamp()
    (ROOT / ".runtime/followup_monitor.pid").write_text(str(os.getpid()))
    with (ROOT / ".runtime/followup_gpu.jsonl").open("a", buffering=1) as stream:
        while running and time.time() < deadline:
            output = subprocess.check_output(["nvidia-smi",
                "--query-gpu=utilization.gpu,memory.used,power.draw,temperature.gpu",
                "--format=csv,noheader,nounits"], text=True).strip().split(",")
            stream.write(json.dumps(dict(utc=now(), unix=time.time(), gpu_util_percent=float(output[0]),
                gpu_memory_mib=float(output[1]), power_watts=float(output[2]), temperature_c=float(output[3]))) + "\n")
            if (ROOT / "followup/queue_complete.json").exists(): break
            time.sleep(5)
