# Manuscript draft

**December 1 update:** the source now specifies local RTX 5000 Ada 32 GB execution. The retained PDF and historical visual-review hashes predate this edit. Rebuild and inspect the pages before using that PDF; the old audit is not a review of the changed source.

This is a compiling 12-page LNCS research draft, not a completed paper or submission package. It has one conceptual multi-panel figure, native equations and algorithms, two conditional propositions, a planned-methods table, and an evidence-status table. Three measured figure bundles and practical service/cost entries remain unavailable because pilot/freeze/confirmatory/fidelity work is unfinished.

Run from `/home/meow/Documents/repos/ICAISC2027`:

```bash
python3 guardrail_evolutionary_flood_swarm/analysis/plot_method.py
bash guardrail_evolutionary_flood_swarm/manuscript/build.sh
```

Requirements: Python standard library, Inkscape for diagram PDF/PNG export, TeX Live with LNCS dependencies and `pdflatex`, and Poppler `pdfinfo`. The included class is copied verbatim from the pre-existing sibling template, not edited. Build intermediates and page renders stay in ignored `work/paper/`.

`analysis/write_paper_evidence.py` reads the bounded verification manifest, checks its source hashes, and generates `theory_results.tex` plus `evidence_provenance.json`. It fails if source evidence becomes stale or violates the expected interpretation. Regenerate `data/manifests/theory_checks.json` before rebuilding after ledger/temporal changes. The reported 16,104 states and twelve tiny graph comparisons concern the finite centralized abstraction only; they are not service results or proof of a distributed deployment.

The current PDF was rendered page by page and inspected at 90 dpi; fonts are embedded, no undefined references or overfull boxes were found. The figure uses vector PDF/SVG and labels around 8 points at manuscript width. The final paper needs a fresh full-page visual review after results are inserted.

The source uses anonymous author placeholders. Do not submit this draft. Official instructions and the closest-work review are recorded in `docs/related_work_audit.md`; QED and SMBO are important predecessors omitted from the original planning bibliography.
