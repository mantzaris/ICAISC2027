# Evidence-selection and resilience revision

The held-out evaluation is active. Do not launch another runner or read partial outcomes. Its immutable registration is `data/manifests/evidence_resilience_evaluation_freeze_v1.json`; see the latest `progress.md` checkpoint for the owned process and tool session.

This paper focuses on the corrected, controlled evidence-selection/resilience study. It preserves the prior negative studies and both development pilots, without reopening training or evolutionary search. The final deliverable will be one self-contained PDF with four multipanel figures, two tables, the hypotheses and controls, and a predetermined recorded relay-failure storyboard. The current preview is not a completed result.

After all 2,328 rows close, first save `http://127.0.0.1:8000/metrics` to `work/evidence_resilience_v1/server_final_metrics.prom` and confirm zero running/waiting requests. Then stop only the owned server after request settlement and verify its API and engine processes are gone. Record the observed board window (first pilot sample through shutdown), then wait for the captured independent auditor and create a fresh report:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/record_resilience_server_window.py \
  --bundle work/evidence_resilience_v1/evaluation0 --engine-pid 1560254 \
  --out work/evidence_resilience_v1/server_window.json

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python analysis/reconcile_resilience_server_v1.py \
  --results work/evidence_resilience_v1/evaluation0/measurements/analysis/results.json \
  --metrics work/evidence_resilience_v1/server_final_metrics.prom \
  --out data/manifests/evidence_resilience_server_counters_v1.json

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python analysis/report_evidence_resilience_v1.py \
  --results work/evidence_resilience_v1/evaluation0/measurements/analysis/results.json \
  --server-window work/evidence_resilience_v1/server_window.json \
  --out work/evidence_resilience_v1/report0

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/evidence_resilience_v1/verify.py \
  --report work/evidence_resilience_v1/report0/report.json --local

PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/evidence_resilience_v1/build.py \
  --report work/evidence_resilience_v1/report0 --out work/evidence_resilience_v1/paper0
```

The builder requires a new output directory and retains prior attempts. Review every final rendered page, bind the review to source/data/figure/PDF hashes, verify a portable source rebuild, and archive the closed raw evidence before delivery. The source and final paper must state every failed hypothesis and control honestly. No push or submission is authorized.

After the actual every-page review is saved, verify the portable source archive with:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/package_resilience_paper_v1.py \
  --report work/evidence_resilience_v1/report0/report.json \
  --review manuscript/evidence_resilience_v1/visual_review.json \
  --out work/evidence_resilience_v1/portable0
```

The portable rebuild must match every rendered page and extracted text. Its LaTeX package is for reproducible typesetting; the research result remains a single self-contained PDF. Development storyboard previews are explicitly nonpublication artifacts and cannot replace the prescribed evaluation case.
