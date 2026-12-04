# Integrated original study and fresh replication

Current paper: `paper.pdf`, 12 anonymous LNCS pages, four multi-panel figures,
two tables and one algorithm. The paper is self-contained; no supplement is
needed to understand the method, hypotheses, experiment design or results.
The proposal-aligned title is retained. No new calls, training or outcomes
were produced for this publication revision.

## Scientific changes

The fresh 32-world replication is the primary result: service 49.3% to 72.9%,
+23.6 percentage points (95% interval 11.8 to 36.0); the 13.6-point one-sided
lower bound clears the unchanged five-point H1 margin. Original H1 remains
failed and original H2 remains gated. Neither bank is pooled with the other.
Fresh H2 is tested but unsupported: token saving passes its component, while
service noninferiority fails. This is stated in the abstract, Table 2, Figure 3,
results and conclusion. Rounded response means use three decimals (3.504 and
1.865 seconds) to avoid inconsistent double rounding.

Algorithm 1 and Section 2 now include the shared factual mobility interface.
Section 4.4 corrects the old immobility diagnosis using the retained trajectories:
initial zero speed was not a prohibition on movement. All fresh model plans
transmitted directly; improved navigation and a causal old/new prompt effect
are not claimed. The new physical facts do not repair actions or change physics.

Figure 1 retains the original preselected episode and labels its origin.
Figure 2 shows fresh service and every world, with original/fresh intervals
separately. Figure 3 shows fresh token, latency, payload and the failed H2
service margin. Figure 4 shows fresh CPU baselines and usefulness, plus clearly
historical ordering/cap-six controls that were not repeated. Table 1 separates
both study designs; Table 2 connects gains to practical value and qualifications.
Strong conventional baselines and omitted fresh controls remain explicit.

## Reproducibility

Final report: `work/execution_evidence_publication_v3/report1`.
Reviewed build: `work/execution_evidence_publication_v3/paper2`.
Protected original artifacts: `work/execution_evidence_publication_v3/revision_start.json`.

Run from the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python manuscript/execution_evidence_v3/verify.py --report work/execution_evidence_publication_v3/report1/report.json --review manuscript/execution_evidence_v3/visual_review.json
```

The verifier recomputes the original and fresh frozen analyses independently,
checks every plot coordinate and 114 numeric macros, reconstructs all 18 fresh
mechanism pairs from raw message/delivery traces, and binds the reviewed PDF
and renders. It also verifies 52 unchanged prior artifacts. The original papers
and archived studies remain intact.

The portable source package and its deterministic rebuild are kept under
`work/execution_evidence_publication_v3/portable0`; the rebuilt PDF, extracted
text and all twelve page rasters must match the reviewed build exactly.
This package is a local reproducibility artifact, not a required supplement.
No paper has been pushed or submitted.
