"""Lightweight device telemetry; raw samples stay outside Git."""
import json
import os
import signal
import subprocess
import time
from study.common import ROOT,now

running=True
def stop(signum,frame):
    global running
    running=False
signal.signal(signal.SIGTERM,stop);signal.signal(signal.SIGINT,stop)
(ROOT/".runtime/gpu_monitor.pid").write_text(str(os.getpid()))
with (ROOT/".runtime/gpu_monitor.jsonl").open("a",buffering=1) as stream:
    while running:
        command=["nvidia-smi","--query-gpu=utilization.gpu,memory.used,power.draw,temperature.gpu",
                 "--format=csv,noheader,nounits"]
        output=subprocess.check_output(command,text=True).strip().split(",")
        stream.write(json.dumps({"utc":now(),"unix":time.time(),"gpu_util_percent":float(output[0]),
            "gpu_memory_mib":float(output[1]),"power_watts":float(output[2]),"temperature_c":float(output[3])})+"\n")
        time.sleep(5)
