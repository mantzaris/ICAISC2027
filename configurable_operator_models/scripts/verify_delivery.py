"""Check delivered hashes, PDF anonymity, fonts, and audit coverage on RunPod.

This packaging check does not change scientific results or judge decisions.
"""
from collections import Counter
import json
from pathlib import Path
import re
import subprocess
import tarfile

import yaml

from operator_models.common import digest, evidence_root, file_hash, now, require_runpod, write_json
from operator_models.protocol import project_root, require_test

require_runpod()
root = project_root()
evidence = evidence_root()
freeze = require_test(yaml.safe_load((root / "configs/protocol.yaml").read_text()))
manifests = root / "results/manifests"
analysis = json.loads((manifests / "analysis.json").read_text())
assert analysis["summary_sha256"] == file_hash(root / "results/summary.json")
for entry in analysis["tables"].values():
    assert file_hash(root / entry["file"]) == entry["sha256"], entry["file"]
figures = json.loads((manifests / "figures.json").read_text())
for figure in figures["figures"]:
    for entry in figure["outputs"]:
        assert file_hash(root / entry["file"]) == entry["sha256"], entry["file"]
build = json.loads((manifests / "paper_build.json").read_text())
assert build["pdf_sha256"] == file_hash(root / "paper/review.pdf")
assert build["identified_pdf_sha256"] == file_hash(evidence / "identified_manuscript.pdf")
assert build["pdf_sha256"] == file_hash(evidence / "review_manuscript.pdf")
for key, hash_key in (("source_archive", "source_archive_sha256"),
                      ("identified_source_archive", "identified_source_sha256")):
    assert file_hash(build[key]) == build[hash_key]
with tarfile.open(build["source_archive"]) as bundle:
    names = bundle.getnames()
    assert not any(Path(name).name in ("authors.tex", "identified.tex") for name in names)
with tarfile.open(build["identified_source_archive"]) as bundle:
    assert {"paper/authors.tex", "paper/identified.tex"}.issubset(bundle.getnames())
    assert bundle.extractfile("paper/main.tex").read().startswith(b"\\def\\identifiedsubmission{1}")
for label in ("anonymous", "identified"):
    assert file_hash(build[f"{label}_source_zip"]) == build[f"{label}_source_zip_sha256"]

pdf_checks = {}
author_names = ("Alexander V. Mantzaris", "Haley Stinebrickner", "James H. Korris")
for mode, path in (("anonymous", root / "paper/review.pdf"),
                   ("identified", evidence / "identified_manuscript.pdf")):
    text = subprocess.run(["pdftotext", "-layout", str(path), "-"],
                          check=True, capture_output=True, text=True).stdout
    normalized = re.sub(r"\s+", " ", text).replace("\u2212", "-")
    if mode == "anonymous":
        forbidden = (*author_names, "@ucf.edu", "@cretecinc.com", "/workspace/", "/home/resort/")
        assert not any(value in normalized for value in forbidden), "Identifying review text"
        metadata = subprocess.run(["pdfinfo", str(path)], check=True, capture_output=True, text=True).stdout
        assert not any(value in metadata for value in forbidden), "Identifying review metadata"
        assert "Anonymous Authors" in normalized
    else:
        assert all(name in normalized for name in author_names), "Missing identified author"
        assert "0000-0002-0026-5725" in normalized, "Missing supplied ORCID"
    font_output = subprocess.run(["pdffonts", str(path)], check=True,
                                 capture_output=True, text=True).stdout
    font_rows = font_output.splitlines()[2:]
    assert font_rows and all(row.split()[-5] == "yes" for row in font_rows), "Unembedded PDF font"
    assert not any("Type 3" in row for row in font_rows), "Bitmap PDF font"
    pdf_checks[mode] = dict(sha256=file_hash(path), fonts=len(font_rows),
                           all_fonts_embedded=True, author_boundary_verified=True)
    (evidence / f"{mode}-pdf-text.txt").write_text(text)
    (evidence / f"{mode}-pdf-fonts.txt").write_text(font_output)

claims = json.loads((root / "results/claim_ledger.json").read_text())
expected = {claim["id"] for claim in claims["claims"]}
claim_hashes = {claim["id"]: digest(claim) for claim in claims["claims"]}
audits = {}
for role in ("auditor_1", "auditor_2"):
    report = json.loads((manifests / f"presentation_{role}.json").read_text())
    assert {claim["id"] for claim in report["claims"]} == expected
    assert all(claim["claim_hash"] == claim_hashes[claim["id"]] for claim in report["claims"]), "Stale claim audit"
    audits[role] = dict(claim_verdicts=dict(Counter(c["result"]["verdict"] for c in report["claims"])),
                        invalid_claim_responses=sum(not c["valid"] for c in report["claims"]))
    if role == "auditor_1":
        assert {figure["figure"] for figure in report["figures"]} == {1, 2, 3, 4}
        for figure in report["figures"]:
            assert figure["sha256"] == file_hash(root / "figures" / f"figure{figure['figure']}.png")
        audits[role]["figure_verdicts"] = dict(Counter(f["result"]["verdict"] for f in report["figures"]))

report = dict(timestamp=now(), status="delivery_integrity_passed", protocol_hash=freeze["protocol_hash"],
              source_commit=freeze["source_commit"], tables=len(analysis["tables"]), figures=4,
              pages=build["pages"], pdf_checks=pdf_checks, automated_reviews=audits,
              latex_warnings=build["warnings"],
              interpretation="Integrity and anonymity checks do not override failed scientific targets or generative-auditor disagreement.")
report["latex_packages"] = subprocess.run(["dpkg-query", "-W", "texlive-latex-base", "texlive-latex-extra",
    "texlive-fonts-recommended", "latexmk", "cm-super", "poppler-utils"],
    check=True, capture_output=True, text=True).stdout
write_json(manifests / "delivery.json", report)
print(json.dumps(report, indent=2), flush=True)
