"""Build the self-contained paper directory and flat submission packages on RunPod."""
import argparse
import json
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import zipfile

from operator_models.common import digest, file_hash, now, require_runpod, write_json
from study import paths, require_lock
from report_paper import PAPER, FIGURES


parser = argparse.ArgumentParser()
parser.add_argument("--compare-previous", type=Path,
    help="For a layout-only migration, require identical normalized PDF text to this saved text file.")
args = parser.parse_args()
require_runpod()
lock = require_lock()
root, results = paths()
delivery = root / "delivery"
delivery.mkdir(exist_ok=True)
source_files = ["main.tex", "references.bib", "llncs.cls", "splncs04.bst", "llncs-readme.txt", *FIGURES]
main = (PAPER / "main.tex").read_text()
authors = ("Alexander V. Mantzaris", "Haley Stinebrickner", "James H. Korris")
identifiers = ("alexander.mantzaris@ucf.edu", "haley.stinebrickner@ucf.edu",
    "james.korris@cretecinc.com", "0000-0002-0026-5725")
anonymous_authors = ("\\author{Anonymous Authors}\\authorrunning{Anonymous Authors}\n"
    "\\institute{Anonymous institution}")
author_block = re.compile(r"% BEGIN AUTHOR MODE\n.*?% END AUTHOR MODE", re.S)
if len(author_block.findall(main)) != 1:
    raise RuntimeError("main.tex must contain one inline author-mode block")
if sorted(p.name for p in PAPER.rglob("*.tex")) != ["main.tex"]:
    raise RuntimeError("paper/main.tex must be the sole LaTeX text source")
if sorted(p.name for p in PAPER.rglob("*.bib")) != ["references.bib"]:
    raise RuntimeError("The paper must have one local references.bib")
if re.search(r"\\(?:input|include)\b", main):
    raise RuntimeError("The manuscript still imports external LaTeX text")
graphics = re.findall(r"\\includegraphics(?:\[[^\]]*\])?\{([^}]+)\}", main)
if sorted(graphics) != sorted(FIGURES):
    raise RuntimeError(f"The manuscript must use the five local figures: {graphics}")
if r"\bibliography{references}" not in main:
    raise RuntimeError("The manuscript does not use its local bibliography")
if any(not (PAPER/name).is_file() or (PAPER/name).is_symlink() for name in source_files):
    raise RuntimeError("A self-contained source asset is missing or is a symlink")


def compile_paper(work, label):
    call = subprocess.run(["latexmk", "-pdf", "-interaction=nonstopmode", "-halt-on-error", "main.tex"],
        cwd=work, text=True, capture_output=True)
    (delivery/f"{label}_build.log").write_text(call.stdout+call.stderr)
    if call.returncode:
        raise RuntimeError(f"{label} clean compilation failed; the build log is retained")
    text = subprocess.run(["pdftotext", str(work/"main.pdf"), "-"], capture_output=True, text=True, check=True).stdout
    info = subprocess.run(["pdfinfo", str(work/"main.pdf")], capture_output=True, text=True, check=True).stdout
    pages = int(next(line.split(":")[1] for line in info.splitlines() if line.startswith("Pages:")))
    fonts = subprocess.run(["pdffonts", str(work/"main.pdf")], capture_output=True, text=True, check=True).stdout
    log = (work/"main.log").read_text(errors="replace")
    warnings = [line for line in log.splitlines() if any(k in line for k in ("Overfull", "undefined", "Warning"))]
    if "Type 3" in fonts or any("undefined" in w for w in warnings):
        raise RuntimeError(f"{label} contains bitmap fonts or unresolved references")
    (delivery/f"{label}_text.txt").write_text(text)
    (delivery/f"{label}_fonts.txt").write_text(fonts)
    descriptions = (work/"DescriptionTexts.txt").read_text()
    if len(descriptions.splitlines()) != len(FIGURES):
        raise RuntimeError(f"{label} is missing figure descriptions")
    (delivery/f"{label}_figure_descriptions.txt").write_text(descriptions)
    return text, pages, warnings


versions = {}
texts = {}
all_warnings = {}
page_counts = {}
same_text = None
with tempfile.TemporaryDirectory(prefix="operator-self-contained-", dir="/workspace") as temporary:
    for mode in ("repository", "anonymous", "identified"):
        work = Path(temporary)/mode
        work.mkdir()
        for name in source_files: shutil.copyfile(PAPER/name, work/name)
        if mode == "anonymous":
            anonymous_main = author_block.sub(lambda _: anonymous_authors, main)
            if any(value in anonymous_main for value in (*authors, *identifiers)):
                raise RuntimeError("Identifying metadata remains in the anonymous source")
            (work/"main.tex").write_text(anonymous_main)
        elif mode == "identified":
            (work/"main.tex").write_text("\\def\\identifiedsubmission{1}\n"+main)
        text, pages, warnings = compile_paper(work, mode)
        texts[mode] = " ".join(text.split())
        all_warnings[mode] = warnings
        page_counts[mode] = pages
        if mode in ("repository", "anonymous"):
            if any(value in text for value in identifiers) or "Anonymous Authors" not in text:
                raise RuntimeError(f"{mode} PDF violates the anonymous author boundary")
        elif any(name not in texts[mode] for name in authors):
            raise RuntimeError("The identified default entry omits a supplied author")
        if mode == "repository":
            if args.compare_previous:
                same_text = texts[mode] == " ".join(args.compare_previous.read_text().split())
                if not same_text:
                    raise RuntimeError("PDF text changed during a layout-only migration; inspect the retained text")
            shutil.copyfile(work/"main.pdf", PAPER/"main.pdf")
            continue
        if mode == "anonymous" and texts[mode] != texts["repository"]:
            raise RuntimeError("Removing inactive author metadata changed the rendered review text")
        shutil.copyfile(work/"main.pdf", delivery/f"capability-{mode}.pdf")
        package = delivery/f"capability-{mode}-source.zip"
        package_files = [*source_files, "DescriptionTexts.txt"]
        with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
            for name in package_files: bundle.write(work/name, arcname=name)
        versions[mode] = dict(source_files={name:file_hash(work/name) for name in package_files},
            package=str(package), package_sha256=file_hash(package), pages=pages,
            sole_tex_source="main.tex", bibliography="references.bib", flat=True)

files = {p.name:dict(path=str(p), bytes=p.stat().st_size, sha256=file_hash(p))
    for p in delivery.iterdir() if p.suffix in (".pdf", ".zip")}
layout = dict(timestamp=now(), protocol_hash=lock["protocol_hash"], directory=str(PAPER),
    sole_tex_source="main.tex", bibliography="references.bib", compiled_pdf="main.pdf",
    graphic_dependencies=graphics, external_tex_inputs=[], flat_source_packages=True,
    source_files={name:file_hash(PAPER/name) for name in source_files},
    clean_copy_build=True, normalized_pdf_text_sha256=digest(texts["repository"]),
    previous_text_path=str(args.compare_previous) if args.compare_previous else None,
    previous_normalized_pdf_text_sha256=digest(" ".join(args.compare_previous.read_text().split())) if args.compare_previous else None,
    text_matches_previous=same_text)
write_json(results/"paper_layout.json", layout)
write_json(results/"paper_build.json", dict(timestamp=now(), protocol_hash=lock["protocol_hash"],
    pages=page_counts["repository"], page_counts=page_counts, figure_count=5, empirical_figure_count=4,
    application_storyboard=True, clean_source_build=True, anonymous_author_check=True,
    identified_default_entry_check=True, type3_fonts=False, warnings=all_warnings["repository"],
    warnings_by_mode=all_warnings, files=files, versions=versions,
    main_pdf_path=str(PAPER/"main.pdf"), main_pdf_sha256=file_hash(PAPER/"main.pdf"),
    sole_tex_source="paper/main.tex", flat_source_packages=True))
print(json.dumps(dict(pages=page_counts, warnings=all_warnings, text_matches_previous=same_text,
    main_pdf=str(PAPER/"main.pdf"), packages=list(files)), indent=2), flush=True)
