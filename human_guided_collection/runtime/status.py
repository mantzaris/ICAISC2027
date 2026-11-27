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


def last_json_line(path):
    """Ignore incomplete log writes and JSON fragments at the tail boundary."""
    if not path.exists():
        return None
    with path.open("rb") as stream:
        stream.seek(max(0, path.stat().st_size - 16384))
        lines = stream.read().splitlines()
    for line in reversed(lines):
        try:
            value = json.loads(line)
            if isinstance(value, dict):
                return value
        except (json.JSONDecodeError, UnicodeDecodeError):
            continue
    return None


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
    local_records = bool(complete or active)
    counts_source = "local run markers and batch checkpoints"
    evidence_utc = None
    if not local_records:
        # A source checkout deliberately omits bulk rollouts. Retained execution
        # evidence can still report the original study's status without implying
        # that those records are available here for numerical replay.
        queue = (read(ROOT / "runtime/evaluation_queue_complete.json")
                 or read(ROOT / "runtime/evaluation_queue_checkpoint.json", {}))
        complete = [tag for tag in queue.get("runs", queue.get("completed", [])) if tag in tags]
        snapshot = (read(ROOT / "results/replay_all.json")
                    or read(ROOT / "results/secondary_analysis.json", {}))
        saved = snapshot.get("episodes", snapshot.get("completed_episodes"))
        evidence_utc = snapshot.get("completed_utc", snapshot.get("analyzed_utc"))
        counts_source = "retained compact evidence; rollout count excludes any later unanalysed batches"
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
              "saved_rollouts": saved, "active": active,
              "local_run_records_available": local_records,
              "record_counts_source": counts_source}
    if evidence_utc:
        result["rollout_count_evidence_utc"] = evidence_utc
    if replay:
        result["replayed_runs"] = len(replay["completed"])
        result["replay_checkpoint_utc"] = replay["updated_utc"]
        covered, partial = 0, []
        queue = read(ROOT / "runtime/evaluation_queue_complete.json", {})
        cutoff = dt.datetime.fromisoformat(queue["completed_utc"]).timestamp() if queue else None
        for tag in tags:
            if tag in replay["completed"]:
                checked = read(ROOT / "results" / (tag + "_replay.json"), {})
                if checked.get("pass"):
                    covered += checked["episodes"]
            elif local_records and cutoff is not None:
                log = ROOT / ".runtime" / (tag + "_replay.log")
                # Exclude old preflight logs from before full evaluation ended.
                if log.exists() and log.stat().st_mtime >= cutoff:
                    checked = last_json_line(log)
                    if checked and "episodes" in checked:
                        covered += checked["episodes"]
                        partial.append({"run": tag, **checked})
        result["replay_rollouts_reported"] = covered
        result["replay_active_progress"] = partial
        result["replay_progress_scope"] = (
            "Completed-run passes plus latest logged partial counts; partial counts are not final passes."
            if local_records else "Retained completed-run replay results; no local partial logs.")
    if postprocess:
        result["analysis_tasks_completed"] = len(postprocess["completed"])
    # The monitor samples the whole device; these are not per-arm measurements.
    telemetry = ROOT / ".runtime/gpu_monitor.jsonl"
    sample = last_json_line(telemetry)
    if sample:
        result["latest_gpu_sample"] = sample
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
