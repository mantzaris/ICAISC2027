# Configurable Operator Decision Models with Generative Distillation and Replayable Traces for Civilian Constructive Test and Evaluation

Prepared December 1, 2026 for ICAISC 2027. **Status: prospective research plan; no experiments or results exist for this project yet.** Read this document first, then [the computational plan](computational_plan.md). Together they define a new study, independent of the completed studies elsewhere in this repository.

**Proposed paper title:** Configurable Operator Decision Models for Constructive Test and Evaluation of Municipal Dispatch through Generative Distillation.

**Civilian application:** municipal public works dispatch during bursts of drainage, road obstruction, and debris removal requests. The modeled operator decides which request to assign, whether to request an update, or whether to wait while crews are busy. The experiment represents a synthetic dispatcher with adjustable proficiency, workload, decision latency, service priorities, and information access.

**Research question:** Can a small learned operator model preserve the changes in a generative reference operator's action and timing distributions when these settings change, while producing verifiable decision traces and running much faster across scenario ensembles?

The proposed contribution is **paired response distillation**: train on matched observations under different operator configurations, and explicitly preserve the difference between their predicted behaviors. Ordinary imitation can match average decisions while smoothing away the very differences that a test analyst wants to study. A second contribution makes traces executable: explanations refer to measured changes under specified information interventions, with evidence identifiers and replay records.

**Paper emphasis:** build explicitly on existing controllable simulation and distillation methods. Identify what is inherited, what is changed, and which matched experiment establishes the added value. A new civilian setting or a newer language model alone is insufficient evidence of methodological improvement.

The intended improvement is more accurate and less expensive **simulation of configurable behavior**, including imperfect behavior. Maximizing completed jobs is not the training objective: a model that silently turns every profile into an expert would be a poor operator simulator. All experimental interpretation and qualitative assessment use generative AI evaluators, supported by executable measurements; there are no human subjects, human raters, or human adjudicators.

**Keywords:** operator decision modeling; constructive simulation; test and evaluation; human behavior representation; configurable behavior profiles; generative AI; knowledge distillation; counterfactual interventions; decision traceability; uncertainty characterization; scenario ensembles; modular simulation integration.

## Solicitation and conference grounding

The government [SBIR topic page for MDA27BZ02-DV009](https://www.sbir.gov/topics/13095) describes a gap between detailed physical simulations and simplified operator representations. It calls for configurable behavior, repeated scenarios, modular interfaces, provenance, and evidence about uncertainty and limitations. Its description identifies a Direct-to-Phase-II prototype objective, although its category tag says “BOTH.” It lists a December 2, 2026 opening and January 6, 2027 closing date. On this plan's date, the latter is 36 calendar days away; the supplied “61 days” is an older countdown.

The [original DSIP topic PDF endpoint](https://www.dodsbirsttr.mil/topics/api/public/topics/02cddf2419624c9fbafde401a12be9d7_86733/download/PDF) and the agency portal returned HTTP 403 during research. The full government topic text was read in the **Text version** section of [the mirrored topic document](https://govtribe.com/file/government-file/mda27bz02dv009-mda27bz02-dv009-dot-pdf), separately from that site's AI summary. That text includes configurable experience, workload, latency, information and rules; technical objectives for integration and repeatable evaluation; and prior-feasibility expectations. It also lists ITAR/EAR language and projected CMMC Level 2 (Self). Those are solicitation metadata, not certifications or classifications established by this academic study. Recheck the original document before any bid submission.

This paper can demonstrate relevant methods and working evidence. It cannot, by itself, establish human behavioral validity, government-environment integration, accreditation, or fulfillment of the topic's complete feasibility requirements. Keep the research entirely civilian and use public data and synthetic worlds. The supplied fit score is discovery metadata, not a research metric.

The intended venue is the **26th International Conference on Artificial Intelligence and Soft Computing**, Zakopane, Poland, June 20–24, 2027. The [official ICAISC site](https://icaisc.eu/) currently lists December 22, 2026 for submission, double-blind review, an anonymized PDF accompanied by nonanonymized sources, and full papers preferably around 12 pages. Target 12 pages including references as a project budget, not an asserted hard conference limit. This is the conference already used by sibling projects, rather than the unrelated smart-cities conference with the same acronym. Reconfirm the deadline and submission requirements during packaging.

## Why this civilian analogue fits

The proposed public works setting preserves the decision-modeling problem with little physical simulation. Requests compete for finite crews. Reports arrive late, priorities can conflict, and a slow or overloaded dispatcher changes the queue even when crew capabilities are unchanged. The application needs heterogeneous synthetic operators for planning exercises, software testing, and sensitivity analysis.

The following is our proposed correspondence, rather than a claim that the solicitation specifies a civilian implementation:

| Requested capability | Civilian realization | Evidence the paper can produce |
| --- | --- | --- |
| Configurable operator representation | Dispatcher profiles set before an episode, plus evolving observable workload | Behavior curves across settings and unseen combinations |
| Decision latency and proficiency | Joint distributions over action and response-delay category | Calibration, diversity, and paired configuration effects |
| Rules and priorities | Public works service policy, crew compatibility, and priority weights | Proposed-action violations, execution checks, policy-change tests |
| Limited information | Delayed crew reports and masked request attributes | Information-boundary tests and intervention traces |
| Constructive scenario ensembles | Short stochastic queue and mobile-crew simulations | Paired outcome distributions and sensitivity estimates |
| Modular integration | One operator interface used by two small simulator adapters | Adapter conformance, unchanged model hash, replay results |
| Auditable decisions | Source-linked observations, probabilities, actions, timing, and measured interventions | Numeric replay plus blinded generative audit |

Use two related public works environments, not two unrelated application domains. Environment A is a batched service queue. Environment B adds region-to-region travel and asynchronous crew events through a small event-driven adapter. This tests portability without building a city-scale traffic, hydraulic, or infrastructure simulator.

## Scientific position and novelty boundary

Recent work makes a generic “LLM simulates people” paper insufficient. The following primary research directly shapes this study:

| Work | What already exists | Consequence for this project |
| --- | --- | --- |
| [Tennenholtz et al., Controllable User Simulation, 2026, v2](https://arxiv.org/html/2605.11519v2) | Identifies bias from controls inferred using complete trajectories and develops prior, dynamic, and policy-conditioned controls | Assign profiles before rollout; compute workload from the available prefix. Do not claim these causal-ordering principles as new. |
| [Ceder et al., Teaching a Tree to Recover, 2026](https://arxiv.org/abs/2610.39775) | Distills an LLM supervisor into a compact model using counterfactual replay | Cheap inference and counterfactual distillation alone are established. The distinction here is preserving configurable action-and-delay responses, not learning recovery rules. |
| [Mooney et al., Are LLM Agents Behaviorally Coherent?, revised 2026](https://arxiv.org/abs/2509.03736) | Tests consistency between agent profiles and behavior | Measure actual behavioral responses rather than accepting fluent persona descriptions. |
| [Seshadri et al., Lost in Simulation, 2026](https://arxiv.org/abs/2601.17087) | Finds substantial limitations in treating LLM users as human proxies | State explicitly that reference agreement and automated audits establish synthetic-model properties, not fidelity to actual dispatchers. |
| [Park et al., Relational Knowledge Distillation, 2019](https://arxiv.org/abs/1904.05068) | Distills relationships between examples using distance and angle losses | Require a distance-wise relational-distillation comparator; matching relationships is not new by itself. |
| [Czarnecki et al., Sobolev Training for Neural Networks, 2017](https://papers.nips.cc/paper_files/paper/2017/hash/758a06618c69880a6cee5314ee42d52f-Abstract.html) | Trains on target derivatives as well as outputs, including policy distillation | Describe equation (1) as an application-specific finite-difference extension; do not claim to invent sensitivity matching. |

The narrow proposed contribution is a **joint action-and-delay application of response-preserving distillation, an executable intervention trace, and a controlled portability experiment for civilian operator models**. The older papers establish the mathematical lineage; the implementation still uses current generative models and the recent controllable-simulation framework. Before freezing the protocol, inspect the closest papers' full methods and artifacts and search specifically for profile-conditioned behavioral distillation and latency-aware operator simulation. If a materially equivalent objective exists, cite it as the foundation and locate the contribution in the supported adaptation and experiments.

### What the study retains and extends

| Inherited approach | Retained capability | Proposed extension to test | Evidence required |
| --- | --- | --- | --- |
| Prior and dynamic controls from controllable user simulation | Profiles set before episodes; workload based on the observation prefix | Preserve the magnitude and direction of behavior changes when those controls vary | Ordinary conditional distillation `D` versus proposed `P`, with identical controls and observations |
| Conventional and relational distillation | A compact student learns from a common frozen teacher dataset | Align configuration-specific changes in named action probabilities and delay CDFs | `P` versus ordinary `D` and relational `K`, with the same student, samples, and search budget |
| Compact LLM supervision, exemplified by the 2026 tree work | Transfer expensive generative decisions to a cheap executable model | Represent distributions across configurations, including imperfect and slow decisions | A probabilistic tree control `BT` and the neural models on the same cases; do not call `BT` a reproduction of the robotics system |
| Model explanations and counterfactual checks | Preserve decisions, observations, and intervention definitions | Ground generated trace statements in replayed action-and-time effects | Record-only versus ledger-conditioned explanations, including failure rates and coverage |

The working hypothesis is that semantically aligned response vectors retain useful configuration effects that a generic relational loss may not retain as accurately. This is an empirical question: ordinary cross-entropy or relational distillation may already suffice. Keep causal controls, available information, and modern model versions equally strong in all applicable baselines.

Equation (1) must receive an explicit comparison with finite-difference/Sobolev objectives in the methods section. If they are equivalent under a choice of weights and coordinates, say so. The testable contribution then concerns the selection of operator interventions, action-and-delay representation, trace integration, and measured civilian evaluation benefit—not a new class of optimization objective.

The repository also provides local methodological foundations: [the metacognitive collection study](../metacognitive_collection/research_description.md) uses source/time-linked observations and recorded generative decisions, while [the analyst-guided collection study](../human_guided_collection/research_plan.md) motivates structured, provenance-preserving interventions. Reuse suitable observation-boundary, trace, and replay utilities with source commits and file hashes recorded. This project extends those practices to a learned configurable operator; its hypotheses, datasets, outputs, and figures remain independent evidence. Describe actual code reuse accurately in the paper and anonymize repository links for review.

## Experimental world and synthetic operators

Each episode represents a short public works shift with a modest number of arriving requests and three crews. Requests carry observable category, coarse region, reported urgency, report age, and eligibility information. Hidden service requirements, future arrivals, and future updates remain evaluator-only. Simulated deadlines and urgency weights are declared benchmark assumptions, not municipal standards.

The operator can assign a compatible free crew to a visible request, request a delayed status update, or wait. A shared candidate generator offers at most eight options, always including wait; all methods receive exactly the same candidate-generation rule. Backlog outside this menu remains in outcome accounting. The model also chooses a delay category before its action takes effect. Revalidate an action at execution time and log both the proposal and any fallback.

| Configuration | Proposed meaning | Boundary |
| --- | --- | --- |
| Proficiency | A synthetic low-to-high procedural competence setting | No demographic proxy or empirically calibrated human expertise claim |
| Workload | Current queue pressure plus independently assigned distraction burden | Record the dynamic value before each decision; never label it from later failure |
| Latency preference | Fast-to-deliberative response tendency | Learn a stochastic delay distribution, rather than inserting a different fixed delay and calling it a learned effect |
| Service priorities and rules | Urgency versus age weighting; verification-before-dispatch variants | Separate shared physical feasibility from soft policy preferences and proposed policy errors |
| Information availability | Observation-channel masking, age, and delayed updates | Enforce access in the observation broker; prompting alone is insufficient |

Profile names such as “novice” are shorthand for these declared settings. No real personnel profiles or personal data are used. Do not impose a universal rule that higher proficiency or faster decisions must improve every outcome; the experiments measure interactions and tradeoffs.

The main benchmark is freshly generated stochastic simulation. A small additional study uses arrival times, categories, and coarse borough labels from [NYC's public 311 service-request dataset](https://data.cityofnewyork.us/Social-Services/311-Service-Requests-from-2020-to-Present/erm2-nwe9/about_data). This is **public-arrival replay with synthetic dispatch**, not observed human decision data. Do not use closed dates as operator-action labels or claim that synthetic service outcomes were observed in New York. The computational plan fixes a bounded extraction and temporal split.

## Proposed method and equations

### Paired response distillation

Let \(x=(h,z,r,\mathcal A)\) contain the observation history available at the decision, current configuration, service policy, and candidate-action identifiers. The history contains only information delivered by that time. A frozen generative reference produces samples of \(y=(a,d)\), an action and one of four delay categories. From repeated independent generations, estimate its joint distribution \(q_T(y\mid x)\). A small conditional neural model learns \(p_\theta(y\mid x)\).

Define \(f(p)\) as the concatenation of action marginal probabilities and the first three delay-CDF values. These coordinates describe both what the operator does and how promptly it acts. For a matched intervention \(x\rightarrow x'\), write \(\Delta f_\theta=f(p_\theta(\cdot\mid x'))-f(p_\theta(\cdot\mid x))\), and define \(\Delta f_T\) analogously. The proposed training objective is

\[
\boxed{
\mathcal L_{\mathrm{PRD}}(\theta)=
\underbrace{\mathbb E_x\,\mathrm{CE}\!\left(q_T(\cdot\mid x),p_\theta(\cdot\mid x)\right)}_{\text{joint action and delay imitation}}
+\lambda\underbrace{\mathbb E_{(x,x')}\!
\left\|\Delta f_\theta-\Delta f_T\right\|_W^2}_{\text{preserve configuration response}}.
}
\tag{1}
\]

Use a fixed diagonal \(W\) that gives equal total weight to the action block and delay block; normalize each block by its number of coordinates. Pad unavailable action slots with zero probability and mask them identically. Include both members of every pair in the ordinary cross-entropy term. The main baseline sees those exact same samples, architecture, training steps, and tuning budget with \(\lambda=0\). Therefore, a benefit cannot be attributed simply to receiving more training data.

Intervene on one configuration value at a time for the primary local-response experiment. Keep the visible history and physical candidate set fixed. Test information masking and policy changes separately, with explicit slot alignment and any feasibility changes recorded. A current-step configuration intervention does not reconstruct the history of a different real person; it measures this model's response to a declared input change. Full episodes separately test consistently configured operators.

**Why equation (1) might help:** a compact model may underfit contrasts that have small average probability mass but large consequences during bursts. The paired term directs capacity toward those contrasts. **Why it might fail:** finite reference samples can make differences noisy, or ordinary distillation may already preserve them. Both are testable; repeat reference draws and include a shuffled-pair control.

### Executable information-intervention traces

A compact-model decision trace stores the actual probability distribution before sampling, the sampled action and delay, the observation IDs, the rule version, and the model hash. For each of at most four eligible evidence items, define \(I_jx\) as an explicit intervention that replaces that item's value with an “unknown” token, preserves its timestamp, and explicitly marks the introduced missingness. Do not remove facts required to define action identity or physical feasibility in this experiment.

For the recorded action \(a_t\), define the proposed trace vector

\[
\boxed{
\mathbf r_{t,j}=
\begin{bmatrix}
 p_\theta(a_t\mid x)-p_\theta(a_t\mid I_jx)\\[2pt]
 \displaystyle\sum_d d\,p_\theta(d\mid x)
 -\displaystyle\sum_d d\,p_\theta(d\mid I_jx)
\end{bmatrix}.
}
\tag{2}
\]

Its units are probability and simulated minutes. Keep them separate; do not sum incompatible units into an unexplained score. Store every tested intervention, including near-zero effects. A generative renderer can turn this ledger into concise statements linked to evidence IDs, such as a measured decrease in the chosen action's probability after hiding a report. Its claims are checked against stored probabilities and a fresh replay.

Equation (2) describes a controlled change in the implemented model, not a causal explanation of a person's reasoning or access to a language model's internal thoughts. An item with zero measured effect must not be described as decisive. Interventions can be unrealistic; register eligible fields and report that limitation with the trace.

Test the usefulness of the ledger with a matched explanation ablation: the same renderer sees either the decision record alone or the record plus the measured intervention ledger. Both use the same statement schema, token allowance, and independent auditors. If the extra computation does not reduce unsupported claims at adequate coverage, the trace-benefit claim fails.

## Hypotheses and decision rules

All targets below are prospective practical targets, not forecasts or measured results. A disjoint pilot may justify a documented change before the test protocol is frozen. After test access, retain the registered targets.

For a held-out pair, define response error \(E=\|\Delta f_\theta-\Delta f_T\|_W^2\), with the same fixed normalization for every method. The unit of uncertainty is an independent source world, not an action, token, or repeated sample.

| Claim | Prespecified target | Required comparison |
| --- | --- | --- |
| H1, primary methodological benefit | At least 15% lower mean paired response error | Full model versus identical ordinary distillation on held-out configurations and worlds in A; separate transfer replication in B |
| G1, fidelity guard | Joint predictive cross-entropy worsens by less than 0.05 nats per decision | Same comparison, scored on independent reference samples |
| Hprev, improvement over prior approaches | At least 10% lower response error, with less than 0.05 nats predictive-loss degradation | `P` versus the strongest eligible development-selected comparator among `R`, `C`, `D`, `K`, and `BT`; select before test access |
| H2, trace benefit | At least 10 percentage points lower explanation-failure rate, with at least 80% eligible-case coverage | Ledger-conditioned versus record-only rendering; unsupported claims and missing or abstaining explanations count as failures |
| H3, practical efficiency | At least 10 times as many complete simulated episodes per wall-clock second in a matched workload | Compact model versus direct generative operator; include trace construction and report offline costs separately |
| Application check | More accurate estimates of profile-induced service deadline misses | Compare each compact model's profile contrasts with fresh direct-reference rollouts in each environment; report magnitude and uncertainty without assuming improvement |
| Integration guard | All recorded executed actions and event order reproduce under saved-output replay; no unreported feasibility repairs | Both adapters, with declared numeric tolerances |

For H1, calculate a paired cluster-bootstrap interval for \(\bar E_{\rm full}-0.85\bar E_{\rm ordinary}\). An upper one-sided 97.5% bound below zero supports the target; a lower bound above zero rules out the target at that confidence level; otherwise report it as inconclusive. For G1, use an upper bound below 0.05 nats. The main benefit claim requires both H1 and G1 in A. Train on A only; an unchanged-model replication in B determines whether the benefit transfers. Report raw errors as well, especially when baseline error is already tiny.

The stronger paper claim of improvement over the selected prior-approach comparator additionally requires Hprev: an upper bound below zero for `mean(E_P) - 0.90 * mean(E_Bstar)` and below 0.05 for `CE_P - CE_Bstar`. The computational plan defines the development-only selection rule. Publish every comparator's result; a win over the selected comparator does not establish superiority over every method or over the source papers' original tasks. If H1 passes but Hprev fails, describe an improvement over ordinary distillation only.

Treat H2 and H3 as secondary hypotheses with their own intervals and a prespecified multiplicity adjustment if making confirmatory claims about both. H2 uses all scheduled eligible decisions, counts malformed or missing explanations as failed coverage, and reports both auditors separately. Efficiency has a dedicated repeated timing protocol. A polished anecdote, a favorable average service outcome, or agreement among judges cannot rescue a failed primary comparison.

## Evaluation without humans

All evaluation is automated. Generative evaluators examine blinded trace packets, policy descriptions, numerical scorecards, and final claims. Programmatic calculations supply the actual probabilities, replay checks, event counts, and uncertainty intervals that those evaluators assess; asking an LLM to invent numerical scores would not provide a credible experiment.

Use two auditor model families distinct from the main generative teacher. They receive randomized method identifiers and matched presentation formats. They check factual support, policy interpretation, and whether explanations match their declared intervention. Preserve disagreement and abstentions; do not use human tie-breaking or silently replace the least favorable judge.

Challenge the auditors with automatically constructed examples: swapped evidence IDs, future-dated observations, reversed effect signs, impossible assignments, and unsupported numeric claims, plus unchanged controls. Report detection and false-alarm rates. These known corruptions provide a limited check of audit reliability without human annotation. If the auditors fail the preregistered calibration gate, their semantic judgments remain descriptive and cannot support H2.

Separate four forms of evidence: reference-model fidelity, executable software correctness, synthetic task outcomes, and generative semantic assessment. None constitutes validation against real human behavior. A cross-family reference-model sensitivity analysis makes dependence on the chosen synthetic teacher visible.

## Required figures and paper narrative

Produce **four substantial empirical figures**. A schematic does not replace any of these. Each figure must be regenerated from compact saved numerical tables and use consistent methods, confidence intervals, units, readable labels, and colorblind-safe colors. Plan vector PDF/SVG outputs and a small PNG preview; all plotting and figure audits run on RunPod.

| Figure | Panels and axes | Scientific role |
| --- | --- | --- |
| 1. Configuration response fidelity | Action-probability curves versus proficiency/workload; delay CDFs; paired-response-error heatmap across unseen settings; full/ordinary/relational/tree/shuffled-pair contrasts | Tests equation (1) and improvement over prior approaches, including negative and near-zero effects |
| 2. Consequences for constructive evaluation | Deadline-miss fraction versus profile in each adapter; predicted versus reference profile effects; burst-load sensitivity; public-arrival replay with separate uncertainty bands | Shows whether improved local fidelity matters to civilian scenario analysis |
| 3. Trace support and audit reliability | Unsupported-claim rate versus coverage; numeric intervention-replay agreement; corruption-detection confusion matrices for both judges; disagreement by evidence condition | Tests equation (2) and the limitations of automated assessment |
| 4. Efficiency and portability | Episodes/second versus reference error; offline-plus-online cost versus ensemble size; cross-adapter degradation; per-component time and trace overhead | Establishes the useful operating region instead of reporting an isolated speedup |

Optional Figure 5 is a reproducible decision example: synchronized arrival/decision/execution timeline, two configuration settings, selected action probabilities, source IDs, and one audited intervention. Select the median primary-error case and the largest failure using a frozen rule, not the most flattering story. A compact architecture inset can show configuration → observation broker → operator model → adapter → trace/evaluation.

Do not fabricate expected curves or present schematic numbers as results. Plot failed targets, confidence intervals crossing zero, auditor disagreement, and costs if they occur. A useful null-result paper would show where ordinary distillation suffices or where synthetic teachers do not produce stable configurable behavior.

### How to emphasize the advance in the paper

The introduction should move from the strongest relevant prior approaches to the unresolved configuration-response question, then describe the specific extension and its measured effect. Use explicit attribution: retain the prior control framework, adapt established distillation ideas, and test the added operator-specific representation and trace mechanism.

Include a compact contribution table separating inherited components, changes made here, and supporting experiments. In the methods section, place the cited baseline objective immediately before equation (1) and identify the changed term and representation. In the results section, lead with `D`, `K`, and `BT` comparisons and confidence intervals; follow with the ablation, application consequences, trace evaluation, and cost. Figure captions must name the comparator and whether the improvement target passed. In the abstract and conclusion, report only observed improvements, with their conditions and costs. Reserve claims of a new objective or broad superiority for evidence that actually supports them.

## Scope, handoff, and completion

The conference-sized deliverable is one application-specific loss formulation, one executable trace mechanism, two lightweight adapters for the same domain, seven core comparison conditions, a small public-arrival replay, and four empirical figures. The added relational and tree comparisons reuse existing teacher data. No full-city simulation, foundation-model pretraining, large reinforcement-learning campaign, or human evaluation is needed.

The next session should follow [the computational plan](computational_plan.md), obtain the provided RunPod connection, run a bounded pilot, and freeze an executable protocol before collecting test results. All substantive computation—including CPU simulation, inference, training, statistical analysis, and plotting—belongs on RunPod. Local work is limited to source editing, documentation, Git, and small static checks.

Keep all project source under `configurable_operator_models/`, commit on `main`, and leave pushing to the user. Store weights, datasets, trajectories, and raw model outputs outside Git, with a persistent evidence archive and hashes. Completion requires honest results, figures with source data, automated claim audits, and a reproducible manuscript package; this initial planning task creates only the two plans and a small artifact-exclusion file.
