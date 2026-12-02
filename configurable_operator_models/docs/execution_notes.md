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
