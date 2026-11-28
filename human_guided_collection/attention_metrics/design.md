# Exploratory attention-demand analysis

Requested after completion of the original study, 2026-11-28 UTC. This is a
newly authorized, bounded analysis of saved data. The original study's
2026-11-27T22:13:07Z deadline and completion records remain unchanged. No fresh
model generations, training, collection policies, held-out cases or participant
data will be created. Existing primary results are already known. This document
will be hashed before calculating these additional metrics; that audit step
does **not** make this a prospective experiment or an independent confirmation.

## Question and scope

Does selective structural review reduce potential demands on operator attention
relative to always-review, fixed polarity review and entropy-triggered review?
Report increases and null differences alongside reductions. Use the existing
GPU joint-law model and saved controller traces. The nine outcomes below form
one exploratory family: 9 metrics × 3 comparators × 2 domains = 54 contrasts.
The original five primary targets, including their failed joint claim, remain
the primary experiment. None of these diagnostics measures cognitive fatigue,
experienced workload, gaze, reading time, visual clutter or human performance.

## Fixed definitions

All quantities are per episode. An executed action excludes STOP and padding.

1. **Review requests:** number of executed report queries (previously reported).
2. **Scheduled report-word exposure:** sum of whitespace-separated units in each
   requested report body, counted once. This is text supplied by the schedule,
   not actual words read, repeated reading, presentation time or viewport load.
3. **Review–collection mode changes:** number of adjacent executed actions that
   change between report review and sensor acquisition. This is an algorithmic
   transition count, not an observed human task-switch cost.
4. **Rejected interpretation exposures:** requested reports whose saved editor
   output is abstention (2). They are review requests ending without an accepted
   edit; they may still convey information. No claim of frustration is made.
5. **Misleading-notice exposures:** requested reports whose declaration differs
   from the simulated true structure. Only the evaluator uses this hidden label;
   the policy does not know which reports are misleading before reading them.
6. **Duplicate-source acquisitions:** indicator that both A and B were acquired
   when B's true input is copied from A, possibly complemented. Such observations
   can still help infer structure; they are not proved unnecessary operations.
7. **Adverse terminal report contributions:** count of reviewed reports for
   which terminal Brier loss is greater by more than 1e-12 than after removing
   only that report's conditioning from the final posterior. Hold all acquired
   sensor values and other report outcomes fixed. Do not replan, refund time or
   alter the policy. This is a realized, fixed-history diagnostic with outcome
   hindsight; it is not the causal effect of declining a review. Also retain the
   sum of positive loss differences descriptively, outside inferential claims.
8. **Forecast movement on review:** sum of absolute changes in target probability
   immediately following report actions. Useful updates can increase this;
   smaller is not intrinsically better. A baseline of zero yields no percentage.
9. **Executed decision operations:** sensor acquisitions plus report requests.
   These are simulator steps, not measured human time or effort.

For metric 7, with terminal acquired history H, reviewed report set R(H), target
y, and the same calibrated posterior p used by the controller, define

    A(H,y) = sum[r in R(H)] 1{(p(y=1|H)-y)^2
                             -(p(y=1|H without r)-y)^2 > 1e-12}.

This is a new diagnostic definition for this analysis, not a claim that squared
loss deletion diagnostics or these count measures are novel in general.

Record repeated requests for the same sensor/report as a negative control;
they must be zero by the action constraints, so they cannot establish a benefit.
Show misleading, rejection and adverse-contribution rates per review as
descriptive ratios of totals. A zero denominator is undefined, not zero risk.
Counts can fall merely because fewer reports are requested. Do not present
correlated count reductions as independent psychological mechanisms. Do not
construct or calibrate a composite "fatigue score" from these traces.

## Data, estimation and multiplicity

Analyze all saved traces from six matched joint-model controllers in the Qwen
primary run: sensor mixture, always-review, fixed polarity, entropy-triggered,
myopic review and selective review. Use the same six in the Phi run as a path
consistency check, not an independent replication. Also summarize the three
available controllers in each exact-text and deception-stress run. Exclude
closed-graph, independent-edit and oracle controllers because their inference
models differ from the matched posterior used in the deletion diagnostic.

Use all 8,192 synthetic and 1,416 semi-native episodes per controller; cluster
by the original 2,048 synthetic contexts and 66 shared native 14-day blocks.
Estimate selective-minus-comparator differences with 20,000 paired cluster
bootstrap draws on CUDA float64, seed 87411, marginal 95% percentile intervals.
Use the original cluster sign-randomization test, seed 87412, 20,000 draws,
for one-sided reductions, acknowledging its cluster-symmetry assumption.
Apply Holm once across all 54 comparisons. Intervals are descriptive/marginal,
not simultaneous. Degenerate equal outcomes receive p=1. Report all contrasts;
"supported reduction" requires upper CI < 0 and adjusted p < .05.

Report relative changes as ratios of means, not mean episode-level ratios;
undefined ratios remain null. Recompute native paired intervals with shared
28-day blocks (35 clusters), without a second significance family. Report all
six policies, both models, controls and stress results descriptively. Preserve
original Brier summaries as decision-quality context, not new noninferiority
tests against comparators whose margins were never prospectively declared.

## Checks and reproducibility

Verify the original protocol and every input chunk SHA-256. Reconstruct reports
and final posterior probabilities from the original seeds/calibration; require
agreement within 1e-12. Verify source identity, editor output, sensor outcomes,
state transitions and review counts against saved traces. All numerical
posterior operations, metric reductions and resampling run on the existing RTX
6000 Ada; parsing, string word counts, serialization and plotting run on CPU.
Use hand-calculated examples for padding/STOP, mode changes, report units,
misleading/rejected cases, and the posterior-deletion diagnostic before freezing
the analysis implementation. Log checkpoints and archive compact per-episode
metrics outside Git. Keep the original three evidence archives immutable.

## Interpretation rule

The strongest permissible favorable conclusion is a reduction in specified
simulated attention demands at the already reported predictive performance.
If fixed polarity has similar/better Brier with lower costs on some diagnostics,
state that tradeoff. Native zero-review results also describe never-review.
A future display study must measure rendered clutter and critical-cue retention;
a participant study must measure workload and fatigue over sustained blocks.
