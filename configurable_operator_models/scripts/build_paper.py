"""Compile an isolated anonymous source package on RunPod and retain provenance."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile

from operator_models.common import evidence_root,file_hash,now,require_runpod,write_json
from operator_models.protocol import project_root

require_runpod()
root=project_root()
evidence=evidence_root()
with tempfile.TemporaryDirectory(prefix="operator-paper-",dir="/workspace") as directory:
    staging=Path(directory)
    paper=staging/"paper"
    paper.mkdir()
    for path in (root/"paper").glob("*.tex"):
        shutil.copyfile(path,paper/path.name)
    shutil.copyfile(root/"references.bib",paper/"references.bib")
    for name in ("llncs.cls","splncs04.bst"):
        shutil.copyfile(root/"paper/template"/name,paper/name)
    (staging/"figures").mkdir()
    for number in range(1,5):
        shutil.copyfile(root/"figures"/f"figure{number}.pdf",staging/"figures"/f"figure{number}.pdf")
    source_files={str(p.relative_to(staging)):file_hash(p) for p in staging.rglob("*") if p.is_file()}
    result=subprocess.run(["latexmk","-pdf","-interaction=nonstopmode","-halt-on-error","main.tex"],cwd=paper,text=True,capture_output=True)
    (evidence/"paper-build.log").write_text(result.stdout+result.stderr)
    if result.returncode:
        raise RuntimeError("Clean manuscript compilation failed; inspect paper-build.log")
    pdf=paper/"main.pdf"
    shutil.copyfile(pdf,root/"paper/review.pdf")
    info=subprocess.run(["pdfinfo",str(pdf)],text=True,capture_output=True)
    pages=next((int(line.split(":")[1]) for line in info.stdout.splitlines() if line.startswith("Pages:")),None)
    warnings=[line for line in (paper/"main.log").read_text(errors="replace").splitlines() if any(x in line for x in ("Overfull","undefined","Warning"))]
    archive=evidence/"anonymous-paper-source.tar.gz"
    with tarfile.open(archive,"w:gz") as bundle:
        for filename in source_files:
            bundle.add(staging/filename,arcname=filename)
    write_json(root/"results/manifests/paper_build.json",dict(timestamp=now(),status="compiled_clean_source_package",
        pages=pages,pdf_sha256=file_hash(root/"paper/review.pdf"),source_files=source_files,warnings=warnings,
        source_archive=str(archive),source_archive_sha256=file_hash(archive),
        author_status="Anonymous manuscript. Author/affiliation metadata remains for the user's nonanonymous submission source."))
    print(json.dumps(dict(pages=pages,warnings=warnings,pdf=str(root/"paper/review.pdf")),indent=2),flush=True)
