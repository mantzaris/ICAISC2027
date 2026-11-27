# Research plan for human guided collection through adaptive evidence graphs

Prepared November 26, 2026 for ICAISC 2027.

**Operator-attention framing (November 27):** The paper now emphasizes limiting
potential review demands, with visual distraction and cognitive fatigue as
motivating outcomes that remain unmeasured. The [attention and visual-validation
plan](docs/attention_focus.md) distinguishes review counts, display clutter,
workload and fatigue. This is a post-study interpretation and future design,
not a replacement for any frozen primary hypothesis.

**Current implemented direction (November 27):** [Selective structural review](repair/README.md) treats report review as a costly acquisition whose value depends on later sensing. Its [separate prospective plan](repair/analysis_plan.md) and [new equation/derivation](repair/derivation.md) supersede this initial proposal for the main paper. Four of five primary targets pass; the changed-structure target and joint claim fail. All three studies remain reported, with no test-based retuning.

**Planning history:** This document preserves the initial proposal. Execution follows the [prospectively frozen protocol](protocol.json) and [documented refinements](docs/prospective_refinements.md), including all assigned misleading reports for H2 and the user's 28-hour execution window. The original multi-week schedule below is superseded. See [execution checkpoints](progress.md) for the current state.

**Working title:** Human Guided Collection through Report Grounded Adaptive Evidence Graphs

**Research question:** Can an analyst contribute knowledge from reports through an annotated event network so that a generative collection system makes better decisions under fixed sensing and attention budgets, including when some reports are misleading?

The paper will introduce a method for turning report-grounded analyst interventions into inspectable changes to collection decisions. A network diagram, linked evidence panel, and synchronized ranked list are the operator's working interface. Generative AI interprets contextual language and proposes hypotheses; a GPU numerical engine evaluates those hypotheses, verifies constraints, and produces reproducible collection options. A frozen reasoning agent occupies the analyst role in the experiments.

All performance thresholds below are proposed acceptance criteria, not observed results. This plan must become a frozen evaluation protocol after a disjoint development study.

## Research scope and relationship to DARPA

The motivating topic is **DPA27BZ02-DV002, Autonomous Metacognitive Collection Orchestration for Multi-Domain Intelligence**. Its official description calls for asynchronous collection, hard resource constraints, inspectable option sets, reproducible explanations, and local adaptation. It also confines operator interaction to pre-mission intent and after-action audit. The requested interactive research therefore extends the topic's interaction boundary. [Official DARPA topic](https://www.darpa.mil/research/programs/amcom-di)

Implement two modes:

1. **Pre-mission knowledge configuration:** the analyst supplies available reports, hypotheses, and constraints before collection; execution is autonomous and the graph supports subsequent audit.
2. **During-mission knowledge intervention:** the analyst can introduce or challenge report-grounded knowledge at bounded review opportunities while collection continues.

The second mode is the main scientific subject. Compare it with the first rather than presenting both as equivalent to the solicitation's operating model. Use public environmental monitoring as a real-data analogue and synthetic heterogeneous sensing for controlled experiments.

The topic lists export-control restrictions and projected CMMC Level 2 self-assessment. Those are solicitation metadata, not certifications conferred on this academic project. The user's supplied fit score is discovery metadata and is not a scientific performance target. [Official topic metadata](https://www.darpa.mil/research/programs/amcom-di)

The conference and funding schedules differ. ICAISC lists December 22, 2026 for papers; DARPA lists January 6, 2027 at 12:00 PM ET for the opportunity. As of this plan, those dates are 26 and 41 calendar days away, respectively. [ICAISC instructions](https://icaisc.eu/), [DARPA opportunity](https://www.darpa.mil/work-with-us/opportunities/dpa27bz02-dv002)

## Scientific contribution and prior work

### Foundation in the 2019 paper

[Mantzaris, Walker, Taylor, and Ehling (2019)](https://link.springer.com/article/10.1186/s40537-019-0187-2) discretize event attributes and use Hamming-distance affinity propagation to compare candidate event windows. Window selection aggregates ranks of mean cluster entropy, entropy variability, and variation of information. Variable-label co-occurrence counts define an adjacency matrix; one- and two-step walks yield complementary network views. Their examples concern monitoring event associations.

The extension is an executable knowledge-intervention loop: report passages become typed, revisable annotations; annotations alter a probabilistic collection model; candidate measurements can verify consequential annotations; and an audit records how each intervention changed the options. The graph is thus both an inspection surface and an input to collection.

### Difference from the autonomous sibling project

The [existing project](../metacognitive_collection/README.md) studies temporal explanations of sensor faults and genuine changes. Reuse its separation of hidden world state from policy observations, delayed collection, budget enforcement, frozen generative inference, and recorded-generation replay. Its current collection rule uses information scores and cost normalization; it does not establish the value of an analyst's report interpretation or of the proposed annotation-verification term.

Create adapters or a versioned source snapshot in this project. Record the source commit and file hashes. Keep the existing protocols, runs, and manuscript intact. Reusing the published local results to choose new test thresholds would compromise a fresh evaluation.

### Novelty boundary

Mixed-initiative interfaces already combine direct manipulation and automation, and semantic interaction already connects analyst actions to model updates. These are foundations to cite, not new inventions. [Horvitz (1999)](https://www.microsoft.com/en-us/research/publication/principles-mixed-initiative-user-interfaces/), [Endert, Fiaux, and North (2012)](https://faculty.cc.gatech.edu/~aendert3/resources/Endert_CHI2012_Semantic_Interaction.pdf)

The proposed methodological contribution is the combination of:

- A typed bridge from report passages and graph interventions to a temporal probabilistic collection model.
- A new acquisition criterion that tests influential annotations as well as reducing task uncertainty.
- A provenance-preserving, bounded update and retraction mechanism, with numerical before-and-after explanations.
- An experimental design that separates report access, intervention structure, acquisition scoring, and interface representation.

Before manuscript claims are finalized, extend the literature review to interactive knowledge graphs, active feature acquisition, expert elicitation, visual analytics, and LLM user simulation. The proposed equation is a new formulation for this project, not a verified claim of mathematical priority over all prior work.

## Falsifiable claims

Let \(L_{e,m}=(p_{e,m}-z_e)^2\) be terminal binary Brier error for episode \(e\), method \(m\), predicted target probability \(p\), and evaluator-only outcome \(z\). Lower is better. All methods face the same episode deadline and resource envelope. Never omit an episode because its method failed to decide.

| Claim | Prespecified target | Evidence needed |
| --- | --- | --- |
| H1 Knowledge intervention | Full method reduces mean terminal Brier error by at least 0.02 against the development-selected strongest report-aware autonomous comparator | Paired comparisons on useful-report synthetic cases and, separately, all eligible native real test episodes |
| H2 New acquisition equation | Full method reduces Brier error by at least 0.01 against the identical method with the verification coefficient set to zero | Synthetic cases with influential misleading reports; forecasting mechanism, generative backbone, operator policy, and budgets otherwise matched |
| G1 Protection against harmful knowledge | Full method is no worse than the report-aware comparator by more than 0.02 Brier on irrelevant and misleading reports, and on genuine changes | Separate noninferiority checks; do not hide a harmful subgroup in an overall average |
| G2 Resource and audit validity | No executed hard-constraint violations; exact replay of discrete actions and annotations; maximum numerical replay error at most \(10^{-5}\) | Automated checks over every recorded decision, including fallbacks |
| R1 Representation question | Graph plus list may improve decisions or reduce inspection operations relative to an information-equivalent list | Secondary comparison; agent results concern representation and tool use, not human cognitive benefit |

For H1 define \(\Delta=\bar L_{\mathrm{full}}-\bar L_{\mathrm{comparator}}\). An upper one-sided 97.5% confidence bound below \(-0.02\) supports the stated minimum benefit. A lower bound above \(-0.02\) rules out that target at the corresponding confidence level; an interval spanning the threshold is inconclusive. Apply the analogous rule with \(-0.01\) for H2 and \(+0.02\) for noninferiority guards.

The complete claim requires H1 in both data settings, H2, and both guards. Treat this as a conjunction: success on one endpoint cannot compensate for failure on another. Report all component estimates and intervals. A beneficial mean alone does not establish the minimum effect.

These margins are provisional practical targets, not estimates from the sibling study. Freeze them before test access. If the new term does not help, report that result and narrow the contribution to the tested intervention mechanism.

## Method and mathematical formulation

### Observable events and graph layers

Represent an event as

\[
e_i=(\mathrm{id},s_i,t_i^{\mathrm{acq}},t_i^{\mathrm{arr}},x_i,\mathrm{quality},\mathrm{provenance}).
\]

Only events with arrival time at or before the current decision enter the actor's history \(\mathcal H_t\). Keep missingness, measurement age, late arrivals, and pending requests explicit. Multiple requests for one cached packet do not create independent evidence.

Use four linked layers:

| Layer | Nodes and connections | Interpretation |
| --- | --- | --- |
| Event associations | Source-qualified variable labels, observed co-occurrence, and shared-neighbor links | Statistical associations in collected data |
| Reports and knowledge | Documents, exact passages, entities, contextual rules, and contradictions | Claims with provenance, scope, confidence, and expiry |
| Belief model | Target states, source reliability, contextual hypotheses, and hypothesized dependencies | Explicit modeling assumptions; distinguish them from observed association |
| Collection options | Available measurements, report inspections, waits, and option-to-hypothesis links | Actions and the uncertainty they could resolve |

Build event windows from the causally available prefix. Choose discretization using calibration data only. A bounded implementation of the inherited ranking uses candidate sizes \(W=\{32,64,128\}\), with the final set frozen after development. Compare partitions on shared event identities when calculating variation of information; skip pairs with insufficient overlap. This overlap convention and prefix-only recalculation are declared adaptations for streaming use.

For asynchronous sources, form association rows using an explicit time tolerance. Count at most one packet per source in an association row, retain its age, and use a missing token when no permitted packet exists. This prevents a fast source from dominating by sheer message count. Compare this rule with a fixed-window construction in an ablation.

Retain separate direct-count and two-step-walk edge types. Remove self-loops from display. In graphs with more than two variable groups, a two-step walk need not join labels of the same variable; apply an explicit mask if a within-variable view is desired. Neither co-occurrence nor visual proximity establishes causation.

### Generative interpretation and structured interventions

A frozen generative model performs report retrieval reasoning, proposes contextual hypotheses, maps passages to graph entities, and produces candidate interventions. It may identify negation, time qualifications, exceptions, shared upstream sources, or contextual explanations that a fixed extractor misses. Report-aware automatic baselines receive the same opportunities.

The supported intervention schema includes:

- Attach a report passage to a node or relationship.
- Propose a source-dependence, reliability, temporal-lag, or contextual-condition hypothesis.
- Challenge or retract an existing annotation, including a request to verify it.
- Select or veto a displayed feasible option, defer a decision, or abstain.

Every proposed knowledge update carries an annotation ID, exact document hash and passage offsets, affected graph IDs, a typed predicate, validity interval, confidence, provenance group, and author role. Uncited experiential knowledge may be entered as an explicitly unsupported hypothesis; it is excluded from the primary report-grounded claim and tested separately.

An illustrative annotation is:

~~~json
{
  "annotation_id": "example_only_k17",
  "predicate": "shared_upstream_source",
  "targets": ["source_A", "source_B"],
  "document_id": "example_report_07",
  "passage_offsets": [120, 198],
  "valid_from": 40,
  "valid_until": 90,
  "confidence": 0.6,
  "provenance_group": "feed_provider_2",
  "requested_check": "independent_source_C",
  "status": "proposed"
}
~~~

This is a schema illustration, not an observed report or result. Source offsets must resolve against actual preserved text in an experiment.

A deterministic validator checks schema, provenance, time availability, entity references, and permitted changes. An accepted dependency annotation activates a shared-cause hypothesis in the probabilistic model; merely adding a visual edge is insufficient. Hard mission limits remain outside the generative model's authority.

### Probabilistic updates and bounded influence

Use a small, inspectable latent catalog for target \(Z\), source reliability, context, and possible common causes \(\Theta\). The generative model proposes hypotheses within a registered schema and categorical observation likelihoods. Normalize those likelihoods and calibrate their confidence on calibration data. Construct a coherent joint model from priors and conditional likelihoods; do not independently elicit incompatible posterior and predictive distributions.

For a prototype, an annotation can contribute a bounded factor:

\[
p_t^K(Z,\Theta)\ \propto\
p_t^0(Z,\Theta)
\exp\!\left[
\sum_g \operatorname{clip}
\left(\sum_{k\in K_g}\alpha_k\phi_k(Z,\Theta),-\kappa,\kappa\right)
\right].
\tag{1}
\]

Here \(p_t^0\) is the observation-based model, \(K_g\) groups claims sharing provenance, \(\phi_k\) is a registered compatibility function, \(\alpha_k\) is a calibrated influence, and \(\kappa\) caps a group's log influence. The cap prevents repeated versions of one report from producing unlimited confidence. A dependency or lag update also changes the corresponding likelihood structure; equation (1) alone cannot correct double-counted sensor evidence.

When an annotation is removed, rebuild the affected model from the event ledger and remaining factors. Do not multiply a report into a posterior again each time it is redisplayed. Maintain nonzero support for competing hypotheses, track subsequent predictive errors, expire stale claims, and revise reliability using newly arriving evidence. A copied report is not independent validation of its source.

A concrete reliability update adds a tempered predictive log-likelihood ratio between the full and group-removal models to the group's previous log odds. Both forecasts must have been committed before the observation arrived. Clip log odds to give reliability between 0.05 and 0.95, and assimilate each unique validation packet once. Shared-source observations require the registered joint likelihood. Freeze the tempering value on development data; compare this adaptive reliability with a constant-weight ablation.

Local adaptation changes hypotheses, annotation weights, validity intervals, and selected collection actions. The language-model weights and calibration parameters remain frozen during evaluation.

### Proposed new acquisition equation

Ordinary information gain can favor a measurement that is informative only if a contested report is trusted. The proposed **annotation verification acquisition score** also values a measurement expected to resolve disagreement between the current model and a model with an influential report group removed.

Let \(K\) be active annotations and \(K\setminus g\) remove every annotation sharing provenance group \(g\). Remove derived summaries and cached forecasts that depend on that group as well; otherwise the counterfactual would retain the knowledge it claims to remove. Hold the sensor history fixed and keep report influence explicit in \(K\). Let \(p_t^K(Z)\) and \(p_t^{-g}(Z)\) be their target distributions. For candidate action \(a\), \(Y_a\) is its possible returned observation, including missingness. Define:

\[
\begin{aligned}
q_{t,g}(y\mid a)
&=\tfrac12\left[p_t^K(y\mid a)+p_t^{-g}(y\mid a)\right],\\
C_{t,g}(a)
&=\operatorname{JS}\!\left(p_t^K(Z),p_t^{-g}(Z)\right)\\
&\quad-\sum_y q_{t,g}(y\mid a)
\operatorname{JS}\!\left(
p_t^K(Z\mid y,a),p_t^{-g}(Z\mid y,a)
\right).
\end{aligned}
\]

\[
\boxed{\displaystyle
S_t(a)
=I_{p_t^K}(Z;Y_a\mid\mathcal H_t)
+\lambda\,
\frac{\sum_{g\in\mathcal G_t}\omega_{t,g}C_{t,g}(a)}
{\max\!\left(1,\sum_{g\in\mathcal G_t}\omega_{t,g}\right)}
}
\tag{2}
\]

JS is Jensen–Shannon divergence, using the same base-2 logarithm as mutual information. Thus both terms are in bits and \(\lambda\) is dimensionless. The first term values task information. The second is expected contraction of annotation-dependent disagreement. The pooled predictive distribution gives both models a voice when forecasting possible observations.

Use \(\omega_{t,g}=4\rho_{t,g}(1-\rho_{t,g})v_{t,g}\), where \(\rho\) is an evidence-based, bounded reliability estimate and \(v\in[0,1]\) encodes remaining validity. Freeze the reliability update and validity rule before testing. The normalized denominator bounds aggregate influence as the number of reports grows. If no annotations exist, the second term is zero.

This is the proposed new equation and the principal mathematical extension to test. Its ingredients are established quantities; the contribution is their report-group counterfactual construction and use in collection. \(C\) may be negative: a measurement may expose additional disagreement. Do not silently clip it. Agreement is also not proof of correctness. Test whether optimizing this score improves actual held-out decisions, and report cases where it encourages an unhelpful consensus.

Choose \(\lambda\) using development episodes only from a small registered grid, initially \(\{0,0.25,0.5,1\}\). If development selects zero, retain and report that finding rather than forcing a positive verification contribution. H2 compares the selected method with \(\lambda=0\). Reuse cached generative proposals whenever visible histories are identical, and match compute allowances. After policies choose different observations, allow their histories and interventions to diverge; reserve exact intervention matching for the same-history diagnostic.

For tractability, begin with at most eight active report groups and sixteen candidate actions. Batch the full and group-removal models on the GPU. Candidate likelihoods include acquisition age and arrival delay; an observation arriving after the decision deadline cannot receive usable gain. On a small diagnostic subset, branch complete rollouts to check how well this one-step score predicts downstream value.

### Feasible option sets and operator choices

First compute the feasible set:

\[
\mathcal A_t^{\mathrm{feas}}=
\left\{a:
\mathbf c_t(a)\preceq\mathbf B_t,\ 
t+d_t(a)\leq T,\ 
\mathrm{access}_t(a)=1
\right\}.
\tag{3}
\]

The cost vector includes energy, bandwidth, emissions, and allocated review effort; \(\mathbf B_t\) is the remaining envelope. Reserve resources for pending actions and enforce concurrency limits. Use conservative delay bounds where required. Costs are not penalties that an information score may override.

Construct a Pareto set over higher \(S_t(a)\) and lower individual costs and delay. Display up to five diverse options, while retaining the complete feasible frontier and omitted alternatives in the ledger. The user can inspect all options. A fixed declared preference and deterministic tie rule choose an action when the operator abstains.

In the main experiment, offer four review opportunities on a fixed schedule so that the effect of annotations is separable from learning when to interrupt the analyst. An adaptive review trigger based on forecast error and report disagreement is an exploratory extension. Report inspections and reasoning consume explicit effort and latency budgets.

### Reproducible reasons

Each decision record contains the visible-history hash, model and graph versions, active annotation IDs, all candidate predictions, both terms of equation (2), cost vectors, feasibility flags, Pareto comparisons, operator intervention, and executed action.

For each rejected option, record its actual reason: constraint failure, missed deadline, domination, or the declared preference among nondominated choices. For each influential annotation, show score and rank changes after removing its provenance group while keeping the observed history fixed. These are counterfactual changes within the model, not identified causal effects in the world.

Generate explanatory prose only from this record. A fluent rationale without matching arithmetic is not a valid trace. Replay stored structured model outputs and actor actions rather than relying on fresh model sampling to reproduce the same text.

## Interface and analyst workflow

The interface has three linked panels:

| Panel | Required content and interaction |
| --- | --- |
| Network | Stable node IDs and layout; node type, age, uncertainty, source, and annotation status; visibly distinct observed, inferred, proposed, and contradicted edges; neighborhood expansion and temporal filtering |
| Ranked list | Collection candidates with information gain, verification contribution, separate costs, arrival time, affected hypotheses, and why-not reasons; a second tab lists reports and unresolved annotations |
| Evidence detail | Original report passage, provenance and validity, linked entities, before-and-after option preview, accept/challenge/retract controls, and history |

Selecting a node or edge filters the list and opens its evidence. Selecting a list row highlights the corresponding graph neighborhood. A report can be dragged or assigned to a relationship, but inference changes only after a typed intervention is confirmed. Layout movement alone has no evidential meaning.

Keep color redundant with line style, icon, and text. Preserve the operator's pinned nodes across updates; show when a source becomes stale rather than making it vanish. Start with a bounded overview and permit expansion. Record display truncation so that an invisible node cannot masquerade as absent evidence.

Gephi-style force-directed exploration is the interaction reference. Provide GraphML or GEXF export for inspection in Gephi and other tools; keep decisions in the linked interface and ledger. Exported positions do not control the model.

~~~mermaid
flowchart LR
    E[Arrived sensor events] --> G[Adaptive event graph on GPU]
    R[Available report passages] --> L[Generative interpretation on GPU]
    G --> V[Linked graph and ranked list]
    L --> V
    V --> O[Human operator or experimental surrogate]
    O --> K[Validated knowledge interventions]
    K --> P[GPU belief and counterfactual models]
    G --> P
    P --> A[Equation 2 and feasible option set]
    A --> V
    A --> C[Selected collection action]
    C --> E
    K --> T[Replayable decision ledger]
    A --> T
~~~

For example, two fast sources agree on an anomaly. A report says both depend on one upstream service during maintenance. The analyst links that passage to both source nodes and proposes dependence. The model then reassesses the apparent corroboration and may rank an independent measurement higher. Another report may be outdated or wrong; the method must be able to test and retract it. This is an illustrative scenario, not an assumed success.

## GPU and generative AI requirements

GPU computation is a design requirement. Substantial numerical research work must run on CUDA: simulation, graph construction, probabilistic inference, acquisition scoring, and statistical analysis, as well as generative inference. CPU work is restricted to file and network I/O, tokenization where required by the runtime, scheduling, logging, and interface rendering. Do not introduce a CPU research-compute fallback.

| Workload | GPU implementation plan | Evidence to retain |
| --- | --- | --- |
| Generative interpretation and surrogate reasoning | Frozen local model served through the sibling project's CUDA inference stack; batched structured decoding | Weight/tokenizer revisions, precision, prompts, sampling settings, output tokens |
| Event graph and window selection | PyTorch tensor binning, pairwise Hamming distances, bounded affinity-propagation iterations, cluster histograms, sparse co-occurrence accumulation and matrix products | Device assertions, convergence/fallback records, timings, memory |
| Model updates and equation (2) | Batched latent catalogs and full/removal branches; tensorized entropy, JS, predictive integration, and feasibility reductions | Numerical checks, branch counts, kernel timings |
| Synthetic worlds and real replay | Batched GPU simulation; measured observations loaded once into device-resident episode batches | Seed manifests, visibility masks, transfer accounting |
| Layout computation | Bounded GPU force-directed layout; preserve prior positions between updates | Layout seed, graph hash, frame time |
| Evaluation | GPU reductions, cluster bootstrap, permutation checks, and resource summaries | Resampling seeds, unit definitions, interval outputs |

Start with the sibling project's frozen Qwen3-8B setup as a feasibility candidate, not an irrevocable model choice. Freeze the final checkpoint and serving configuration after development. Replicate core comparisons using a second independently trained model family when available; do not choose it by test performance.

Use generative AI for report interpretation, hypothesis proposals, categorical observation forecasts, analyst decisions, and trace-grounded explanations. Use validated numerical operators for budgets and scoring. Include a matched GPU non-generative likelihood or extraction baseline to test whether generative components add value.

Cache by complete visible-state and model-version hash, never by hidden world ID. Bound tokens, active annotations, graph size, and counterfactual branches to fit available GPU memory. Keep actors in isolated contexts even when inference is batched.

The runner must fail clearly if CUDA is unavailable. Assert device placement for scientific tensors and check representative traces with a GPU profiler. Report hardware, peak memory, throughput, end-to-end and GPU-only refresh latency, and time spent transferring data. Do not claim GPU acceleration merely because the language model uses the GPU while the remaining research calculations run on the CPU.

## Experimental analyst substitute

Use a frozen generative reasoning agent as the experimental operator. It receives only the same collected observations, reports available by the current time, graph/list contents, candidate options, and permitted intervention tools that a human would receive.

Its tools are limited to viewing entities and neighborhoods, filtering the list, opening a cited report, proposing or retracting an annotation, selecting a feasible option, and abstaining. It has no evaluator, hidden labels, uncollected measurements, future reports, unrestricted web access, or simulator internals. Use independent conversational state for the controller and operator roles.

Start with four review opportunities, at most two report openings and two knowledge changes per opportunity, and a fixed token budget. Charge invalid calls, retries, and reading to that budget. Development establishes the exact limits and latency model. Automatic report-aware comparators receive an equal total report/token allowance and comparable generative compute; unused allowances are recorded.

Do not equip the surrogate with secret correct answers or privileged domain rules. It may have a common, task-independent domain briefing available to every report-aware arm. Simulator truth is reserved for evaluation and the clearly labeled oracle diagnostic.

Test skill variation through model family, token budget, and controlled evidence conditions rather than assuming that a prompt saying “expert” produces expertise. Include abstention, mistaken annotations, report copying, stale knowledge, and text that attempts to induce unauthorized tool actions.

A text agent reading graph JSON does not see a diagram. The primary structured-agent experiment tests graph-mediated interventions and navigation. A separate image-observing agent experiment may compare rendered graph-plus-list and list-only views with identical facts, actions, and budgets; record image resolution and perception errors. Neither experiment measures human workload, trust, or usability.

## Synthetic dataset

Construct asynchronous monitoring worlds with a binary target, nuisance contexts, source-specific failure processes, and dependencies. The evaluator owns the complete latent trajectory. The policy sees packets only after requesting them and waiting for their arrival.

Use four source types with distinct cadence, noise, latency, energy, bandwidth, and emissions profiles. Begin with manageable cadence ratios and add an event-driven stress test spanning four orders of magnitude. The stress horizon must include multiple opportunities from the slowest source; changing a ratio without allowing slow arrivals would be an invalid test.

| Experimental factor | Conditions |
| --- | --- |
| World regime | Stable state; genuine change; one drifting source; correlated misleading sources |
| Report condition | Useful contextual report; plausible irrelevant report; misleading or stale report |
| Knowledge content | Shared source, lag explanation, maintenance exception, location/context qualification, contradiction |
| Resource stress | Standard and reduced budgets; delayed or denied verification; review latency |
| Representation stress | Rare labels, dense neighborhoods, rapid updates, cross-source ambiguity |

Generate reports from separate templates and contextual variables. Hold out language templates and combinations of contextual rules. Reports can describe mechanisms or historical conditions; they must not disclose the episode's future outcome, hidden failure flag, or optimal action. Have a development audit check this distinction.

Default evaluation size is **160 independent latent worlds**, 40 per regime. Render each under all three report conditions, giving **480 scenario instances**, not 480 independent worlds. Run every main method on matched latent worlds and exogenous random draws. Use separate calibration and development seeds.

Primary H1 uses useful-report scenarios; G1 uses irrelevant/misleading scenarios and genuine-change strata. H2 uses misleading reports whose registered knowledge type can affect the model, without selecting cases based on the full method's realized success. Report results over all assigned cases, including cases where the actor never submits an annotation.

Use disjoint pilot variance to determine power for exceeding the minimum effect, not merely for detecting a nonzero effect. Freeze a larger sample before testing if needed. The default 160 worlds is a planning floor, not a guarantee of power.

## Real datasets and collection replay

The primary real benchmark will join public hydrological observations, weather observations, and contemporaneous weather discussions. It supplies real numeric streams and real contextual reports. Their alignment, subset selection, and simulated collection interface are new benchmark construction work.

| Source | Contents and role | Boundary |
| --- | --- | --- |
| [USGS continuous water data](https://api.waterdata.usgs.gov/ogcapi/v0/?f=html) | Timestamped discharge or gage-height observations and station metadata; target and candidate sensing streams | Confirm historical parameter coverage for each selected station |
| [NOAA Integrated Surface Database](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database) | Hourly/synoptic weather including precipitation, temperature, wind, and quality flags | Preserve accumulation intervals, missingness, and station quality flags |
| [NWS text products archived by IEM](https://mesonet.agron.iastate.edu/info/datasets/afos.html) | Original forecast discussions with issue times, spatial context, uncertainty, and explanations | Archive completeness varies; text must be available before the decision |

USGS provides continuous observations and associated metadata; its API identifies the data as public-domain government work. NOAA's archive integrates surface observations from multiple sources. IEM preserves issued NWS text and documents gaps and culling. Freeze actual retrieved files, provenance, terms, and hashes rather than assuming coverage from a dataset description. [USGS documentation](https://api.waterdata.usgs.gov/ogcapi/v0/?f=html), [NOAA documentation](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database), [IEM archive documentation](https://mesonet.agron.iastate.edu/info/datasets/afos.html)

### Task and split

Begin with three Iowa or adjacent Midwestern catchments with adequate upstream/downstream gauge coverage and weather stations. Select sites by coverage and geographic linkage before examining test outcomes. Exact station IDs and report products are an early feasibility deliverable, not facts already established by this plan.

Use 2021–2022 for calibration, 2023 for development, and 2024–2025 for chronological testing, subject to the preregistered coverage audit. All sites affected by the same regional storm share a cluster. Separate adjoining storm episodes with a time buffer and never split a storm across calibration/development/test.

For each episode, forecast whether downstream discharge will exceed that station's calibration-period 95th percentile **three hours after a fixed decision deadline**. Freeze the episode length and decision schedule on development data. This is a statistical high-flow target, not an official flood-warning threshold. Reference observations used to score the future target remain evaluator-only.

At a request, reveal only the chosen source's latest eligible archived packet, with a declared collection delay. The target's future observation is never available before the deadline. Use identical initial history and candidate sources across methods. Keep source cadences native where possible.

Construct eligible episodes using a calendar/meteorological rule fixed on calibration and development data, without conditioning inclusion on successful annotations or test outcomes. Include quiet periods. Aim for at least 30 independent regional storm/control blocks with coverage across catchments. Report the attained count and uncertainty; do not replace missing independent blocks with overlapping windows.

Issue time establishes report availability, not the time mentioned inside a report. If archive receipt time is unknown, apply a declared conservative ingestion lag and sensitivity analysis. Later amendments appear only at their own issue time. Historical sensor values may have been revised after collection; label this a retrospective replay rather than claiming an exact reconstruction of operational feeds.

### Testing knowledge ignored by automation

Make the full report archive equally accessible to every report-aware arm. A claim is “missed” only when the automatic system fails to represent an available, relevant passage in its structured state. Distinguish failed retrieval, incorrect entity linking, missed negation, missed temporal scope, and failure to turn a recognized claim into a collection change.

Build a small, outcome-blinded annotation audit with exact passages and accepted entity/predicate mappings. Evaluate citation validity and extraction fidelity separately from forecast accuracy. Treat uninterpretable or unresolved passages as such rather than assigning convenient truth labels.

Keep native measurements and reports as the main real result. Separately inject swapped locations, stale passages, report duplication, delayed observations, and sensor corruption. Call these **semi-synthetic real-data stresses**. Do not pool them into the native-data headline.

All collection prices, emissions costs, and added request delays in replay are assigned experimental parameters. Querying an archive does not demonstrate physical sensor control, measured power savings, or operational intelligence effectiveness.

### Feasibility and fallback

By November 29, demonstrate one complete episode with genuinely contemporaneous reports and source measurements. NOAA currently notes access disruptions during a cloud migration, making this an immediate feasibility check. [NOAA access notice](https://www.ncei.noaa.gov/products/land-based-station/integrated-surface-database)

The sibling project's [UCI Room Occupancy Estimation data](../metacognitive_collection/followup/data/README.md) is a useful secondary engineering check. Its measurements are real, but added maintenance narratives would be synthetic. Existing windows have also already been examined in the sibling study. It cannot substitute for fresh evidence that native reports improve decisions; if the main real benchmark fails, narrow or defer that claim.

## Baselines and ablations

| Arm | What it tests |
| --- | --- |
| A Autonomous temporal controller | Adapt the sibling controller to the new task without reports; contextual reference only |
| B Automatic structured report integration | Same reports, generative backbone, ontology, token allowance, numeric controller, and equation (2); automatic extraction and insertion without interactive analyst review |
| C Autonomous retrieval agent | A strong generative agent reads the same reports and selects from feasible actions; its structured outputs and decisions are logged |
| D Pre-mission intervention | Same knowledge interface before execution; only documents available then; subsequent collection is autonomous |
| E Full proposed method | Adaptive graph and list, report-grounded intervention, bounded model updates, equation (2), and replayable traces |
| F List-only intervention | Same facts, available relationships as rows, intervention actions, and attention budget; tests representation and navigation |
| G Display without model updates | Same review interface and feasible option selection, but annotations do not alter probabilistic factors; isolates executable knowledge updates |

Select B or C as the H1 comparator using development performance, with a frozen tie rule. Report both test comparisons. The report-free arm alone is not an adequate novelty baseline.

Required ablations are: \(\lambda=0\); fixed versus adaptive windows; no provenance grouping; no validity expiry/influence cap; constant versus adaptive report reliability; and a GPU non-generative interpretation/likelihood alternative. Also report B with ordinary information gain to show how much the new score helps automatic integration. Apply harmful-component removals only in the experimental replay, with the same hard resource validator.

Add a scripted correct-annotation oracle as an evaluator-only upper reference. It is not a human substitute, not a realistic baseline, and not included in the primary claim.

For factor attribution, also replay identical saved annotations into full and ablated models on the same history. This diagnostic isolates equation and model changes. Complete interactive rollouts remain the main evidence because actors may change their behavior when previews change.

## Analysis and reproducibility

Use the latent world as the synthetic resampling unit and the regional storm/control block as the real-data unit. Average within each unit before comparing methods, with equal block weighting and separately reported regime results. Keep all variants of one world or storm together during resampling.

Use paired GPU cluster bootstrap intervals with 10,000 draws and fixed seeds. Apply the prespecified one-sided bounds to the joint claim; adjust separately reported secondary superiority comparisons with Holm's procedure. Report two-sided 95% intervals and raw effect sizes for interpretability. When real cluster counts are small, add a paired cluster-level permutation/sign analysis and explicitly limit generalization.

Record primary terminal Brier error and secondary decision error, calibration, time to a sustained correct decision, all resource expenditures, operator inspections and edits, invalid outputs, harmful interventions, and recovery after false knowledge. Undecided cases receive the terminal probability and a capped latency; they are not dropped.

Measure annotation mechanism outcomes: citation correctness, scoped knowledge adoption, changed option ranks, independent verification requests, expiry/retraction, and the fraction of claimed important annotations whose removal actually changes a score or action.

Use a fixed main decoding seed and repeat a preregistered subset with three decoding seeds to estimate actor variability. Repeated model runs are nested replicates, not additional independent worlds. Freeze the secondary-model subset before results.

Malformed generations, timeouts, nonexistent citations, and infeasible choices use a deterministic fallback and remain in the intention-to-treat analysis. Scientific checks must include temporal visibility, source dependence, counterfactual branch consistency, JS/entropy numerical identities, empty-annotation reduction to ordinary information gain, zero-gain waits, hard budgets, and exact replay of saved decisions.

Preserve dataset hashes, retrieval dates, station/report manifests, split rules, report availability, model revisions, prompts, generated outputs, numeric state, GPU environment, code revision, and analysis protocol. A local frozen protocol is not a public preregistration unless it is deposited and timestamped externally.

## Implementation milestones

These are planned modules, not implemented files:

| Module | Responsibility |
| --- | --- |
| data adapters | Download/cache provenance, enforce report availability, construct chronological episodes |
| GPU event graph | Discretization, window selection, co-occurrence and typed edges, stable layout |
| knowledge ledger | Passage links, entity mapping, intervention validation, provenance groups, expiry |
| generative models | Frozen interpretation, conditional forecasts, analyst substitute, structured outputs |
| GPU controller | Belief factors, group-removal branches, equation (2), hard feasibility, Pareto options |
| linked interface | Network, lists, report panel, annotation preview, selections and history |
| evaluation and replay | Hidden-state isolation, paired scenarios, metrics, resampling, trace verification |

| Dates | Deliverable and exit condition |
| --- | --- |
| Nov 26–29 | Finalize novelty map; audit one real report/sensor episode; measure CUDA feasibility and model memory; fix station and report inventory |
| Nov 30–Dec 4 | Implement GPU event graph, intervention schema, generative actor, equation (2), and linked views; replay one synthetic and one real episode |
| Dec 5–8 | Run disjoint development pilot, calibrate forecasts, estimate variance/runtime, choose comparator and score settings, freeze complete protocol |
| Dec 9–14 | Execute main synthetic and native-real comparisons plus required equation ablation; preserve all failures and budget accounting |
| Dec 15–17 | Complete component/stress tests, secondary model subset, statistical analysis, and replay audit; finalize claim decisions |
| Dec 18–20 | Write and compile manuscript; derive figures and tables from frozen records; check anonymity and references |
| Dec 21–22 | Author scientific review and conference packaging, contingent on completed evidence |

The schedule is ambitious. If compute or data coverage is insufficient, reduce exploratory variants before reducing baseline strength, temporal separation, or the required real-report evaluation. Do not manufacture a positive claim to meet the deadline.

## Paper structure and decision gates

ICAISC requests full papers preferably around twelve pages, with an anonymized PDF and the specified source package. Plan for twelve pages including references, subject to a final check of the official instructions. [ICAISC author instructions](https://icaisc.eu/)

Allocate the manuscript to motivation and related work; the inherited graph construction and new intervention semantics; equation (2) and GPU execution; experimental design; results and failure cases; and limitations.

Prepare five compact figures:

1. Linked graph, list, and report interface showing one concrete intervention.
2. Full versus annotation-removed belief models and the two terms of equation (2).
3. Paired synthetic effects across useful, irrelevant, and misleading reports.
4. Native real-data effects by independent block, with semi-synthetic stresses separately labeled.
5. One successful and one harmful intervention trace, including option changes, resources, and retraction.

Use a main table for H1/H2 and guards, and a smaller table for GPU runtime, attention costs, and component removal. Every result figure must derive from saved records.

The paper is ready for author submission review only when the new equation is implemented and ablated, both synthetic and native real evidence are present, the report-aware baselines are competitive and fairly resourced, and all discrete decisions replay. Unsupported hypotheses can still be reported in a valid paper, but the title, abstract, and conclusions must reflect the measured outcome.

The defensible initial claim is about **a human-compatible intervention mechanism evaluated with agent substitutes**. Claims about people detecting overlooked knowledge more effectively, understanding the graph faster, trusting the system appropriately, or experiencing less workload require a subsequent human study. That follow-up should use an information-equivalent graph/list comparison, randomized task order, independent participants, and participant-level analysis.
