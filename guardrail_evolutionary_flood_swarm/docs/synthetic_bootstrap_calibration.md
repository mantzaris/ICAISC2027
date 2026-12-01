# Synthetic crossed-bootstrap sensitivity, version 1

This prospective CPU-only analysis checks software arithmetic and statistical sensitivity in explicit synthetic populations. It does not estimate empirical power, justify the registered sample size, access held-out outcomes, or freeze a confirmatory protocol. Production statistics.py is unchanged.

The source-bound declaration is `analysis/bootstrap_calibration_v1.json`. Eight bounded additive random-effect scenarios use 60 paired blocks, two nested environmental realizations, and five independent policy seeds per stochastic method. A separate CLASSICAL case has one configuration and no invented policy-seed variation. Scenarios range from paired-world-dominant variation through high policy and interaction variation; one has rare high-policy values, and one isolates policy-seed sampling. These are disclosed hypothetical populations, not project variance estimates. Uniform halfwidths have standard deviation halfwidth/sqrt(3); the rare-policy distribution is +halfwidth with probability .2 and -halfwidth/4 otherwise, with mean zero. No clipping changes the means.

Each variance scenario has 200 independently generated datasets and 10,000 bootstrap replicates with registered seed 7719. Blocks resample jointly and policy seeds independently between methods, after nested averaging. Exact production RNG choice ordering is converted into multiplicity weights for faster matrix arithmetic. Two full 60-block comparisons (5vs5 and5vs1) must match the production estimator within 1e-12 before the main simulation. Unit tests also check shared block weights, nested averaging and type7 endpoints.

All four margins (.05,.02,.03,-.02) and a fixed .03 increment above each margin are translations of the SAME datasets and bootstrap arrays. These translations add no independent Monte Carlo replicates. Reported support, coverage and ruled-out rates have 95% Wilson Monte Carlo intervals. At 200 datasets maximum binomial standard error is 3.54 percentage points; at nominal 2.5% support it is 1.10 points, and at 95% coverage it is 1.54 points. This precision is coarse, and scenario intervals are not simultaneous. Shared registered bootstrap weights mean the exercise conditions on that bootstrap RNG seed rather than estimating sensitivity to other bootstrap seeds.

Four constant-score checks call production directly at mathematical margin equality, retaining any binary-floating strict-comparison failure separately from random-population Monte Carlo rates. There is no tolerance repair or production edit in this analysis. Marginal interval sensitivity does not identify full H1/H2/H3/G1 conjunction power without a joint cross-hypothesis population model; G2 is not simulated.

Run with CUDA disabled and OMP/BLAS/MKL/NUMEXPR thread counts 1, using `nice -n19 .venv/bin/python analysis/calibrate_crossed_bootstrap.py --spec analysis/bootstrap_calibration_v1.json --output analysis/bootstrap_calibration_v1_results`. A 180-second prospective admission budget checks before each scenario; an admitted scenario finishes. Exact spec and source copies, environment, weight/data hashes, all replicate estimates/intervals, every scenario summary and any failure/unrun scenario are retained. An existing output is never overwritten or silently retried.

The remaining empirical power gate needs disjoint development evidence from genuinely independent searches/trained policies, paired world blocks, and distinct nested exogenous realizations. Nineteen same-parent descriptor proposals cannot estimate between-search variance. This synthetic check can expose numerical and finite-seed interval limitations while that evidence remains absent.

## Recorded version 1 outcome

All eight scenarios completed in 8.19 wall seconds (8.18 process CPU seconds), with no model calls or held-out access. The optimized calculations differed from production by at most 1.67e-16. Five focused tests passed. The raw per-dataset outputs remain at their originally declared, narrowly Git-ignored path; the compact receipt is `data/manifests/bootstrap_synthetic_calibration_v1.json`.

The four deterministic mathematical-margin cases all failed the exact-arithmetic expectation: binary representations of .55-.5, .52-.5 and .53-.5 exceed their positive margins by about 1e-17, so production reports supported; .48-.5 falls below-.02 and reports target ruled out. This is an arithmetic boundary defect, not a randomized coverage estimate. No production repair was made. A separately reviewed prospective numerical-equality convention and regression would be required.

| Synthetic variance scenario | Boundary-null support /200 | Coverage /200 | Support at margin+.03 /200 |
|---|---:|---:|---:|
| Paired world dominant |3|190|200|
| Low policy variance |9|183|193|
| Moderate policy variance |7|184|44|
| High policy variance |9|177|21|
| Policy-block dominant |5|188|77|
| Rare high policy |7|186|66|
| CLASSICAL singleton comparator |10|178|73|
| Policy only uniform |11|176|21|

The counts are identical across the four reused margin translations and must not be multiplied into a larger Monte Carlo denominator. All rates and Wilson intervals are retained in the receipt. For example, high-policy coverage is 88.5% (95% Monte Carlo interval 83.3–92.2%); policy-only coverage is 88.0% (82.8–91.8%); CLASSICAL-case coverage is 89.0% (83.9–92.6%). Policy-only null support is 5.5% (3.10–9.58%), against a nominal 2.5% one-sided boundary target. These marginal synthetic results expose finite-five-policy interval sensitivity; they do not validate nominal coverage generally, establish real-study power, or justify an outcome-selected estimator change. The empirical sample-size gate remains open, and any estimator/sample-size amendment needs prospective review before confirmatory outcomes.

## Prospective arithmetic-only correction

Following preservation of the original result, margin_decision now treats endpoint differences within 8 × math.ulp(1.0)=1.7763568394002505e-15 as numerical equality. The fraction-scale convention covers the observed sub-ULP representation errors; it is an explicit tiny arithmetic comparison band, not a practical effect margin, a confidence adjustment, or a new interval estimator. The four registered margins stay unchanged. Endpoint changes of ±1e-12 retain their meaningful direction. A separate deterministic receipt from `analysis/check_margin_boundaries.py` verifies all four original interval values are bitwise unchanged and each corrected classification is inconclusive; the original four failure cases remain recorded.

The registered percentile estimator is currently **unqualified for confirmatory freeze**: correcting ties does not repair the observed synthetic coverage failures or establish empirical power with five independent policies. More bootstrap draws do not add independent policy information. Owen's [The pigeonhole bootstrap](https://arxiv.org/abs/0712.1111) studies separate factor resampling with consistency properties under crossed random-effect conditions; Owen and Eckles' [Bootstrapping data arrays of arbitrary order](https://arxiv.org/abs/1106.2125) studies factor-weight variance estimation and conservativeness under stated sufficient conditions. Those results do not supply a finite-five-policy percentile-interval coverage guarantee for this study. No interval-method replacement follows from this exercise or those abstracts.


To reproduce the original, pre-correction run after main statistics.py changes, use the retained source rather than current main:

```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 NUMEXPR_NUM_THREADS=1 nice -n 19 .venv/bin/python analysis/replay_bootstrap_calibration.py --capture analysis/bootstrap_calibration_v1_results --output work/bootstrap_calibration_v1_replay
```

`--verify-only` (without `--output`) verifies import identity without drawing any new datasets. The helper verifies the original result/declaration/source hashes, creates a separate temporary source copy with an explicit regular-package __init__.py anchor, invokes isolated Python, then asserts both gprme.statistics and gprme.search __file__ paths and hashes before invoking the archived script. Neither original raw files nor hashes change. This prevents an installed or current regular gprme package from shadowing the retained namespace directory. The output path must be new; an arithmetic replay is not a new independent Monte Carlo sample.
