# Selective structural review: prospective analysis plan

This third stage changes the target from universal forecast improvement to **selective expenditure of review effort**. The two completed stages, their failed hypotheses, source locks and exact reproduction archives remain intact. This is a new local prospective protocol, not an external registry entry. The original deadline is 2026-11-27 22:13:07 UTC.

## Scientific question and falsifiable claim

Can downstream decision value identify which report reviews justify their time cost when an annotation can change a measurement dependency or encoding?

The five primary requirements are: (1–2) selective review's mean terminal Brier loss is less than .005 worse than reviewing both reports, separately on synthetic and semi-native data; (3–4) its mean review count is at least 30% lower in each domain; and (5) it improves Brier loss by at least .005 against a strong sensor-only mixture on synthetic changed-structure cases (structures 1, 2 and 3). Requirement 5 prevents a trivial never-review policy from satisfying the entire claim. All five must pass. Results for all structures and negative-control source regimes remain visible regardless of the primary result.

Use five two-sided 99% percentile cluster-bootstrap intervals with 20,000 CUDA draws, yielding nominal Bonferroni family coverage of at least 95% under the bootstrap approximation. The paired estimand is episode-weighted. A target is supported only when the full interval crosses its threshold in the required direction; the opposite crossing rules it out; otherwise it is inconclusive. Noninferiority is not inferred from a nonsignificant difference. The .005 margin is a declared engineering tolerance, not a validated operational threshold.

## Data and units

Synthetic: 64 development and **2,048 fresh evaluation contexts**, each crossed with all four structures. Evaluation seeds begin at 44,000,000 and development at 33,000,000. Within each context the target and unmodified readings are shared across structures and policies. The context is the independent resampling unit. The predetermined mixture has 50% informative specialist B, 25% redundant high-quality channels and 25% already-certain target priors. Its prevalence is designed, not estimated from deployments. A weaker initial development generator and the reason for its revision are retained in `development_history.json`.

Semi-native: three new USGS catchments (Wapsipinicon, Maquoketa, Turkey), each using a named upstream/downstream gauge pair. Calibration is 2021–2022, development is 2023, and evaluation is 2024–2026 through October 2026. Raw evaluation bytes may be fetched and hashed before freeze but evaluation parsing is blocked. The additional evaluation years were selected before opening their outcomes to improve temporal-block precision. The two previous stages used other catchments; no new evaluation target is used for tuning.

At each predetermined date, four binary features describe upstream/downstream 3-hour and 24-hour rises. The binary target is a >10% downstream discharge rise at +46 hours. All finite, positive-current-discharge cases on the fixed calendar grid are retained, with no usefulness or class filter. A seasonal mixture of calibration prototypes defines a smoothed joint distribution. Sensor dependence is preserved in that distribution. Weekly evaluation snapshots are grouped into 14-day calendar blocks shared across catchments, structures and methods; a 28-day sensitivity is mandatory. Long-range hydrological dependence remains a limitation.

Native trajectories and targets are real. Aliasing/polarity transformations and processing notices are controlled. This is **semi-synthetic evidence**, not documented native sensor incidents, intelligence operations or operational reports. Each generated notice states the true structure bit with probability .90. The planner assumes that benchmark reliability. The separately registered stress changes actual reliability to .55 and retains the .90 assumption.

## Matched policies and resources

Four decision ticks; at most three distinct sensor acquisitions and two distinct report reviews. Either action consumes a tick and returns an observation on the next tick. Each sensor is a snapshot feature that can be acquired once. Each sensor costs one simulated energy and bandwidth unit; D additionally consumes one emissions unit for descriptive accounting. Stopping is allowed. These are abstract costs, not measured sensor hardware demands or genuine multirate dynamics.

All reviewing policies share the same raw report text, cached generative interpretation, citation/NLI acceptance rule, graph-edit vocabulary, source budget and review time cost. The selector cannot inspect an unopened report's body or cached interpretation. The strong no-review comparator retains the same four-structure mixture and may learn structure from acquired sensor observations. The closed nominal graph is only a weak descriptive baseline.

Comparators: always review both reports; fixed one-topic review selected on development; uncertainty-triggered review with a development-selected Brier-risk threshold; myopic immediate target-risk reduction; and an independence ablation that preserves target-conditional sensor marginals but discards dependence. The proposed policy optimizes finite-horizon terminal Brier Bayes risk plus the development-selected review price. A privileged correct-structure, sensor-only oracle diagnoses headroom; it is not a fair operator comparator or a per-case realized-error upper bound.

Development selects the largest price in {0, .0003, .001, .003, .01, .03} satisfying the recorded quality/review constraints and .005 synthetic benefit over no review, with zero-price fallback. Fixed-topic and entropy baselines minimize equal-domain development Brier plus the selected review price. The selected price is .01, fixed topic is polarity, and the risk threshold is .15. Both pinned model families use their own development-calibrated interpretation confusion matrix with Jeffreys-style .5 cell smoothing. Actual human cost is not inferred from this numerical price.

## Secondary and sensitivity analyses

One fixed Holm family contains 28 one-sided paired cluster sign-randomization comparisons: selective review against seven nonprivileged baselines, two domains, and two model families. Each uses 20,000 randomizations. This procedure assumes cluster symmetry; its 95% descriptive intervals are not the primary simultaneous intervals. Report all adjusted results, not only successes.

Run an exact-text interpretation control for sensor mixture, all-review and selective review with the same calibrated planner. It reads the notice's stated bit even when the notice is wrong. Run the .55-truth stress with this exact-text channel to isolate structural misspecification from parsing. Keep stress outcomes descriptive, separate from the primary family. Report structure-specific and source-utility subgroups, agent/exact-text path agreement, query counts and simulated resource use. Do not select subgroups after seeing results.

## Integrity and interpretation

Freeze the complete scientific source, transitive numerical/model helpers, analysis, development selections and resource manifests before evaluation. Commit the lock on main before opening test cases. Checkpoint complete four-structure clusters. Replay every trajectory from the recorded model outputs and acquired observations, rebuild the native cache from original bytes, verify every actor input against a public-field whitelist, and recompute unique semantic-gate pairs on the pinned CUDA model.

Generation outputs are precomputed to ensure paired policies face identical annotations. Charge only requested reviews in the simulated policy ledger. Consequently review-call savings are **not measured GPU-time savings**: offline experiment execution deliberately computes unused responses. GPU telemetry describes experiment execution only, without CPU speedup or per-arm energy claims.

The workbench must expose graph/list selection, cited structural annotations, uncertain graph weights, counterfactual action values and an exportable ledger. Functional interface checks do not demonstrate human usability, domain expertise, workload reduction or benefit from network visualization. No human-participant claim is permitted. Finite known edit operators do not establish open-world model discovery or arbitrary deception robustness.
