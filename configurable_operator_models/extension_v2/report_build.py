"""Compile clean anonymous/identified capability packages on RunPod."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

from operator_models.common import file_hash, now, require_runpod, write_json
from study import PROJECT, paths, require_lock

require_runpod();lock=require_lock();root,results=paths()
delivery=root/"delivery";delivery.mkdir(exist_ok=True)
paper_source=PROJECT/"paper/capability_extension"


def compile_paper(paper,label):
    call=subprocess.run(["latexmk","-pdf","-interaction=nonstopmode","-halt-on-error","main.tex"],cwd=paper,text=True,capture_output=True)
    (delivery/f"{label}_build.log").write_text(call.stdout+call.stderr)
    if call.returncode:raise RuntimeError(f"{label} compilation failed; inspect retained build log")
    text=subprocess.run(["pdftotext",str(paper/"main.pdf"),"-"],capture_output=True,text=True,check=True).stdout
    return text


with tempfile.TemporaryDirectory(prefix="operator-capability-",dir="/workspace") as temporary:
    stage=Path(temporary);paper=stage/"paper";paper.mkdir()
    for path in paper_source.glob("*.tex"):shutil.copyfile(path,paper/path.name)
    shutil.copyfile(PROJECT/"paper/authors.tex",paper/"authors.tex")
    (paper/"references.bib").write_text((PROJECT/"references.bib").read_text()+"\n"+(PROJECT/"extension_v2/references.bib").read_text())
    for name in ("llncs.cls","splncs04.bst"):shutil.copyfile(PROJECT/"paper/template"/name,paper/name)
    (stage/"figures").mkdir()
    for n in range(1,5):shutil.copyfile(PROJECT/f"figures/extension_v2/figure{n}.pdf",stage/f"figures/figure{n}.pdf")
    shutil.copyfile(PROJECT/"figures/extension_v2/application_storyboard.pdf",stage/"figures/application_storyboard.pdf")
    source_files=[str(p.relative_to(stage)) for p in stage.rglob("*") if p.is_file()]
    anonymous_text=compile_paper(paper,"anonymous")
    for identifier in ("alexander.mantzaris@ucf.edu","haley.stinebrickner@ucf.edu","james.korris@cretecinc.com","0000-0002-0026-5725"):
        if identifier in anonymous_text:raise RuntimeError("Author metadata leaked into review PDF")
    if "Anonymous Authors" not in anonymous_text:raise RuntimeError("Review author boundary missing")
    info=subprocess.run(["pdfinfo",str(paper/"main.pdf")],capture_output=True,text=True,check=True).stdout
    pages=int(next(line.split(":")[1] for line in info.splitlines() if line.startswith("Pages:")))
    fonts=subprocess.run(["pdffonts",str(paper/"main.pdf")],capture_output=True,text=True,check=True).stdout
    if "Type 3" in fonts:raise RuntimeError("Type-3 fonts in final PDF")
    log=(paper/"main.log").read_text(errors="replace")
    warnings=[line for line in log.splitlines() if any(k in line for k in ("Overfull","undefined","Warning"))]
    if any("undefined" in line for line in warnings):raise RuntimeError("Unresolved references in final paper")
    shutil.copyfile(paper/"main.pdf",paper_source/"review.pdf")
    shutil.copyfile(paper/"main.pdf",delivery/"capability-anonymous.pdf")
    (delivery/"anonymous_text.txt").write_text(anonymous_text)
    (delivery/"pdf_fonts.txt").write_text(fonts)
    versions={}
    anonymous_files=[p for p in source_files if not p.endswith("authors.tex")]
    for mode in ("anonymous","identified"):
        selected=anonymous_files if mode=="anonymous" else source_files
        if mode=="identified":
            main=paper/"main.tex";main.write_text("\\def\\identifiedsubmission{1}\n"+main.read_text())
            identified_text=compile_paper(paper,"identified")
            (delivery/"identified_text.txt").write_text(identified_text)
            normalized=" ".join(identified_text.split())
            for name in ("Alexander V. Mantzaris","Haley Stinebrickner","James H. Korris"):
                if name not in normalized:raise RuntimeError(f"Identified default entry point omitted {name}")
            shutil.copyfile(paper/"main.pdf",delivery/"capability-identified.pdf")
            (delivery/"identified_text.txt").write_text(identified_text)
        package=delivery/f"capability-{mode}-source.zip"
        with zipfile.ZipFile(package,"w",compression=zipfile.ZIP_DEFLATED) as bundle:
            for filename in selected:bundle.write(stage/filename,arcname=filename)
        versions[mode]=dict(source_files={p:file_hash(stage/p) for p in selected},package=str(package),package_sha256=file_hash(package))
    files={p.name:dict(path=str(p),bytes=p.stat().st_size,sha256=file_hash(p)) for p in delivery.iterdir() if p.suffix in (".pdf",".zip")}
    write_json(results/"paper_build.json",dict(timestamp=now(),protocol_hash=lock["protocol_hash"],pages=pages,
        figure_count=5,empirical_figure_count=4,application_storyboard=True,
        clean_source_build=True,anonymous_author_check=True,identified_default_entry_check=True,type3_fonts=False,
        warnings=warnings,files=files,versions=versions,review_pdf_sha256=file_hash(paper_source/"review.pdf")))
    print(json.dumps(dict(pages=pages,warnings=warnings,packages=list(files)),indent=2),flush=True)
