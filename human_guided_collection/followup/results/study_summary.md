# Prospective follow-up: complete evaluation, validation in progress

The follow-up strengthens the experimental design and reproducibility of the
paper, but **does not establish an improvement from the new IPV equation or from
state-dependent agent review**. A secondary synthetic result supports semantic
gating under Phi. Human performance remains unmeasured.

All five registered runs completed at **2026-11-27 07:57:15 UTC**, totaling
**28,945 rollouts**. The protocol was committed as `086d73e` before evaluation.
The original 28-hour deadline remains **2026-11-27 22:13:07 UTC**.
No coefficient, prompt, cohort or scientific source was changed after freeze.

## What changed

The proposed influence-weighted predictive verification (IPV) term weights
full-versus-report-removed predictive Jensen–Shannon disagreement by squared
influence on the target probability. It is nonnegative, bounded and zero for
currently target-neutral or predictively indistinguishable report factors. Those
properties do not imply better decisions or globally optimal acquisition.

The study adds recurring collection capacity, immutable claim versions, explicit
report-role and citation constraints, a generative scope check and an independent
DeBERTa content check. Shared-extraction numerical arms receive identical
proposals and verdicts, isolating the effect of their acquisition rules. New
controls include Brier-risk acquisition, latent-hypothesis information gain,
predictive JS without influence weighting, exact report interpretation and Phi.

The main evaluation uses **512 new synthetic worlds** in three report conditions
and **257 fresh 2026 environmental cases** from USGS, ASOS and NWS sources. Native
calibration remains 2021–2022 and development uses 2023. The first experiment's
2024–2025 test period is excluded from the new readers. There are thirteen main
arms. Phi repeats four arms on 128 of the same synthetic worlds and all native
cases; this is model sensitivity, not an independent dataset replication.

## Four prospective primary claims

Differences are method minus comparator; negative favors the first. Each claim
requires a **0.005 absolute Brier reduction**. Intervals are 98.75% per contrast,
with nominal 95% Bonferroni coverage for the four-comparison family. Synthetic
contrasts combine useful and misleading conditions over 512 world clusters;
native contrasts use 257 cases in 22 shared calendar-fortnight blocks.

| Contrast | Mean difference | 98.75% interval | Decision about the 0.005 target |
|---|---:|---|---|
| Shared IPV − shared EIG, synthetic | +0.000101 | [−0.000267, +0.000517] | Margin ruled out |
| Graph-review IPV − shared IPV, synthetic | −0.003404 | [−0.011619, +0.004471] | Inconclusive |
| Shared IPV − shared EIG, native | 0 | [0, 0] | Margin ruled out in the evaluated cohort |
| Graph-review IPV − shared IPV, native | +0.000368 | [−0.006691, +0.008347] | Inconclusive |

Neither cross-domain conjunction is supported. The native zero interval comes
from identical recorded pairs and does not prove universal policy equivalence.
Using 28-day native blocks leaves the equation contrast unchanged; the review
interval becomes [−0.004138, +0.005511], ruling out the margin under that blocking
without establishing an advantage over zero.

## What did improve, and what did not

**Phi synthetic semantic gating:** shared IPV's mean Brier loss is **0.07405**
with the gate and **0.08784** without it. The paired difference is −0.013790,
with descriptive 95% interval [−0.022136, −0.006044] and **Holm-adjusted p=0.0244**
across all 61 secondary contrasts. The gate rejects all 285 unsupported shared
Phi proposals in this finite-template test. It also rejects all 489 unsupported
Qwen graph-review proposals and all 480 unsupported Phi graph-review proposals.
These are repeated annotation counts, not independent language-understanding
samples. Semantic support means matching the report's predicate and onset;
neither source truth nor confidence calibration is thereby established.

**Native gating:** Qwen accepts 295 of 771 shared review points. The ungated mean
is lower, 0.11838 versus gated 0.12398; no native gating benefit is established.
There are no expert native semantic labels. Phi accepts only 21/771 shared and
4/771 graph-review points and has substantial output/contract failures.

**Other controls:** shared Brier acquisition has a lower synthetic mean than
IPV (0.05094 versus 0.05481, across all three conditions), without an established
Holm-adjusted IPV advantage. The native comparison against latent-hypothesis
information gain survives Holm correction (p=0.033), but target EIG produces the
same forecasts as IPV. That finding cannot be credited to the new score.
Graph over list superiority is not established.

## Why the new score did not deliver the target

IPV changes 75/1,536 synthetic acquisition paths relative to EIG and no native
paths. It changes 75 same-history shadow choices synthetically and none natively.
This is not simply the original early-collection problem: native IPV now makes
881 requests after later reviews. At the selected coefficient, its bonus still
does not change the native ranking decisions.

The exact-text control gives the same aggregate equation contrast as shared
Qwen. Thus synthetic report interpretation error does not explain this small
equation effect. Graph review improves the misleading-report mean while worsening
the useful-report mean; its prespecified pooled improvement remains uncertain.
No additional coefficient was chosen after observing these results.

## Human interface and verification

The revised workbench passed **17 scripted browser checks** for citation
preview/discard, feasible overrides, resource renewal, graph/list navigation,
GEXF attributes, native-case navigation and desktop/mobile layout. Its two new
publication networks each have **36 nodes**, with 66 synthetic and 62 native
links. Fixed development identifiers selected them without using predictive loss.
The main manuscript has four figures.

The GPU unit suite passed 14 checks. Raw native reconstruction passed all 1,285
tensor-field and 2,827 metadata comparisons across 257 cases, restoring the exact
evaluated cache afterward. Full replay passed all **28,945 rollouts**, **347,340
decisions** and **79,514 actor/checker inputs**, with **zero numerical discrepancy**.
It also checked 129,940 active citations, 8,711 same-path inference identities and
7,302 common annotation states. The independent audit and device accounting remain
in progress and will be added before delivery.

The interface demonstrates functionality. Agent inputs are structured graph or
list records, not a test of human visual comprehension. The ontology is finite,
the public view shows proposed rather than internally adapted support, and model
or human reading time does not advance the simulated clock. Environmental costs,
delays and residual dynamics are modeled. These limits prevent claims of measured
human benefit or operational intelligence readiness.

## Publication interpretation

The defensible contribution is an executable report-to-model intervention method,
a proposed bounded acquisition construction, and a controlled assessment of its
limits. The new design fixes important confounds and adds stronger comparators,
but acceptance cannot be inferred from those additions. A claim that IPV improves
collection accuracy would contradict the registered results.

The [first-stage report](../../results/study_summary.md), original protocol and
original exact archive are preserved. Its mixed findings are still reported in
the manuscript. The stages use different targets and acquisition schedules and
must not be presented as a direct before/after accuracy comparison. See the
[follow-up reproduction guide](../REPRODUCE.md) and [complete statistical output](final.json).
