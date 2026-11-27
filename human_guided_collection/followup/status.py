"""Read-only follow-up progress, without inspecting performance outcomes."""
import argparse
import datetime as dt
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parents[1]


def read(path, default=None):
    return json.loads(path.read_text()) if path.exists() else default


def recent_phase(tag):
    log = ROOT / ".runtime" / (tag + ".log")
    if not log.exists(): return None
    with log.open("rb") as stream:
        stream.seek(max(0, log.stat().st_size - 16384))
        lines = stream.read().decode("utf-8", errors="replace").splitlines()
    for line in reversed(lines):
        try: item = json.loads(line)
        except ValueError: continue
        if isinstance(item, dict) and "phase" in item:
            return {k: item[k] for k in ("phase", "completed", "total", "utc", "batch_size") if k in item}
    return None


def status():
    session = read(ROOT / "followup/session.json", {})
    protocol = read(ROOT / "followup/protocol.json", {})
    queue = read(ROOT / "followup/queue_checkpoint.json", {})
    post = read(ROOT / "followup/postprocess_checkpoint.json", {})
    rows = {}
    for tag in protocol.get("runs", {}):
        folder = ROOT / "runs" / tag
        check = read(folder / "checkpoint.json")
        complete = read(folder / "complete.json")
        if check:
            rows[tag] = dict(completed=check["completed"], total=check["total"], evidence_utc=check["updated_utc"],
                             complete=complete is not None, evidence="live run checkpoint")
        elif (folder / "configuration.json").exists():
            config = read(folder / "configuration.json")
            rows[tag] = dict(completed=0, total=len(config["world_ids"]) * len(config["variants"]),
                             complete=False, status="initialized; awaiting first completed rollout batch",
                             latest_logged_phase=recent_phase(tag))
        else:
            summary = read(ROOT / "followup/results" / (tag + ".json"))
            rows[tag] = (dict(completed=summary["episodes"], total=summary["episodes"], evidence_utc=summary["updated_utc"],
                              complete=True, evidence="retained compact summary") if summary else dict(status="not yet represented"))
    deadline = dt.datetime.fromisoformat(session["deadline_utc"].replace("Z", "+00:00"))
    current = dt.datetime.now(dt.timezone.utc)
    return dict(checked_utc=current.isoformat(), deadline_utc=session["deadline_utc"],
                hours_remaining=max(0., (deadline - current).total_seconds() / 3600), session_status=session["status"],
                active_evaluation=queue.get("active"), active_validation=post.get("active"),
                evaluation_complete=(ROOT / "followup/queue_complete.json").exists(),
                validation_complete=(ROOT / "followup/postprocess_complete.json").exists(), runs=rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(); parser.add_argument("--watch", action="store_true"); args = parser.parse_args()
    while True:
        print(json.dumps(status(), indent=None if args.watch else 2), flush=True)
        if not args.watch: break
        time.sleep(55)
