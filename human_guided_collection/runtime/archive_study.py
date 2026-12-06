"""Package exact reproduction evidence, excluding models and environments.

Run only after evaluation, analysis, replay and the manuscript are complete.
The compressed artifact is ignored by Git; a compact inventory is retained.
"""
import hashlib
import json
from pathlib import Path
import tarfile
from study.common import ROOT, digest, now, write_json
from runtime.package_paper import completed_evidence


def sha256(path):
    result = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(8 * 1024 * 1024), b""):
            result.update(chunk)
    return result.hexdigest()


def main():
    evidence = completed_evidence()
    protocol = json.loads((ROOT / "protocol.json").read_text())
    replay = json.loads((ROOT / "results/replay_all.json").read_text())
    audit = json.loads((ROOT / "results/record_audit.json").read_text())
    sources = json.loads((ROOT / "results/source_inventory_audit.json").read_text())
    if not replay["pass"] or not audit["pass"] or not sources["pass"]:
        raise ValueError("Source inventory, full replay and independent record audit must pass before archiving")
    if set(replay["runs"]) != set(protocol["registered_runs"]):
        raise ValueError("Replay coverage differs from the registry")
    package = json.loads((ROOT / "runtime/paper_package.json").read_text())
    if package["completed_evidence"] != evidence:
        raise ValueError("Paper package refers to different completion evidence")
    for filename, packaged in (("main.pdf", "ICAISC2027_anonymous.pdf"),
                               ("named.pdf", "ICAISC2027_named.pdf"),
                               ("supplement.pdf", "supplement_anonymous.pdf")):
        if sha256(ROOT / "paper" / filename) != package["files"][packaged]["sha256"]:
            raise ValueError("Paper PDF differs from the final package: " + filename)
    folder = ROOT / "artifacts"
    folder.mkdir(exist_ok=True)
    destination = folder / "exact_reproduction.tar.gz"
    if destination.exists():
        raise ValueError("Refusing to overwrite an existing exact-reproduction archive")
    prefixes = ["data/raw", "data/processed", "runs", ".cache/generations"]
    paths = [p for prefix in prefixes for p in sorted((ROOT / prefix).rglob("*")) if p.is_file()]
    # Runtime logs and failed development history are retained for provenance,
    # but secrets, service PID files and cached model binaries are excluded.
    paths += [p for p in sorted((ROOT / ".runtime").glob("*"))
              if p.is_file() and (p.suffix == ".log" or p.name in (
                  "likelihood_generations.json", "gpu_monitor.jsonl", "workbench_figure_state.json",
                  "interface_session.json"))]
    for prefix in ("study", "tests", "analysis", "runtime", "docs", "interface", "paper", "supplement", "figures", "results"):
        paths += [p for p in sorted((ROOT / prefix).rglob("*")) if p.is_file()
                  and "__pycache__" not in p.parts and p.suffix not in (
                      ".pyc", ".png", ".aux", ".log", ".out", ".bbl", ".blg", ".toc")
                  and p.name not in ("artifact_inventory.json", "DescriptionTexts.txt")]
    paths += [p for p in ROOT.iterdir() if p.is_file()
              and (p.suffix in (".json", ".md", ".bib", ".txt") or p.name == ".gitignore")]
    paths = sorted(set(paths))
    inventory = []
    for path in paths:
        inventory.append({"path": str(path.relative_to(ROOT)), "bytes": path.stat().st_size,
                          "sha256": sha256(path)})
    detailed = folder / "exact_reproduction_files.json"
    write_json(detailed, {"created_utc": now(), "protocol_sha256": digest(protocol), "files": inventory})
    temporary = folder / "exact_reproduction.partial.tar.gz"
    with tarfile.open(temporary, "w:gz", compresslevel=6, dereference=True) as archive:
        for path in paths:
            archive.add(path, arcname="human_guided_collection/" + str(path.relative_to(ROOT)), recursive=False)
        archive.add(detailed, arcname="human_guided_collection/artifact_files.json", recursive=False)
    temporary.replace(destination)
    total = sum(item["bytes"] for item in inventory)
    output = {"created_utc": now(), "protocol_sha256": digest(protocol),
              "archive_path": str(destination), "archive_bytes": destination.stat().st_size,
              "archive_sha256": sha256(destination), "member_count": len(paths) + 1,
              "uncompressed_source_bytes": total, "file_inventory_sha256": sha256(detailed),
              "excluded": ["model weights", "Python environment", "compiled caches", "SSH credentials"],
              "contents": prefixes + ["runtime logs", "frozen protocol", "source", "compact results", "manuscript and figures"],
              "git_policy": "The archive and detailed bulk inventory are ignored; only this compact manifest is tracked."}
    write_json(ROOT / "runtime/artifact_inventory.json", output)
    print(json.dumps(output, indent=2))


if __name__ == "__main__": main()
