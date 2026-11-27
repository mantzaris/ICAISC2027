"""Run the local Chromium check against an already tunneled GPU workbench."""
import os
from pathlib import Path
import subprocess
import time
import requests

ROOT=Path(__file__).resolve().parents[1]


if __name__=="__main__":
    for i in range(100):
        try:
            if requests.get("http://127.0.0.1:18780/api/state",timeout=.5).ok:break
        except requests.RequestException:pass
        time.sleep(.1)
    else:raise RuntimeError("Start the GPU workbench and loopback SSH tunnel first")
    prefix="/tmp/hgc-repair-browser-"+str(os.getpid())
    environment=dict(os.environ,XDG_CONFIG_HOME=prefix+"-config",XDG_CACHE_HOME=prefix+"-cache",XDG_RUNTIME_DIR=prefix+"-runtime")
    Path(environment["XDG_RUNTIME_DIR"]).mkdir(exist_ok=True)
    with (ROOT/".runtime/repair_chrome.log").open("a") as log:
        process=subprocess.Popen(["google-chrome","--headless=new","--no-sandbox","--disable-dev-shm-usage",
            "--disable-background-networking","--remote-debugging-port=9230","--remote-allow-origins=http://127.0.0.1:9230",
            "--user-data-dir="+prefix,"about:blank"],env=environment,stdout=log,stderr=subprocess.STDOUT)
        try:
            for i in range(100):
                try:
                    if requests.get("http://127.0.0.1:9230/json/version",timeout=.5).ok:break
                except requests.RequestException:pass
                if process.poll() is not None:raise RuntimeError("Chromium did not start")
                time.sleep(.1)
            with (ROOT/".runtime/repair_browser_check.log").open("a") as result:
                subprocess.run(["python3","repair/interface_check.py"],cwd=ROOT,stdout=result,stderr=subprocess.STDOUT,check=True)
        finally:
            process.terminate()
            try:process.wait(timeout=10)
            except subprocess.TimeoutExpired:process.kill()
