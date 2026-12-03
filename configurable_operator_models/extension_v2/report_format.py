"""Check the current paper against the retained official ICAISC/LNCS sources."""
import hashlib
import json
from pathlib import Path
import re
import subprocess
import zipfile

from report_environment import execution, file_hash, now, paths, require_lock, write_json
from report_paper import PAPER, FIGURES


lock = require_lock()
root, results = paths()
sources = root / "sources/conference_format"
provenance = json.loads((sources / "source_manifest.json").read_text())
build = json.loads((results / "paper_build.json").read_text())
main = (PAPER / "main.tex").read_text()
class_text = (PAPER / "llncs.cls").read_text()
checks = {}
checks["retained_official_source_hashes"] = all(
    file_hash(sources / Path(r["path"]).name) == r["sha256"] for r in provenance["records"])
with zipfile.ZipFile(sources / "springer-latex-template.zip") as template:
    template_hashes = {n: hashlib.sha256(template.read(n)).hexdigest() for n in ("llncs.cls", "splncs04.bst")}
checks["unmodified_official_class_and_bibliography_style"] = all(
    file_hash(PAPER / name) == expected for name, expected in template_hashes.items())
checks["official_class_options"] = r"\documentclass[runningheads]{llncs}" in main
checks["official_times_text_and_math"] = all(s in main for s in (
    r"\usepackage[T1]{fontenc}", r"\usepackage{newtxtext}", r"\usepackage[varvw]{newtxmath}"))
checks["standard_printing_area"] = all(s in class_text for s in (
    r"\setlength{\textwidth}{12.2cm}", r"\setlength{\textheight}{19.3cm}")) and not re.search(
    r"\\(?:setlength|addtolength)\{\\(?:textwidth|textheight|oddsidemargin|evensidemargin|topmargin)\}|\\usepackage(?:\[[^\]]*\])?\{geometry\}", main)
abstract = main.split(r"\begin{abstract}", 1)[1].split(r"\keywords", 1)[0]
abstract_words = len(abstract.split())
checks["abstract_150_to_250_words"] = 150 <= abstract_words <= 250
figures = re.findall(r"\\begin\{figure\}.*?\\end\{figure\}", main, re.S)
tables = re.findall(r"\\begin\{table\}.*?\\end\{table\}", main, re.S)
checks["all_figures_have_production_alt_text"] = len(figures) == len(FIGURES) and all(
    len(re.findall(r"\\Description\{", block)) == 1 for block in figures)
checks["figure_captions_below"] = all(block.index(r"\includegraphics") < block.index(r"\caption") for block in figures)
checks["table_captions_above"] = all(block.index(r"\caption") < block.index(r"\begin{tabular}") for block in tables)
checks["supplied_author_order_and_correspondence"] = (
    main.index("Alexander V. Mantzaris") < main.index("Haley Stinebrickner") < main.index("James H. Korris")
    and r"\thanks{Corresponding author: \email{alexander.mantzaris@ucf.edu}.}" in main)
checks["confirmed_disclosure"] = r"\begin{credits}" in main and "The authors declare no competing interests." in main
checks["anonymous_pdf_and_identified_source"] = build["anonymous_author_check"] and build["identified_default_entry_check"]
font_report = (root / "delivery/repository_fonts.txt").read_text()
checks["times_fonts_embedded_in_pdf"] = "TeXGyreTermes" in font_report and "Type 3" not in font_report and all(
    row.split()[-5] == "yes" for row in font_report.splitlines()[2:] if row.strip())
checks["no_overfull_boxes_or_unresolved_references"] = not any(
    "Overfull" in warning or "undefined" in warning for rows in build["warnings_by_mode"].values() for warning in rows)
versions = {}
for package in ("newtxtext.sty", "newtxmath.sty"):
    location = subprocess.check_output(["kpsewhich", package], text=True).strip()
    content = Path(location).read_text()
    versions[package] = dict(path=location, sha256=file_hash(Path(location)),
        version=re.search(r"\\def\\fileversion\{([^}]+)\}", content).group(1))
record = dict(timestamp=now(), execution=execution(), protocol_hash=lock["protocol_hash"], checks=checks, passed=all(checks.values()),
    main_source_sha256=file_hash(PAPER / "main.tex"), main_pdf_sha256=file_hash(PAPER / "main.pdf"),
    official_conference_url="https://icaisc.eu/#submission", template_hashes=template_hashes,
    class_version="2.25 (2026-09-03)", printing_area_cm=[12.2, 19.3], abstract_word_count=abstract_words,
    page_counts=build["page_counts"], page_guidance=dict(preferred_around=12, published_hard_maximum=None),
    corresponding_author="Alexander V. Mantzaris", author_confirmation_date="2026-12-02",
    competing_interests="The authors declare no competing interests.", font_packages=versions,
    sources=provenance, alt_text_scope="Publisher production descriptions emitted by the official class; this does not certify tagged-PDF accessibility.",
    scope="Local presentation checks; scientific sources, comparisons and results are unchanged. Figures are rendered locally from retained results.")
write_json(results / "conference_format.json", record)
print(json.dumps(dict(passed=record["passed"], checks=checks, pages=build["page_counts"], abstract_words=abstract_words), indent=2))
if not record["passed"]:
    raise SystemExit(1)
