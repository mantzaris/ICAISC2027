# Execution notes after the final pretest lock

Scientific source is bound to commit `8a4050f` and protocol
`a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
These notes do not amend hypotheses, samples, tuning, estimators or gates.

- The pilot measured throughput, validity, fitting, simulation cost and replay
  correctness. A prospective interval-width/power calculation was not completed.
  The original inventory was retained; no claim of adequate power is made.
  This limitation is explicit in the manuscript, rather than retrospectively
  presenting a power calculation as a pretest design decision.
- The first artificial reporting build compiled to 13 pages. Print sizing uses
  a presentation-only wrapper around frozen plots, with an approximately
  eight-point minimum printed label and both H2 effect intervals displayed.
  No numerical data or filters are changed by that wrapper.
- Author metadata was supplied while the reference experiments ran. The review
  entry point stays anonymous. The separate identified entry point includes
  all three names, supplied affiliations/emails and the supplied ORCID.
- `P_syn` is a synthetic-trajectory training ablation. Its generator shares the
  same training-only observed-arrival calibration; it is not a comparison
  against a method with no exposure to observed arrival statistics.
- Resource accounting preserves every attempted call, schema retry, HTTP error,
  missing raw record, and measured storage total. Overlapping request durations
  are not treated as billed GPU hours; no invoice-rate estimate is invented.
- Post-analysis presentation checks found crowded legends and long panel titles.
  The plotting wrapper now abbreviates labels, separates annotations and shows
  timing components as unstacked log-scale points. Original numerical values,
  filters and percentile intervals remain unchanged. Zero time components are
  explicitly shown at 1e-5 seconds. The frozen plotting module is unmodified.
- Nested resampling shifts several squared-error percentile intervals above
  their plug-in estimates. No post-test correction or new primary estimator was
  introduced. The manuscript explicitly limits confidence-coverage claims and
  does not interpret failed targets as proof of equality or general futility.
- `scripts/prepare_paper.py` adds existing-table diagnostic values, failure counts,
  explicit caption verdicts and ordinary float placement to the generated text.
  Both families audit the added claims. This changes presentation only.
- Repeated presentation-audit server sessions retain their previous stage records
  under `stage_history/` so final resource totals include each load and session.
- Packaging added Covert, Lundberg and Lee (JMLR 2021) as explicit attribution
  for the already implemented removal-based explanation principle. Its primary
  publisher abstract and framework were checked after analysis; this is a
  literature-reporting clarification, not a prospective design claim or a
  change to Equation 2, interventions, comparators or tests.
- The final conference-page check is recorded in `venue_packaging.json`.
  No manuscript was uploaded and no publishing or registration action occurred.
- The final packaging review supplements the unchanged vision rubric with actual
  manuscript captions, method/stratum definitions and measured font/axis facts.
  Its separate report does not replace the original visual verdicts or any H2
  judgments. It is a presentation check, not a new scientific comparison.
- Print geometry checks enforce at least eight-point text at the 122 mm LNCS
  width. The full `cm-super` package fixes bitmap-font fallback. The identified
  source ZIP compiles with authors from its default `main.tex`; the repository
  review entry point and separate anonymous ZIP remain anonymous.
- Storage totals use allocated bytes (`du -s -B1`), avoiding duplicate counting
  of Hugging Face cache links. Fitted checkpoints and experimental evidence are
  archived; public pretrained weights remain redownloadable by pinned revision,
  without a separate controlled full mirror.
