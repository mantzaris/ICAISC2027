# Execution Plan for Generative Metacognitive Collection

Prepared November 25, 2026, for the ICAISC 2027 submission.

**Execution amendment:** The [local evaluation protocol](preregistration.md) is the final specification. It records all changes made before held-out evaluation: factored generative beliefs, numeric likelihood elicitation after the logit-interface failure, belief reopening and diagnostic reservation, the feedback-tempered evidence update, thirteen primary arms, 42 balanced worlds per regime, and eleven stress conditions. The original equation remains a `gate_only` comparison. This document is preserved as the original execution plan; it is not evidence that its proposed experiments succeeded.

This plan turns [the research description](research_description.md) into implementation, evaluation, and manuscript deliverables. The central question remains whether a frozen generative agent can distinguish source failure from real environmental change and improve its next collection choice. The execution adds a literature-based method comparison, a proposed acquisition equation, and **five required figures**, including both methodological and empirical panels.

The new acquisition rule is a hypothesis to test. Improved robustness and originality must be established through the comparisons below; neither follows merely from introducing an equation. All experiments use the RTX PRO 4500 GPU, and all study artifacts belong in this directory. Work stays on `main`; the user performs any push.

## Deliverables and completion criteria

| Deliverable | Required evidence of completion |
| --- | --- |
| Generative collection system | Frozen local LLM generates hypotheses, forecasts, and memory revisions; collection changes without weight updates. |
| Prior-method comparison | An independently runnable adaptation of BED-LLM, with a pinned upstream revision and a documented adaptation checklist. |
| Proposed methodological equation | Defined variables, relation to prior equations, limiting cases, numerical checks, and an ablation isolating its contribution. |
| Controlled experiments | Matched synthetic worlds, fixed sensing budgets, sealed evaluation seeds, and separate estimates of memory and acquisition-rule effects. |
| Robustness evaluation | Delayed or missing data, false reports, repeated corruption, and failures of the independent-diagnostic assumption. |
| Five manuscript figures | Reproducible multi-panel figures, captions, plotting data, uncertainty intervals, and descriptions of failures as well as improvements. |
| Submission package | An approximately 12-page LNAI manuscript, source files, references, and reproducibility manifests, prepared for the December 22 deadline. |

The execution details below refine the initial proposal before preregistration. In particular, a shared resource-normalization term replaces its provisional delay-only ranking for the principal memory controls. The original memory hypothesis and the genuine-change specificity requirement remain. The original delay-only score is retained as a secondary sensitivity control.

## Build on prior approaches

| Foundation | What is retained | Concern or new experiment | Proposed response |
| --- | --- | --- | --- |
| [BED-LLM, Sections 3.1–3.3 and Equations 1–3](https://arxiv.org/html/2508.21184v3) | LLM-derived hypotheses and likelihoods, history-consistency filtering, and full expected information gain. | The new application has changing source reliability, unequal costs, and asynchronous arrivals. | Compare the adapted method directly with an acquisition rule that changes the value of diagnosis after forecast failures. |
| [Reflexion](https://arxiv.org/abs/2303.11366) | Feedback retained in context without changing model weights. | Whether prose feedback is sufficient for source and time attribution. | Include a prose-memory control with the same facts as the structured ledger. This is a controlled adaptation of the memory idea, not a full Reflexion reproduction. |
| [Bayesian Model Discovery, Equations 6–7](https://arxiv.org/html/2610.25747v1) | Distinguish information about competing explanations from information within an explanation. | Joint information gain can spend resources on diagnosis even when the application mainly needs the current world state. | Compare a fixed joint objective with an error-dependent diagnostic weight. The conditional-information decomposition itself is established mathematics. |
| [Adaptive Experimentation Can Hide Model Error, Sections 4–5](https://arxiv.org/html/2611.07529v1) | Treat checking a model and learning within it as different collection objectives. | Selected observations can conceal errors; a trigger can also stop diagnostic collection too early. | Include fixed probing, unseen failure mechanisms, and repeated-exposure tests. Do not interpret a quiet monitor as proof that the model is adequate. |
| [Large Language Models Cannot Self-Correct Reasoning Yet](https://arxiv.org/abs/2310.01798) | Distinguish intrinsic revision from correction supported by external evidence. | Self-reported certainty can conceal wrong predictions. | Base feedback on forecasts committed before actual readings arrive, and evaluate against hidden simulator truth. |

The methodological contribution sought is the combination of a temporal error record, a diagnostic acquisition objective, and a controlled demonstration of when it improves a generative collection application. A literature review must establish whether a substantially equivalent rule already exists. If it does, present the method as an adaptation and place the contribution in the new experiments and validated robustness improvements.

## Proposed acquisition equation

### Shared probabilistic model

Let `D_t` contain only observations received by decision time `t`, their provenance, and the forecasts made before they were revealed. Let `Z` denote the current environmental state and `H` a competing explanation, including nominal operation, genuine change, source faults, and an unresolved case. Hypotheses include a time interpretation so that a current state is not incorrectly imposed on historical readings.

The frozen LLM supplies beliefs `b_t(z,h)` and conditional outcome probabilities `L_t(y | z,h,a)` for each collection action `a`. Construct all information scores from the **same normalized joint distribution**:

```math
p_t(z,h,y\mid a,D_t)=b_t(z,h)L_t(y\mid z,h,a).
```

The reported world-state forecast is the marginal of `b_t` over `H`. Beliefs are generated before evaluating any particular candidate action. Evaluate finite sums exactly on the GPU; never replace the conditional entropy term with a raw predictive-entropy heuristic.

Use compact structured generation for hypotheses and memory. For binary likelihoods, prefer batched scoring of the two permitted answer labels using the local LLM's logits. Verify tokenization and obtain both label probabilities, rather than assuming a truncated top-k response contains them. Score the binary label distribution consistently across the matched mechanism arms. Generated numeric probability tables remain a sensitivity alternative, not a silent substitute if logit extraction fails. Neither representation is assumed to be calibrated without measurement.

### Literature reference equation

The expected-information-gain reference is:

```math
\operatorname{EIG}_t(a;\Theta)
=\mathcal H_t(Y_a)-\mathbb E_{\Theta\sim b_t}
  [\mathcal H_t(Y_a\mid\Theta)]
=I_t(\Theta;Y_a).
\tag{1}
```

This is the established acquisition objective underlying BED-LLM. For the present application, take `Theta = (Z,H)` when comparing fixed joint acquisition. The chain rule gives `I_t(Z,H;Y_a) = I_t(Z;Y_a) + I_t(H;Y_a | Z)`. All information values use natural logarithms. [BED-LLM Equations 1–3](https://arxiv.org/html/2508.21184v3)

### Online evidence of forecast failure

For a received reading `i` from source `s`, let `q_i` be its previously committed probability of outcome one, `y_i` its binary outcome, and `tau_i` its acquisition time. Only readings already received by `t` enter `R_s(t)`. Define:

```math
\begin{aligned}
w_{i,t}&=2^{-(t-\tau_i)/h_{1/2}},\\
r_{s,t}&=\left[
 \frac{\displaystyle\sum_{i\in R_s(t)}w_{i,t}
       \big((y_i-q_i)^2-q_i(1-q_i)\big)}
      {\displaystyle\nu+\sum_{i\in R_s(t)}w_{i,t}}
 \right]_+,\\
g_t&=\eta+(1-\eta)\operatorname{clip}
 \left(\frac{\max_s r_{s,t}-\kappa}{1-\kappa},0,1\right).
\end{aligned}
\tag{2}
```

Here `[x]_+ = max(x,0)`, `h_half > 0` is an age half-life in decision-epoch units, `nu > 0` supplies shrinkage for sparse evidence, `0 <= eta < 1` is a diagnostic-weight floor, and `0 <= kappa < 1` is a development-set threshold. Convert native acquisition ticks to epoch units before applying the decay. Empty source histories give `r = 0`.

For each reading, subtracting `q_i(1-q_i)` centers its Brier residual at zero in conditional expectation when its committed forecast is correct. Adaptive sampling, the random denominator, positive clipping, and maximization do not preserve that guarantee for the aggregate monitor. The subtraction is intended to distinguish excess error from anticipated noise. This is a heuristic control signal, **not a calibrated hypothesis test or an estimate of source truthfulness**. A real environmental change can also activate it, appropriately prompting diagnosis.

The pseudocount `nu` matters: it allows old, unsupported discrepancies to decay even when a source supplies no fresh readings. That decay indicates weaker recent evidence, not restored reliability. Preserve unresolved hypotheses in memory until observations justify revision. The floor `eta` keeps a diagnostic component in the objective but does not guarantee exploration if the model assigns identical predictions to all hypotheses.

### New domain-specific acquisition rule

For feasible actions, propose:

```math
\begin{aligned}
S_t(a)&=
\frac{\displaystyle I_t(Z;Y_a)
       +\lambda g_t I_t(H;Y_a\mid Z)}
     {\displaystyle 1+
       \alpha_E\frac{e_a}{R^E_t}+
       \alpha_B\frac{b_a}{R^B_t}+
       \alpha_A\frac{m_a}{R^A_t}+
       \alpha_D\frac{\delta_a}{T-t}},\\
a_t^*&=\operatorname*{arg\,max}_{a\in\mathcal F_t}S_t(a).
\end{aligned}
\tag{3}
```

**Equation 3 is the proposed new equation for the paper:** an error-conditioned, resource-normalized modification of information-gain acquisition. Its individual ingredients are established; the application-specific combination and its measured consequences are the proposed contribution.

| Symbol | Meaning |
| --- | --- |
| `I_t(Z;Y_a)` | Expected information about the environmental state. |
| `I_t(H;Y_a conditioned on Z)` | Additional information about the explanation after accounting for the state; this avoids simply adding two overlapping marginal information scores. |
| `lambda >= 0` | Maximum relative weight on diagnosis. |
| `g_t` | Evidence-dependent weight from Equation 2, computed without hidden labels. |
| `e_a, b_a, m_a` | Energy units, bandwidth units, and active-measurement allowance consumed by the request. |
| `R_t^E, R_t^B, R_t^A` | Remaining amounts of the corresponding resources. |
| `delta_a` | Expected arrival delay in decision epochs. |
| `T-t` | Remaining decision horizon. |
| `alpha_E, alpha_B, alpha_A, alpha_D` | Nonnegative intent weights; start with all four equal to one. |
| `F_t` | Requests that are available, affordable under every individual cap, and expected to arrive by the horizon, plus `wait`. |

Reject infeasible actions **before** scoring. A positive cost with zero remaining resource is infeasible; define a zero-cost/zero-resource ratio as zero. At `t = T`, issue no new request. `wait` and previously observed sample IDs have zero information gain. For equal scores, prefer lower energy, then lower delay, then the declared action order. Preserve nondominated feasible alternatives using the information components and resource costs, and log the components used for each selection.

The equation is intended to direct scarce measurements toward distinguishing causes after unexplained forecast failures. It does not automatically distrust the surprising source. All explanations, including genuine environmental change, compete in the same probabilistic model.

Required checks and ablations are:

- With `lambda = 0`, Equation 3 reduces to resource-normalized world-state EIG.
- With `lambda = 1` and `g_t = 1`, it reduces to resource-normalized joint EIG. This is the principal acquisition-rule control.
- With equal denominators, that fixed-joint control ranks actions by Equation 1 for `Theta = (Z,H)`.
- With identical conditional outcome distributions, information gain is zero even if predictive entropy is high.
- If the explanation is already determined by the world state, `I_t(H;Y_a conditioned on Z) = 0`; the gate cannot change the ranking through that term. The method can add value only where conditional diagnostic uncertainty remains.
- No received data implies `g_t = eta`; unavailable or duplicate readings never become free evidence.
- Replacing source acquisition age with zero, removing the excess-noise subtraction, fixing the gate, and shuffling provenance must each be independently configurable.

Start development with `lambda = 1`, `h_half = 8` epochs, `nu = 1`, and `eta = 0.1`. Estimate `kappa` from nominal development histories, initially their 95th percentile of the maximum source discrepancy. This does not confer a 5% false-alarm guarantee because observations are dependent and repeatedly inspected. Limit tuning to a declared six-setting grid over `lambda` in `{0.5,1,2}` and `h_half` in `{4,8}`; keep the other choices fixed unless a documented implementation failure requires a pre-test revision. Select using development decision error subject to the genuine-change margin, then freeze everything.

## Required methodological comparison

The named external comparator is **BED-LLM adapted to asynchronous collection**. The official code supports local GPU models and exposes multiple acquisition strategies. The inspected upstream revision is `476d6df917d7b91ad8869667192b06a2e0f22b80`; preserve its MIT license when using source. Keep a pinned source snapshot without a nested Git repository. [Official code and revision](https://github.com/DeeproChoudhury/BED-LLM/tree/476d6df917d7b91ad8869667192b06a2e0f22b80)

Prepare the comparator in two steps:

1. Validate the upstream acquisition calculation and hypothesis-filter interface on saved probability tables and a small native 20 Questions smoke run using local models. This checks the implementation; changing the backbone does not reproduce the paper's reported benchmark scores.
2. Replace the question/answer environment with the sensor-request interface. Keep diverse hypotheses, consistency filtering, nondeterministic likelihoods, and EIG selection. Use the same observation records, source descriptions, time-indexed hypothesis vocabulary, and resource masks as the proposed method. Enumerate the small action menu instead of asking the LLM to invent sensor actions.

Document each domain adaptation in `baselines/bed_llm_adaptation.md`. In particular, record hypothesis handling, time semantics, noisy-answer filtering, empty-pool behavior, window length, and any difference between the article and the pinned code. The repository's optional log-probability filter has a configurable rejection threshold and fallback behavior; select and freeze the noisy-domain setting during development, and fail or explicitly record unsupported probability extraction rather than silently changing algorithms. [Upstream filtering documentation](https://github.com/DeeproChoudhury/BED-LLM/blob/476d6df917d7b91ad8869667192b06a2e0f22b80/README.md)

Publish both the original EIG ranking within the common feasibility mask and a stronger resource-normalized version. The latter prevents a claimed benefit from being explained solely by adding a cost denominator. Neither receives the proposed attributed error ledger or gate. Label both as **domain adaptations**, and identify the actual backbone; do not present their results as the authors' original experiments.

The full BED-LLM comparison establishes application-level performance against a previous approach. The fixed-joint control below separately isolates Equation 3, because it shares the proposed system's belief construction, likelihood interface, memory, and cost normalization.

## Experiment matrix

### Primary experiments

Retain the four regimes from the research description: stable, genuine change, sensor drift, and false reports. Use 64 decision epochs and the same resource ceilings and hidden intervention schedule. Plan for 40 held-out world seeds per regime, with a separate development split of 12 seeds per regime. Balance the affected source and the direction of change.

| Configuration | Memory and collection rule | Main comparison |
| --- | --- | --- |
| J raw | Raw observations and forecasts; fixed joint EIG with Equation 3's denominator. | Explicit feedback versus raw history. |
| J aggregate | Pooled forecast-error summary; same fixed joint rule. | Original primary memory comparator. |
| J attributed | Source-linked error ledger; same fixed joint rule. | Original memory hypothesis; acquisition control with `g = 1`, `lambda = 1`. |
| J prose | Same ledger facts serialized as controlled prose; same fixed joint rule. | Representation versus information content. |
| J shuffled | Permuted error-to-source links; same fixed joint rule. | Correct attribution versus a misleading memory. |
| Fixed probing | Predeclared feasible collection schedule; the same LLM forecasts the world state. | Adaptive collection versus ordinary exploration. |
| BED adapted | Upstream-derived belief/filter procedure and EIG ranking. | Required prior-method comparison. |
| BED normalized | Same adapted BED procedure, divided by Equation 3's cost denominator. | Stronger comparison controlling for resource normalization. |
| Proposed | Attributed memory and Equations 2–3. | Full proposed solution. |

This is **nine configurations × four regimes × 40 seeds = 1,440 episodes**, or **92,160 decision epochs**. These are planning counts; final sample size depends on prospective precision and throughput estimates before the held-out split is opened.

Prespecify three comparisons: J attributed versus J aggregate for memory; Proposed versus J attributed for the equation; Proposed versus BED normalized for the application-level improvement. Report BED adapted as well, irrespective of which baseline looks stronger. Adjust inference across these confirmatory comparisons, rather than selecting a favorable comparator after testing.

Paired worlds use pre-generated potential readings indexed by seed, source, acquisition time, and request type. Actions reveal a subset of those readings. Shared seeds must not accidentally produce different worlds because policies consume random-number streams in different orders. Never expose unrequested readings, true source-health labels, or intervention times to an agent.

Keep model revision, raw-history window, retention policy, resource caps, and probability interface fixed in the mechanism arms. Prose formatting uses no additional generation call. The upstream-derived baseline may require more hypothesis-filter or likelihood passes; allow the work its algorithm needs and measure it. Equal sensing budget is not a claim of equal inference compute. Add a prespecified compute-ceiling comparison on a subset if the full algorithms have substantially different costs.

### Robustness and mechanism experiments

Use Proposed, J attributed, and BED normalized as the mandatory trio for stress tests. Allocate 20 new paired world seeds per prespecified setting. Do not multiply every factor into a large factorial study; change one stress factor at a time and then run one deliberately combined condition.

| Stress or ablation | Settings and purpose |
| --- | --- |
| Missing or late evidence | 0%, 20%, and 40% loss; separately add arrival jitter while keeping acquisition timestamps. Test whether stale discrepancies drive incorrect diagnosis. |
| Collection resources | Scale energy and bandwidth ceilings together by 0.5, 0.75, and 1.0; retain the active-measurement cap. Measure performance against both ceilings and actual expenditure. |
| Repeated exposures | Five corruption-and-recovery cycles, with memory retained within each episode. Compare per-cycle error and forgetting; independent episodes start with fresh memory. |
| Diagnostic dependence | Replace independent D noise with a shared latent disturbance affecting D and a routine source, at mixing probabilities 0, 0.25, and 0.5. Identify the boundary of the independence assumption. |
| Unrepresented failure | Inject an unannounced response-lag change or a two-source fault absent from the initial single-source hypothesis vocabulary. Permit the common unresolved hypothesis but provide no fault label. |
| Equation components | Set `lambda = 0`; fix `g = 1`; remove age decay; remove the expected-noise subtraction. Compare against the full rule with the same beliefs and costs. |
| Provenance mechanism | At the same saved observation state and budget, replay the next decision with correct, masked, and shuffled provenance. These are mechanism probes, separate from full trajectory performance. |
| Generic exploration | On the unrepresented-failure subset, apply the same 5% uniform feasible-request exploration to Proposed and BED normalized. Test whether a generic coverage fix explains the difference. |
| Combined stress | 20% missing readings, 0.75 resource scale, and a source fault. Declare this combination before observing test performance. |

A noisy-source control should verify that high outcome entropy alone does not make a source desirable. No-change and genuine-change episodes remain necessary in every experiment that supports a robustness claim. Minimum coverage for Figures 3–5 is the three-point resource sweep, 20% missing readings, five repeated exposures, diagnostic dependence at 0.5, one unrepresented failure with and without shared exploration, and the combined condition. Additional missingness, jitter, and intermediate-dependence settings are optional extensions. Freeze any reduction before their evaluation results are examined; retain the minimum evidence needed for each required figure.

## Outcomes and evidence standards

Retain mean world-state Brier score over the 24 epochs after the event as the main outcome. Evaluate at every epoch, including waits and exhausted budgets. The corruption strata receive equal weight. Report absolute paired effects, relative effects, and confidence intervals clustered by world seed; timesteps and repeated cycles are not independent replicates.

For the original memory comparison, keep the practical 15% Brier-improvement target. For the equation and named-method comparisons, report superiority intervals and effect sizes separately; do not inherit the 15% target as an assumed result. A broad robustness claim also requires the upper confidence bound on loss in stable and genuine-change conditions to stay below the prespecified 0.02 Brier margin. Use a declared multiple-comparison procedure, such as Holm-adjusted paired tests with corresponding adjusted intervals for confirmatory claims.

Secondary outcomes are restricted mean recovery time with nonrecoveries included, false fault attribution, incorrect confident decisions, resource usage, source-selection frequency, probability calibration, invalid outputs, trace replay agreement, and inference latency and energy. Define the recovery threshold and confidence-duration rule on development data. For unequal realized spending, provide budget sweeps and matched-expenditure summaries alongside fixed-horizon results; neither alone identifies the other tradeoff.

For same-history decision probes, the evaluator may compare one-step consequences using simulator counterfactuals. Such values stay in evaluation artifacts and never enter the agent prompt or acquisition score. Mark model-estimated gain and evaluator-measured improvement as distinct quantities in plots.

The application-level success claim requires improvement over BED normalized, an isolated contribution from Equation 3 or an explicitly narrower claim, and acceptable genuine-change performance. If the equation adds no benefit beyond attributed memory, report that finding and retain the equation as an evaluated proposal rather than describing it as a robustness advance. Report worse conditions and failed runs in the main results.

## Five required figures

Each figure must answer a research question, combine complementary panels, and remain legible at the final LNAI print size. Use consistent method colors, line styles, source labels, units, and intervention markers across the paper. Define abbreviations in captions. Export vector PDF and SVG plus a 300-dpi PNG preview, with embedded fonts and a color-vision-safe palette. Use Matplotlib or an equivalent standard plotting library, not image generation for scientific results.

### Figure 1 Method and information boundaries

**Question:** How do committed forecasts, delayed evidence, and the new equation produce an auditable collection decision?

- Panel A: the complete loop from asynchronous sources to the frozen LLM, forecast ledger, error monitor, feasible options, action selection, and later arrivals. Show the evaluator and hidden truth outside the agent's information boundary.
- Panel B: a time diagram for sources A–D showing acquisition, forecast commitment, request, and arrival. Include a stale observation and a delayed diagnostic request.
- Panel C: the two components of Equation 3, the error gate, and the separate hard resource masks. Mark which values are generated, measured, or computed.
- Panel D: a small structured decision record showing a selected option, a feasible alternative, and an infeasible alternative with a constraint-based explanation. Use a labeled illustrative record during development; use a recorded run in the final paper.

**Artifacts:** `figures/fig01_method.*`, `figures/data/fig01_trace.json`, and `analysis/plot_method.py`. The caption must distinguish the proposed mechanism from validated results and explain why historical forecasts cannot be rewritten.

### Figure 2 Main performance and specificity

**Question:** Does the proposed method reduce error after corruption without mishandling genuine change?

- Panels A–D: world-state Brier score versus epochs relative to the event in sensor drift, false reports, genuine change, and stable episodes. Stable episodes use their hidden pseudo-boundary.
- Show Proposed, BED normalized, J attributed, and J aggregate with common axes and paired-bootstrap uncertainty bands. Place all nine methods in an adjacent effect-size summary or the accompanying results table instead of crowding every trajectory panel.
- Add compact panel annotations with the paired post-change effects and the genuine-change noninferiority margin where applicable. Report the number of independent worlds and explain whether bands are pointwise or simultaneous.

**Artifacts:** `figures/fig02_performance.*`, `figures/data/primary_trajectories.parquet`, `figures/data/paired_effects.csv`, and `analysis/plot_performance.py`. Preserve the pre-event region and show unsuccessful recovery; no cropped axes that hide failures.

### Figure 3 Recovery and resource tradeoffs

**Question:** What collection and inference costs accompany any improvement?

- Panel A: the fraction of episodes not yet recovered versus elapsed post-change time, including right-censored episodes and counts at risk.
- Panel B: mean post-change Brier score versus the three collection-budget scales, with paired intervals and actual expenditure annotated separately.
- Panel C: a scatter or frontier plot of decision error against measured GPU seconds per episode; marker shape distinguishes memory and acquisition variants. Show uncertainty rather than implying a universal Pareto frontier from a few points.
- Panel D: diagnostic requests per episode and time to the first diagnostic request, separated between corrupted and healthy/genuine-change cases. This reveals unnecessary checking.

**Artifacts:** `figures/fig03_tradeoffs.*`, `figures/data/recovery.csv`, `figures/data/resource_metrics.csv`, and `analysis/plot_tradeoffs.py`. Keep dimensionless sensing costs, simulated time, real inference latency, and measured GPU joules in separately labeled panels or axes.

### Figure 4 Mechanism and equation ablations

**Question:** Are the improvement and the timing of diagnostic actions attributable to correct error memory and the new acquisition rule?

- Panel A: a paired-effect forest plot for structured versus aggregate memory, structured versus prose memory, shuffled provenance, fixed joint acquisition, and the full new rule. Include zero and the relevant practical margin.
- Panels B–C: aligned source-error heatmaps, `g_t`, explanation probabilities, and collection actions from a reproducibly selected representative episode. Show the independent reading that supports or refutes the suspected cause.
- Panel D: decompose the competing action scores into world information, conditional diagnostic information, gate weight, and normalized cost at the decisive epoch. Connect the plotted scores to the replayable decision record.

**Artifacts:** `figures/fig04_mechanism.*`, `figures/data/ablation_effects.csv`, `figures/data/representative_trace.json`, and `analysis/plot_mechanism.py`. Choose the episode by a rule fixed beforehand, such as the world nearest the median paired effect, and include the worst-effect case in the supplement. Episode narratives illustrate mechanisms; aggregate ablations establish their measured effect.

### Figure 5 Robustness and limits

**Question:** Where does the method remain useful, and where do its assumptions fail?

- Panel A: a method-by-stress heatmap of paired Brier differences against BED normalized, covering missing evidence, budget reduction, diagnostic dependence, and the combined condition. Mark intervals that include zero and display sample sizes.
- Panel B: recovery time or post-event error across five repeated exposures, with world-clustered intervals. Keep the same source and timing scales across cycles.
- Panel C: false fault attribution in healthy and genuine-change cases as missingness or delay increases.
- Panel D: performance under an unrepresented failure, with and without the shared exploration control. Show unresolved hypotheses and nonrecoveries explicitly.

**Artifacts:** `figures/fig05_robustness.*`, `figures/data/stress_effects.csv`, `figures/data/repeated_exposures.csv`, and `analysis/plot_robustness.py`. Include deteriorating conditions; do not report only settings where the proposed method wins.

All plotting tables must be derived from immutable run records. Each figure gets a manifest containing the source-run IDs, analysis commit, aggregation settings, and data checksum. An empty or failed experiment must prevent publication of its result panel, rather than silently yielding a fabricated or incomplete chart. Figures 1–5 are required main-paper outputs; move extended diagnostics to a supplement if page space is tight.

## Implementation work packages

Paths below are planned artifacts relative to `metacognitive_collection/`, not files already implemented.

| Package and target dates | Implementation and artifacts | Exit criterion |
| --- | --- | --- |
| 1 Specification, November 25–27 | `configs/scenario.yaml`, `schemas/decision.schema.json`, `docs/information_boundary.md`, `docs/method_lineage.md`; fix time semantics, candidate types, costs, metrics, and literature-to-method mapping. | Every agent input is classified; no evaluator-only field can enter the prompt; the equation and baseline adaptations have explicit definitions. |
| 2 GPU runtime, November 27–28 | `runtime/`, dependency lock, model revision, device checks, structured generation, and binary-logit extraction. Keep environments and caches in the remote study tree. | CUDA-only model placement and numerical kernels verified; full-length test records fit VRAM; throughput and malformed-output rate measured. |
| 3 Simulator and records, November 28–30 | `src/simulator.py`, `src/records.py`, `src/constraints.py`, event queue, paired potential outcomes, and immutable forecast IDs. | No premature observation access; sampling order cannot change hidden worlds; duplicate and delayed readings are handled correctly. |
| 4 Baselines and method, November 30–December 2 | `baselines/bed_llm/`, adaptation notes, `src/memory.py`, `src/acquisition.py`, and all nine configurations. | Upstream EIG agrees with the GPU calculation on identical probability tables; equations pass limiting-case checks; every option set replays from logs. |
| 5 Development and freeze, December 2–4 | Development pilots, sample-size and throughput analysis, `preregistration.md`, immutable seed manifests, prompts, and configuration hashes. | Enough precision for the planned claims or an explicit exploratory scope; test seeds sealed; no remaining method tuning. |
| 6 Primary runs, December 5–9 | All required paired regimes and methods; checkpointed run folders and hardware telemetry. | Complete declared coverage, including failures; no selectively rerun unfavorable outcomes; corruption and genuine-change comparisons available. |
| 7 Robustness, December 10–12 | Prespecified stress conditions, repeated exposures, and same-history probes. | Required robustness claims have direct evidence; reductions in scope were fixed before inspecting their results. |
| 8 Analysis and figures, December 13–15 | `analysis/`, exported figure data, Figures 1–5, and a results table with adjusted inference. | Every plotted point traces to runs; censoring, seed clustering, and cost accounting checked. |
| 9 Paper and audit, December 16–21 | `paper/main.tex`, bibliography, captions, limitations, anonymized PDF, and submission source archive. | All five figures legible at print size; comparisons and Equation 3 explained; claims agree with results and logs. |
| 10 Submission preparation, December 22 | Recheck official instructions, validate the final PDF and source package, and record checksums. | Files ready for submission; any external submission follows the user's instructions. |

Use meaningful verification for the scientific implementation: probability normalization and information identities; forecast-before-observation ordering; timestamp conversion; paired-world invariance; resource exhaustion; censored recovery; and replay equality. GPU numerical checks should include constructed cases of a noisy uninformative source, an informative source, and mutually indistinguishable failure hypotheses.

## GPU schedule and reproducibility

Use the connected RTX PRO 4500 Blackwell and start with the frozen `Qwen/Qwen3-8B` configuration in the research description. Inference, batched simulation, information calculations, and numerical analysis run on CUDA. CPU work is limited to tokenization, orchestration, validation, file handling, and rendering. No classifier or learned collection-policy training is introduced.

Keep one model loaded and batch independent episodes or likelihood queries. Isolate prompts and memory by run ID. Interleave method execution in a seeded order to limit timing and hardware drift effects, while measuring per-decision latency on a separate, standardized load setting. A saturated batching server's queue time must not be presented as intrinsic model latency.

At 92,160 epochs and a provisional 768 generated-token ceiling per principal decision, the primary matrix allows approximately **70.8 million output tokens**. Decoding alone would take about **98.3 hours at 200 aggregate output tokens/second**, or **196.6 hours at 100**. These are arithmetic estimates, not measured throughput. Native baseline filtering, batched likelihood scoring, prefill, development runs, and robustness experiments add substantial work; token count alone does not estimate them reliably.

Benchmark complete episodes for each method before the December 4 freeze. Reserve an additional 20% runtime allowance for infrastructure failures and fixed-policy reruns, and estimate stress-test cost separately. If the schedule is infeasible, reduce optional sweeps or the context/batch configuration during development, then recalculate precision. Preserve the named comparison, equation ablation, genuine-change control, and five-figure evidence requirements. Do not reduce only a slow or unsuccessful comparator after seeing its test outcomes.

Checkpoint at episode boundaries and save pending requests, RNG state, resource balances, forecasts, and memory if an episode is resumable. An interrupted episode resumes exactly or reruns from the same declared seed under a documented failure policy. Preserve the initial failure record. Keep model failures in the analysis using the predefined `wait` fallback and last valid state forecast; infrastructure outages are reported separately.

Maintain `runs/<run_id>/` with configuration and prompt hashes, model/tokenizer revisions, environment lock, world/decoding seeds, raw outputs, probability tables, decisions, costs, and evaluator-only outcomes in a separate record stream. Keep weights, caches, environments, and bulk runs out of Git with a study-local ignore file. Commit source, compact manifests, figure data needed to reproduce published charts, and manuscript sources on `main`; do not push.

## Manuscript allocation and claim review

Use approximately one page for the problem and contribution, one for related work, three for the method and equations, two for benchmark and protocol, three for results, and two for limitations and references. Adjust the allocation to accommodate the five figures and the official template rather than shrinking text or labels below legibility. The method section must distinguish the published acquisition principle from Equations 2–3 and state the adaptations required for the sensor setting.

Before drafting the abstract, answer four questions from the actual results: Did attributed memory help? Did the new equation add value? Did the complete method improve on the named prior approach at matched sensing budgets? Did that improvement survive genuine changes and the specified stress tests? Claim only the supported answers, and report the inference cost and failure boundary alongside any improvement.
