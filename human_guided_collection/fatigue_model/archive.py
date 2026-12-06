"""Build the separate conditional-model archive once, preserving prior archives."""
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import tarfile
from .package_checks import completed_fatigue_evidence, sha
from runtime.publication_paths import manuscript_sources

ROOT = Path(__file__).resolve().parents[1]


def main():
    evidence = completed_fatigue_evidence()
    output = ROOT / "artifacts/fatigue_model_exact_reproduction.tar.gz"
    if output.exists():
        raise RuntimeError("Completed archive exists; do not overwrite it")
    previous = {}
    for name, manifest in (
            ("exact_reproduction.tar.gz", "runtime/artifact_inventory.json"),
            ("followup_exact_reproduction.tar.gz", "followup/artifact_inventory.json"),
            ("repair_exact_reproduction.tar.gz", "repair/artifact_inventory.json"),
            ("attention_metrics_exact_reproduction.tar.gz", "attention_metrics/artifact_inventory.json")):
        expected = json.loads((ROOT / manifest).read_text())["archive_sha256"]
        if sha(ROOT / "artifacts" / name) != expected:
            raise ValueError("Previous archive changed: " + name)
        previous[name] = expected
    paths = list((ROOT / "fatigue_model").rglob("*"))
    paths += list((ROOT / "runs/attention_metrics").glob("*.jsonl.gz"))
    paths += list((ROOT / "artifacts/submission").glob("*"))
    paths += [ROOT / name for name in (
        "runs/fatigue_model/grid.pt", "study/__init__.py", "study/common.py",
        "analysis/__init__.py", "analysis/statistics.py", "README.md", "progress.md",
        "paper/references.bib", "docs/submission_notes.md", "docs/attention_focus.md",
        "attention_metrics/protocol.json", "attention_metrics/results/final.json",
        "attention_metrics/artifact_inventory.json", "repair/artifact_inventory.json",
        "figures/fatigue_model.pdf", "figures/fatigue_sensitivity.pdf",
        "figures/fatigue_model.png", "figures/fatigue_sensitivity.png",
        "runtime/verify_archive.py", "runtime/paper_package.json",
        "runtime/paper_fatigue_model_revision.json", "repair/results/source_bundle_validation.json")]
    paths += list((ROOT / "attention_metrics/results").glob("*_extraction.json"))
    paths += manuscript_sources(ROOT / "paper")
    paths += list((ROOT / "supplement").glob("*.tex"))
    paths += [ROOT / "runtime/publication_paths.py", ROOT / "runtime/publication_tables.py"]
    excluded = {"artifact_inventory.json", "archive_verification_local.json",
        "archive_verification_remote.json", "completion.json"}
    paths = sorted({p for p in paths if p.is_file() and "__pycache__" not in p.parts
        and not ("fatigue_model" in p.parts and p.name in excluded)})
    files = [dict(path=str(p.relative_to(ROOT)), bytes=p.stat().st_size,
        sha256=sha(p)) for p in paths]
    inventory = dict(protocol_sha256=evidence["protocol_sha256"], files=files,
        unchanged_previous_archives=previous)
    raw = (json.dumps(inventory, indent=2) + "\n").encode()
    with tarfile.open(output, "w:gz", compresslevel=6, dereference=True) as bundle:
        for path in paths:
            bundle.add(path, arcname="human_guided_collection/" + str(path.relative_to(ROOT)), recursive=False)
        member = tarfile.TarInfo("human_guided_collection/artifact_files.json")
        member.size = len(raw)
        bundle.addfile(member, io.BytesIO(raw))
    compact = dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),
        protocol_sha256=evidence["protocol_sha256"], archive_path=str(output.relative_to(ROOT)),
        archive_sha256=sha(output), archive_bytes=output.stat().st_size,
        member_count=len(files)+1, uncompressed_source_bytes=sum(f["bytes"] for f in files),
        file_inventory_sha256=hashlib.sha256(raw).hexdigest(),
        unchanged_previous_archives=previous, original_archives_modified=False,
        scope="Conditional model, all compact inputs, full GPU grid, publication artifacts and current paper/source bundle. Raw upstream data and trajectories remain in the linked previous archives.",
        git_policy="Archive, input records and tensors ignored; compact code/results tracked.")
    (ROOT / "fatigue_model/artifact_inventory.json").write_text(json.dumps(compact, indent=2) + "\n")
    print(json.dumps(compact, indent=2))


if __name__ == "__main__":
    main()
