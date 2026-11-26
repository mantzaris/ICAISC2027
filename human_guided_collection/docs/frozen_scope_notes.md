# Scope notes after the prospective freeze

These notes document interpretation limits found while preparing the manuscript. They do not amend the frozen scientific source, inputs, claims, sample sizes or analysis. They were written while the first synthetic evaluation run was executing, before any complete held-out performance analysis.

The native surrogate view contains USGS gauge identifiers, feature descriptions, the episode clock and river-scoped flood-statement excerpts. It does not separately provide a gauge-to-river map or the physical discharge thresholds used by calibration. The shared report prompt asks the agent to assess catchment relevance, but this metadata limitation can constrain its interpretation of regional forecast prose. It applies to all report-aware arms. The human workbench additionally labels its development scenario by catchment/date for navigation; its demonstrations are not a human-performance experiment. Report this limitation rather than silently enriching the frozen actor inputs.

The fixed mechanism oracle knows the synthetic mechanism but uses the same bounded update and controller. It is a diagnostic, not a mathematical upper bound on predictive performance. Correct mechanism knowledge does not make every approximate update or collection action optimal.

The weight-one sensitivity coincides with the coefficient selected by development. Its nested paired agreement is a consistency check, not independent replication or a new successful parameter search.

Physical GPU samples during evaluation include shared device activity, such as occasional workbench demonstrations and numerical replay checks. They are workflow measurements, not isolated per-arm energy or latency benchmarks. Collection energy, bandwidth and emission units are simulated resource costs and must not be equated with measured GPU energy.

Agent generation and report-reading time do not advance the simulated decision clock. The experiment can compare collection-delay effects in simulated epochs, but not end-to-end decision latency with inference or human reading included. Logical token accounting, uncached generation requests and physical GPU telemetry are reported separately.

The synthetic prior favors nominal operation with probability .6, whereas evaluation balances four mechanism regimes. Exact conditional sensor likelihoods do not make this a matched-prior experiment. The common prior is fixed across arms and is not fitted to held-out outcomes.

Changing the acquisition coefficient can change both numerical choices and later agent inputs, including visible option scores. The on-policy zero-term comparison therefore includes changes in subsequent annotations. A separate same-history diagnostic removes the term while holding a saved state's annotations and feasible actions fixed.

Delayed packet forecasts are keyed by provenance group, not by an immutable claim version. When a predicate changes while a packet is pending, its old full/removal forecast comparison can adjust the replacement claim's support on return. The independent audit counts these exposures; the frozen implementation is not altered. This bounds interpretation of the group-level reliability heuristic, and does not constitute a claim-version-specific Bayesian update.
