# Attention-demand diagnostics from saved traces

This exploratory analysis expands attention-focused reporting to nine diagnostics, reusing recorded review/operation counts and deriving additional measures. It measures simulated attention demands, **not reduced human cognitive fatigue**. All 172,944 selected rollouts were analyzed on the RTX 6000 Ada; no fresh model generations or policy rollouts were run.

## Main findings

Selective review reduces text exposure and total operations against both always-review and the stronger fixed-polarity comparator. Its advantages are not uniform: fixed polarity produces fewer rejected interpretations and fewer adverse report contributions; entropy-triggered review has fewer review–collection switches. The full primary experimental claim still fails.

| Synthetic metric (per episode) | Always-review | Fixed polarity | Entropy | Selective |
| --- | ---: | ---: | ---: | ---: |
| Review requests | 2.00000 | 1.00000 | 1.41699 | 0.85388 |
| Report words | 53.96021 | 27.96191 | 38.21021 | 23.06726 |
| Mode changes | 1.00000 | 1.00000 | 0.72168 | 0.93567 |
| Rejected interpretations | 0.50085 | 0 | 0.35645 | 0.20105 |
| Misleading notices | 0.20447 | 0.10254 | 0.14734 | 0.09033 |
| Duplicate sources | 0.01135 | 0.01318 | 0.00781 | 0.01111 |
| Adverse report contributions | 0.51685 | 0.19958 | 0.35083 | 0.28162 |
| Forecast movement | 0 | 0 | 0 | 0.00015 |
| Executed operations | 4.00000 | 4.00000 | 3.70898 | 3.45801 |

## All exploratory contrasts

Differences are selective minus reference, with marginal 95% paired cluster-bootstrap intervals. Holm adjusts the complete 54-test family. Percentage reductions use ratios of means; no percentage is defined when the reference is zero at numerical precision. Native 28-day sensitivity and all model/control summaries are in [final.json](results/final.json).

| Domain/reference | Metric | Difference [95% CI] | Reduction | Holm p |
| --- | --- | ---: | ---: | ---: |
| S/Both | Review requests | -1.14612 [-1.18701, -1.10486] | 57.31% | 0.0026999 |
| S/Both | Report words | -30.8929 [-32.0053, -29.7767] | 57.25% | 0.0026999 |
| S/Both | Mode changes | -0.0643311 [-0.109985, -0.0181885] | 6.43% | 0.049698 |
| S/Both | Rejected interpretations | -0.299805 [-0.311523, -0.288208] | 59.86% | 0.0026999 |
| S/Both | Misleading notices | -0.114136 [-0.122192, -0.106079] | 55.82% | 0.0026999 |
| S/Both | Duplicate sources | -0.000244141 [-0.00354004, 0.00317383] | 2.15% | 1 |
| S/Both | Adverse report contributions | -0.235229 [-0.250244, -0.220456] | 45.51% | 0.0026999 |
| S/Both | Forecast movement | 0.000153101 [2.62586e-05, 0.000306459] | undefined | 1 |
| S/Both | Executed operations | -0.541992 [-0.563477, -0.520508] | 13.55% | 0.0026999 |
| S/Fixed | Review requests | -0.146118 [-0.187012, -0.104858] | 14.61% | 0.0026999 |
| S/Fixed | Report words | -4.89465 [-6.00598, -3.77832] | 17.50% | 0.0026999 |
| S/Fixed | Mode changes | -0.0643311 [-0.109985, -0.0181885] | 6.43% | 0.049698 |
| S/Fixed | Rejected interpretations | 0.20105 [0.189575, 0.212402] | undefined | 1 |
| S/Fixed | Misleading notices | -0.012207 [-0.0198975, -0.0045166] | 11.90% | 0.016499 |
| S/Fixed | Duplicate sources | -0.0020752 [-0.00585938, 0.00170898] | 15.74% | 1 |
| S/Fixed | Adverse report contributions | 0.0820312 [0.0668945, 0.097168] | -41.10% | 1 |
| S/Fixed | Forecast movement | 0.000153101 [2.62586e-05, 0.000306459] | undefined | 1 |
| S/Fixed | Executed operations | -0.541992 [-0.563477, -0.520508] | 13.55% | 0.0026999 |
| S/Entropy | Review requests | -0.56311 [-0.600952, -0.526364] | 39.74% | 0.0026999 |
| S/Entropy | Report words | -15.1429 [-16.1625, -14.1514] | 39.63% | 0.0026999 |
| S/Entropy | Mode changes | 0.213989 [0.174561, 0.253418] | -29.65% | 1 |
| S/Entropy | Rejected interpretations | -0.155396 [-0.16626, -0.144775] | 43.60% | 0.0026999 |
| S/Entropy | Misleading notices | -0.0570068 [-0.0632324, -0.0509033] | 38.69% | 0.0026999 |
| S/Entropy | Duplicate sources | 0.0032959 [0.000244141, 0.00646973] | -42.19% | 1 |
| S/Entropy | Adverse report contributions | -0.0692139 [-0.0782471, -0.0605469] | 19.73% | 0.0026999 |
| S/Entropy | Forecast movement | 0.000153101 [2.62586e-05, 0.000306459] | undefined | 1 |
| S/Entropy | Executed operations | -0.250977 [-0.27002, -0.232422] | 6.77% | 0.0026999 |
| N/Both | Review requests | -2 [-2, -2] | 100.00% | 0.0026999 |
| N/Both | Report words | -53.9209 [-54.039, -53.8036] | 100.00% | 0.0026999 |
| N/Both | Mode changes | -1 [-1, -1] | 100.00% | 0.0026999 |
| N/Both | Rejected interpretations | -0.499294 [-0.514482, -0.484247] | 100.00% | 0.0026999 |
| N/Both | Misleading notices | -0.207627 [-0.232574, -0.182997] | 100.00% | 0.0026999 |
| N/Both | Duplicate sources | -0.00211864 [-0.00571429, 0] | 100.00% | 1 |
| N/Both | Adverse report contributions | -0.117232 [-0.146622, -0.0890201] | 100.00% | 0.0026999 |
| N/Both | Forecast movement | -6.5106e-17 [-6.84867e-17, -6.15878e-17] | undefined | 0.0026999 (roundoff) |
| N/Both | Executed operations | -1 [-1, -1] | 25.00% | 0.0026999 |
| N/Fixed | Review requests | -1 [-1, -1] | 100.00% | 0.0026999 |
| N/Fixed | Report words | -27.9195 [-28.0321, -27.8082] | 100.00% | 0.0026999 |
| N/Fixed | Mode changes | -1 [-1, -1] | 100.00% | 0.0026999 |
| N/Fixed | Rejected interpretations | 0 [0, 0] | undefined | 1 |
| N/Fixed | Misleading notices | -0.112288 [-0.131983, -0.0931949] | 100.00% | 0.0026999 |
| N/Fixed | Duplicate sources | -0.0903955 [-0.115278, -0.0679191] | 100.00% | 0.0026999 |
| N/Fixed | Adverse report contributions | -0.14548 [-0.176029, -0.115598] | 100.00% | 0.0026999 |
| N/Fixed | Forecast movement | -3.29107e-17 [-3.54721e-17, -3.02939e-17] | undefined | 0.0026999 (roundoff) |
| N/Fixed | Executed operations | -1 [-1, -1] | 25.00% | 0.0026999 |
| N/Entropy | Review requests | -0.855932 [-1.00548, -0.712401] | 100.00% | 0.0026999 |
| N/Entropy | Report words | -23.1045 [-27.1124, -19.2493] | 100.00% | 0.0026999 |
| N/Entropy | Mode changes | -0.550847 [-0.642857, -0.460704] | 100.00% | 0.0026999 |
| N/Entropy | Rejected interpretations | -0.204802 [-0.24446, -0.166892] | 100.00% | 0.0026999 |
| N/Entropy | Misleading notices | -0.0918079 [-0.115767, -0.070028] | 100.00% | 0.0026999 |
| N/Entropy | Duplicate sources | -0.00211864 [-0.00571429, 0] | 100.00% | 1 |
| N/Entropy | Adverse report contributions | -0.0388418 [-0.0632447, -0.0188547] | 100.00% | 0.0031998 |
| N/Entropy | Forecast movement | -3.44004e-17 [-4.10535e-17, -2.79294e-17] | undefined | 0.0026999 (roundoff) |
| N/Entropy | Executed operations | -0.437853 [-0.512465, -0.365589] | 12.74% | 0.0026999 |

## Interpretation and audit

Fewer misleading reports mostly reflects fewer reports requested, not a learned truth filter. On synthetic episodes, the misleading fraction per opened report is 10.58% for selective, 10.22% for always-review, and 10.25% for fixed polarity. Lower exposure does not establish better reliability selection.

Adverse contributions remove one report from the terminal posterior while retaining the realized sensor history and other reports; this is a hindsight diagnostic, not a replanned no-review counterfactual. Beneficial learning can also increase forecast movement. Duplicate-source acquisitions may convey structural information. Repeated requests for the same item are prohibited and zero for every policy, so no reduction in repetition is claimed.

Semi-native selective review requests zero reports, matching sensor-only inference: report-exposure diagnostics are zero and operations fall from four to three. This is avoided review cost, not a native fatigue experiment or successful filtering of native reports. The text and faults are controlled, even though measurements and target outcomes are real.

Phi reproduces all nine diagnostics exactly for 57,648 matched episode/controller pairs; shared traces and the shared entailment gate prevent treating this as an independent replication. Terminal and intermediate posterior reproduction error is zero; original mean Brier reproduction differs by at most 2.78e-17. The new computation took 30.6 seconds and peaked at 635.1 MiB of allocated CUDA memory. Four hand-derived metric checks pass.

The post-extraction reporting rule treats absolute values at or below 1e-12 as numerical zero for display/interpretation and suppresses ratios with such baselines. Some algebraically unchanged forecasts differ by about 1e-16: raw sign tests detect these machine differences, which are not meaningful behavioral reductions. All raw tests, including these rows, remain in the 54-test family and in the unchanged raw result file; [reporting.json](results/reporting.json) records the rule transparently.

[Locked exploratory plan](design.md) · [Metric definitions and code](metrics.py) · [Synthetic forest plot](../figures/attention_synthetic.pdf) · [Native forest plot](../figures/attention_semi_native.pdf)

The original 28-hour study window is closed and unchanged. This additional saved-data analysis follows a new user request on 28 November 2026. It introduces no participants, retraining, held-out rollouts, or display intervention. A sustained participant experiment is still required to measure workload and cognitive fatigue.
