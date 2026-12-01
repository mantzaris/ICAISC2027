# Closed matched-factor synthetic calibration

The separately predeclared matched-factor calibration completed all eight scenarios (200 independent datasets each) from source commit `a13ea7f5c1acff50b064fafe51f0bab838db0dde`. Its6.344-second wall interval used6.335 CPU seconds with one thread and CUDA disabled. There were no execution failures. Before the simulated datasets, three deterministic full-size arithmetic checks agreed with the production estimator to at most2.22e−16. No code, scenario, interval, margin or retention rule changed after outcomes.

| Prospective scenario | 95% interval coverage | Boundary-null support | Support at margin+.03 |
|---|---:|---:|---:|
| Exact common panel effect | 200/200 (100%) | 0/200 | 200/200 |
| Common panel dominant | 187/200 (93.5%) | 8/200 | 200/200 |
| Moderate nonshared policy variance | 169/200 (84.5%) | 19/200 | 53/200 |
| High nonshared policy variance | 168/200 (84%) | 20/200 | 32/200 |
| Unequal shared loading | 166/200 (83%) | 17/200 | 78/200 |
| Opposite shared loading | 165/200 (82.5%) | 15/200 | 24/200 |
| Rare independent policy effect | 174/200 (87%) | 13/200 | 83/200 |
| Policy-only matched difference | 178/200 (89%) | 14/200 | 35/200 |

These are eight prespecified synthetic variance settings, not measured study performance or empirical power. The same200 datasets and fixed bootstrap weights within each scenario were translated to all four margins and the+.03 alternative; their counts coincide and are not independent repetitions. For each binomial simulation rate, the compact receipt retains its95% Wilson interval. Maximum Monte Carlo standard error at n=200 is3.54 percentage points. Six coverage intervals have upper endpoints below the nominal95%; for example, opposite shared loading yielded82.5% coverage (Wilson76.6–87.1%), and the high nonshared-policy case yielded10% boundary-null support (Wilson retained in the receipt) against the nominal2.5% one-sided level.

Matching the actual shared search factor corrects the dependence representation. It does not supply a finite-five-replicate percentile-interval guarantee. Exact common effects canceled as specified, while unshared or differently loaded policy effects exposed persistent finite-sample limitations. The conditional fixed-bank algorithmic estimand, n=5 adequacy, confirmatory interval qualification and empirical-power/sample-size gates remain explicitly unresolved. More bootstrap resamples cannot create additional independent searches. No conjunction power or structural-failure probability was simulated.

The original independent-factor calibration and its failures remain unchanged. All new raw score arrays, per-dataset point estimates/intervals, original declaration, source bytes and execution log remain under ignored `work/bootstrap_matched_calibration_v1/run0` (log at `work/bootstrap_matched_calibration_v1_run0.log`). `data/manifests/bootstrap_matched_calibration_v1.json` is the compact source-bound receipt and contains exact artifact references, all eight aggregate scenarios, arithmetic comparisons, limitations and unchanged-source checks. Exact reproduction uses the retained-source command in `docs/matched_bootstrap_calibration_v1.md`, with a fresh replay directory; a replay is not additional evidence.

An independent retained-array audit recomputed all1,600 datasets and64 translated summaries using separately written count weights and explicit type7 interpolation. Its largest arithmetic difference was3.33e−16; it generated zero new datasets. The exact summary grid, indices, seeds, source/declaration/artifact references and full compact/terminal joins are checked. Explicit negative fixtures reject a missing non-H1 cell, changed artifact reference and Python optimized mode with disabled assertions. Their ignored log is `work/audit_revisions/matched_calibration_guard_checks.log`, SHA256 `e5528c7bb75a1bccc64d52253a2f34f0aecaf90006507b9030737eaddd0eba7e`. The initial audit script/receipt remain in `work/audit_revisions/matched_calibration_v1_initial`; the strengthened audit and receipt are `analysis/audit_matched_calibration_v1.py` and `data/manifests/bootstrap_matched_calibration_v1_independent_audit.json`. This is arithmetic/provenance verification, not a second calibration sample.
