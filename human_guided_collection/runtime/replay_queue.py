"""Replay every registered run; run after the generation queue has finished."""
import json
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor, as_completed
from study.common import ROOT, now, write_json, check_deadline, digest
from study.run import source_hashes, resource_hashes


def replay_one(tag):
    check_deadline(reserve_minutes=60)
    marker = ROOT / "runs" / tag / "complete.json"
    if not marker.exists():
        raise ValueError("Cannot replay an incomplete run: " + tag)
    expected = json.loads(marker.read_text())["episodes"]
    destination = ROOT / "results" / (tag + "_replay.json")
    verifier = digest((ROOT / "analysis/replay.py").read_bytes())
    protocol_digest = digest(json.loads((ROOT / "protocol.json").read_text()))
    if destination.exists():
        cached = json.loads(destination.read_text())
        if (cached.get("pass") and cached["episodes"] == expected
                and cached.get("verifier_sha256") == verifier
                and cached.get("protocol_sha256") == protocol_digest):
            print("REPLAY VERIFIED CACHE", tag, flush=True)
            return tag
    print("REPLAY", tag, now(), flush=True)
    with (ROOT / ".runtime" / (tag + "_replay.log")).open("w") as stream:
        subprocess.run([sys.executable, "analysis/replay.py", tag], cwd=ROOT,
                       stdout=stream, stderr=subprocess.STDOUT, check=True)
    result = json.loads(destination.read_text())
    if not result["pass"] or result["episodes"] != expected:
        raise ValueError("Replay did not cover every episode: " + tag)
    result.update(verifier_sha256=verifier, protocol_sha256=protocol_digest)
    write_json(destination, result)
    return tag


def main():
    protocol = json.loads((ROOT / "protocol.json").read_text())
    if source_hashes() != protocol["source_hashes"] or resource_hashes() != protocol["resource_hashes"]:
        raise ValueError("Frozen scientific inputs changed")
    completed = []
    # Independent run replays write distinct files. Four CPU launchers keep
    # small CUDA kernels occupied after all language-model generation ends.
    # Each replay's arithmetic, ordering and recorded generations are unchanged.
    with ThreadPoolExecutor(max_workers=4) as executor:
        futures = {executor.submit(replay_one, tag): tag for tag in protocol["registered_runs"]}
        for future in as_completed(futures):
            completed.append(future.result())
            write_json(ROOT / "runtime/replay_queue_checkpoint.json", {
                "updated_utc": now(), "completed": sorted(completed),
                "total_runs": len(protocol["registered_runs"]), "concurrent_run_replays": 4,
            })
    completed = list(protocol["registered_runs"])
    results = [json.loads((ROOT / "results" / (tag + "_replay.json")).read_text()) for tag in completed]
    output = {"completed_utc": now(), "protocol_sha256": digest(protocol), "runs": completed,
              "concurrent_run_replays": 4,
              "pass": all(r["pass"] for r in results)}
    for key in ("episodes", "decisions", "actions_matched", "messages_matched", "knowledge_matched", "constraint_violations"):
        output[key] = sum(r[key] for r in results)
    output["max_numeric_error"] = max(r["max_numeric_error"] for r in results)
    write_json(ROOT / "results/replay_all.json", output)
    print(json.dumps(output, indent=2))


if __name__ == "__main__":
    main()
