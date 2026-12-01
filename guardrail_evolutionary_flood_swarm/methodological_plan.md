# Methodological protocol for generative evolutionary sensing swarms

Prepared November 30, 2026. Status: prospective protocol to implement and freeze after a disjoint feasibility pilot. No results have been produced.

Read this with the [high level research direction](research_plan.md), [simulation and compute plan](simulation_compute_plan.md), and [figure and submission plan](paper_figures_submission_plan.md). The next research session should start with [NEXT_SESSION.md](NEXT_SESSION.md). This document supplies the implementation and analysis decisions that the earlier high level plan leaves open.

## Research contribution and practical question

Develop **Generative Partition-Recoverability MAP-Elites**, or GPR-ME, for a civilian flood-monitoring sensor swarm. A fixed fleet hosts a bounded population of generative software agents. Their private memories and received messages inform executable plans, role assignments, requests for corroboration, and software descendants. An offline LLM mutation operator evolves typed local coordination protocols. A recovery descriptor preserves protocols that retain useful options when the communication graph splits.

The question is whether this search mechanism improves timely delivery of valid evidence under the same physical resources, information restrictions, enforcer, and inference limits. The practical output is a measured operating range: when generative coordination earns its latency and cost, when a conventional controller is preferable, and when communication or sensing limits make additional software agents ineffective.

The foundation is [Evolution through Large Models](https://arxiv.org/abs/2206.08896), [MAP-Elites](https://arxiv.org/abs/1504.04909), and local generative control exemplified by [LLM2Swarm](https://arxiv.org/abs/2410.11387). The candidate novelty is the recovery-guided archive for grounded sensing protocols, not LLM mutation, memory, decentralized shielding, or replication credits alone. Retain the closest-work comparison in the high level plan and update it before freezing the novelty claim.

## System boundaries and task definition

Use eight differential-drive sensor carriers in a 40 by 40 metre traversable environment, with static obstacles and designated reporting gateways. Primary episodes last 180 simulated seconds. The full numerical specification is in the compute plan. Sixteen- and twenty-four-body experiments are held-out scaling diagnostics.

Keep three populations distinct: physical bodies, physical sensors, and software agents. A child agent inherits permitted knowledge and controller context, not a new body, sensor, radio, or battery. At most one admitted motion command controls a body at a time. All agents resident on a body share its radio, sensing schedule, and inference allowance.

Define each monitoring task as a record with task ID, release time, deadline, monitoring location, modality, required number of distinct physical sensor sources, observation-age limit, priority, and a fixed reporting gateway. Start with 12–24 tasks per episode, weights 1 or 3, 45–90 second deadlines, and a 15-second maximum observation age at first valid delivery. Require acquisition at or after task release; a fresh but earlier reading does not satisfy the task. Keep releases early enough that registered deadlines lie within the episode; do not censor late tasks. Make half the tasks require two sensor sources in the initial balanced benchmark, then freeze the fraction after the pilot.

Use a mixture of scheduled monitoring requests and event-triggered requests. Initial instructions give all methods the same static map and service rules. A newly released task enters the relevant gateway's outgoing queue; it reaches agents only through actual modeled communication. A local sensor can also discover a relevant event. The evaluator retains every issued task, including requests never received by an agent. Record unavailable-task announcements separately so their effect can be understood.

The environmental generator and task list are independent of controller output. Synthetic fields provide controlled ground truth. A raw observation contains sensor ID, host ID, acquisition time, location, modality, measured value, quality metadata, and an immutable observation ID. Sensor noise is indexed by world, sensor, and acquisition opportunity, not by the number or order of random calls made by a policy. A copied observation retains the same identity.

For synthetic fields, freeze a measurement-tolerance rule, initially three nominal noise standard deviations, for objective scoring. Bias and correlated faults may cause a syntactically genuine observation to be wrong. The executor verifies provenance and permissions; it cannot use evaluator-only truth to decide whether the measurement is accurate. The evaluator checks accuracy, source diversity, age, location, and delivery time. Generated prose and invented measurement IDs cannot satisfy a task.

The external suite uses USGS temporal observations with separate basin/event/time splits. Record what is replayed and what remains synthetic, including motion, communication, and added sensor faults. Do not describe interpolated gauge data as validated flood hydrodynamics. [USGS data documentation](https://api.waterdata.usgs.gov/docs/ogcapi/migration/)

## Generative state and executable protocol

Each agent has a local evidence store, bounded episodic memory, role, commitments, inbox, current plan, and view of its host's resource ledger. Keep observation, hypothesis, peer assertion, and reflection-summary types separate. Reflection retains evidence references and acquisition times. No prompt may contain hidden field values, future failures, undelivered messages, other agents' private stores, or global task completion.

The frozen Qwen3-8B backbone receives an agent-local snapshot and a protocol genome. It generates a structured plan or message at an event, rather than every physics tick. Registered events include new tasks, conflicting readings, loss of contact, failed delegation, completed plans, low energy, and expired commitments. A minimum two-second event debounce and one pending request per agent prevent free repeated deliberation. Audit both executed and suppressed triggers.

The genome is a restricted typed object. Initial limits are four role definitions, eight trigger clauses, eight memory-selection clauses, four steps per generated plan, and 1,024 tokenizer tokens for the canonical genome. Limit runtime outputs to 192 tokens initially and offline mutations to 1,024; the pilot must verify that the grammar fits these limits. The 4,096-token context is the total prompt plus generated tokens: runtime prompts must fit 3,904 tokens and mutation prompts 3,072. Required fields include version, roles, trigger rules, message priorities, delegation/replication conditions, memory selection, and plan-composition instructions. Free-text fields cannot introduce new tools or alter permissions.

Allowed primitives include move to a reachable waypoint, sample, inspect locally available evidence, request corroboration, transmit a typed message, propose a role, request a descendant, retire, and wait. Plans contain current preconditions, expiry, resource requests, evidence references where applicable, and a fallback. A deterministic compiler checks typed fields, size, bounded step counts, and allowed operations. It cannot prove arbitrary natural-language instructions safe or terminating; the executor independently enforces all limits.

The shared model server shares weights only. Logical agents have separate requests and stores. Primary runs emulate local inference availability with a latency distribution calibrated on the local RTX 5000 Ada; a separate simulated gateway-dependent mode denies inference when the required route is unavailable. Model hardware sharing does not demonstrate on-board 8B inference or physical disconnected deployment.

### Algorithm 1 Asynchronous local execution

```text
Inputs: frozen genome g, model and parser, local stores, enforcer,
        physical simulator, network queues, registered event rules.
For each simulation tick, using a frozen event-order and tie rule:
  1. Advance physics using the last admitted low-level controls.
  2. Complete sensing and deliver only packets whose arrival time has passed.
  3. Update private evidence, memory references, and commitments.
  4. For completed model requests:
       parse the proposal; verify expiry and current preconditions;
       validate provenance, permissions, and current credit ownership;
       admit through the host executor or record rejection and fallback.
  5. Arbitrate the single actuator authority and bounded radio service per body.
  6. On a registered decision event, if no request is pending and budget remains:
       snapshot that agent's causal context; enqueue one generation request;
       retain the current valid plan or fallback while the request is pending.
  7. Execute admitted primitives; durably reserve before child admission;
       serialize messages; settle only acknowledged or fenced operations.
  8. Append observations, request/completion IDs, decisions, and ledger transitions.
```

Requests become usable at modeled completion time in reproducible simulations, or actual completion time in wall-clock tests. A slow request never pauses all agents. Infrastructure wall time may be slower than simulation time in calibrated replay; keep those clocks separate. Use common low-level navigation and event arbitration for every method. Greedy or learned non-generative controllers retain their actual cheaper inference timing; latency matching is a diagnostic, not a handicap imposed on the main baseline.

## Objective and evolutionary search

For task j let w_j be its fixed priority, and let I_j be one only when all required valid evidence reaches its registered gateway by its deadline. The primary completion score is

\[
C_e(g)=\frac{\sum_{j\in J_e}w_j I_j(g)}{\sum_{j\in J_e}w_j}.
\tag{1}
\]

Require nonempty task sets. Keep lost, unvisited, unannounced, and budget-exhausted tasks in the denominator. Count a task once. Also report raw valid on-time tasks per 100 issued: a five-point change in weighted completion is not necessarily five extra tasks per 100.

Let p_e(t), a_e(t), and q_e(t) denote pending, active, and quarantined credits, B the global credit supply, M the number of training episodes, and T the horizon. Define quality and archive descriptors by

\[
\widehat C(g)=M^{-1}\sum_e C_e(g),\quad
\rho(g)=\frac{1}{MTB}\sum_e\int_0^T[p_e(t)+a_e(t)+q_e(t)]\,dt,\quad
R(g)=Q_{0.10}\{c_f(g)\}_{f=1}^{K},\quad b(g)=(\rho(g),R(g)).
\tag{2}
\]

The charged-credit descriptor includes quarantined credits so uncertain allocations do not disappear from resource cost. This refines the earlier active-plus-pending occupancy descriptor. With varying episode horizons, normalize each episode separately before averaging.

For c_f, use exactly two snapshots across the entire four-world training panel: the designated partition world's state at 60 seconds and the designated mixed-condition world's state at 120 seconds. Fork each snapshot into two communication-cut probes, giving four forks total per candidate. Freeze this world/time selector across candidates and methods within a search seed. Continue for 30 seconds with a fixed nonempty probe workload; existing work consumes resources but only probe tasks enter c_f. Preserve memories, in-flight packets, generation requests, credits, and physical state. Freeze probe task placement rules and cut generators independently of candidate outcomes. Reject an invalid scenario before applying any method, not because a candidate performs poorly.

Use an empirical type-7 linear quantile for the initial K = 4 fork scores. Four probes are a search descriptor, not an estimate of rare-event reliability. Reassess finalists on eight fresh development probes and publish descriptor instability. Final selection uses validation completion, not a test outcome.

### Algorithm 2 Generative recovery-guided protocol evolution

```text
Inputs: restricted genome grammar; fixed LLM; shared enforcer;
        training bank; probe bank; validation bank; search seed;
        candidate and GPU-hour ceilings; archive/tie rules.
Initialize a 6 x 6 archive with frozen pilot-derived edges and common seed genomes.
For each budgeted candidate proposal:
  1. Select a parent uniformly from occupied cells, or a common seed if empty.
  2. Request one bounded genome mutation; meter and retain its raw output.
  3. Compile typed fields. If invalid, record rejection; the proposal still costs budget.
  4. Run the registered ordinary training episodes with Algorithm 1.
  5. Compute quality C_hat and charged fraction rho; save registered snapshots.
  6. Run registered counterfactual forks and compute R.
  7. Map (rho,R) to a fixed archive cell.
  8. Replace its incumbent only for higher C_hat; use the frozen tie rule.
Select at most four finalists per search seed from training archive quality.
Re-evaluate those finalists on the untouched validation bank and fresh probes.
Select one by mean validation completion, then freeze genome and dependencies.
Return the selected genome, complete archive history, and cost/provenance ledger.
```

Derive six-bin descriptor edges from empirical quantiles on one disjoint pilot genome panel, using the same procedure for both quality-diversity methods. Freeze the edges, endpoint convention, and pilot hashes; assign cells by ordered-edge lookup. If repeated edges leave fewer effective bins, report that and resolve descriptor collapse before freezing rather than pretending the archive has 36 distinct cells. Break quality ties first by lower measured training cost and then by a stable genome hash. Finalists are the four highest-quality distinct genomes, with stable ties; do not hand-pick attractive roles. Validation ties use lower cost and then hash. If fewer than four valid finalists exist, record that fact rather than generating unbudgeted replacements.

Start with 64 candidate proposals per searched method per seed, including common initialization, and **four ordinary episodes per valid candidate**. Select a balanced four-world panel per search seed from the training bank, covering healthy, partition, host/process failure, and mixed sensing/communication conditions. Keep that panel and its exogenous random keys fixed for every candidate and incumbent within that search, with matched panels across methods. This makes archive fitness comparable; do not rotate candidate panels while retaining old incumbent scores. Inspect generalization on separate validation worlds. Plot development curves at 16, 32, and 64 proposals. If the archive remains unstable or the descriptor collapses, increase or revise development search before test access; 64 is a feasibility starting point, not evidence of adequate optimization.

The ordinary MAP-Elites ablation substitutes normalized role-switching frequency for R while retaining the model, mutation operator, genome, and archive size. Enforce a common ten-second minimum role-hold time after birth or the last committed role change, resetting the timer on process restart and accumulating it only while the agent is live. Define switching frequency as ten seconds times the number of committed role changes divided by total live-agent seconds, which lies in [0,1] under that hold rule; use zero if no agent is ever live. Exclude initial role assignment, child creation, rejected proposals, and unchanged-role proposals from the numerator. Freeze its pilot-derived bin edges with the same procedure used for R. Compute its recovery probes for the equal-candidate comparison so diagnostic information and accounting can be audited, but do not use them for archive decisions. In a separate equal-GPU-time comparison, allow its production version to omit unused probes and spend saved compute on further candidates under a frozen extension rule. The scalar evolutionary baseline uses the same mutations and a validation-tuned objective C_hat + lambda R. It must not receive extra tuning for free.

## Theoretical results and their tests

### Proposition 1 Conserved authorization

Assume exclusive durable credit ownership, reservation before execution, an injective association between live/admitted agents and charged credits, idempotent duplicate admission, trusted executors, and release only after acknowledged termination or effective fencing. Then

\[
f_t+p_t+a_t+q_t=B,\qquad N_{\mathrm{live}}(t)\leq p_t+a_t+q_t\leq B.
\tag{3}
\]

**Proof sketch.** Credits initially form a disjoint partition of B. Every admitted transition moves ownership or state without copying a credit. A launch requires a charged credit not already associated with another admission; uncertain execution remains charged. Induction over transitions proves conservation and the live-agent bound. Conservation by itself is insufficient if one credit can launch two processes.

This is an implementation-specific application of established conservation principles, not the paper's novelty claim. [Fault-tolerant budget conservation](https://arxiv.org/abs/2610.00349)

Implement a bounded explorer for two hosts and at most four credits, including duplicate launch/transfer messages, lost acknowledgments, restart between reservation and launch, late completion, and parent retirement while children remain live. Also include a deliberately faulty timeout-refund variant: the explorer must find its counterexample. Report state-space bounds and transition coverage. Large-run zero-violation counts complement these checks but do not prove arbitrary implementation correctness.

### Proposition 2 Deadline-aware evidence reachability

For fixed physical trajectories and contact opportunities X, construct a relaxed time-expanded graph. Vertices represent bodies/gateways at simulation times. Storage edges retain evidence; contact edges represent every physically possible transmission under geometry, occlusion, injected partitions, and minimum transport delay. Ignore bandwidth competition, inference delay, energy, and allocation limits. Seed labels at every potential valid measurement opportunity along X, not just measurements actually chosen. Labels retain physical sensor identity.

For task j requiring k_j sensor sources, let R_j(X) be the set of distinct physical sensors whose potential valid observations after release have a time-respecting path to the registered gateway by the deadline. Then

\[
z_j(X)=\mathbf 1\{|R_j(X)|\ge k_j\},\qquad
U(X)=\frac{\sum_j w_j z_j(X)}{\sum_j w_j},\qquad
C(g\mid X)\le U(X).
\tag{4}
\]

**Proof sketch.** Each successful task has the required valid distinct-source observations. Each observation has an actual acquisition/storage/transmission history contained in the relaxed graph. Thus success implies z_j = 1; weighting and summing yields the bound.

Implement sensor-ID bitset propagation in increasing time. To preserve an optimistic bound, relax post-acquisition freshness limits if the bitset representation does not retain observation timestamps; do not accidentally discard a path that delivered fresh evidence earlier than the deadline. Temporal rounding must never remove a feasible actual path. A static union of links is insufficient because their ordering matters. [Temporal networks](https://arxiv.org/abs/1108.1780)

Use a fixed-mobility suite for a common cross-method U. For each registered trace, all methods inherit the same body trajectories while controlling sensing, reasoning, routing, and replication. The difference U minus C identifies unused sensing/communication opportunity. For ordinary adaptive motion, U computed from the realized trajectory is conditional on that method's movement and is not a global optimum. Never replace the primary score with C/U; poor movement could reduce the denominator.

Test twelve tiny graphs with exhaustive path enumeration and twelve larger fixed-trajectory layouts. Include a permanent cut, early reconnection, links in the wrong temporal order, only one reachable sensor for a two-source task, and a low-bandwidth case where the bound is optimistic. Every observed successful task must satisfy z_j = 1. A violation signals an evaluator, provenance, graph, or information-leak bug, not superhuman coordination.

The practical theoretical statement is limited but useful: software replication cannot create independent physical evidence or transmit through an information cut after a deadline. GPR-ME must exploit existing opportunities better. Neither proposition proves that its evolutionary search wins; that is the empirical question.

## Baselines and causal comparisons

Use six main methods: tuned conventional decentralized coverage/allocation; parameter-sharing MAPPO with decentralized execution; fixed-protocol event-triggered LLM agents; ordinary generative MAP-Elites; scalar generative evolutionary search; and GPR-ME. All receive the same causal information in a representation they can consume, shared primitives, task definitions, motion controller, and enforcer. MAPPO may use centralized training critics, but actor execution remains local and the training-information difference is declared. [MAPPO](https://arxiv.org/abs/2103.01955)

Select the headline comparator on development results only. For H1 choose the strongest eligible practical method by validation stress completion; for H3 choose the stronger conventional/MAPPO alternative. Aggregate over independent policy seeds before method selection. Freeze ties by lower cost and then method ID. Publish all pairwise estimates, not only the selected comparison.

Mechanism arms are full GPR-ME, memory removed, replication disabled, communication removed, meaning-shuffled communication, and zero modeled inference latency. Also run deterministic generation replacement with actual and matched latency. Retain the selected genome, interface, memory representation, and permissions in those replacements; only plan/message composition changes. Tune the template interpreter on development data. This estimates the effect of the implemented generative component, not all possible generative reasoning.

For shuffled messages, preserve transport, byte count, source/provenance framing, and timing while altering valid semantic payloads through a registered permutation. Report messages rendered invalid by the intervention instead of silently dropping them. Compare no-communication results with and without radio-cost compensation to distinguish information from resource savings; any added arm requires an explicit compute-matrix entry before freeze.

## Statistical protocol and practical endpoints

Preserve these proposed margins: H1 full system versus selected comparator at +0.05 weighted completion on stress cases; H2 versus ordinary generative MAP-Elites at +0.02 on the same cases; H3 versus the selected non-generative alternative at +0.03 on unseen task/fault combinations; G1 healthy-operation noninferiority at -0.02; G2 zero executed structural violations.

Use five independent search seeds for searched methods and MAPPO, five generation seeds for the fixed LLM protocol, and one frozen deterministic conventional configuration. Evaluate 60 independent stress blocks, 60 unseen-combination blocks, 60 healthy blocks, and twelve external basin/event blocks, with two nested realizations each. The deterministic controller has no invented training replicates. External evidence remains descriptive if independence or event count is limited.

Average nested realizations within each block/seed. Estimate paired-scenario effects with a crossed bootstrap, using 10,000 resamples. Resample scenario blocks jointly across methods, but resample independent policy/generation seeds separately for each method unless an actual matched-search construction is registered. Identical numerical seed IDs alone do not establish paired training replicates. For a deterministic baseline its per-block result is reused without inflating its sample size. Display two-sided 95% intervals; their 2.5th-percentile lower endpoints supply the one-sided 97.5% bounds. Verify analysis with synthetic data having known effects and dependence before any test access.

Success requires the lower bound above the registered margin. An upper bound below it rules out the target; an interval crossing it is inconclusive. The full advertised claim is a conjunction of H1, H2, H3, G1, and G2, not a menu from which to select favorable endpoints. Use a separate prespecified adjustment if making additional individual confirmatory claims. Mechanistic and scaling suites are secondary unless their margins and multiplicity plan are frozen in advance.

Estimate variance and power on a disjoint pilot. The 60-block design is a planning choice, not a guarantee, particularly with only five independent searches. Check between-search variation and publish every seed. Increase sample size before opening the test bank when warranted; never stop early on significance or extend only after a disappointing test result.

Report weighted completion and raw on-time valid tasks per 100, unrecovered-run fraction, censored time to recovery, p95 latency among valid completed reports, evidence age, radio KiB per valid report, modeled energy, measured runtime GPU-seconds/cost, and generation/guardrail failures. Display completion beside conditional latency so nonresponses are visible. When there are no valid reports, latency and bytes-per-valid-report are undefined, not zero; retain those episodes in completion and total-cost statistics. Register recovery as restoration of a service-rate threshold for a fixed interval; otherwise report time to next valid report, which is less ambiguous. Never omit non-recovering runs. Label energy as normalized model units unless independently calibrated.

Allocate measured batch-level GPU time across all attempted episodes, including failures, and publish total time and the allocation rule. Local rental cost is not applicable; report electricity cost only with measured energy and a stated tariff, separately from simulated robot energy. Incremental cost per extra valid task is interpretable only when extra valid tasks are positive; otherwise report that the method is dominated or that the ratio is undefined. Keep development-search cost separate from deployment inference cost.

## Implementation artifacts and correctness gates

Implement modules for world generation, local observation projection, network/timing, agent memory, model serving, typed protocol compilation, enforcer/ledger, evolutionary search, baselines, evaluation, analysis, and plotting. Separate hidden world state from actor-facing interfaces at the type and API level. Keep the same interface in VMAS, process validation, and Gazebo adapters.

Each job must record method, suite, block, nested realization, policy seed, generation seed, engine, timing mode, genome hash, protocol hash, model/tokenizer revisions, source commit, and cost counters. Save:

- episode metrics with raw numerators/denominators and terminal failure reason;
- trajectories and contact opportunities with physical-body IDs;
- sensing/provenance and delivered-message events;
- model requests, completions, parsing outcomes, and request/ready/execute times;
- credit transitions, launch IDs, lineage, and quarantined allocations;
- search archives, mutation failures, validation selections, and compute curves.

Before performance runs, test causal-information isolation, no duplicate physical evidence, exclusive actuator authority, reservation before launch, late-plan rejection, byte/token accounting, deterministic world replay, graph-bound correctness, and deliberately faulty guardrail mutants. Then run the process harness, timing pilot, and independent-engine primitive checks specified in the compute plan.

Test-time bugs require a new protocol/source version and rerunning all affected comparisons, not silently repairing only the proposed method's failures. Preserve the original run ledger and explain what changed. Infrastructure failure can be rerun with the identical job key under a frozen rule; invalid plans, budget exhaustion, deadlocks caused by policy, and missed deadlines remain algorithm outcomes.

## Result interpretation and paper use

Write the paper around executed behavior and registered evidence. H1 plus H2 supports the proposed method's practical value; H1 without H2 supports a useful system but not the recovery descriptor. H3 is system-level superiority over the tested alternatives, while generation replacement addresses attribution. Simulator ranking reversals narrow fidelity claims. Failure to beat baselines can support an honest cost/robustness study, but requires revising the title and abstract.

The [figure and submission plan](paper_figures_submission_plan.md) maps every claim, theorem, algorithm, table, and rich figure panel to required artifacts. No plotted result or performance claim should exist without a traceable run and analysis output.
