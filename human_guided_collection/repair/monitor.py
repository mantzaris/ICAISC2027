"""Separate telemetry stream for the third-stage evaluation window."""
import json
import os
import signal
import subprocess
import time
from study.common import ROOT, now

running = True
def stop(*args):
    global running
    running = False

if __name__ == "__main__":
    signal.signal(signal.SIGTERM, stop); signal.signal(signal.SIGINT, stop)
    (ROOT/".runtime/repair_monitor.pid").write_text(str(os.getpid()))
    with (ROOT/".runtime/repair_gpu.jsonl").open("a", buffering=1) as f:
        while running:
            row = subprocess.check_output(["nvidia-smi", "--query-gpu=utilization.gpu,memory.used,power.draw,temperature.gpu",
                "--format=csv,noheader,nounits"], text=True).strip().split(",")
            f.write(json.dumps(dict(utc=now(), unix=time.time(), utilization=float(row[0]), memory_mib=float(row[1]),
                                   power_watts=float(row[2]), temperature_c=float(row[3])))+"\n")
            time.sleep(5)
