# Completed evidence-selection and resilience revision

The targeted study is complete: all 2,328 frozen evaluation episodes and both 54-call development pilots are retained and independently audited. No training or evolutionary search was reopened. The original large evolutionary confirmatory protocol remains uncompleted.

The self-contained anonymous `paper.pdf` has 13 pages, four multipanel figures, two tables, native equations and an algorithm. Its title follows the proposal theme. Figure 1 uses the prospectively fixed first primary world, showing a relay failure at 10 seconds and verified task completion at 18.4 seconds. No supplement is needed to assess the paper's claims.

H1 clears both registered practical-effect margins: complete sets minus exact fractional is +0.17484 [0.13535, 0.21226], and minus greedy is +0.17692 [0.13494, 0.21467]. H2 also meets its registered service-retention criterion. All 144 primary post-disruption joint decisions received complete sensor pairs; 133 delivered a valid multi-source task. The broad-family contrasts are positive but descriptive. Conventional forwarding remains better than generative complete sets by 0.0375 on average.

H3 meets its unchanged numerical rule but is **not a clean useful-service equivalence result**: both generative arms achieve 0.04123 completion, versus 0.91667 conventionally; 82/96 responses hit the 192-token output limit. The paper discloses this floor, all 90 plan-rejection episodes, the failed first pilot and prior negative studies. No held-out settings were changed or cases added after readout.

All new physical runs used 1,800 local model calls, 2.768 hours of GPU collector intervals, 1.502 MJ of measured episode board energy and 345.8 MiB of retained run files. The broader observed first-pilot-to-shutdown window is 3.502 hours and 1.644 MJ. Model weights/environment, reporting/backup copies and startup before the first sample have separately stated exclusions. The owned server and engine are stopped.

## Authoritative records

- Registration: `data/manifests/evidence_resilience_evaluation_freeze_v1.json`
- Complete captured audit: `work/evidence_resilience_v1/evaluation0/measurements/analysis/results.json`
- Compact aggregate: `data/manifests/evidence_resilience_results_v1.json`
- Reporting diagnostics and costs: `data/manifests/evidence_resilience_reporting_diagnostics_v1.json`
- Server reconciliation: `data/manifests/evidence_resilience_server_counters_v1.json`
- Final report/figures: `work/evidence_resilience_v1/report2`
- Final rendered build: `work/evidence_resilience_v1/paper3`
- Every-page visual review: `manuscript/evidence_resilience_v1/visual_review.json`

The committed `paper.tex`, `main.tex`, `results.tex`, four PDFs under `figures/evidence_resilience_v1`, and `manuscript/template/llncs.cls` suffice for typesetting. From this manuscript directory, run `TEXINPUTS=../template: pdflatex paper.tex` three times using the LaTeX packages listed in `main.tex`. A portable ZIP is also retained locally and independently rebuilt with identical extracted text and page renders. It is a typesetting artifact, not a required research supplement.

To verify raw evidence and paper bindings from the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/evidence_resilience_v1/verify.py \
  --report work/evidence_resilience_v1/report2/report.json \
  --review manuscript/evidence_resilience_v1/visual_review.json --local
```

Author identities remain placeholders. The official conference instructions prefer around 12 pages and request an anonymous review PDF plus non-anonymous sources. No submission or push has occurred. Before submission, supply the actual author metadata and recheck the conference requirements. Closed evidence has a verified second copy on the same filesystem; this is not an off-device backup. See the final progress checkpoint and paper manifest for its exact receipt.
