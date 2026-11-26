"""Read-only execution status; works without importing a CUDA environment."""
import argparse
import datetime as dt
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]


def read(path, default=None):
    try:
        return json.loads(path.read_text())
    except FileNotFoundError:
        return default


def status():
    current = dt.datetime.now(dt.timezone.utc)
    session = read(ROOT / "runtime/session.json", {})
    deadline = dt.datetime.fromisoformat(session["deadline_utc"].replace("Z", "+00:00"))
    protocol = read(ROOT / "protocol.json", {})
    tags = list(protocol.get("registered_runs", {}))
    complete, active, saved = [], [], 0
    for tag in tags:
        folder = ROOT / "runs" / tag
        marker = read(folder / "complete.json")
        checkpoint = read(folder / "checkpoint.json", {})
        if marker is not None:
            complete.append(tag)
            saved += marker["episodes"]
        elif (folder / "configuration.json").exists():
            saved += checkpoint.get("completed", 0)
            active.append({"run": tag, **checkpoint})
    stage = "generation" if active else "awaiting generation or remote-only records"
    replay = read(ROOT / "runtime/replay_queue_checkpoint.json")
    postprocess = read(ROOT / "runtime/postprocess_checkpoint.json")
    if (ROOT / "runtime/evaluation_queue_complete.json").exists():
        stage = "replay" if replay else "analysis"
    if (ROOT / "runtime/postprocess_complete.json").exists():
        stage = "analysis and replay complete"
    if session.get("status") == "complete":
        stage = "complete"
    result = {"utc": current.isoformat(), "stage": stage,
              "remaining_authorized_hours": round((deadline - current).total_seconds() / 3600, 2),
              "completed_runs": len(complete), "registered_runs": len(tags),
              "saved_rollouts": saved, "active": active}
    if replay:
        result["replayed_runs"] = len(replay["completed"])
    if postprocess:
        result["analysis_tasks_completed"] = len(postprocess["completed"])
    # The monitor samples the whole device; these are not per-arm measurements.
    telemetry = ROOT / ".runtime/gpu_monitor.jsonl"
    if telemetry.exists():
        with telemetry.open("rb") as stream:
            stream.seek(max(0, telemetry.stat().st_size - 4096))
            lines = stream.read().splitlines()
        for line in reversed(lines):
            try:
                result["latest_gpu_sample"] = json.loads(line)
                break
            except (json.JSONDecodeError, UnicodeDecodeError):
                continue
    return result


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--watch", action="store_true")
    parser.add_argument("--interval", type=float, default=55)
    args = parser.parse_args()
    if args.interval < 5:
        parser.error("The monitoring interval must be at least five seconds")
    while True:
        result = status()
        print(json.dumps(result), flush=True)
        if (not args.watch or result["stage"] in ("complete", "analysis and replay complete")
                or result["remaining_authorized_hours"] <= 0):
            return
        time.sleep(args.interval)


if __name__ == "__main__":
    main()
