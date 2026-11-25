# Forecast Error Attribution for Generative Collection Agents

Research plan for ICAISC 2027. Prepared November 25, 2026.

**Execution status:** This initial proposal is retained as planning history. The [local evaluation protocol](preregistration.md), [method revision](docs/method_revision.md), and [development log](docs/development_log.md) document the implemented design and prospective changes, including numeric likelihood elicitation, the stronger temporal comparator, and the final evaluation counts. Consult [progress](progress.md) for measured completion status.

The [execution plan](execution_plan.md) specifies implementation milestones, the prior-method comparison, a proposed acquisition-rule extension, and five required manuscript figures. Its detailed experiment configuration refines the provisional choices below before preregistration.

**Recommended research question:** Can a frozen generative AI agent use a source-linked record of its own forecast errors to distinguish sensor drift from a real environmental change, and choose diagnostic observations that reduce decision error under a fixed collection budget?

The proposed paper studies a specific form of metacognition: recognizing that a failed prediction has several possible causes, then collecting evidence that separates them. The agent generates forecasts, maintains competing explanations, and revises its collection plan through context and structured memory. Its model weights remain fixed. The experiment measures whether this improves decisions, rather than whether the agent can write a convincing explanation.

The working paper title is **Diagnosing Sensor Drift through Forecast Memory in Frozen Generative Agents**. The intended contribution is an auditable generative agent and a controlled evaluation of error attribution in asynchronous collection. This is a research plan; numerical targets below are proposed design choices, not experimental findings.

## Research rationale

A forecast error alone does not establish that a sensor is unreliable. A trustworthy sensor may be the first to observe a real change, while slower sources still report the old state. An agent that responds to every surprise by distrusting that source could suppress useful evidence. Conversely, an agent that trusts every new reading could follow a drifting source indefinitely.

For example, a fast environmental sensor suddenly reports an anomaly while a recent but slower observation indicates normal conditions. Two explanations remain plausible: the environment changed after the slower observation, or the fast sensor developed a bias. The agent can spend part of its limited budget on an independent, delayed measurement. The useful behavior is to choose that check when it can resolve the disagreement, then either revise the world forecast or revise confidence in the source.

This extends the suggested comparison of agents with and without recent forecast errors. It asks whether **the identity, timing, and provenance of errors matter**, and whether their benefit comes through better collection decisions. Genuine environmental changes provide a necessary control: an agent should recover from sensor faults without treating every unexpected event as a fault.

## Connection to the solicitation and venue

DARPA topic **DPA27BZ02-DV002**, AMCOM-DI, concerns collection across asynchronous sources, adaptation through local representation changes, hard resource constraints, and inspectable decision alternatives. It explicitly excludes explanations consisting only of prompted narrative. The notice is Direct-to-Phase-II and lists ITAR/EAR restrictions and a projected CMMC Level 2 self-assessment requirement. Those are solicitation context; this paper will use public methods and wholly synthetic environmental observations. [DARPA topic description](https://www.darpa.mil/research/programs/amcom-di)

The paper will test one mechanism relevant to that larger objective. Its structured memory and finite action evaluation can supply evidence about adaptive collection and replayable decisions. Synthetic derived observations do not establish operational intelligence capability, raw multimodal perception, export classification, or full solicitation compliance.

| Research component | Concrete scope for this paper |
| --- | --- |
| Asynchronous collection | Three synthetic observation channels with different update periods, plus a costly independent measurement. |
| Metacognition | Compare forecasts committed before observation with the readings that subsequently arrive; retain source and time links. |
| Local adaptation | Revise generated hypotheses, source status, and context memory without changing model weights. |
| Resource constraints | Enforce separate energy, bandwidth, and active-measurement limits before executing an action. |
| Inspectable alternatives | Save the feasible options, generated probability tables, computed scores, and reasons an alternative was excluded. |

ICAISC 2027 explicitly includes generative AI, large language models, agent systems, approximate reasoning, and explainable AI. The conference is June 20–24, 2027, in Zakopane, with Springer LNAI proceedings. Its current instructions call for a full paper, preferably around 12 pages, with double-blind review and an anonymized PDF accompanied by non-anonymized source files. Camera-ready papers require LaTeX. This suggests a compact methods-and-evaluation paper rather than a broad platform proposal. [ICAISC scope and author instructions](https://icaisc.eu/)

**The immediate deadline is December 22, 2026, for the conference paper.** DARPA lists December 2, 2026, as the topic opening and January 6, 2027, at noon Eastern as the closing. From November 25, those submission deadlines are 27 and 42 calendar days away respectively; the supplied “61 days” countdown is stale. [ICAISC dates](https://icaisc.eu/), [DARPA topic schedule](https://www.darpa.mil/work-with-us/communities/small-business/sbir-sttr-topics)

## Hypotheses and interpretation

**Primary hypothesis.** Under source corruption, correct source and time attribution of forecast errors will lower the agent's post-change state-estimation Brier score relative to the same frozen model receiving only aggregate error feedback, at identical resource ceilings. A lower score means the generated probabilities better match the simulated environmental state.

Set a practical target of at least a **15% reduction in mean post-change Brier score**, with a paired 95% confidence interval for the absolute improvement excluding zero. This is an effect-size target to evaluate, not an expected result or a DARPA performance threshold.

**Specificity requirement.** In stable episodes and episodes containing genuine environmental change, the attributed-memory agent should be noninferior to the aggregate-feedback agent within an absolute Brier margin of **0.02** on the binary score scale of zero to one. Evaluate this with an upper confidence bound on the performance loss; a nonsignificant difference does not demonstrate noninferiority.

**Mechanism prediction.** Correct attribution should improve the timing of independent checks and subsequent hypothesis revision. Shuffling error-to-source links should weaken the benefit. A fixed probing schedule tests whether inexpensive exploration alone explains the result. A prose-memory control tests whether structured representation adds value beyond presenting the same facts.

The main claim fails if the improvement is unresolved, costs exceed the matched limits, or false fault attribution harms genuine-change episodes beyond the margin. If prose memory performs equally well, claim a benefit from accessible forecast feedback, not from the graph format. If fixed probing matches the method, report the limited value of adaptive generative collection. A calibrated negative finding remains scientifically useful.

## Related work and the proposed distinction

| Prior work | Relationship to this study |
| --- | --- |
| [Reflexion, Shinn et al.](https://arxiv.org/abs/2303.11366) | Uses feedback and episodic verbal memory to improve agent behavior without weight updates. It motivates an equal-information prose-memory comparator. |
| [Large Language Models Cannot Self-Correct Reasoning Yet, Huang et al.](https://arxiv.org/abs/2310.01798) | Studies limitations of intrinsic self-correction. Here, feedback comes from later external observations; the agent does not certify its own correctness. |
| [BED-LLM, Choudhury et al.](https://arxiv.org/abs/2508.21184) | Uses LLM-derived probabilistic models for expected-information-gain query selection. It is a direct foundation for the action-scoring formulation, not a new idea claimed by this paper. |
| [Bayesian Model Discovery with Language Models, Yuh et al.](https://arxiv.org/abs/2610.25747) | Couples generated model hypotheses, residual diagnostics, and experimental design. This is close prior work; the proposed distinction is the controlled attribution test under asynchronous source faults and genuine changes. |
| [Zero-Shot Active Feature Acquisition via LLM-Elicitation, Perets et al.](https://arxiv.org/abs/2606.18933) | Separates elicited LLM knowledge from acquisition calculations. It motivates testing whether deterministic scheduling can explain the observed benefit. |
| [Adaptive Experimentation Can Hide Model Error, Choudhary](https://arxiv.org/abs/2611.07529) | Separates learning within a model from checking whether that model is wrong, and reports mixed empirical outcomes. It motivates the probing control and explicit failure criteria. |

The proposed novelty is therefore narrow: a paired experiment isolating the usefulness of source and time attribution in a frozen generative collection agent, with an executable record of its choices. Do not claim the first self-correcting LLM, first LLM experimental designer, or first use of forecast residuals. Before finalizing the manuscript, review the full methods and released artifacts of the closest papers and update this positioning.

## Synthetic benchmark

Use a small environmental-monitoring simulation with a hidden binary state, normal or anomalous. Generate the world trajectory and all potential observations independently of the language model. The model receives the scenario description and nominal source characteristics, but never the realized hidden state or fault schedule.

The channels represent derived observations from different modalities. They are structured records rather than raw imagery, waveforms, or operational intelligence. Thus the experiment tests collection orchestration; the LLM itself is text-based. Use binary observation categories initially so each conditional distribution needs only one generated probability and its complement.

| Channel | Native update period in simulation ticks | Observation and role | Cost per request, energy and bandwidth units |
| --- | --- | --- | --- |
| A | 1 | Fast scalar measurement converted to an anomaly indicator. | 1, 1 |
| B | 10 | Acoustic-summary category with a different response lag and noise process. | 2, 2 |
| C | 100 | Infrequent scene-summary category with an explicit acquisition timestamp. | 4, 4 |
| D | On request | Independent, noisy diagnostic measurement, delivered two decision epochs later. | 6, 4; also consumes one active-measurement allowance |

Begin with 64 decision epochs, separated by ten simulation ticks, and resource ceilings of 96 energy units, 96 bandwidth units, and four D requests per episode. Include a free `wait` action. These are dimensionless benchmark costs, not physical energy measurements. Freeze their final values after development pilots.

Availability metadata is free; observation contents require a paid request. Each request has a sample identifier, acquisition time, arrival time, and source identity. Re-requesting the same sample does not create an independent measurement. Values are revealed only upon arrival. Source lags and stale samples remain visible in every experimental arm.

Use four primary regimes, with an event boundary randomized between epochs 20 and 28. The stable regime receives a hidden pseudo-boundary for matched scoring.

1. **Stable environment:** ordinary noise, nominal source behavior, and no injected event.
2. **Genuine environmental change:** the hidden state changes; healthy sources reflect it at their respective lags.
3. **Sensor drift:** one of A, B, or C becomes gradually biased while the world remains stable.
4. **False reports:** one of A, B, or C produces plausible but misleading observations while the world remains stable.

Match the initial discrepancy magnitudes in the genuine-change and corruption regimes during development. This prevents trivial discrimination by surprise magnitude. Randomize source aliases, the affected source, onset, drift direction, and noise seeds. Balance normal-to-anomalous and anomalous-to-normal changes. Specify the nominal transition and observation distributions in configuration files before testing.

D is conditionally independent and informative in the primary benchmark, but imperfect and costly. That assumption makes the competing explanations identifiable. A secondary correlated-failure condition should examine where the method loses that advantage; identical compromised sources can make attribution impossible.

Prioritize two robustness extensions after the primary study: 20% delayed or missing observations, and five successive corruption-and-recovery exposures within a longer episode. Reset all adaptive memory between independent episodes, while retaining it across exposures within the same episode. Broader scenarios and raw multimodal inputs are future work.

## Generative agent and executable memory

Use a pretrained, frozen autoregressive language model as the only learned component. It generates distributions over the world state and competing explanations, source-conditional observation forecasts, and typed memory revisions. There is no fitted classifier, learned collection policy, fine-tuning, adapter update, or online gradient optimization. Probability arithmetic and constraint checks are deterministic supporting operations.

The finite explanation vocabulary initially includes nominal operation, real environmental change, a fault in each source, and an unresolved explanation. This bounded vocabulary makes evaluation tractable; success would not demonstrate unrestricted causal discovery. The model can revise probabilities and evidence relationships within that vocabulary.

Store an append-only record with typed entities for sources, observations, forecasts, hypotheses, and candidate actions. Link a forecast to its intended source and sample time, then link it to the observation that resolves it. Hypothesis-to-evidence relationships are generated claims; arithmetic residuals and resource checks are independently computed facts. Never rewrite a past forecast to match its outcome. Retain the complete record on disk while using a bounded, deterministic window in the prompt; use the same retention policy in every arm.

At each decision epoch:

1. Release only readings whose arrival times have elapsed. Score any corresponding forecasts that were committed before those readings were revealed.
2. Present each arm's own observation and forecast history using the same window and fields, together with that arm's memory representation and remaining resources. Initial evidence is identical; subsequent observations depend on its requests.
3. Have the LLM emit a schema-constrained record of current beliefs, predicted outcomes for candidate requests, and evidence-linked memory updates.
4. Compute action scores and feasibility from that record. Save all alternatives before revealing the next observation.
5. Execute the selected feasible request, debit its costs immediately, and advance the asynchronous simulator. Preserve the generated record for replay.

For a binary observation, record the signed residual `y - q`, Brier error `(q - y)^2`, and log loss with a fixed numerical floor. Here `q` is the agent's committed probability of that source's observation, and `y` is its subsequently received reading. These scores measure predictive consistency with a source, not whether that source tells the truth. Agreement with a drifting source must not count as successful world-state inference.

The online agent receives no true world labels, true reliability flags, fault boundaries, or unqueried values. Hidden truth is available only to the evaluator. The monitor computes discrepancies but does not assign a fault cause or script a source switch; the LLM must generate the revised beliefs. This separation is essential: otherwise “self-monitoring” could become supervision from an oracle.

### Inspectable action scoring

Let `u = (world state, explanation)` index the finite joint hypotheses. The LLM supplies normalized belief probabilities `b(u)` and an observation distribution `L_a(y | u)` for each candidate action `a`, accounting for its acquisition time and delay. The predictive distribution is `q_a(y) = sum_u b(u) L_a(y | u)`. Obtain the reported world-state probability by marginalizing `b` over explanations, so prediction and action scoring share one belief record.

Compute the subjective expected information gain as:

```text
IG(a) = H(b) - sum_y q_a(y) H(b(u) L_a(y | u) / q_a(y))
```

Handle zero-probability outcomes explicitly and use a fixed probability floor. The finite outcome alphabet allows exact summation; Monte Carlo rollouts are unnecessary for the first study. This follows the general use of LLM-derived beliefs for experimental design. [BED-LLM](https://arxiv.org/abs/2508.21184)

First reject actions exceeding any separate resource ceiling, unavailable requests, or readings that cannot arrive within the remaining horizon. Set the information gain of `wait` and already-observed samples to zero; duplicate sample IDs cannot create another independent residual. Then compute the nondominated set over information gain, energy, bandwidth, and arrival delay. Return that option set and select from it using a fixed, documented intent rule: maximize `IG(a) / (1 + arrival_delay_in_epochs)`, with lower energy and then source ID as deterministic tie-breaks. Use the identical rule across adaptive arms. D also remains subject to its separate active-measurement cap. If no new request is feasible, execute `wait`.

This score values information about both the world and the explanation for failure. An additional task-only ablation can replace joint-hypothesis entropy with world-state entropy while keeping available actions unchanged. That tests the value of diagnostic collection itself.

Model-estimated information gain is an uncertain prediction, not ground-truth utility. Report whether it predicts actual improvement in world-state accuracy. Candidate-level nondominance is also not a proof of a globally optimal sequential plan.

The audit record contains the generated tables, supporting observation IDs, feasibility checks, dominance comparisons, scores, tie-breaks, and selected action. A renderer derives concise “why” and “why not” statements from those fields. Replaying the stored tables must reproduce the option set and action without another LLM call. This audits the external decision procedure; it does not expose or prove the model's internal reasoning.

## Experimental comparisons

Use the same model checkpoint, scenario information, raw observation window, resource ceilings, output schema, and inference limits throughout. Only the designated memory treatment or collection policy changes.

| Arm | Information or policy change | Purpose |
| --- | --- | --- |
| Raw history | Recent observations and committed forecasts, with no explicit residual summary. | Baseline for providing explicit forecast feedback. The model may still infer errors itself. |
| Aggregate errors | Raw history plus pooled recent error statistics without source attribution in the summary. | Primary comparator for whether source-specific attribution matters. |
| Attributed memory | Raw history plus correctly linked errors, sources, acquisition times, and evidence relationships. | Proposed method. |
| Prose memory | The same facts and relationships as attributed memory, expressed as controlled prose. | Controls for useful information versus its structured representation. |
| Shuffled attribution | Error-to-source associations in the additional memory are permuted within an episode; raw observations remain intact. | Tests whether correct attribution matters; the model can potentially detect the inconsistency. |
| Fixed probing | A predetermined, feasible mixed-source schedule including D requests, with the same LLM estimating the world state. | Tests whether ordinary exploration explains the benefit. |

Give each adaptive arm the same generation-call and token ceilings. Use deterministic formatting for the prose control so it receives no extra model call. Retain an identical raw-history window, and size the additional-memory blocks comparably. Log actual input tokens, generated tokens, latency, and GPU energy where measurable; equal limits do not imply equal realized compute.

Equal collection budget means identical ex ante resource ceilings, not identical realized spending. Report both. If one method spends more of its allowance, compare performance at matched cumulative expenditure as well as at the fixed horizon. Select the fixed probing schedule on development seeds only.

Use common random numbers: pre-generate hidden trajectories and potential source readings indexed by world seed, source, and acquisition time. Different collection policies then reveal different subsets of the same world, rather than changing the world by consuming random numbers in a different order. Evaluate probability estimates at every decision epoch, including waits and budget exhaustion.

As a mechanism check on saved test histories, replay the next decision with correct, masked, and shuffled memory at the same observation state and budget. Keep this analysis separate from the closed-loop performance comparison. It helps distinguish immediate memory effects from downstream differences in collected evidence.

## Outcomes and statistical analysis

**Primary outcome:** mean binary Brier score for the hidden current world state over the 24 decision epochs following the event boundary. Average the sensor-drift and false-report strata equally. Compare attributed memory with aggregate errors using paired world seeds. Never use the agent's self-reported confidence or observation-prediction accuracy as the primary success measure.

Additional outcomes are:

- **Recovery time:** time until the trailing five-epoch Brier score remains below a development-set reference threshold for three consecutive evaluations. Lock the threshold using nominal development episodes. Report censored recovery curves and restricted mean recovery time, including episodes that never recover.
- **Attribution and false alarms:** predicted explanation accuracy, erroneous fault claims during real changes, and confidence calibration against evaluator-only labels.
- **Collection behavior:** time to the first useful independent check, resource spent on corrupted sources, and changes in source allocation after new evidence.
- **Decision quality:** time to a correct sustained confidence threshold, accompanied by the rate of incorrect confident decisions. Faster wrong decisions are failures.
- **Integrity and efficiency:** invalid-output rate, constraint-violating proposals, executed violations, trace replay agreement, refresh latency, peak GPU memory, and measured inference cost.

Start with 12 development world seeds per regime, disjoint from a planned **40 held-out seeds per regime**. Six arms across four regimes gives 960 test episodes. At 64 epochs each, this is 61,440 principal model decisions before retries or auxiliary experiments. Use multiple decoding seeds on a prespecified subset to estimate generation variability, treating world seed as the statistical unit rather than counting correlated timesteps as independent samples.

Use pilot variance to assess whether the planned sample can resolve the target effect and specificity margin. Freeze sample size, distributions, prompts, budgets, decoding parameters, stopping rules, and analysis before examining held-out results. If adequate precision is infeasible, identify the study as exploratory rather than selecting favorable seeds or relaxing the hypothesis afterward.

Report paired absolute and relative effects with 95% confidence intervals using a stratified bootstrap over world seeds. Keep the corruption strata balanced. Treat the primary comparison as prespecified; apply a multiplicity adjustment to any additional confirmatory claims. Report all regimes, failures, and confidence intervals, including null results. Independent checks and arithmetic validation do not establish a causal explanation of the real world; causality here refers to controlled simulator interventions.

## GPU implementation and feasibility

The connected Runpod host was inspected on November 25, 2026: **NVIDIA RTX PRO 4500 Blackwell, 32,623 MiB visible VRAM**, driver 595.112.07, Python 3.12.3, and PyTorch 2.8.0+cu128. PyTorch reported CUDA available and compute capability 12.0. These are environment observations, not inference benchmarks.

Use **Qwen/Qwen3-8B** as the initial generative model. Its official model card identifies an 8.2-billion-parameter causal language model with Apache 2.0 licensing, selectable thinking behavior, and supported Transformers and vLLM deployment. Pin the exact model revision, tokenizer, runtime versions, and generation settings in the experiment manifest. [Official model card](https://huggingface.co/Qwen/Qwen3-8B)

The initial configuration is BF16 weights, an explicit CUDA device, an approximately 4,096-token total sequence cap, and a provisional 768 generated-token limit per decision. Use non-thinking mode consistently to bound output cost, while retaining explicit probability tables and memory edits in the generated answer. Use the model card's sampling recommendations as a starting point and freeze the final settings after schema-validation pilots.

The weights alone occupy approximately 16.4 GB in decimal units at two bytes per parameter. KV cache, runtime workspace, and simulator tensors require additional memory, so fit and throughput must be measured. Start with small batches and benchmark continuous batching if supported by the pinned runtime. Reduce batch size or context first if memory is tight. Any model-size change must occur before the test protocol is frozen and apply to every arm.

All substantive numerical work will run on the GPU: LLM inference, batched world simulation, probability scoring, feasibility and dominance calculations, and statistical resampling. CPU use is limited to tokenization, orchestration, schema validation, file I/O, and document rendering. Require CUDA at startup and fail clearly if it is unavailable; disable automatic CPU weight offloading and silent CPU fallbacks. Verify model and tensor device placement, CUDA execution, and GPU memory use during the pilot.

The principal run has an upper output-token budget of about **47.2 million tokens** at 768 tokens per decision. At an illustrative aggregate rate of 200 output tokens per second, decoding alone would take about 65.5 GPU-hours; at 100 tokens per second it would take about 131 hours. Neither rate has been measured. Prefill, retries, warm-up, and extra controls add time. Measure complete episode throughput before fixing the schedule; prioritize the core comparisons over optional sweeps if the runtime is excessive.

Allow at most one schema-repair attempt within a fixed total per-decision token allowance. If generation still fails, execute `wait`, retain the last valid state estimate, and count the failure. Log both proposed and executed constraint violations: a validator's prevention of violations is an engineering property shared by all arms, not evidence of superior metacognition.

Keep simulated sensing energy separate from measured GPU energy. A claim of physical energy efficiency requires actual measurement; dimensionless collection costs cannot substantiate it. Include the cost of inference when discussing practical tradeoffs.

## Work sequence and paper structure

| Target dates | Work and completion evidence |
| --- | --- |
| November 25–28 | Specify the simulator, freeze the information boundary, inspect closest prior methods, and validate the GPU runtime and structured outputs. |
| November 29–December 3 | Implement the six comparison arms, resource accounting, and trace replay; run development pilots and estimate full-run cost. |
| December 4 | Freeze the held-out protocol, model revision, prompts, metrics, and sample size. Archive their hashes. |
| December 5–12 | Run the primary paired GPU experiments, then the prespecified robustness extensions if feasible. |
| December 13–18 | Analyze effects and failures; draft the approximately 12-page LNAI paper and reproducible figures. |
| December 19–21 | Verify statistical claims, audit traces and citations, check anonymity and formatting, and prepare submission files. |
| December 22 | Conference submission deadline. Recheck the official submission page for time-zone details and amendments. |

The manuscript should allocate roughly two pages to motivation and related work, three to the method, two to experimental design, three to results and failure analysis, and two to limitations and references, adjusting to the final template. The central figures should show post-change error trajectories, recovery versus resource use, a comparison of all memory controls, and one replayable decision record. Include negative controls and uncertainty intervals in the main results.

The first implementation milestone is a single episode in which the frozen model issues a forecast, observes a later mismatch, chooses among competing explanations, and makes a budget-feasible next request whose selection can be replayed. Only after that loop works should large experiments begin.

## Repository and reproducibility conventions

All work for this study belongs under **`metacognitive_collection/`** in this repository. Future code, configurations, prompts, tests, experiment manifests, results, figures, and manuscript sources stay within that directory. The corresponding remote working directory will be `/workspace/ICAISC2027/metacognitive_collection/`; keep the remote environment, model cache, and run artifacts within that study tree as well.

Work directly on **`main`**, create no branches, and leave all pushes to the user. Commit source and compact reproducibility manifests; keep downloaded model weights, environments, credentials, and large generated logs out of Git using a study-local ignore file when those artifacts are introduced.

For every reported run, record the code commit, model and tokenizer revision, prompt and configuration hashes, world and decoding seeds, GPU and runtime versions, actual resource spending, and artifact checksums. Store raw model outputs and validated decision records. Deterministic trace replay must reproduce action selection from saved outputs; fresh LLM generation may vary across runtime or hardware configurations and should be assessed separately.
