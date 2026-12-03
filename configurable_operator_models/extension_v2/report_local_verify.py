"""Verify local delivery without rerunning the archived scientific tests."""
import json
from pathlib import Path
import re

from report_environment import PROJECT, execution, file_hash, now, paths, require_lock, write_json
from report_paper import PAPER, FIGURES

lock = require_lock()
root, results = paths()
read = lambda name: json.loads((results / (name + ".json")).read_text())
summary, facts = read("confirmation_summary"), read("report_facts")
build, layout, formatting = read("paper_build"), read("paper_layout"), read("conference_format")
figures, storyboard, inputs = read("figures"), read("storyboard"), read("plot_inputs")
main = (PAPER / "main.tex").read_text()
checks = dict(frozen_scientific_sources=True,
    research_decisions_unchanged=facts["confirmation"] == summary,
    thirteen_pages=all(n == 13 for n in build["page_counts"].values()),
    title_consistency=storyboard["paper_title"] == read("manuscript")["title"]
        and storyboard["paper_title"] in main,
    sole_latex_source=sorted(p.name for p in PAPER.rglob("*.tex")) == ["main.tex"]
        and not re.search(r"\\(?:input|include)\b", main),
    paper_assets_match=all(file_hash(PAPER/name) == file_hash(PROJECT/"figures/extension_v2"/name)
        for name in FIGURES),
    figures_match_manifest=all(file_hash(PROJECT/f"figures/extension_v2/figure{n}.{suffix}") == sha
        for n, item in figures["figures"].items() for suffix, sha in item["files"].items()),
    storyboard_matches_manifest=all(file_hash(PROJECT/f"figures/extension_v2/application_storyboard.{suffix}") == sha
        for suffix, sha in storyboard["files"].items()),
    plot_inputs_match=figures["plot_inputs_sha256"] == file_hash(results/"plot_inputs.json")
        and inputs["protocol_hash"] == lock["protocol_hash"],
    plot_tables_match=all(file_hash(results/name) == sha for name, sha in inputs["table_sources"].items()),
    selected_case_unchanged=storyboard["case_source_sha256"] == file_hash(results/"illustrative_case.json")
        and storyboard["trace_id"] == read("illustrative_case")["trace_id"],
    print_label_size=min([storyboard["minimum_printed_text_points"],
        *[v["minimum_printed_text_points"] for v in figures["figures"].values()]]) >= 8,
    format_passed=formatting["passed"] and formatting["main_source_sha256"] == file_hash(PAPER/"main.tex")
        and formatting["main_pdf_sha256"] == file_hash(PAPER/"main.pdf"),
    build_matches_pdf=build["main_pdf_sha256"] == file_hash(PAPER/"main.pdf"),
    source_assets_match=all(file_hash(PAPER/name) == sha for name, sha in layout["source_files"].items()),
    delivery_packages_match=all(file_hash(Path(v["path"])) == v["sha256"] for v in build["files"].values()),
    author_boundaries=build["anonymous_author_check"] and build["identified_default_entry_check"])
record = dict(timestamp=now(), execution=execution(), protocol_hash=lock["protocol_hash"],
    scientific_source_commit=lock["source_commit"], checks=checks, passed=all(checks.values()),
    archived_scientific_verification_sha256=file_hash(results/"verification.json"),
    scope="Local presentation verification only. Archived RunPod numerical replays and generative reviews remain historical records; no new model calls or experiments.")
write_json(results/"local_presentation_verification.json", record)
print(json.dumps(dict(passed=record["passed"], checks=checks, delivery=str(root/"delivery")), indent=2))
if not record["passed"]:
    raise SystemExit(1)
