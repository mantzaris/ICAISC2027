# Follow-up analysis specification, before evaluation

This specification is recorded during development and before fresh evaluation.
The final protocol hashes it together with the scientific implementation.

## Primary family

Four paired comparisons form one family. Each has a practical improvement target
of **0.005 absolute terminal Brier loss**, smaller than the first study's 0.02
target because this follow-up isolates an acquisition component against a strong,
report-aware numerical controller. The margin is fixed before coefficient
selection, not inferred from evaluation results.

1. Shared-extraction IPV versus shared-extraction target EIG, synthetic useful and
   misleading conditions combined with equal weight per latent world.
2. The same equation comparison on all eligible fresh native cases.
3. State-dependent graph-review IPV versus shared-extraction IPV, synthetic useful
   and misleading conditions combined.
4. The same review comparison on all eligible fresh native cases.

For each difference (method minus comparator), use 20,000 CUDA paired cluster
bootstrap draws and a **98.75% two-sided percentile interval**, providing nominal
Bonferroni family coverage over the four comparisons. Support requires the upper
bound below -0.005. A lower bound above -0.005 rules out that margin; otherwise
the result is inconclusive. A cross-domain advantage requires both domain
components. The two interventions are evaluated separately; one supported
comparison does not rescue an unsuccessful conjunction.

Synthetic clusters are latent worlds, joining report-condition variants. Native
clusters are fixed 14-day calendar blocks shared across catchments; 28-day blocks
are a prespecified sensitivity. Dependence beyond those blocks remains a limit.
Report each primary estimate and interval even when the method performs worse.

## Comparators and mechanism checks

Sensor-only EIG, lexical-report EIG, report-aware Brier-risk acquisition,
latent-hypothesis information gain, the original contraction equation, and
predictive JS without target-influence weighting are included. Review-EIG,
review-list IPV, pre-mission IPV and ungated shared-extraction IPV isolate other
components. Secondary one-sided sign randomization uses 20,000 draws with Holm
adjustment across the reported secondary family; symmetry of cluster contrasts
is an additional assumption. Ordinary 95% effect intervals are descriptive.

The shared-extraction arms receive the exact same generated proposal and semantic
verdict at each review, independent of controller history. Their posterior update,
costs, access windows and forecasts are otherwise identical. Therefore a loss
difference between these equation arms must be mediated by their chosen
collection trajectories, rather than differing report extraction. Report actual
path differences and post-review differences. A shadow target-EIG choice at each
IPV decision uses that exact history, knowledge and remaining resources, isolating
the score's immediate action effect.

State-dependent review sees actual collected observations, model probabilities,
knowledge and candidates. It does not see uncollected readings or outcomes. Graph
and list serialization expose the same relations; this is not a human visual
comprehension experiment. No human-performance claim will be made.

## Selection and untouched evaluation

Use 32 new development worlds per synthetic regime (128 worlds, three report
conditions) and all eligible 2023 native development cases. Each candidate's
selection objective is the equal-domain mean Brier loss, using all three synthetic
conditions. Select IPV and predictive-JS coefficients from {1,4,16,64}; select the
original contraction coefficient from {0.25,1,4}. Choose the smallest coefficient
on an exact tie. Record the complete grid, including unfavorable results.

The main evaluation uses **128 new worlds per regime** (512 latent worlds and
1,536 report-condition episodes) and the fixed 2026 native grid defined in the
data source (January 3 through October 28, every three days, three catchments;
eligibility is determined only by required measurement availability). All 13
methods are included. Pre-freeze unit-test-only synthetic draws are excluded by
using a new evaluation seed range beginning at 19,800,000. Tests thereafter use
development worlds only.

A secondary-model check uses the first 32 evaluation worlds per regime and all
eligible native cases, with shared EIG, shared IPV, review IPV and ungated IPV.
It uses the same world definitions, frozen model revisions, selected coefficients
and output contract. This is a model-sensitivity analysis, not an independent
dataset replication. The original failed secondary-model experiment remains
reported separately.

A synthetic-only exact-text-interpretation control compares EIG and IPV on the
same 512 worlds and three report conditions, using the already selected IPV
coefficient. It supplies the stated report predicate with fixed confidence 0.80;
it does not supply the latent mechanism or process outcome. Thus a misleading
report remains misleading. This separates acquisition behavior from extraction
errors. It is an evaluator control, not an achievable performance bound or a
human experiment. Its paired comparison joins the secondary multiplicity family.

## Validity, stopping and reporting

Report generated, accepted and semantically unsupported annotations, separately
from whether their underlying source claim is true. Synthetic reports have known
semantic labels retained only for evaluation. Native second-pass semantic checks
are automated opinions, not expert annotations. The final gate requires both a
generative scope verdict and an independently trained DeBERTa content-entailment
score of at least 0.70. Timing and single/shared-mechanism scope remain separate
from that content score. The same entailment model is used with both analyst
models, so the model-family check varies the analyst and generative checker,
not the entire pipeline. Report abstention and malformed output rates and
preserve rejected outputs.

Do not stop because an effect becomes favorable or unfavorable. Complete the
registered fixed sample unless the original 28-hour deadline or a technical
failure prevents it. Incomplete coverage must be labeled and cannot be described
as a completed confirmatory test. Reserve the last 90 minutes for validation and
delivery. Record changes made during development and freeze the final source,
models, raw data inventory, selection and run registry before any evaluation.
