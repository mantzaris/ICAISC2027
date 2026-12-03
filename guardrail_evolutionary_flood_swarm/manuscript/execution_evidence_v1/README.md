# Execution-aware evidence study: completed exploratory extension

The 12-page anonymous paper is self-contained: four measured multipanel figures,
two tables, one algorithm, equations, full principal results and limitations.
The prior evidence_resilience_v1 paper remains unchanged.

The primary five-point superiority criterion was NOT met. The compact-interface
estimate is +16.63 points, 95% world-bootstrap interval [0.57, 32.32], one-sided
lower bound 3.24. H2 is not reached under the frozen hierarchy. A post-readout
fidelity audit found an inherited generic 0.5 m/s travel statement conflicting
with static physics and no speed field in the private view. All failed outcomes
are retained. This is a completed, qualified exploration, not a demonstrated
robust solution or a submission-ready superiority claim. A capability-correct
prospective replication would be a NEW study; do not retune the closed worlds.

From the project root, verify the closed results and paper bindings:

```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 \
.venv/bin/python manuscript/execution_evidence_v1/verify.py \
 --report work/execution_evidence_v1/report2/report.json \
 --priority work/execution_evidence_v1/priority0/analysis/results.json \
 --review manuscript/execution_evidence_v1/visual_review.json
```

From this manuscript directory, compile tracked sources with:

```sh
TEXINPUTS=../template: SOURCE_DATE_EPOCH=1796328000 FORCE_SOURCE_DATE=1 pdflatex -interaction=nonstopmode -halt-on-error paper.tex
TEXINPUTS=../template: SOURCE_DATE_EPOCH=1796328000 FORCE_SOURCE_DATE=1 pdflatex -interaction=nonstopmode -halt-on-error paper.tex
```

Use TeX Live with the packages named in main.tex. A portable archive with the
same final source and figures is retained under work/execution_evidence_v1/portable0.
Model weights, environment, raw runs and backups remain ignored by Git.
The owned local model server is stopped. No training, remote inference, push or
conference submission occurred. Author details still need to be supplied for any
non-anonymous submission sources. Official requirements were checked December 3,
2026: https://icaisc.eu/ (deadline December 22; approximately 12 pages preferred).
