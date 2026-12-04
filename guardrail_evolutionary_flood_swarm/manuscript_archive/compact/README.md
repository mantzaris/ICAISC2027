# Completed reduced exploratory manuscript

`compact_study.pdf` is the **reviewed 12-page final paper** for the user-authorized smaller study. It contains four multipanel figures, two native tables, six equations, two algorithms and two conditional propositions. Its SHA-256 is `9ff89e75e136d0d2a31ec09da4824302a457db83b5414c23f2a01f1c6bc4cc35`. All 12 final page images and all four final figures were visually inspected; `visual_review.json` records exact hashes and page-review lineage. `build_receipt.json` and `result_provenance.json` preserve the builder's earlier, truthful pending-review status; the separate completed review supersedes that status without rewriting history.

The complete prospective compact matrix has 36 search attempts, 32 validation episodes and 148 evaluation rows: 145 executed episodes and three unavailable Cumberland rows. It reused existing MAPPO checkpoints with no additional training. The full original confirmatory protocol remains unfulfilled. The paper reports the stronger classical/MAPPO baselines, one-cell archives, unexercised interventions, incomplete gauge coverage, hardware timing limitations and the disclosed clock-only analyzer repair. It does not claim population superiority, simulation equivalence or field readiness.

From the project directory, verify the committed artifacts without inference or training:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/verify_reviewed_build.py
```

Add `--include-local-evidence` to verify the retained ignored page renders and detailed resource census. A portable source bundle includes `paper/paper.tex`, which compiles using ordinary `pdflatex`; its generated result text and figures require no model. The full local audited build can be regenerated into a **new** directory:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/build.py \
  --results data/manifests/compact_study_results_v1.json \
  --resources work/compact_reporting_v1/run2/resource_census.json \
  --figures figures/compact_publication_v3 \
  --out work/compact_paper/NEW-BUILD
```

Requirements: Python, TeX Live with the recorded LNCS 2.25 class and `newtxtext`/`newtxmath`, `pdflatex`, and Poppler. A rebuild may change PDF metadata/hash and must receive its own review; never reuse the final review for different bytes. Original source/experiments and every intermediate build/figure export are retained. The exact four-file source snapshot seen by the final builder is under `work/compact_paper/final-v4/source_at_build/`; subsequent README edits do not alter rendering inputs.

Original raw evidence, selected checkpoints, telemetry and independently verified same-filesystem backups stay local, ignored and checksum-addressed. The light source package omits them and model weights. It supports inspection and paper/figure regeneration from audited aggregates; a raw-data re-audit requires the retained local evidence paths. The preserved failed original analyzer and version-2 repair remain separately inspectable.

ICAISC 2027's official requirements were rechecked December 1, 2026: December 22 submission deadline, approximately 12 pages preferred, double-blind review, anonymized PDF plus non-anonymized source. The published deadline has no specified timezone. This PDF is anonymous; the author list/institutions must be supplied by the user before any submission package is prepared. Nothing has been submitted or pushed.
