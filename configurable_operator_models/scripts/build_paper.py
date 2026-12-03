"""Compile an isolated anonymous source package on RunPod and retain provenance."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import tarfile
import tempfile
import zipfile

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
    shutil.copyfile(pdf,evidence/"review_manuscript.pdf")
    info=subprocess.run(["pdfinfo",str(pdf)],text=True,capture_output=True)
    pages=next((int(line.split(":")[1]) for line in info.stdout.splitlines() if line.startswith("Pages:")),None)
    warnings=[line for line in (paper/"main.log").read_text(errors="replace").splitlines() if any(x in line for x in ("Overfull","undefined","Warning"))]
    identified=subprocess.run(["latexmk","-pdf","-interaction=nonstopmode","-halt-on-error","identified.tex"],cwd=paper,text=True,capture_output=True)
    (evidence/"identified-paper-build.log").write_text(identified.stdout+identified.stderr)
    if identified.returncode:
        raise RuntimeError("Identified manuscript compilation failed; inspect identified-paper-build.log")
    shutil.copyfile(paper/"identified.pdf",evidence/"identified_manuscript.pdf")
    archive=evidence/"anonymous-paper-source.tar.gz"
    with tarfile.open(archive,"w:gz") as bundle:
        for filename in source_files:
            if Path(filename).name not in ("authors.tex","identified.tex"):
                bundle.add(staging/filename,arcname=filename)
    anonymous_zip=evidence/"anonymous-paper-source.zip"
    with zipfile.ZipFile(anonymous_zip,"w",compression=zipfile.ZIP_DEFLATED) as bundle:
        for filename in source_files:
            if Path(filename).name not in ("authors.tex","identified.tex"):
                bundle.write(staging/filename,arcname=filename)
    # The identified submission sources compile with authors from main.tex too.
    # The repository's review entry point remains unchanged and anonymous.
    main=paper/"main.tex"
    main.write_text("\\def\\identifiedsubmission{1}\n"+main.read_text())
    default_identified=subprocess.run(["latexmk","-pdf","-interaction=nonstopmode","-halt-on-error","main.tex"],cwd=paper,text=True,capture_output=True)
    (evidence/"identified-default-build.log").write_text(default_identified.stdout+default_identified.stderr)
    if default_identified.returncode:
        raise RuntimeError("Identified default source entry point did not compile")
    shutil.copyfile(paper/"main.pdf",evidence/"identified_manuscript.pdf")
    identified_source_files={filename:file_hash(staging/filename) for filename in source_files}
    identified_archive=evidence/"identified-paper-source.tar.gz"
    with tarfile.open(identified_archive,"w:gz") as bundle:
        for filename in source_files:
            bundle.add(staging/filename,arcname=filename)
    identified_zip=evidence/"identified-paper-source.zip"
    with zipfile.ZipFile(identified_zip,"w",compression=zipfile.ZIP_DEFLATED) as bundle:
        for filename in source_files:
            bundle.write(staging/filename,arcname=filename)
    manuscript_manifest=root/"results/manifests/manuscript.json"
    if manuscript_manifest.exists():
        metadata=json.loads(manuscript_manifest.read_text())
        metadata["author_status"]="User-supplied authors, affiliations, emails and provided ORCID are in paper/authors.tex; review PDF remains anonymous."
        metadata["files"]={str(p.relative_to(root)):file_hash(p) for p in (root/"paper").glob("*.tex")}
        write_json(manuscript_manifest,metadata)
    write_json(root/"results/manifests/paper_build.json",dict(timestamp=now(),status="compiled_clean_source_package",
        pages=pages,pdf_sha256=file_hash(root/"paper/review.pdf"),source_files=source_files,warnings=warnings,
        source_archive=str(archive),source_archive_sha256=file_hash(archive),
        identified_source_archive=str(identified_archive),identified_source_sha256=file_hash(identified_archive),
        anonymous_source_zip=str(anonymous_zip),anonymous_source_zip_sha256=file_hash(anonymous_zip),
        identified_source_zip=str(identified_zip),identified_source_zip_sha256=file_hash(identified_zip),
        identified_source_files=identified_source_files,
        identified_pdf_sha256=file_hash(evidence/"identified_manuscript.pdf"),
        author_status="User-supplied metadata included in the identified package; main review PDF and anonymous source package exclude it."))
    print(json.dumps(dict(pages=pages,warnings=warnings,pdf=str(root/"paper/review.pdf")),indent=2),flush=True)
