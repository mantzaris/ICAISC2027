"""Replay every registered run; run after the generation queue has finished."""
import json
import subprocess
import sys
from study.common import ROOT, now, write_json, check_deadline, digest
from study.run import source_hashes, resource_hashes


def main():
    protocol = json.loads((ROOT / "protocol.json").read_text())
    if source_hashes() != protocol["source_hashes"] or resource_hashes() != protocol["resource_hashes"]:
        raise ValueError("Frozen scientific inputs changed")
    completed = []
    for tag in protocol["registered_runs"]:
        check_deadline(reserve_minutes=60)
        marker = ROOT / "runs" / tag / "complete.json"
        if not marker.exists():
            raise ValueError("Cannot replay an incomplete run: " + tag)
        print("REPLAY", tag, now(), flush=True)
        with (ROOT / ".runtime" / (tag + "_replay.log")).open("w") as stream:
            subprocess.run([sys.executable, "analysis/replay.py", tag], cwd=ROOT,
                           stdout=stream, stderr=subprocess.STDOUT, check=True)
        result = json.loads((ROOT / "results" / (tag + "_replay.json")).read_text())
        expected = json.loads(marker.read_text())["episodes"]
        if not result["pass"] or result["episodes"] != expected:
            raise ValueError("Replay did not cover every episode: " + tag)
        completed.append(tag)
        write_json(ROOT / "runtime/replay_queue_checkpoint.json", {
            "updated_utc": now(), "completed": completed, "total_runs": len(protocol["registered_runs"]),
        })
    results = [json.loads((ROOT / "results" / (tag + "_replay.json")).read_text()) for tag in completed]
    output = {"completed_utc": now(), "protocol_sha256": digest(protocol), "runs": completed,
              "pass": all(r["pass"] for r in results)}
    for key in ("episodes", "decisions", "actions_matched", "messages_matched", "knowledge_matched", "constraint_violations"):
        output[key] = sum(r[key] for r in results)
    output["max_numeric_error"] = max(r["max_numeric_error"] for r in results)
    write_json(ROOT / "results/replay_all.json", output)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
