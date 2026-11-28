# Conditional computational fatigue-load analysis

This separately requested follow-up uses the completed attention diagnostics.
Those results are already known. It does not change their frozen no-composite
analysis, the original three studies, or the original 28-hour window. Definitions
and code are locked before calculating this additional model's outputs, as an
audit step, not a prospective preregistration. No new policy runs, model training,
human observations or visual-display intervention are performed.

## Scientific question

Under explicit, uncalibrated effort assumptions, does selective review reduce
the accumulated load that could contribute to cognitive fatigue? Show both
positive and reversed comparisons. Do not label this a measured reduction in
human fatigue, a validated fatigue instrument, a NASA-TLX score, an estimate of
clinical fatigue, or an independent experiment.

Matthews et al. (2023), Cognition 240:105603, DOI 10.1016/j.cognition.2023.105603,
model effort-related fatigue with recoverable/persistent components and an
error-related component in the cognitive domain. Their estimates used people's
ratings and choices. We use that work only to motivate accumulation, recovery,
convex effort sensitivity and a possible cost for dealing with rejection. Their
fitted human parameters and empirical validation are **not** transferred here.
Gate abstention is not an observed human error or feeling of frustration.

## Model and observables

For saved episode i and policy pi, define an effective effort input

    E_i,pi(a,b,c) = O_i,pi + a W_i,pi/25 + b S_i,pi + c V_i,pi,
    L_i,pi = E_i,pi^q.

O is executed operations, W scheduled report words, S within-episode
review/collection mode changes, and V rejected interpretations. One operation
sets the arbitrary unit. A 25-word block is a convenient explicit scaling,
not a calibrated reading-time conversion. All costs are nonnegative. These
four variables can be observed from an executed schedule and its returned
gate outputs. Hidden misleading/duplicate labels, target outcomes, Brier loss
and hindsight report-deletion effects do not enter E. They remain separate
quality diagnostics. No inference of actually read text or visual clutter is
made. Cross-episode navigation and common task setup are outside this model.

In an illustrative queue with a common between-case retention rho, let

    R_(k+1) = rho R_k + L_i(k),pi,
    U_(k+1) = U_k + eta L_i(k),pi,
    F_k = R_k + U_k, with R_0 = U_0 = 0.

R is a recoverable load component and U a persistent component. This is our
coarse scenario model, not a reimplementation of the cited fitted participant
model. It assumes a common hypothetical cadence/retention across policies; it
does not reward selective review with invented extra rest. It has no feedback
from modeled fatigue into decisions, accuracy, compliance or time-to-decision.

If each case has the same marginal empirical task distribution, then

    E[F_k] = (sum[j=0..k-1] rho^j + eta*k) E[L].

Thus relative reductions in expected *incremental* load equal reductions in
mean L for all common rho in [0,1], eta >= 0 and k > 0. Curves do not constitute
additional evidence beyond E[L]. They show accumulation under assumptions.
We do not treat the four counterfactual structures of a snapshot as a real
chronological sequence or invent hours of human work. Curves show 0..32
hypothetical cases, rho=.95 and eta=.1, with arbitrary load units. A common
nonzero initial fatigue changes relative percentages of total fatigue.

## Fixed scenarios, grid and counterexamples

Report all four scenarios in both domains and all controls:

1. Unit-cost linear: a=b=c=1, q=1. Each listed unit costs one operation.
2. Unit-cost convex: a=b=c=1, q=2. This penalizes concentrated high-effort cases.
3. High rejection cost: a=b=1, c=8, q=1. Test reversal against fixed-one review.
4. Operations only: a=b=c=0, q=1. A transparent lower-complexity reference.

The illustrative curve uses scenario 1 because its equal unit coefficients are
easy to inspect, not because it fits people or maximizes a difference. Report
scenario 2 with equal prominence in the table, even if its result is negative.

Evaluate the full factorial grid: a=0,.1,...,2 (21 values),
b=0,.5,1,1.5,2 (5 values), c=0,.2,...,8 (41 values), q=1,1.5,2 (3 values).
All 12,915 settings remain in an ignored numerical artifact. Show the fixed-one
comparison as a phase plot at b=1, with separate q contours, and report ranges
across the entire grid. Do not call a fraction of this arbitrary grid a
probability of success, human population coverage, or a posterior probability.
Include sensor-only in the plots and report its worse synthetic Brier alongside
its lower load, so never reviewing is not concealed as a simple alternative.

For the linear model against fixed-one, delta V > 0, derive the break-even cost

    c* = -(delta O + a delta W/25 + b delta S) / delta V.

Report c* for a=b=1 and a=b=0, with paired cluster bootstrap intervals. This
boundary is in operation-cost units and is a condition to test in a future
calibration study, not an estimated human rejection cost. The convex model
can reverse a ranking even if mean E is lower; explicitly test that possibility.

## Computation and uncertainty

Use the existing six matched controllers' per-episode Qwen records, plus Phi
as a consistency check and the exact-text/low-truth controls descriptively.
Preserve original Brier scores. Native no-review still equals sensor-only.
Verify all four compressed input hashes against the completed attention
extraction manifests. Evaluate costs, powers, accumulation, grid and resampling
on CUDA float64; CPU work is limited to parsing, bookkeeping and rendering.

The four scenarios × three review comparators × two domains form a separate
24-comparison exploratory family. Use 20,000 paired cluster bootstrap draws,
seed 96217, with 2,048 synthetic contexts or 66 shared native 14-day groups;
report marginal 95% intervals for differences and ratios of means. One-sided
cluster sign randomization uses seed 96218 and one Holm correction across
all 24 contrasts, with its symmetry assumption. These tests concern the defined
proxy, not human fatigue. They do not replace the original primary family or
the earlier 54 raw-diagnostic comparisons. Retain native 28-day sensitivity.

Before locking, check hand-derived effort values, a convexity-induced ranking
reversal, accumulation at rho=0 and rho=1, the break-even formula, and unequal
cluster-size weighting. Record source/input hashes and intermediate checkpoints.
No coefficients or scenarios may be retuned after the new outputs are inspected.
