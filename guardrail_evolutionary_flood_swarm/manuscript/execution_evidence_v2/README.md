# Execution-aware evidence: publication revision

This is the current 12-page self-contained anonymous paper. It preserves all
completed study results and the original execution_evidence_v1 publication.
No new training, model calls, trial selection or hypothesis changes were made.

The algorithm now distinguishes certificate selection from reference encoding
and distinguishes runtime validation from retrospective support auditing.
The four multipanel figures show the actual episode and method path, paired
service results, separate model/radio costs, and strong conventional controls.
Table 2 and Section 4 explicitly connect measured improvements to practical value:

- Compact-interface pruning: +16.6 percentage points, with exact local support
  preservation; the stronger predeclared five-point H1 remains unconfirmed.
- Literal-interface pruning: +32.5 points, a secondary comparison.
- Compact references: 46.7% mean paired output-token saving, and response time
  3.57 to 2.01 seconds (43.6% reduction in the ratio of means).
- Same-forwarder payload: 872.41 to 689.97 bytes (20.9% ratio-of-means reduction),
  isolating record size from zero-upload model failures. Both use two fragments.
- Fifteen paired direct uploads show the deadline mechanism; they are episode
  pairs, not additional independent worlds or an unbiased conditional rate.

The failed H1 margin gates formal H2. The inherited mobility-instruction mismatch
and strong conventional forwarding remain explicit. These are measured and
qualified engineering benefits, not established robust generative superiority.
Correcting capabilities and testing on fresh worlds would be a new study.

Verify from the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 \
.venv/bin/python manuscript/execution_evidence_v2/verify.py \
 --report work/execution_evidence_publication_v2/report2/report.json \
 --priority work/execution_evidence_v1/priority0/analysis/results.json \
 --review manuscript/execution_evidence_v2/visual_review.json
```

Compile the tracked manuscript from this directory (twice):

```sh
TEXINPUTS=../template: SOURCE_DATE_EPOCH=1796328000 FORCE_SOURCE_DATE=1 pdflatex -interaction=nonstopmode -halt-on-error paper.tex
```

The final rendered build is work/execution_evidence_publication_v2/paper2.
The standalone source archive and byte-identical rebuild are in portable1 under
that same work root. package.py can reproduce this check into a new output path.
All twelve final page rasters were reviewed. No supplementary file is required
to read the paper; the user-facing deliverable is one PDF. Author details are
still needed for non-anonymous submission sources. No submission or push occurred.
