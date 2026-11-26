# Result tables and units

These schemas describe the outputs of the frozen analysis. They are generated only from complete run records.

| Output | Unit and key | Interpretation |
| --- | --- | --- |
| `results/episodes.parquet` | One episode: run, regime, actual world seed, method | Primary 24-epoch Brier, recovery, resource use, generation failures, and recorded controller summaries. |
| `results/steps.parquet` | One decision epoch within an episode | World forecast and evaluator loss, action, remaining resources, residuals, and generation metadata. |
| `results/sensor_forecasts.parquet` | One distinct received, nonmissing observation within an episode | The sensor forecast committed before the reading arrived, source, timing, and outcome. Repeated appearance in a context window does not create another row. |
| `results/audit_manifest.json` | One completed suite task | Exact coverage, run manifest, source snapshots, input checksums, and sampled gross GPU energy. |
| `results/checksums.json` | One generated data file | Hashes of the compact Parquet tables and same-history probe record. |
| `results/replay_audit.json` | Whole frozen rollout study | Numeric, prompt, action, and resource checks using recorded generations. |
| `results/pipeline_completion.json` | Sequential pipeline | Stage completion timestamps and return codes. |
| `results/execution_summary.json` | Whole frozen rollout study and separate probe counts | Descriptive token/failure totals and sampled gross GPU energy, with explicit exclusions. |

Pair methods using `(regime, seed)` within the same condition. Primary, ablation, and stress suites use disjoint base seeds. The stress condition called `nominal` means the reference configuration and still includes all four regimes; the healthy regime is called `stable`. Different horizons are not claimed to share identical disturbance arrays.

The frozen method ID `proposed` denotes the **reserve controller**, an earlier development proposal retained as a comparator. The final source/common-error update is `feedback`. The method `attributed` supplies source-linked error summaries in the prompt and uses ordinary joint information gain. `bed_recent` is the strengthened temporal BED adaptation. `fb_no_source` recovers that update at the selected zero common-shortening strength. These identifiers are retained in data for exact provenance; figure legends use descriptive names.

Time in the simulator is measured in decision epochs, with ten native ticks per epoch. Energy and bandwidth columns use abstract sensing units; active measurements are counts. They are not joules or emissions measurements. `allocated_inference_seconds` divides each generation batch's wall time equally among its concurrent episodes. It is not the standalone response latency of a method. Gross GPU joules come from one-second power samples integrated on CUDA and cover rollout tasks only, excluding model startup, probes, and analysis.

`post_brier` averages every epoch in the first 24 epochs from the event or stable pseudo-boundary. The score ranges from zero to one, with lower values better. Missing reports are absent outcomes, not zero-valued measurements. `false_fault_fraction` is the fraction of post-event epochs with at least 0.5 total mass on the four fault causes, defined only in stable and genuine-change worlds; missing values in corrupted worlds mean “not applicable.” This descriptive metric depends on the vocabulary and threshold: a uniform distribution over the seven causes already assigns 4/7 to faults. It is not a calibrated alarm probability or an operator decision.

`recovery_time` is missing when final sustained recovery was not established. `restricted_recovery_35` retains that episode with value 35. An episode with no qualifying error excursion has recovery time zero. The first post-event diagnostic delay is similarly missing if no check is requested; its reported restricted summary uses 35. Diagnostic counts cover the whole episode, including pre-event requests.

`control_gate` records the gate supplied to the controller, which differs from measured `gate` in the constant-alarm arm. Gate values affect the reserve/gate-only family; the final feedback update uses continuous residuals and does not use the high-quantile gate. Source residuals and common error are heuristic control signals, not probabilities that a source is faulty. `fault_probability` is generated/updated cause mass, distinct from those residuals and from evaluator-only fault identity.

The compact step table defaults `common_error` to zero and `effective_half_life` to the configured half-life when no feedback update is recorded. These defaults are not evidence that an update occurred. The raw `baseline_filter.feedback` field identifies update availability; the mechanism figure reads that field and leaves gaps for absent updates.

The CSV files under `figures/data/` contain the already-computed plotting statistics:

- `confirmatory_effects.csv`: five corruption comparisons; difference is first method minus second, so a negative value favors the first. Relative reduction uses the opposite sign, with a positive value indicating improvement. Intervals are two-sided 99%; Holm sign-flip values are secondary.
- `specificity_guards.csv`: stable and genuine-change comparisons. A guard passes only when the upper 99.5% bound is below the +0.02 margin. Nonsignificance is not a passing guard.
- `primary_summary.csv`, `primary_trajectories.csv`, and secondary/stress tables: descriptive 95% world-bootstrap intervals. Trajectory intervals are pointwise.
- `ablation_effects.csv`: primary memory controls and separate component-ablation worlds, identified by `source_condition`. Their sample sizes differ.
- `recovery.csv`: fraction without final sustained recovery, retaining nonrecoveries. This is not an independent-event survival model.
- `spending_landmarks_individual.csv`: first crossing of each incremental energy threshold, with elapsed time, actual spending, and a reach flag. Nonreaching episodes retain their final error; comparisons do not imply equal elapsed time or identical realized spending.
- `sensor_calibration.csv`: descriptive bins of policy-selected sensor forecasts, not independent-reading significance tests.
- `same_history_effects.csv`: three saved histories averaged within each world before paired inference. `same_history_actions.csv` describes action disagreement over the 144 histories.
- `primary_execution.csv`: primary-arm failure counts, equally allocated batch time, and gate activity. This is descriptive compute accounting; the measured gate is not the feedback method's control variable.
- `source_usage.csv`: mean requests to A--D and waits for each primary method/regime, across 42 worlds. These are descriptive counts without an additional significance test.
- `representative_trace.json` and `worst_effect_trace.json`: illustrations chosen by the prospectively fixed rules, with both arms' full records.

Each figure manifest identifies its data hashes, plotting-code hash, source run IDs, and frozen scientific implementation commit. The original planning documents are historical proposals; the locally frozen protocol and the documented analysis amendments govern the completed study.
