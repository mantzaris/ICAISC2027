# Automated review and retained limitations

Executable checks passed: all 13,440 episodes replayed exactly; 400 selected
predictions/interventions were recomputed within 1e-5; compact-table aggregates
match the manuscript; the anonymous and identified source packages compile with
embedded vector fonts and the intended author boundary. The review is 13 pages,
one above the project's 12-page preference; the checked venue page states a
preference for around 12 pages rather than a hard maximum.

Gemma supported all 15 manuscript claims. Ministral returned 3 supported,
10 unsupported and 2 inconclusive verdicts. Some unsupported verdicts reject
statements that targets were not established while citing the very failed
gates that support non-establishment. Both reports and raw responses are kept;
no human or replacement judge adjudicated them. Executable registered decisions
remain authoritative for the numerical conclusions.

The vision reviewer retained revision requests in both its original review and
the supplementary review with actual captions and executable geometry. Layout
repairs shortened titles, moved legends, separated annotations and unstacked
logarithmic timing components. Font sizes, axis scales, limits and labels are
recorded in `results/manifests/figures.json`; they supplement rather than erase
the model's warnings. No unanimous visual-approval claim is made.

The explanation pipeline failed under its frozen cap: 215 of 400 ledger
explanations and 12 of 400 record-only explanations remained invalid. All 1,066
rendering attempts returned HTTP 200; 492 ended at the output-length limit.
The 266 retries and all raw responses remain archived. Numerical ledger replay
was exact, but eligible judged coverage was only 16.6%/12.3%, and Ministral's
held-out corruption detection was 65%. These failures prevent H2 support.

Registered nested squared-error percentiles can exclude their plug-in means.
Their confidence coverage was not validated, and no post-test correction was
introduced. The paper reports failed practical targets without inferring
equality or general futility. The pilot omitted prospective power/interval-width
analysis; five timing blocks on one Pod limit generalization of the 111.6× result.

See `delivery.json`, `report_verification.json`, `failures.json`, `resources.json`,
both `presentation_auditor_*.json` reports and `figure_review_with_context.json`.
