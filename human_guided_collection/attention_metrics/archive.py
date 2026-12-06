"""Separate small supplement to the immutable third-stage evidence archive."""
import datetime as dt
import hashlib
import io
import json
from pathlib import Path
import tarfile
from .package_checks import completed_attention_evidence, sha
from runtime.publication_paths import manuscript_sources

ROOT=Path(__file__).resolve().parents[1]


def main():
    evidence=completed_attention_evidence()
    output=ROOT/"artifacts/attention_metrics_exact_reproduction.tar.gz"
    if output.exists():raise RuntimeError("Archive already exists; never overwrite a completed archive")
    base=json.loads((ROOT/"repair/artifact_inventory.json").read_text())
    if sha(ROOT/"artifacts/repair_exact_reproduction.tar.gz") != base["archive_sha256"]:
        raise ValueError("Base science archive does not match")
    paths=list((ROOT/"attention_metrics").rglob("*"))
    paths += list((ROOT/"runs/attention_metrics").glob("*.jsonl.gz"))
    paths += list((ROOT/"artifacts/submission").glob("*"))
    paths += manuscript_sources(ROOT / "paper")
    paths += list((ROOT/"supplement").glob("*.tex"))
    paths += [ROOT / "runtime/publication_paths.py", ROOT / "runtime/publication_tables.py"]
    paths += [ROOT/n for n in ("paper/references.bib","README.md","progress.md","docs/attention_focus.md",
        "figures/attention_synthetic.pdf","figures/attention_semi_native.pdf","runtime/verify_archive.py",
        "runtime/paper_package.json","runtime/paper_attention_metrics_revision.json",
        "repair/artifact_inventory.json","repair/results/source_bundle_validation.json")]
    excluded={"artifact_inventory.json","archive_verification_local.json","archive_verification_remote.json","completion.json"}
    paths=sorted({p for p in paths if p.is_file() and "__pycache__" not in p.parts and
        not ("attention_metrics" in p.parts and p.name in excluded)})
    files=[dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha(p)) for p in paths]
    inventory=dict(protocol_sha256=evidence["protocol_sha256"],files=files,
        requires_base_archive_sha256=base["archive_sha256"])
    raw=(json.dumps(inventory,indent=2)+"\n").encode()
    with tarfile.open(output,"w:gz",compresslevel=6, dereference=True) as bundle:
        for path in paths:bundle.add(path,arcname="human_guided_collection/"+str(path.relative_to(ROOT)),recursive=False)
        entry=tarfile.TarInfo("human_guided_collection/artifact_files.json");entry.size=len(raw)
        bundle.addfile(entry,io.BytesIO(raw))
    compact=dict(created_utc=dt.datetime.now(dt.timezone.utc).isoformat(),protocol_sha256=evidence["protocol_sha256"],
        archive_path=str(output.relative_to(ROOT)),archive_sha256=sha(output),archive_bytes=output.stat().st_size,
        member_count=len(files)+1,uncompressed_source_bytes=sum(f["bytes"] for f in files),
        file_inventory_sha256=hashlib.sha256(raw).hexdigest(),base_archive_sha256=base["archive_sha256"],
        scope="Post-hoc diagnostic code, compact per-episode records, complete statistical results and current paper bundle. Restore on top of the immutable third-stage archive for raw inputs; no weights or environments included.",
        original_archives_modified=False,git_policy="Archive and per-episode records ignored; commit compact code/results only.")
    (ROOT/"attention_metrics/artifact_inventory.json").write_text(json.dumps(compact,indent=2)+"\n")
    print(json.dumps(compact,indent=2))


if __name__=="__main__":main()
