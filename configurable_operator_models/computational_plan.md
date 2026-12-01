# RunPod Computational Plan for Configurable Operator Decision Models and Replayable Decision Traces

Prepared December 1, 2026. **Status: implementation specification, not an existing implementation or completed experiment.** Start with [the research plan](research_plan.md), which defines the civilian application, equations (1) and (2), hypotheses, and four required empirical figures. No RunPod connection has been supplied in this session, and no compute instance has been started.

The deliverable is a conference-sized study of paired response distillation for synthetic municipal public works dispatchers. All inference, training, simulation, data processing, statistical analysis, figure generation, and generative evaluation must run on RunPod. The local workstation is for source editing, documentation, Git, and small static checks only. There are no human evaluators or human-in-the-loop experiments.

## Execution contract for the next session

1. Read both plans and inspect the current Git state. Continue on `main`; do not create a feature branch. Preserve unrelated work and the sibling studies.
2. Use the RunPod connection supplied by the user. Confirm the actual GPU, memory, CPU allocation, persistent mount, and usable disk before choosing batch sizes. Do not put credentials, SSH keys, tokens, or connection files in Git.
3. Implement the small simulator, operator interface, trace recorder, and comparison methods. Run a bounded development pilot on RunPod.
   Establish the prior-method lineage first: record each source, retained mechanism, adaptation, and associated comparison. The relational-distillation and probabilistic-tree controls below are required, not optional weak-baseline substitutes.
4. Freeze configuration ranges, data splits, model revisions, prompts, teacher sampling, hyperparameter budgets, metrics, sample sizes, and decision rules before accessing test results. Save a compact protocol with a hash and commit it on `main`.
5. Execute independent, restartable stages; retain complete evidence off Git. Report unsuccessful hypotheses and invalid runs as well as successful ones.
6. Build four empirical figures and the manuscript from measured data. Perform generative audits of claims and figures, supported by executable checks. Commit compact sources and summaries on `main`. The user performs the final push and conference submission.

No purchase, deployment, push, or conference upload is part of this planning task. When execution is requested, use the provided service within the agreed resource envelope; the estimates below are planning limits rather than a statement of current pricing or permission to expand resources indefinitely.

## RunPod resources and current model choices

Target one GPU with approximately 48 GB VRAM, at least 8 vCPUs, 32–64 GB RAM, and about 150 GB of persistent storage. A 24 GB GPU is a fallback after a small quantization and batch-size pilot; do not silently change precision between methods. Larger GPUs are optional, not a requirement. Serve large models sequentially so the study does not depend on simultaneous multi-model residency.

| Role | Initial candidate | Work and constraint |
| --- | --- | --- |
| Generative teacher and explanation renderer | [Qwen/Qwen3.5-9B](https://huggingface.co/Qwen/Qwen3.5-9B) | Public current-generation model; text-only structured sampling for this task |
| First auditor; separate reference-family sensitivity probe | [google/gemma-4-12B-it](https://huggingface.co/google/gemma-4-12B-it) | Blinded semantic evaluation; a separate prompt and dataset for the reference sensitivity check |
| Second auditor | [mistralai/Ministral-3-8B-Instruct-2512](https://huggingface.co/mistralai/Ministral-3-8B-Instruct-2512) | Independent family and rubric execution; verify hardware support for the published precision |
| Learned operator | Small shared candidate encoder plus short-history GRU and joint action-delay head | Approximately 0.5–3 million parameters; trained on GPU from scratch |
| Lightweight simulations | Batched tensor queue and a small event-driven crew simulator | GPU batching where helpful; bounded CPU work on the Pod |

These model repositories and cards were checked on December 1, 2026. Pin a concrete revision and tokenizer hash during setup, not the moving `main` revision. Verify model licenses, available serving support, and structured-output behavior at that revision. If a candidate is unavailable, substitute before protocol freeze and record the reason. Do not upgrade a model after seeing its test scores.

Use a compatible pinned PyTorch and Transformers stack. Prefer vLLM for batched teacher generation if the exact model and structured-output features work in the pilot; otherwise use batched Transformers generation with the same recorded decoding policy. Use bounded JSON outputs, short shared prompts, prefix caching where supported, and no unnecessary long reasoning transcripts. Start with a 2,048-token input cap and 192 generated tokens for teacher records; use up to 256 tokens for audit records. Record truncations as failures.

Use persistent storage for all irreplaceable evidence. RunPod distinguishes Pod volume disks, which disappear on Pod termination, from network volumes retained independently; see [storage types](https://docs.runpod.io/pods/storage/types) and [network volumes](https://docs.runpod.io/storage/network-volumes). Verify the actual mounted storage type instead of assuming `/workspace` is durable. Keep a separate verified copy of the evidence archive before releasing a Pod. Model caches can be redownloaded; generated reference outputs cannot be reconstructed reliably from a seed alone.

## Small implementation structure

Create this structure incrementally; this plan does not ask for empty placeholders or hundreds of files:

```text
configurable_operator_models/
  research_plan.md
  computational_plan.md
  .gitignore
  pyproject.toml                 # pinned install and CLI entry point
  src/operator_models/           # a small number of focused modules
  configs/                      # protocol, scenarios, profiles, model revisions
  prompts/                      # teacher, renderer, and auditor templates
  tests/                        # consequential behavioral and replay checks
  results/tables/                # compact CSV figure data and uncertainty summaries
  results/manifests/             # hashes, counts, environment, exclusions
  paper/                        # LaTeX, bibliography, selected vector figures
```

Keep large files in a task-specific directory on persistent RunPod storage, for example `/workspace/operator_models_evidence/`, **outside the checkout**. Put model caches, public-data extracts, teacher generations, checkpoints, raw traces, audit packets, and delivery archives there. The local project `.gitignore` also protects common bulk directories if they are accidentally created within the checkout.

Use typed schemas with explicit versions:

| Object | Minimum fields |
| --- | --- |
| Observation | scenario and decision IDs, simulation time, delivered evidence IDs/times, visible request and crew features, missingness and age, available action IDs |
| Profile | immutable profile ID, proficiency, distraction burden, latency preference, priority weight, information regime, policy version |
| Decision | input hash, action ID, delay category, joint probability array when available, sampler seed/record, model and prompt hashes, validity status |
| Trace | input evidence references, proposal and executed action, intervention IDs and definitions, base/intervened predictions, equation (2) vectors, event sequence, fallback reason |
| Evaluation | world/profile/method/model-seed IDs, reference replicate, task metrics, failures, elapsed time, token counts, audit result IDs |

Expose `reset(seed, scenario)`, `observe()`, `candidate_actions()`, `apply(action, delay)`, and `export_events()` through a simulator adapter. The operator only sees the observation schema. Keep the true world state and evaluator-only fields in separate objects; prohibit their serialization into teacher, student, or renderer inputs. Auditor access to future events must be explicitly tagged as retrospective and must not leak back into decision generation.

## Lightweight stochastic benchmark

Use a 128-minute synthetic episode with at most 64 requests, three crews, four coarse regions, and 32 scheduled decision opportunities at four-minute intervals. A decision delay is sampled from `{1, 2, 4, 8}` simulated minutes. If a decision is still pending, skip the next opportunity and record that condition without querying a model. No episode requires more than 32 teacher calls. Define completion events, action execution, and new observations in a fixed order when timestamps tie.

Generate arrivals from a bounded ordinary/burst mixture. Service and travel durations have positive, bounded stochastic distributions. The pilot sets their scales to produce both idle and congested episodes; freeze them before testing. Include noisy reported urgency, stale updates, and missed information. Use a half-minute time grid in Environment A; let Environment B process event times directly. The resulting differences are part of the portability test and must not be hidden by tuning against its test cases.

| Environment | Implementation and purpose | Size limit |
| --- | --- | --- |
| A: service queue | Batched PyTorch arrays for requests, crews, pending actions, and observations; no road network | 128–512 simultaneous worlds if memory allows; at most 256 half-minute steps per world |
| B: regional crews | Small SimPy or equivalent event loop with region travel and delayed crew messages | At most four Pod CPU workers; no geographic routing or physical flow solver |

A shared menu offers wait, a status-update request, and up to six feasible crew-request assignments. Candidate construction may use only currently visible information. Randomize display order with a recorded independent stream, while retaining stable action IDs. Count unfinished and omitted-from-menu requests in the outcome denominator. Log raw proposals before the execution guard so that violations are not concealed by fallback behavior.

Separate physical constraints from soft service policies. A shared physical guard prevents double-booking or incompatible assignment. Rules such as “verify an old report before dispatch” can be violated by a proposal and are scored as such. Store both proposed and executed behavior. Never credit the learned model for a constraint enforced identically by every adapter.

Use separate random streams for arrivals, service times, observation noise, profiles, and operator sampling. Key exogenous draws by world/event/request IDs, rather than consuming one mutable RNG stream whose alignment breaks after different actions. Share exogenous randomness between methods and paired configurations; keep reference-generation draws independent. The world is stochastic, while saved event and model-output records allow exact discrete replay within each adapter.

### Public-arrival replay

Use the official [NYC 311 metadata endpoint](https://data.cityofnewyork.us/api/views/erm2-nwe9.json) to confirm fields and current category vocabulary. During planning, `unique_key`, `created_date`, `complaint_type`, `descriptor`, `borough`, and `closed_date` were confirmed. Fetch only `unique_key`, `created_date`, `complaint_type`, `descriptor`, and `borough`; exclude closed dates, exact addresses, coordinates, and free-form personal information.

Bound the extraction to April–September 2026 and at most 50,000 rows of public works categories selected from the metadata and a small development query. Use April–June for workload fitting, July for development, and August–September for held-out replay. Freeze the category mapping before test extraction. Prefer drainage, debris, and street/tree obstruction categories where the actual vocabulary supports them; do not invent labels absent from the source.

Choose 20 held-out day blocks by a seeded rule fixed before examining model outcomes. Preserve within-block timing up to a documented global time scaling and deterministic thinning to the episode limit. Do not select only dramatic storms or only days favorable to the method. Report exclusions, retained fractions, and time scaling. Assign synthetic deadlines, urgency, service times, and crew resources separately. Resample uncertainty by original day, not by individual request. If this bounded source is unusable, retain the synthetic study and explicitly remove the public-replay claim; do not relabel invented arrivals as real data.

## Data separation and experiment inventory

Build distinct registries for training worlds, development worlds, held-out synthetic worlds, and public day blocks. All histories, profile variants, paraphrases, and interventions derived from a world stay in its split. Split before generating labels. Student checkpoints and teacher prompts can use development information only.

Train and tune on Environment A only. Construct its training histories with a fixed mixture of the numerical rule operator and random feasible exploration; this needs no extra generative rollouts. Summarize the last four observation/action records and the current visible queue in a shared bounded representation. Teacher and student receive the same facts and policy meanings. A service-rule identifier must have a documented feature encoding; do not claim zero-shot interpretation of arbitrary new prose by the small student. Use B's tiny adapter-conformance fixtures for software checks only, and freeze its evaluation scenarios before testing. Both adapters use the same final model hashes and feature normalization.

Select approximately 24 training, eight development, and eight held-out profile combinations using a seeded coverage design over three levels per configurable axis. Ensure individual levels occur in training while reserving joint combinations for test; label genuine extrapolation tests separately. Profiles are assigned before rollout and never inferred from subsequent successes. The primary local pairs change proficiency, distraction, latency preference, or priority weight. Information masking and rule changes are separate secondary interventions.

The initial bounded inventory is:

| Stage | Cases and repetition | Maximum generative calls |
| --- | --- | ---: |
| Pilot | At most 600 short calls on development-only worlds | 600 |
| Training pairs | 1,200 matched pairs from about 200 worlds; two members; four independent samples/member | 9,600 |
| Development pairs | 200 pairs; two members; eight samples/member | 3,200 |
| Held-out local probes | 150 pairs from 50 new worlds in each adapter; two members; 16 samples/member | 9,600 |
| Closed-loop synthetic reference | 2 adapters × 30 fixed test worlds × 4 profile settings × 2 operator replicates; at most 32 decisions/episode | 15,360 |
| Public-arrival reference | 20 day blocks × 4 profiles × 2 replicates; at most 32 decisions/episode | 5,120 |
| Cross-family reference probe | 150 fixed probe pairs; two members; eight samples/member | 2,400 |
| Explanation renderings | 400 fixed decision records × 2 explanation conditions | 800 |
| Blinded trace audits | 400 records × 2 explanation conditions × 2 auditors | 1,600 |
| Auditor challenge set | 100 uncorrupted and 100 corrupted packets × 2 auditors | 400 |

This is **48,680 scheduled calls including the pilot**, before separately counted retries and final figure/claim audits. Reserve a ceiling of 55,000 total calls. Teacher records have a 192-token output cap; all scheduled calls together have a conservative output-token ceiling below 10 million using the teacher/auditor caps above, before the reserve. Log actual input and output token totals, including failures. Never interpret the table as a requirement to consume the maximum.

Of the 300 test probe pairs, assign 120 per adapter equally across the four numeric controls and 30 per adapter to secondary information/rule interventions. The 120 numeric pairs in A define H1; the 120 in B are the separate transfer replication. Preselect the 30 closed-loop worlds per adapter from the test registry without outcome-based selection. In closed loops use a nominal profile and three predeclared variants: increased distraction; lower proficiency plus slower preference; reduced information plus altered service priority. These compound contrasts are scenario tests, not estimates of a single factor's causal effect.

Execute cheap learned and numerical models on at least the same episode IDs as the reference. Larger student-only ensembles may estimate throughput and stress response, but must not be presented as extra independent reference comparisons. Use three training seeds for neural models and retain all three. Train uncertainty is not multiplied into a fictitious sample count of independent worlds.

Reference sampling estimates the model's actual stochastic output distribution. Do not substitute its self-reported confidence for sampled probabilities. Select a fixed decoding policy during the pilot, retain failed generations, and keep smoothing and fallback rules identical across methods. Use the same raw reference outputs for both full and ordinary distillation. For training, stratify batches by pair and configuration axis so rare controls are not overwhelmed by nominal cases.

## Comparators and ablations

| ID | Method | Purpose |
| --- | --- | --- |
| R | Configurable stochastic priority/queue rules with sampled delay | No generative actor or teacher; transparent low-cost alternative with all exposed knobs |
| C | Conditional multinomial action model plus conditional delay model, fitted to the same reference samples | Checks whether a small conventional learned model explains the gain |
| D | Neural joint action-delay model trained with ordinary distillation and the same prior/dynamic controls as `P` | Main matched comparator, equation (1) with `lambda = 0`; an application of the controllable-simulation principles |
| K | Distance-wise relational-distillation adaptation on the same action/delay response representation | Mandatory prior-method comparator; distinguishes signed configuration responses from relational distance matching |
| BT | Probabilistic decision tree fitted to the same joint action-delay samples | Mandatory compact-model control; tests whether a simple executable model already suffices |
| P | Identical neural model with paired response distillation | Proposed method |
| T | Frozen generative operator called directly at decisions | Expensive synthetic reference, not human ground truth |

The generative/no-generative comparison concerns the operator, since all experimental auditing still uses generative AI. A numerical rule model may be sufficient for some uses; report this if it occurs. Do not score a rule model against its own generator and use that result to claim human realism.

Required ablations are `P` versus `D`, a shuffled-pair version of `P`, and record-only versus ledger-conditioned explanations. Keep pair endpoints, data volume, initialization seeds, architecture, and training steps matched for `P`, `D`, and `K`. Shuffle correspondence within compatible action schemas for the negative control, preserving marginal sample exposure.

Allocate the same bounded development search to `P`, `D`, and `K`: at most six configurations each, evaluated on a predeclared score combining joint predictive loss and response error. Select one shared architecture in the pilot; tune ordinary distillation's learning rate and regularization within that architecture. For `P`, explore a small fixed `lambda` grid, such as `{0.1, 0.3, 1.0}`, with two learning-rate settings. Give `K` an equivalent coefficient/rate search. Tune `BT` over at most six depth/minimum-leaf settings. Freeze selection and train the three final seeds for the neural methods. No test-driven expansion of the search.

### Required implementation of the prior-approach comparisons

Implement `K` from the distance-wise mechanism in [Relational Knowledge Distillation](https://arxiv.org/abs/1904.05068), consulting the [authors' project and code links](https://cvlab.postech.ac.kr/research/RKD/). Apply its normalized pair-distance loss to `sqrt(W) * f(p)`, alongside the same joint cross-entropy, so action and delay blocks receive the same weighting as in `P`. Use the same registered configuration pairs with aligned action IDs. Document representation, pair selection, normalization, zero-distance handling, and loss coefficients. This is a domain adaptation of RKD-D; omitting the angle term must be stated rather than presenting it as a reproduction of the full RKD method.

For `BT`, use leaf-level joint action-delay frequencies with development-selected smoothing and the same input facts, candidate identity mapping, and physical masks. The [2026 tree-supervision paper](https://arxiv.org/html/2610.39775v1) motivates testing compact executable models, but its online rule growth, counterfactual recovery retirement, and robot-control task differ from this fitted control. Label `BT` accurately; do not claim to beat that complete published system. Likewise, `D` adopts prior/dynamic controls from [Controllable User Simulation](https://arxiv.org/html/2605.11519v2); it does not reproduce that paper's dialogue benchmark.

Before protocol freeze, compare equation (1) algebraically with finite-difference adaptations of [Sobolev training](https://papers.nips.cc/paper_files/paper/2017/hash/758a06618c69880a6cee5314ee42d52f-Abstract.html). Record equivalent terms and the remaining application-specific changes. An equivalent loss is inherited methodology, not an additional supposedly independent baseline or a novel objective. Preserve the contribution that can be tested: configuration-pair design, joint action/timing representation, executable traces, and civilian evaluation.

Store a small baseline manifest with paper/version, code commit when used, retained components, deviations, data access, training/tuning budget, and applicable claims. Check the adapted losses on small analytical examples and verify that all methods receive the same teacher records. `K` and `BT` require no new teacher calls; keep the 55,000-call ceiling and existing RunPod time envelope, budgeting their fitting in the pilot.

Choose `Bstar` before test access from `R`, `C`, `D`, `K`, and `BT`: retain candidates whose development cross-entropy is at most `CE_D + 0.05` nats, then select the lowest development response error, breaking ties by measured runtime. `D` is always eligible. Save the selection and all scores in the frozen manifest. Show all test comparators, including any that outperform the development-selected one.

The full loss uses joint categorical cross-entropy over at most 8 × 4 action-delay classes, plus the paired marginal response penalty. Equation (2) requires additional inexpensive student forward passes, not fresh teacher sampling. Generate human-readable text after execution for the fixed audit sample; the deployment artifact is a structured ledger even when natural-language rendering is disabled.

## Automated measurement and generative audit

Compute numerical metrics in code on RunPod; give those records to generative evaluators for independent interpretation and claim checking. All semantic ratings and adjudication are performed by models. No human labels or human tie-breaking enter the experiment.

| Evidence type | Measurements | Interpretation |
| --- | --- | --- |
| Predictive fidelity | Held-out joint cross-entropy, action total variation, delay-CDF error, profile response error | Agreement with a specified synthetic reference |
| Behavior diversity | Action entropy, conditional delay spread, configuration-effect distributions | Detects collapse to one idealized operator |
| Civilian outcomes | Fraction of due requests missed, priority-weighted unfinished work, crew idle fraction, queue length, proposal violations | Consequences inside the declared synthetic world |
| Trace correctness | Evidence/time validity, reproduced predictions, intervention signs/magnitudes, missing/invalid outputs | Executable correspondence of record and implemented model |
| Semantic auditing | Unsupported claims, policy consistency, abstention, inter-judge disagreement, challenge detection | Calibrated automated assessment, not human validation |
| Resources | Total and component wall time, episodes/second, tokens, peak VRAM, CPU worker time, archive size | Measured cost and feasible ensemble size |

For deadline misses, use requests whose declared deadline falls within the episode horizon; count those still uncompleted as misses. Report requests whose deadlines extend past the horizon separately and include all unfinished requests in the backlog metric. Do not drop congested, invalid, or timed-out episodes from denominators. Persist the exact metric definitions and units before test execution.

The application check compares profile-induced changes in miss fraction: for each fixed world and variant, subtract its nominal-profile result, then compare that contrast with the direct reference's contrast. Report absolute contrast error and bias by environment, plus uncertainty from reference repeats. Ordinary and proposed models use the same world/profile contrasts. A simulation gain means reproducing these effects more faithfully; it does not mean that simulated novice dispatchers must complete more jobs.

### Trace experiment and auditor calibration

Select 400 decision IDs from `P`'s first preregistered training seed by a deterministic, stratified rule over held-out worlds, adapters, and profiles before inspecting explanation quality. This compares two explanations of the same implemented operator, not different operators. For each, compute at most four registered evidence interventions. A decision is eligible for directional-claim evaluation if at least one intervention changes selected-action probability by at least 0.05 or mean delay by at least 0.25 simulated minutes. Freeze these thresholds and report the eligible fraction; if fewer than 100 cases qualify, H2 is inconclusive rather than quietly changing the test.

Produce two explanations per record using the same teacher-family renderer: one receives the observed record, the other also receives the intervention ledger. Both return a bounded schema containing evidence IDs, explicit intervention claims, and an optional abstention. Keep a common token cap and expose the same actual action and policy. Charge ledger construction and text generation to their respective cost accounts.

Both auditors see anonymized packets in randomized order and evaluate each condition independently. They can see the canonical intervention measurements when judging support, even when the renderer did not. For each auditor, define a failed case as any unsupported intervention claim or a missing/malformed/abstaining explanation on an eligible case. Report failed-case rates over **all eligible cases**, plus unsupported-claim rates among produced statements and coverage. This prevents a method from “improving” by making no claims.

Calibrate judges on the 200-packet challenge set: 100 clean packets and 20 examples of each of five corruptions—bad evidence ID, future timestamp, reversed effect, impossible assignment, and unsupported number. Use a separate development challenge set to tune prompts; keep the final challenge set held out. Require at least 85% corruption detection and at most 10% false alarms for each judge, with binomial intervals reported. A failed gate invalidates confirmatory semantic claims; keep the scores visible and retain executable metrics.

Preserve each judge's result, abstention, and disagreement. H2 support requires the stated improvement and coverage for both calibrated judges, alongside numeric trace checks. Agreement is not a substitute for external behavioral validity. The alternative reference-family probe measures whether conclusions depend on the main teacher; it is not a pooled new ground truth or an opportunity to replace the less favorable reference.

## Statistical analysis and failure rules

Use paired comparisons with a fixed 5,000-replicate cluster bootstrap on RunPod. Resample source worlds for synthetic experiments and original day blocks for public replay. Within selected clusters, account for repeated reference draws and average the three student-training seeds; show per-seed sensitivity separately. Preserve pairing across methods and configuration variants. Do not use tokens, within-episode decisions, or repeated generations as independent experimental subjects.

Report effect sizes, 95% two-sided intervals, and the prespecified one-sided bounds used for H1/G1. H1 is the contrast `mean(E_P) - 0.85 * mean(E_D)`; G1 is `CE_P - CE_D < 0.05 nats`. H1 and G1 form a conjunction evaluated in A, so both must pass. Apply the same contrasts separately to B and limit any transfer-benefit claim to its own evidence. For H2 test the explanation-failure-rate difference against `-0.10`; for H3 test the throughput ratio against `10`. If making confirmatory claims for both secondary H2 and H3, apply Holm correction to their two prespecified tests; use the larger of the two auditor-specific p-values for H2's conjunctive test. Report unadjusted effects as well. Display each adapter and the public replay separately rather than hiding failures in a pooled average.

To support improvement over the selected prior-approach comparator, additionally require Hprev: an upper one-sided 97.5% bound below zero for `mean(E_P) - 0.90 * mean(E_Bstar)` and below 0.05 nats for `CE_P - CE_Bstar`, using the same paired world bootstrap in A. The stronger headline is a conjunction of H1, G1, and these two bounds; success on one comparison cannot substitute for another. Report the transfer replication separately. Do not choose a different comparator after seeing test results or infer broad superiority from a win over only `D`.

The 30-world-per-adapter operational study is deliberately modest. Use the disjoint pilot to estimate interval width and choose the final inventory before freeze. The initial plan does not assert adequate power. If the main model difference remains uncertain, report it as uncertain; do not keep adding test cases until significance appears.

Before any H1 claim, check the fresh teacher's test/retest variation. Show a split-reference error floor by splitting its 16 samples per probe member into two groups of eight. This is a diagnostic, not a quantity subtracted to manufacture better results. Fit neither a profile nor a reference distribution using the held-out labels beyond the declared evaluation estimate.

Count invalid generations, timeouts, exhausted tokens, and repair attempts. Allow one schema-only retry under a frozen policy; preserve both outputs and charge both. If the result remains invalid, use the shared wait fallback and count the failure. An infrastructure failure may rerun the exact missing batch, identified in the manifest; a bad scientific outcome may not be rerun selectively. Test results never feed training or prompt revision under the same protocol version.

## Resource measurement and bounded schedule

Start with a development-only pilot capped at two GPU hours and 600 calls. Measure input/output throughput, full record validity, peak memory, queue simulation throughput, and CPU adapter time. Use those measurements to forecast the fixed inventory, including model loading and auditing.

Target roughly **24 GPU hours**, with a planning ceiling of **48 GPU hours** for the complete study. Aim for no more than **12 CPU core-hours** of simulation/analysis on the Pod, excluding CPU resources needed to host GPU inference. These are unmeasured estimates, not promises. If the pilot forecast exceeds the envelope, reduce the inventory prospectively, simplify secondary conditions, or use smaller batches/models before freeze. Preserve the primary paired comparison, both adapters, and all four result figures. Do not silently extend paid compute or remove an unfavorable completed condition.

| Stage | Planning allowance | Exit evidence |
| --- | --- | --- |
| Environment, implementation, pilot | 2–4 GPU hours | Working schemas, throughput forecast, correct small-world behavior |
| Teacher training/development generation | 3–8 GPU hours | Complete indexed labels and failure accounting |
| Model fitting and development selection | 1–3 GPU hours | Matched training budgets; frozen checkpoints |
| Held-out reference rollouts and probes | 5–16 GPU hours | Complete test manifest and raw outputs |
| Generative trace audits and sensitivity | 2–6 GPU hours | Both judge reports and challenge calibration |
| Analysis, figures, manuscript checks | Mostly Pod CPU; up to 3 additional GPU hours for model audits | Rebuilt figures, claim audit, manuscript package |

For efficiency, time complete episode batches after a warm-up, on the same Pod and common episode list. Use at least five independent timing blocks, synchronize GPU work at timing boundaries, and report batch-one latency separately from batch throughput. Include observation preparation, action sampling, fallback handling, and structured trace interventions. Report language-rendering cost separately because it is an optional offline step for all compact models.

Account for teacher-data generation and training in an amortization plot. If `C_off` is incremental offline cost and `c_T`/`c_P` are per-episode online costs measured on the same basis, the break-even ensemble size is `C_off / (c_T - c_P)` when `c_T > c_P`. If the denominator is nonpositive, report no observed break-even. Include consumed Pod time, storage, and retries in the financial estimate using the actual invoice rate; do not infer dollar savings from GPU kernel time alone.

The conference deadline currently leaves 21 days from this plan's date. A useful sequence is: implementation and pilot in days 1–3, freeze and labeling in days 4–6, training and tests in days 7–10, auditing and analysis in days 11–14, figures and manuscript in days 15–18, and packaging in days 19–20. Adapt the calendar to the actual start date and reconfirm [ICAISC's instructions](https://icaisc.eu/); avoid expanding into a journal-sized study.

## Restartable execution and verification

Use stage manifests and bounded shards rather than one long notebook. Each shard records input/configuration hashes, seed ranges, expected and completed counts, retries, output checksums, elapsed time, and a terminal status. Write atomically to a temporary file before marking complete. Resume only missing or explicitly infrastructure-failed shards. Checkpoint training at epoch boundaries and preserve the exact optimizer state needed for resumption.

The intended CLI below is a specification to implement, **not a set of existing commands**. Run it only on RunPod after installing the package:

```bash
python -m operator_models.cli preflight --config configs/development.yaml
python -m operator_models.cli pilot --config configs/development.yaml
python -m operator_models.cli freeze --config configs/protocol.yaml
python -m operator_models.cli label --split train --resume
python -m operator_models.cli label --split development --resume
python -m operator_models.cli train --methods C,D,K,BT,P,shuffle --resume
python -m operator_models.cli evaluate --protocol configs/protocol.yaml --resume
python -m operator_models.cli audit --protocol configs/protocol.yaml --resume
python -m operator_models.cli analyze --protocol configs/protocol.yaml
python -m operator_models.cli figures --protocol configs/protocol.yaml
python -m operator_models.cli package --protocol configs/protocol.yaml
```

Test consequential invariants before expensive generation: no future-state leakage; no action aliasing under menu permutation; exact event ordering at tied times; pending decisions; feasibility revalidation; correct unfinished-job denominators; paired loss reduction to ordinary distillation at zero coefficient; trace recomputation; and interrupted-shard resumption. Use tiny analytically checkable worlds and recorded outputs, rather than testing that code merely reproduces its own formulas. All experiment tests run on RunPod.

For saved-output replay, require identical action IDs, delay categories, and event order, and maximum floating-point prediction difference at most `1e-5` under the frozen numerical runtime. If a runtime cannot meet that tolerance, measure and declare a justified tolerance before freeze. Fresh language-model sampling is a separate repeatability check; never promise bitwise identical generations on different hardware.

## Figures, manuscript, and lean Git delivery

Implement four plotting functions corresponding to Figures 1–4 in the research plan. Save a compact tidy CSV for each panel and a figure manifest with metric definition, filters, count, code commit, and data hash. Plot actual uncertainty, failed runs, and baseline methods consistently. Use readable 8–10 point labels at final printed size, explicit units, panel letters, consistent method colors, and vector text. Avoid 3D plots and dense legends inside data panels.

Use a generative vision-capable auditor on RunPod to inspect rendered figures for cropped labels, unreadable text, misleading axes, missing conditions, and contradictions with source tables. A code check compares captions and reported numbers with those tables. Rebuild the paper from a clean source package on the Pod; do not rely on untracked local figures or fonts. All four empirical figures must be present even if an optional architecture or anecdotal figure is added.

Before the final manuscript, generative evaluators independently audit every claim against result IDs and the frozen decision rules. Keep a compact claim ledger recording supported, unsupported, and inconclusive statements. Include the absence of human validation and the distinction between public arrival data and synthetic outcomes in the paper itself.

Require the manuscript to contain the prior-work contribution table, the cited baseline objective before its extension, a main comparison table covering `R/C/D/K/BT/P/T`, and a figure explicitly showing ordinary, relational, and tree comparisons. Each improvement statement must identify its comparator, metric, effect size, interval, and evaluation setting. A faster student alone does not establish the added value of paired response distillation; the matched methodological comparisons must support that claim. Use the research plan's introduction and results ordering to keep the extension visible throughout the paper.

| Commit to Git | Retain off Git with checksum manifest |
| --- | --- |
| These plans, source, tests, locked dependencies, small configurations and prompts | Downloaded models, model checkpoints, environments and caches |
| Compact result CSVs, aggregate audit reports, seeds/split registry, hashes | Public-data extracts, complete teacher responses and raw traces |
| LaTeX and bibliography, selected vector figures and small previews | Large logs, per-case audit packets, intermediate figure renders |
| Reproduction instructions and artifact inventory | Full evidence archives, submission ZIPs, duplicate compiled PDFs |

Aim for less than 10 MB of new tracked project content, with individual files normally below 1 MB. These are project budgets rather than platform limits. Compress or simplify publication figures where necessary, while preserving complete source files. Raw evidence still needs durable retention; an ignored file that disappears with a Pod is not a reproducibility archive. Keep enough compact per-world results to regenerate statistics and figures without loading model weights.

Stage only explicit project paths, inspect the staged diff and size, and verify that no credentials or bulk outputs are included. Commit logical milestones on `main`; do not push. Do not rewrite existing history or alter completed sibling protocols. At handoff, record the last completed stage, exact next command, source commit, protocol hash, persistent artifact location without credentials, and any failed targets so a new session can resume accurately.

The finished research package must contain the tested operator model interface, both adapter demonstrations, matched-comparator results, equation ablations, generative audit calibration, four reproducible empirical figures, and a manuscript whose claims match the evidence. A null or partial result is acceptable; fabricated improvement or unreported test-driven redesign is not.
