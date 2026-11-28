# Conditional computational fatigue-load model

The unit-cost linear model predicts **28.0% less accumulated fatigue-related load than always-review** and **9.8% less than fixed-one review** on synthetic episodes. These are conditional predictions of an uncalibrated proxy, not measured human fatigue reductions.

![Conditional fatigue-load comparison](../figures/fatigue_model.png)

## Model and interpretation

Per episode, effective effort is `E = operations + a × words/25 + b × mode_changes + c × rejected_interpretations`. The load increment is `L = E^q`. Recoverable/persistent states obey `R_next = rho × R + L`, `U_next = U + eta × L`, and `F = R + U`, starting at zero. The illustration uses a=b=c=q=1, rho=.95 and eta=.1 over 32 hypothetical cases. Units are arbitrary; 25 words are a scaling unit, not measured reading time.

This structure is motivated by [Matthews et al. (2023)](https://doi.org/10.1016/j.cognition.2023.105603), who fitted fatigue models to human ratings and choices. We did not transfer their fitted parameters or validation. A rejected AI interpretation is not an observed human error. No participant ratings, dwell times or physiological signals were collected.

Expected accumulated load equals mean L multiplied by a common positive accumulation factor. Therefore the percentage differences do not depend on the common retention/persistence parameters or number of cases. The curves illustrate the measured proxy means under the model; they add no independent evidence and do not represent actual human sessions. Adding common pre-existing fatigue changes percentages of total fatigue.

## All specified scenarios

| Domain | Scenario | Comparator | Modeled reduction [95% CI] | Holm p |
| --- | --- | --- | ---: | ---: |
| synthetic | Unit-cost linear | Always-review | 27.96% [26.39, 29.54] | 0.0012 |
| synthetic | Unit-cost linear | Fixed-one | 9.82% [7.84, 11.80] | 0.0012 |
| synthetic | Unit-cost linear | Entropy review | 12.64% [11.06, 14.21] | 0.0012 |
| synthetic | Unit-cost convex | Always-review | 34.93% [32.50, 37.34] | 0.0012 |
| synthetic | Unit-cost convex | Fixed-one | -2.32% [-6.16, 1.48] | 1.0000 |
| synthetic | Unit-cost convex | Entropy review | 14.03% [11.38, 16.66] | 0.0012 |
| synthetic | High rejection cost | Always-review | 37.98% [36.23, 39.71] | 0.0012 |
| synthetic | High rejection cost | Fixed-one | -13.18% [-16.39, -9.99] | 1.0000 |
| synthetic | High rejection cost | Entropy review | 21.40% [19.55, 23.23] | 0.0012 |
| synthetic | Operations only | Always-review | 13.55% [13.01, 14.10] | 0.0012 |
| synthetic | Operations only | Fixed-one | 13.55% [13.01, 14.10] | 0.0012 |
| synthetic | Operations only | Entropy review | 6.77% [6.28, 7.26] | 0.0012 |
| semi_native | Unit-cost linear | Always-review | 60.82% [60.74, 60.89] | 0.0012 |
| semi_native | Unit-cost linear | Fixed-one | 50.95% [50.92, 50.99] | 0.0012 |
| semi_native | Unit-cost linear | Entropy review | 41.38% [37.01, 45.25] | 0.0012 |
| semi_native | Unit-cost convex | Always-review | 84.71% [84.65, 84.76] | 0.0012 |
| semi_native | Unit-cost convex | Fixed-one | 75.95% [75.92, 75.99] | 0.0012 |
| semi_native | Unit-cost convex | Entropy review | 72.04% [68.18, 75.09] | 0.0012 |
| semi_native | High rejection cost | Always-review | 73.10% [72.81, 73.38] | 0.0012 |
| semi_native | High rejection cost | Fixed-one | 50.95% [50.92, 50.99] | 0.0012 |
| semi_native | High rejection cost | Entropy review | 54.21% [49.43, 58.23] | 0.0012 |
| semi_native | Operations only | Always-review | 25.00% [25.00, 25.00] | 0.0012 |
| semi_native | Operations only | Fixed-one | 25.00% [25.00, 25.00] | 0.0012 |
| semi_native | Operations only | Entropy review | 12.74% [10.82, 14.60] | 0.0012 |

## Where the claim holds and fails

All 12,915 specified synthetic cost settings have lower mean modeled load than always-review, with reductions from 1.56% to 55.85%. This statement covers only the declared grid, not all possible human costs and not 12,915 independent experiments.

The fixed-one comparison is conditional. With unit linear costs, the modeled reduction is 9.82% [7.84%, 11.80%]. Squaring effort changes the estimate to **2.32% higher load**, with an interval spanning improvement and deterioration. Charging eight operation-equivalents per rejected output produces **13.18% higher load** [9.99%, 16.39%]. Concentrating reviews into demanding cases can therefore remove the average-exposure advantage.

For the linear model with a=b=1, the break-even rejection cost is **3.99 operation-equivalents**, bootstrap interval [3.27, 4.79]. This is a boundary to test in a human calibration study, not an estimated cost. Ignoring all reading and switching savings gives a sufficient mean-condition boundary of 2.70 [2.46, 2.96], conditional on the positive base operation cost.

Semi-native selective review equals sensor-only and requests no reports, so modeled reductions there reflect avoided review effort rather than successful filtering of native reports. Sensor-only also has lower synthetic load, but its Brier loss is .10650 versus .09773 for selective review. Fixed-one has slightly lower mean Brier (.09721). Original decision-quality results and the failed joint primary target remain unchanged.

The complete 21 × 5 × 41 × 3 grid varies word, switching and rejection costs and the convexity exponent. [Sensitivity figure](../figures/fatigue_sensitivity.pdf). Grid fractions are not probabilities of human benefit. All Phi, exact-text and deception-stress scenario means remain in [final.json](results/final.json); lower load does not repair deception-related predictive harm.

## Reproducibility

[Locked model plan](design.md) · [CUDA model](model.py) · [Analysis](analyze.py) · [Publication figure PDF](../figures/fatigue_model.pdf)

Five hand-derived CUDA checks pass. Computation took 3.26 seconds on the RTX 6000 Ada. All four input archives match their saved SHA-256 values; original Brier means are preserved within 2.8e-17, and all Phi scenario means match exactly. The 24 model comparisons form a separate exploratory family with one Holm correction; confidence intervals describe task-sample uncertainty, not human variability.

This newly requested model analysis follows the completed original study. It does not reset the original deadline, retrain models, change policies, calibrate human fatigue, or alter any previous primary finding.
