"""Snapshot the third stage separately; never replace either earlier archive."""
import json
import os
from pathlib import Path
import tarfile
from study.common import ROOT, digest, now, write_json
from runtime.archive_study import sha256
from .package_checks import completed_repair_evidence


def main():
    evidence=completed_repair_evidence()
    package=json.loads((ROOT/"runtime/paper_package.json").read_text())
    if package["completed_evidence"].get("repair")!=evidence:
        raise ValueError("Paper package does not match the completed third stage")
    for name,item in package["files"].items():
        if sha256(ROOT/"artifacts/submission"/name)!=item["sha256"]:
            raise ValueError("Packaged manuscript changed: "+name)
    rebuilt=json.loads((ROOT/"repair/results/source_bundle_validation.json").read_text())
    if not rebuilt["pass"]:raise ValueError("Source ZIP rebuild failed")
    for field,name in (("source_zip_sha256","ICAISC2027_named_source.zip"),
                       ("named_reference_sha256","ICAISC2027_named.pdf"),
                       ("supplement_reference_sha256","supplement_anonymous.pdf")):
        if rebuilt[field]!=package["files"][name]["sha256"]:
            raise ValueError("Source rebuild refers to an older paper package")
    for directory in Path("/proc").iterdir():
        if not directory.name.isdigit() or int(directory.name)==os.getpid():continue
        try:args=(directory/"cmdline").read_bytes().decode().split("\0")
        except (OSError,UnicodeError):continue
        for i,arg in enumerate(args[:-1]):
            if arg=="-m" and args[i+1].startswith("repair."):
                raise ValueError("Third-stage process still running: "+directory.name+" "+args[i+1])
    output=ROOT/"artifacts/repair_exact_reproduction.tar.gz"
    if output.exists():raise ValueError("Refusing to overwrite the third-stage archive")
    protocol=json.loads((ROOT/"repair/protocol.json").read_text())
    paths=[ROOT/"data/raw/repair"/r["path"] for r in protocol["raw_sources"]]
    paths+=list((ROOT/"data/processed").glob("repair_*.pt"))
    paths += [p for p in (ROOT/"runs/repair").rglob("*") if p.is_file()]
    # Editor records preserve public views, raw outputs, prompt/schema hashes and seeds.
    for prefix in ("study","tests","analysis","runtime","docs","interface","paper","supplement","figures","results","followup","repair"):
        paths += [p for p in (ROOT/prefix).rglob("*") if p.is_file()
            and "__pycache__" not in p.parts
            and p.suffix not in (".pyc",".png",".aux",".log",".out",".blg",".bbl",".toc",".zip")
            and p.name!="DescriptionTexts.txt"
            and str(p.relative_to(ROOT)) not in (
                "repair/artifact_inventory.json","repair/results/archive_verification_remote.json",
                "repair/results/archive_verification_local.json")]
    paths += [p for p in ROOT.iterdir() if p.is_file() and
        (p.suffix in (".json",".md",".bib",".txt") or p.name==".gitignore")]
    paths += [p for p in (ROOT/".runtime").glob("repair*") if p.is_file()
        and (p.suffix==".log" or p.name=="repair_gpu.jsonl")
        and p.name!="repair_archive.log"]
    paths += list((ROOT/"artifacts/submission").glob("*"))
    paths=sorted({p for p in paths if p.is_file()})
    inventory=[dict(path=str(p.relative_to(ROOT)),bytes=p.stat().st_size,sha256=sha256(p)) for p in paths]
    detailed=ROOT/"artifacts/repair_exact_reproduction_files.json"
    write_json(detailed,dict(created_utc=now(),protocol_sha256=digest(protocol),files=inventory))
    temporary=output.with_name("repair_exact_reproduction.partial.tar.gz")
    with tarfile.open(temporary,"w:gz",compresslevel=6, dereference=True) as archive:
        for path in paths:
            archive.add(path,arcname="human_guided_collection/"+str(path.relative_to(ROOT)),recursive=False)
        archive.add(detailed,arcname="human_guided_collection/artifact_files.json",recursive=False)
    temporary.replace(output)
    earlier={key:json.loads((ROOT/name).read_text())["archive_sha256"] for key,name in (
        ("original","runtime/artifact_inventory.json"),("ipv","followup/artifact_inventory.json"))}
    manifest=dict(created_utc=now(),protocol_sha256=digest(protocol),archive_path=str(output),
        archive_bytes=output.stat().st_size,archive_sha256=sha256(output),member_count=len(paths)+1,
        uncompressed_source_bytes=sum(p["bytes"] for p in inventory),file_inventory_sha256=sha256(detailed),
        earlier_archive_sha256=earlier,
        scope="Self-contained third-stage numerical replay, editor records, raw USGS files, source and manuscript snapshot. Full earlier trajectories remain in their two unchanged archives.",
        excluded=["model weights","Python environment","credentials","redundant cross-study output cache","earlier rollout archives"],
        git_policy="Bulk archive and per-file inventory ignored; compact manifest tracked.")
    write_json(ROOT/"repair/artifact_inventory.json",manifest)
    print(json.dumps(manifest,indent=2))


if __name__=="__main__":main()
