"""Archive follow-up evidence separately, preserving the original study archive."""
import json
from pathlib import Path
import tarfile
from study.common import ROOT, digest, now, write_json
from runtime.archive_study import sha256
from .package_checks import completed_followup_evidence


def main():
    evidence = completed_followup_evidence()
    package = json.loads((ROOT / "runtime/paper_package.json").read_text())
    if package["completed_evidence"].get("followup") != evidence:
        raise ValueError("Manuscript package does not contain the completed follow-up evidence")
    for name, item in package["files"].items():
        if sha256(ROOT / "artifacts/submission" / name) != item["sha256"]:
            raise ValueError("Packaged paper changed: " + name)
    protocol = json.loads((ROOT / "followup/protocol.json").read_text())
    original = json.loads((ROOT / "runtime/artifact_inventory.json").read_text())
    output = ROOT / "artifacts/followup_exact_reproduction.tar.gz"
    if output.exists(): raise ValueError("Refusing to overwrite an existing follow-up archive")
    # All scientific and workbench writers must have stopped before snapshotting.
    for name, signature in (("followup_queue", "followup.queue"), ("followup_postprocess", "followup.postprocess"),
                            ("followup_monitor", "followup.monitor"), ("followup_interface", "interface/server.py")):
        pidfile = ROOT / ".runtime" / (name + ".pid")
        if pidfile.exists():
            cmd = Path("/proc") / pidfile.read_text().strip() / "cmdline"
            if cmd.exists() and signature in cmd.read_text().replace("\x00", " "):
                raise ValueError("Owned writer is still running: " + name)
    paths = [ROOT / p for p in protocol["raw_sources"]]
    paths += list((ROOT / "data/processed").glob("followup_*.pt"))
    paths += [p for folder in (ROOT / "runs").glob("followup*") for p in folder.rglob("*") if p.is_file()]
    # Generated outputs are small text, not model weights. Retain all cache
    # entries so early development requests remain replayable as recorded.
    paths += [p for p in (ROOT / ".cache/generations").rglob("*.json")]
    for prefix in ("study", "tests", "analysis", "runtime", "docs", "interface", "paper", "supplement", "figures", "results", "followup"):
        paths += [p for p in (ROOT / prefix).rglob("*") if p.is_file() and "__pycache__" not in p.parts
                  and p.suffix not in (".pyc", ".png", ".aux", ".log", ".out", ".blg", ".toc", ".zip")
                  and p.name != "DescriptionTexts.txt"
                  and str(p.relative_to(ROOT)) != "followup/artifact_inventory.json"]
    paths += [p for p in ROOT.iterdir() if p.is_file() and (p.suffix in (".json", ".md", ".bib", ".txt") or p.name == ".gitignore")]
    paths += [p for p in (ROOT / ".runtime").glob("followup*") if p.is_file()
              and (p.suffix == ".log" or p.name in ("followup_gpu.jsonl", "followup_interface_session.json", "followup_workbench_state.json"))
              and p.name != "followup_archive.log"]
    paths += list((ROOT / "artifacts/submission").glob("*"))
    paths = sorted({p for p in paths if p.is_file()})
    inventory = [dict(path=str(p.relative_to(ROOT)), bytes=p.stat().st_size, sha256=sha256(p)) for p in paths]
    detailed = ROOT / "artifacts/followup_exact_reproduction_files.json"
    write_json(detailed, dict(created_utc=now(), protocol_sha256=digest(protocol), files=inventory))
    temporary = output.with_name("followup_exact_reproduction.partial.tar.gz")
    with tarfile.open(temporary, "w:gz", compresslevel=6, dereference=True) as archive:
        for path in paths:
            archive.add(path, arcname="human_guided_collection/" + str(path.relative_to(ROOT)), recursive=False)
        archive.add(detailed, arcname="human_guided_collection/artifact_files.json", recursive=False)
    temporary.replace(output)
    manifest = dict(created_utc=now(), protocol_sha256=digest(protocol), archive_path=str(output),
                    archive_bytes=output.stat().st_size, archive_sha256=sha256(output), member_count=len(paths) + 1,
                    uncompressed_source_bytes=sum(p["bytes"] for p in inventory), file_inventory_sha256=sha256(detailed),
                    original_archive_sha256=original["archive_sha256"],
                    scope="Self-contained follow-up numerical replay and source/paper snapshot. Original first-stage rollouts remain in the separate immutable original archive. Cached generation text includes development history; model weights and environments are excluded.",
                    excluded=["model weights", "Python environment", "credentials", "original first-stage rollout archive"],
                    git_policy="Bulk archive and per-file inventory ignored; compact manifest tracked.")
    write_json(ROOT / "followup/artifact_inventory.json", manifest)
    print(json.dumps(manifest, indent=2))


if __name__ == "__main__": main()
