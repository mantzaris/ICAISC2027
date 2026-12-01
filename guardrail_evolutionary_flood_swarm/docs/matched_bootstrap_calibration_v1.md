# Prospective matched-factor synthetic sensitivity

This is a separate synthetic calibration of the explicit paired-search-factor path committed in e3da01a. It preserves the original independent-factor calibration, its coverage failures, the eight-ULP arithmetic correction, all margins, and the unresolved finite-five-policy and empirical-power gates. No study outcomes or actual panel assignment values enter this calculation.

The declaration fixes eight bounded variance scenarios,200 independent datasets per scenario,60 paired blocks, five shared search-factor levels and two nested realizations. Shared panel effects cancel when their loadings agree; unequal and opposite loadings and nonshared policy variability deliberately stress that assumption. Each method receives the same paired block/nested effects. Independent effects remain independent across methods. The rare-policy case uses a centered p=.2 Bernoulli effect. The generator uses fixed separately declared PCG64 seeds, never draws or estimates study parameters, and never clips scores.

The optimized bootstrap exactly reproduces production's block-then-shared-pair Python RNG order. Before dataset generation it compares point estimates and type7 endpoints against production on three deterministic fixtures at the full10,000 resamples. Actual production uses distinct numerical policy IDs connected by the explicit map, so accidental numeric matching is excluded. All runtime and source pins are checked, captured, and required to be committed before the initial run. The imported statistics/search paths must equal the retained source location; archived replay includes a fixed inert package anchor.

Each scenario's same200 datasets and fixed bootstrap weights are translated to the four registered margins and margin+.03 alternatives. Those translations are not additional independent Monte Carlo replicates. Maximum Monte Carlo standard error is3.54percentage points (1.10points at a2.5% null support probability); per-rate95% Wilson intervals quantify only simulation precision. No joint hypothesis model, conjunction power, empirical variance estimate or sample-size sufficiency claim is made. Boundary support uses the existing8ULP production rule; interval coverage retains inclusive endpoints.

The root coordinator reviews this declaration/code before its exact commit. This is an internal methodological check under the ongoing user instruction, not a new permission request. Only then execute from the project:

```sh
CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python analysis/calibrate_matched_bootstrap.py --spec analysis/bootstrap_matched_calibration_v1.json --stage run --execute
```

No calibration draw has occurred when this declaration is committed. Raw score arrays, per-dataset records, exact source/spec copies and all failed/unrun scenarios remain in ignored `work/bootstrap_matched_calibration_v1/run0`. Only code, tests, declaration, this document, and a later compact aggregate receipt are committed. The180-second cap is checked before each scenario and never triggers extra data or a selected scenario subset. A failure is preserved without automatic retry.

After a completed or failed run, exact retained-source replay uses a fresh ignored directory, with the same single-thread/CUDA-disabled environment:

```sh
.venv/bin/python work/bootstrap_matched_calibration_v1/run0/source/analysis/calibrate_matched_bootstrap.py --spec work/bootstrap_matched_calibration_v1/run0/declaration.json --stage run --execute --replay-of work/bootstrap_matched_calibration_v1/run0 --output work/bootstrap_matched_calibration_v1/replay0
```

Replay reuses the registered seeds and source; it is a reproduction, not additional Monte Carlo evidence. Neither a pass nor a failure silently changes the registered estimator or scientific scope.
