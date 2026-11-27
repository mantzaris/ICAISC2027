"""Resume exact registered follow-up runs sequentially on the single GPU."""
import json
import subprocess
import sys
from study.common import ROOT, now, write_json, check_deadline


def command(args):
    result = [sys.executable, "-m", "followup.run"]
    for key, value in args.items():
        if isinstance(value, bool):
            if value: result.append("--" + key.replace("_", "-"))
        else:
            result.extend(["--" + key.replace("_", "-"), str(value)])
    return result


if __name__ == "__main__":
    protocol = json.loads((ROOT / "followup/protocol.json").read_text())
    completed = []
    for tag, args in protocol["runs"].items():
        check_deadline()
        marker = ROOT / "runs" / tag / "complete.json"
        if not marker.exists():
            write_json(ROOT / "followup/queue_checkpoint.json", dict(updated_utc=now(), active=tag, completed=completed))
            with (ROOT / ".runtime" / (tag + ".log")).open("a") as log:
                outcome = subprocess.run(command(args), cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
            if outcome.returncode: raise RuntimeError("Follow-up run failed: " + tag)
        completed.append(tag)
        print("COMPLETED", tag, now(), flush=True)
        with (ROOT / ".runtime" / (tag + "_analysis.log")).open("w") as log:
            subprocess.run([sys.executable, "-m", "followup.analyze", tag], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=True)
    write_json(ROOT / "followup/queue_complete.json", dict(completed_utc=now(), runs=completed))
    write_json(ROOT / "followup/queue_checkpoint.json", dict(updated_utc=now(), active=None, completed=completed))
