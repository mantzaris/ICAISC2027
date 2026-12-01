# Research plan for generative evolutionary swarms in civilian flood monitoring

> Execution update (November 30, 2026): the user authorized the existing **RTX 6000 Ada** Pod only. Historical L40S choices, alternative GPU recommendations, quoted prices and multi-worker calculations below are superseded planning history, not current hardware or provisioning instructions. Hardware, persistent storage, installed software and the actual rate remain unverified until SSH access is restored. Do not create additional paid resources or terminate the Pod. See `progress.md` for current execution status.

Revised November 30, 2026 for ICAISC 2027. This revision makes GPU-served generative agents and embodied swarm experiments central to the study.

**Execution companion:** Begin with [NEXT_SESSION.md](NEXT_SESSION.md). The [methodological protocol](methodological_plan.md), [simulation and compute protocol](simulation_compute_plan.md), and [figure and submission plan](paper_figures_submission_plan.md) provide the current detailed design and supersede rough settings or counts below. They add comparable fixed training panels, normalized archive descriptors, theoretical checks, and a fully counted evaluation matrix.

**Working title:** Generative Self-Replicating Evolutionary Agentic Swarms with Autonomous Embedded Guardrail Enforcers for Civilian Flood Monitoring

**Method:** Generative Partition-Recoverability MAP-Elites, abbreviated GPR-ME.

**Research question:** Can evolution guided by recovery from communication failures discover generative local protocols that coordinate sensing, evidence exchange, role reassignment, and bounded software replication better than strong conventional and generative swarm controllers?

**Recommended execution:** use the existing user-reported RunPod RTX 6000 Ada GPU (actual VRAM inspection pending), a shared open-weight 8B language model, GPU-vectorized planar physics, and isolated agent state. One GPU fits the core workload; the detailed simulation plan derives parallel worker count from the measured pilot and remaining conference schedule. Final concurrent GPU count depends on the measured pilot and remaining run window. The [RunPod execution plan](runpod_execution_plan.md) specifies memory, inference, budget, and reproducibility assumptions.

All novelty and performance statements below are prospective hypotheses. The study must generate the experimental evidence; neither a plan nor generated dialogue establishes real-world swarm experience.

## High level study

1. Construct a civilian environmental sensing task with a fixed fleet of mobile sensor platforms, stationary gauges, obstacles, limited radio links, and time-sensitive reporting requirements.
2. Give each software agent a private memory, local observations, commitments, and a generative decision loop. Agents generate executable sensing plans, role proposals, evidence requests, messages, and authorized child-agent specifications.
3. Use an LLM mutation operator to evolve typed role-and-communication protocols. Extend MAP-Elites with counterfactual partition recovery as an archive descriptor; retain an immutable execution and permission layer.
4. Evaluate actual trajectories, received evidence, message delivery, role changes, inference latency, and replication lineage. Use both common and difficult environmental conditions, such as sensor faults and conflicting observations.
5. Test the same protocols in separate agent processes and in a small independent physics-engine suite. Publish representative failures as well as successful collective behavior.

The paper's scope is generative coordination of a civilian sensing swarm. It studies how physical resources and software reasoning interact, while keeping the number of physical platforms fixed.

## Civilian task and physical embodiment

Use 8 mobile ground sensor platforms for the primary search and confirmatory suites, with 16 and 24 in held-out scaling tests. Use one ground-platform dynamics family, such as differential-drive sensing rovers operating on designated traversable paths around drainage infrastructure and river margins. Stationary gauges and reporting gateways supplement the mobile sensors. Avoid mixing boats, aircraft, and ground vehicles in the first paper.

The swarm must obtain fresh measurements, investigate inconsistent readings, and deliver evidence to designated reporting gateways before deadlines. Some tasks require corroboration from a different physical sensor. A second software agent on the same sensor does not create independent evidence. Tasks arrive as environmental events and service requests; their weights, deadlines, and required evidence are fixed independently of the controller.

A representative scenario is a rising environmental anomaly near two monitoring locations, followed by loss of a communication relay and a biased sensor. Local agents may specialize into sampling, verification, relay, and analysis roles. They must decide whether to revisit a location, request corroboration, move a relay platform, or create an analysis descendant on a reachable host. These are available behaviors, not a script dictating the successful team arrangement.

Replication creates a software agent containing its controller context, role, memory references, and resource allocation. It does not create a robot, sensor, battery, radio, or extra motion authority. Several agents can reside on a platform, but one trusted platform executor owns the actuator interface and arbitrates requests under the same action budget for every method. Losing a software process and losing its physical host are distinct faults.

## Prior methodology and novelty

The revision improves previous generative swarm and evolutionary methods for a different application: reliable civilian environmental evidence collection under intermittent connectivity and bounded software reproduction.

| Primary prior work | Established method | Proposed extension or comparison |
| --- | --- | --- |
| [LLM2Swarm, Strobel et al. 2024](https://arxiv.org/abs/2410.11387) | LLM-generated controllers and local runtime LLM reasoning for robot swarms. | Quantitative evaluation of generated protocols under explicit communication, inference, and replication constraints. |
| [LLM-Foraging, Li et al. 2026 preprint](https://arxiv.org/abs/2605.01461) | Event-triggered language-model decisions above fixed motion and sensing. | Move from resource collection to evidence-driven sensing, corroboration, and recovery; retain the useful separation of slow reasoning and fast control. |
| [Evolution through Large Models, Lehman et al. 2022](https://arxiv.org/abs/2206.08896) | LLM mutation operators combined with MAP-Elites. | Evolve typed local protocols and preserve diversity in recovery after partitions, rather than claim LLM mutation itself is new. |
| [MAP-Elites, Mouret and Clune 2015](https://arxiv.org/abs/1504.04909) | An archive of high-performing, behaviorally diverse solutions. | Add a recovery descriptor that measures useful sensing and evidence delivery after connectivity changes. |
| [SwarmBench, Ruan et al. 2025](https://arxiv.org/abs/2505.04364) | LLM swarm evaluation with local perception and communication. | Add continuous planar dynamics, asynchronous execution, constrained software replication, and grounded monitoring tasks. |
| [Generative Agents, Park et al. 2023](https://arxiv.org/abs/2304.03442) | Memory, reflection, planning, and interaction. | Use these as existing architectural components, with physical and evidence-based evaluation rather than believability scores. |

Decentralized shielding and fault-tolerant budget conservation are also prior work. The enforcer should reuse those principles, with explicit assumptions, rather than claim a new general safety theorem. [Shield Decentralization](https://proceedings.neurips.cc/paper_files/paper/2022/hash/57444e14ecd9e2c8f603b4f012ce3811-Abstract-Conference.html), [Zhu and Wang 2026 preprint](https://arxiv.org/abs/2610.00349)

The **candidate methodological contribution** is partition-recovery-guided evolution of generative role-and-communication protocols. The recovery descriptor preserves protocols that leave useful evidence, commitments, role capabilities, and replication permissions distributed across the swarm before a cut. The hypothesis is that ordinary performance or behavioral descriptors can discard these protocols prematurely.

The **candidate application contribution** is a reproducible embodied monitoring benchmark that couples evidence quality, physical sampling, communication failures, and bounded software descendants. Neither adding an LLM nor adding flood-themed data alone establishes novelty. Complete a closest-work comparison before protocol freeze; if an equivalent mechanism exists, narrow the novelty claim accordingly.

## Generative agent architecture

### Private state and causal observation

Each agent maintains a timestamped observation store, bounded episodic memory, current role, local map or belief summary, task commitments, inbox, and resource ledger view. Prompts contain only local observations, permitted inherited knowledge, and messages already delivered through the modeled network. The evaluator's hidden environmental state, future failures, global task completion, and other agents' private stores are unavailable.

Reflection creates a concise summary with links to the underlying evidence. A summary cannot change a measurement, reset its timestamp, or turn a hypothesis into a fact. Keep hypothesis, observation, and peer assertion types distinct. On reconnection, exchange versioned evidence and commitments; copied reports retain source IDs so repeated circulation is not counted as independent corroboration.

### Slow generation and fast execution

Use one pinned Qwen3-8B checkpoint as the initial generative model. Each logical agent makes independent requests to the shared inference server. Sharing immutable weights is a compute optimization; it provides neither shared memory nor global coordination. This is **logical decentralization on centralized inference hardware**, not evidence that every disconnected rover can host an 8B model. [Official model card](https://huggingface.co/Qwen/Qwen3-8B)

Trigger generation at meaningful events: a new task, contradictory readings, a failed delegation, contact loss, insufficient energy, or expiry of a plan. The model generates short typed plans, evidence requests, role proposals, and peer messages. For example, it may propose to sample a reachable location, ask a neighbor for a second sensor reading, reserve a verifier descendant, and release that descendant after the report is acknowledged. The sequence and parameters are generated from current local context.

Plans compose allowlisted primitives such as move to a reachable waypoint, sample, inspect a local observation, request corroboration, transmit evidence, propose a role, create a software descendant, retire, and wait. Every proposal includes preconditions, evidence references where relevant, an expiry, a resource request, and a fallback. Generated prose without an executed effect does not count as behavior. Structured decoding helps enforce output syntax, but the executor must still validate meaning and permissions. [vLLM structured outputs](https://docs.vllm.ai/en/latest/features/structured_outputs/)

Use a common fixed low-level controller for navigation and actuation. Physics and sensing continue while the model is thinking; the previous valid plan or a defined fallback continues. A late plan can be rejected because its evidence, route, or reservation has become stale. Generation, reflection, repairs, and rejected requests all consume the registered token and latency budgets.

### Genuine but bounded software reproduction

A child carries the approved controller version, a generated role specification, a permitted subset of parent memory, its own independent state, and exclusive allocated resources. It can itself request descendants. Its startup and memory transfer take time and consume capacity. Remote creation requires a reachable authorized host and completed handshakes; no instantaneous creation across a partition is allowed.

Keep a conserved supply of concurrent-agent credits. If F, P, A, and Q are free, pending, active, and quarantined credits, respectively, require

\[
F_t+P_t+A_t+Q_t=B,\qquad N_{\mathrm{live}}(t)\leq P_t+A_t+Q_t\leq B.
\]

Persist the charge before starting a process. Pending starts can already be physically running while acknowledgment is outstanding, which is why P appears in the bound. Use exclusive ownership, unique operation IDs, and conservative settlement. A timeout cannot refund a credit for a potentially live remote process. Release requires acknowledged termination or effective fencing; otherwise quarantine it.

The immutable core enforces agent count, per-host capacity, tool access, actuator arbitration, and message/inference budgets. A learned or generative monitor can flag suspicious proposals, but cannot expand these permissions or replace the deterministic checks. Separate these structural guarantees from empirical collision, energy, and semantic-error rates; they are not a proof of arbitrary safe behavior.

## Evolutionary method

The evolved object is a **typed protocol genome**, not the model weights. It contains role definitions, event-trigger rules, bounded memory-retrieval instructions, message priorities, delegation conditions, replication conditions, and plan templates with compositional slots. Fix the grammar, maximum genome size, vocabulary of tools, and all resource ceilings before evaluation.

An offline LLM mutation operator proposes edits to an existing genome using training outcomes. A compiler checks a restricted typed language with explicit step limits and no arbitrary loops, rejecting invalid fields, unsupported tools, and permission changes. These checks do not prove that free-text role or memory instructions are safe or terminating. The executor independently limits actions, recursion, time, and resources. Accepted genomes control the runtime generative agents. Record both proposed and accepted mutations, including failures. Offline evolution is explicit; test-time protocol weights and genomes are frozen, while agents continue generating new plans and roles from observations.

Use a small initial MAP-Elites archive with 6 by 6 cells. Its axes are mean occupied-or-reserved agent fraction and **counterfactual partition recoverability**. Quality within a cell is ordinary evidence-backed completion under the development task mixture. Start with standard parent sampling and one mutation per proposal. Failure-witness-guided mutation is a possible later ablation, not another required novelty claim.

For every candidate, choose two fixed training snapshots and two predefined communication cuts per snapshot. Continue each fork for a short registered horizon with fixed, nonempty probe tasks. Keep actual agent memories, in-flight messages, reservations, battery state, and generation latency. Probe tasks have fixed priorities and evidence requirements; existing work still consumes capacity. Let

\[
c_f(g)=\frac{\sum_{j\in J_f}w_j\,\mathbf{1}\{\text{valid required evidence for }j\text{ reaches its gateway by }d_j\}}{\sum_{j\in J_f}w_j},
\qquad R(g)=Q_{0.10}(\{c_f(g)\}_f).
\]

With only four forks this is a noisy lower-tail statistic, not a reliable estimate of rare-event risk. Freeze the quantile convention and re-evaluate surviving elites on additional development probes before selecting a deployed protocol. Probe denominators are fixed externally, preventing a poor nominal policy from gaming a recovery ratio. The probes are training-only diagnostics; runtime agents do not receive their masks or future outcomes.

The methodological claim is that preserving this recovery diversity helps discover better protocols than ordinary generative MAP-Elites or optimizing the same recovery statistic as a scalar reward. Count every diagnostic fork and mutation request in the development compute budget. Select one genome per independent search seed using a frozen validation rule.

## Fidelity contract

[VMAS](https://arxiv.org/abs/2207.03530) supplies GPU-vectorized 2D physics and extensible multi-robot scenarios. It is the fast search engine. Flood fields, asynchronous networks, energy, generative timing, and software reproduction require explicit implementation. Describe the result as physically grounded planar swarm simulation until stronger validation is obtained.

| Layer | Required implementation and measurable check |
| --- | --- |
| Motion | Differential-drive or another single declared ground model; finite speed, turning and acceleration; collision geometry, traversability, travel time, and energy. Check turning, stopping distance, and obstacle encounters against an independent implementation. |
| Sensing | Local range, sampling periods, noise, calibration drift, dropout, timestamps, and occlusion where applicable. Test that hidden state cannot enter prompts through convenience APIs. |
| Radio | Range and visibility dependence, serialized packet size, queues, bandwidth, delay, loss, duplication, and reordering. Generated language consumes bytes; local storage is not a global shared board. |
| Cognition | Separate memories and commitments; evidence provenance; stale-information handling; explicit costs for reflection and retries. |
| Timing | Fast control at a declared rate, initially 10 Hz, with slower asynchronous inference. No global barrier waiting for all LLM responses. |
| Reproduction | Fixed bodies and sensors; bounded processes; startup delay, memory transfer, population credits, shared per-body resources, and one actuator authority. |
| Failures | Distinguish sensor bias, process crash, host loss, radio loss, delayed inference, and uncertain child creation. Test reconnect reconciliation and stale commitments. |

Use a frozen inference-latency model calibrated from measured RunPod requests for the main reproducible simulator experiments. A request can become available only at its scheduled completion time. Use event-keyed randomness and isolated contexts so cloud batching cannot change the simulated information structure. Separately run measured wall-clock experiments with real inference queues, reporting missed deadlines and queue contention. Neither mode may grant free cognition during a partition or hide unavailable per-host inference resources. Declare whether an agent has modeled local inference or depends on a reachable inference gateway; a cloud-dependent mode loses inference access when its route is cut. Use local inference emulation as the primary mode and gateway dependence as a stress test.

Measure range/noise/latency parameters when possible; otherwise label them as assumed and sweep them. GPU use and attractive rendering do not establish physical realism. This study does not simulate fluid mechanics, tire–water interaction, or real flood response unless those capabilities are independently added and validated.

### Numerical prototype specification

These are initial engineering assumptions for an implementable prototype, not measured properties of a deployed rover or radio. Calibrate them with the chosen robot asset and pilot, then freeze the values and sensitivity ranges in a machine-readable manifest.

| Quantity | Initial setting |
| --- | --- |
| Arena and duration | 40 by 40 metres; 180 simulated seconds per episode. |
| Body and motion | Circular footprint radius 0.25 m; maximum speed 0.5 m/s, acceleration 0.25 m/s squared, and turning rate 1 rad/s; integration/control at 10 Hz. |
| Local measurements | 2 m sensing radius; one sample per second; noise standard deviation 0.02 of normalized sensor range, plus separately injected bias/dropout. |
| Radio | 12 m nominal range with obstacle occlusion; 2 KiB/s total transmit budget per host; 512-byte packets with fragmentation; initial latency range 0.1–2 seconds and loss 0–10%. |
| Tasks | 12–24 issued monitoring tasks; 45–90 second deadlines; priority weights 1 and 3; optional second-physical-sensor corroboration specified at task creation. |
| Energy | Normalized 100-unit initial capacity; 0.05 units/s idle plus 0.2 units per metre traveled, with measured-or-assumed sensing/inference charges recorded separately; low-energy starts form a separate regime. |
| Agent population | One initial software agent per mobile host; global concurrent credit supply B = 2 times the number of mobile hosts; maximum four resident agents per host. |
| Generation limits | At most one outstanding request per agent; team request cap 12 times the number of physical hosts, including reflection and repairs; software descendants do not increase this cap. |
| Recovery probes | Two fixed pre-failure snapshots; two cuts each; 30-second probe continuation with registered tasks whose deadlines fit that horizon. |

The main test uses eight physical hosts and a 96-request cap. Primary scaling comparisons preserve per-body resources and the 12-requests-per-body allowance; a separate fixed-total-budget diagnostic holds 96 requests and B = 16 at larger fleet sizes. Report these separately so scale is not confused with starving each agent of reasoning. Check task reachability under the prototype dynamics before selecting the mixture; retain deliberately impossible conditions as a labeled stress regime, not as accidental benchmark design.

## Data and environmental ground truth

Use independently generated spatial anomaly fields for controlled experiments. Their evolution and target events belong to the simulator, not to an LLM. Define restricted traversability independently from the controller. Include misleading sensor readings, contradictory peer reports, and failures whose true cause is hidden from agents. A deterministic evaluator checks measurements, timing, provenance, and ground truth.

Use public USGS gauge height and discharge records for an external replay suite and for temporal variability in additional scenarios. Separate basin/event/time partitions; check coverage before reserving Helene-era records as a held-out case. Preserve raw data, quality flags, units, missingness, and hashes. The [USGS API](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) provides observation records, not rover trajectories, arrival timestamps, radio measurements, or a validated spatial flood surface.

Do not treat interpolation between gauges as established flood truth. Label every interpolated or synthetic field. Station-stream replay can substantiate robustness to real temporal observations, while the spatial embodiment remains simulated. Do not count many windows from one storm as many independent disaster events.

## Experiments and comparisons

Train on limited layouts, ordinary anomalies, and a bounded communication-failure range. Test separately on unseen layouts, unfamiliar combinations of tasks and sensor faults, longer outages, larger swarms, and host losses. Keep environmental severity, task difficulty, and outage schedules independent of the method. Include impossible cases and credit-stranding scenarios rather than filtering them away.

| Comparator | Scientific purpose |
| --- | --- |
| Tuned decentralized coverage and task allocation | A competent conventional swarm controller with local structured observations, relay handling, and credit rebalancing. |
| Parameter-sharing MAPPO with decentralized execution | A learned non-generative baseline; use the same observation content and executable primitives. Report training curves and tuning budget. [MAPPO](https://arxiv.org/abs/2103.01955) |
| Event-triggered LLM agents with fixed protocols | Tests whether evolution improves over a strong generative swarm architecture. Same model, memory, tools, and runtime budget. |
| Ordinary generative MAP-Elites | Same genome, LLM mutation operator, model, and archive size; replace recovery axis with role-switching frequency. Primary methodological ablation. |
| Scalar generative evolutionary search | Same mutation and genome; tune ordinary quality plus lambda times recovery, without a diversity archive. Tests whether archiving adds value beyond the proxy. |
| GPR-ME | Full proposed method. |

Give conventional policies the same information in structured form. Do not create an advantage by encoding an essential observation only in prose that a baseline cannot read. All methods share the same motion controller, enforcer, physical resources, and causal communication interface. Give non-generative methods sufficient development tuning; report both performance and compute cost.

Match runtime token/call budgets across LLM methods. Match total development GPU-hour ceilings across search methods, counting mutation, reflection, diagnostic forks, repairs, and simulator work; also report comparisons at common evaluation counts using saved checkpoints. Baseline lambda and prompt tuning are charged. Report the full performance-versus-cost curves so the result cannot rest on a single favorable budget.

Mechanism interventions on a smaller prespecified suite remove memory, disable replication, remove communication, and shuffle message meaning while preserving byte and latency distributions. Add a runtime-generation replacement control: retain the selected genome, observation interface, memory store, permissions, and primitives, but replace LLM plan/message composition with a development-tuned deterministic template interpreter. Report both its actual faster execution and a latency-matched version to distinguish content effects from deliberation delay. It is a controlled test of this particular generation mechanism, not proof about all generative models. Distinguish a no-communication control from one that also saves radio cost. A latency-free LLM run is diagnostic only. If useful coordination survives removal of all communication, reconsider whether the observed gain is cooperation or independent parallel search.

## Falsifiable claims

Define a task's success by evidence, not a persuasive generated report:

\[
C_e=\frac{\sum_{j\in J_e} w_j\,\mathbf{1}\{\text{all valid required observations are delivered before }d_j\}}{\sum_{j\in J_e}w_j}.
\]

Every issued task stays in the denominator, including unvisited locations, lost work, and failures to corroborate. Score each task once. A copied observation, repeated report, or invented measurement cannot earn additional credit. Use the task's registered gateway; changing the recipient to a conveniently reachable one cannot turn a failure into success.

| Claim | Proposed success criterion |
| --- | --- |
| H1 Useful swarm performance | At least **0.05 absolute improvement in C** over the strongest development-selected practical comparator on the frozen stress mixture, after inference and communication costs. |
| H2 Methodological contribution | At least **0.02 improvement** over ordinary generative MAP-Elites with the same model, genome, resources, and tuning access. |
| H3 Advantage over non-generative alternatives | At least **0.03 improvement** over the stronger development-selected non-generative baseline on a separately frozen suite of unseen task/fault combinations. |
| G1 Healthy operation | No more than **0.02 loss** versus the H1 comparator under ordinary connectivity and demand. |
| G2 Structural validity | Zero executed violations of registered population credits, permissions, actuator ownership, and inference/message budgets in required tests. |

Use lower one-sided 97.5% confidence bounds above the respective margins for H1–H3 and above -0.02 for G1. Treat the full advertised claim as their conjunction with G2. An interval crossing its margin is inconclusive; an upper bound below the target rules out that target. Do not substitute an easier subgroup after looking at test results. H3 concerns the complete system versus the tested alternatives; the matched runtime-generation control is needed to attribute effects to generation. If H3 fails, do not claim a demonstrated advantage over non-generative alternatives.

Start with five independent search seeds and separate test suites: **60 independent stress blocks for H1/H2, 60 unseen-combination blocks for H3, 60 healthy blocks for G1, and 12 basin/event blocks for descriptive external replay**. Use two nested fault realizations per stress/novel block and two stochastic replicates per healthy/replay block. Fixed-protocol LLM baselines use registered generation seeds rather than fictitious training seeds. If twelve distinct external blocks are unavailable, report the actual independent event count and keep external evidence descriptive. Use paired scenarios and event-keyed randomness. Report uncertainty across both search/generation variability and scenario blocks, without treating timesteps, messages, or robots as independent samples. Freeze a crossed resampling analysis after a disjoint pilot.

Estimate power from pilot variability; 60 blocks is an initial planning choice, not a guarantee. For example, with paired standard deviation 0.10, detecting a true 0.09 benefit against a 0.05 margin at one-sided alpha 0.025 and 80% power needs about 49 independent blocks if search variability is negligible. Increase scenarios or search seeds before test access when required. Protect the confirmatory sample when reducing development sweeps.

Secondary results include false or unsupported reports, evidence age, useful coverage, duplicate effort, energy, radio bytes, inference tokens, p95 decision latency, collisions, denied proposals, role stability, and recovery time. A non-recovering run remains a failure with its horizon reported. Zero structural violations does not imply zero physical accidents or correct semantic interpretation.

## Demonstrating swarm behavior and fidelity

The evidence for collective behavior must connect local interactions to measurable team effects:

- Show role specialization, relay formation, coverage complementarity, fragmentation, and rejoining using agent-local traces and communication graphs. Do not require a particular formation in advance and then label its execution emergence.
- Remove a relay or verifier and measure reassignment, message rerouting, task loss, and recovery. Compare with interventions that preserve traffic while removing its information.
- Track each software descendant's lineage, evidence inheritance, credit ownership, lifetime, and physical host. Demonstrate that extra agents do not create extra sensing or actuation capacity.
- Present at least one representative failure involving stale commitments, unsupported evidence, or credit stranding. Choose runs with a predefined sampling rule rather than only attractive videos.

Require a **process-in-the-loop suite** with 4–8 separate agent processes, serialized inboxes, separate local stores, forced process restarts, and the actual RunPod model server. Compare state transitions and outcomes against simulator expectations. This tests the architecture beyond a convenient shared-memory implementation.

Also plan **12 frozen scenario seeds with 4–8 bodies in Gazebo**, covering turning/obstacles, sensing, relay removal, and delayed decisions. Run the selected full protocol, its matched generative ablation, and the strongest conventional baseline without retuning their high-level logic. Fix coordinate/action adapters from development calibration. Inspect discrepancy in travel time, collisions, message opportunity, and relative completion. [Gazebo simulation tutorials](https://gazebosim.org/docs/harmonic/tutorials/)

Set tolerances for primitive-level discrepancies from the development calibration before the transfer runs. If method rankings reverse or errors exceed those tolerances, investigate and report the failure. This small suite checks simulator dependence; it cannot prove broad sim-to-real transfer. If the independent-engine suite is unfinished, the fidelity claim must stop at VMAS plus process-level validation.

Deliver videos tied to run IDs, trajectory files, message graphs, observation provenance, model requests/completions, rejected plans, protocol genomes, and reproducible analysis. These artifacts can establish hands-on experimental competence once produced. Do not imply prior field deployment or real swarm experience that has not occurred.

## Compute and execution scope

The authorized existing Pod uses a **user-reported RTX 6000 Ada GPU (inspection pending)**, with 8–16 vCPUs, about 64 GB or more host RAM, and 100 GB persistent storage. Use one Qwen3-8B model instance with private agent contexts; begin with at most eight concurrent inference requests and small simulator batches. An A100 80 GB is an alternative for memory headroom. One GPU can execute the study sequentially if enough time is available. The detailed plan includes selection, mechanisms, theory, and matched scaling references; derive concurrency from those measured workloads rather than assuming two workers guarantee the deadline.

The language model is frozen. GPU work includes live agent generation, LLM protocol mutation, vectorized simulation, and the non-generative learned baseline. Fine-tuning is not required to make the study generative. Optional LoRA adaptation would be a separate, budgeted extension with its own data split and cannot quietly change the backbone for only the proposed method.

The earlier CPU-only budget is superseded. After separately accounting for stress, novel-combination, healthy, and external suites, the detailed protocol now estimates **507,936 requests before reserve**, with a provisional **650,000-request envelope and 250–700 GPU-hours**, including selection, mechanisms, theory, learned baselines, and fidelity validation. These are budget assumptions, not measured requirements. A 1,000-request mixed-workload pilot must establish actual memory, latency, throughput, and average calls per episode before freezing the experiment. See the detailed [execution plan](runpod_execution_plan.md).

## Schedule and submission

The [ICAISC official site](https://icaisc.eu/) currently lists December 22, 2026 for paper submission and June 20–24, 2027 for the conference. It requests full papers preferably around 12 pages, using the Springer proceedings format and double-blind review. The expanded study is ambitious for the 22-day window from November 30.

| Dates in 2026 | Required milestone |
| --- | --- |
| Nov 30–Dec 3 | Implement one complete generative-agent episode, the local-information boundary, motion/sensing primitives, and the RunPod throughput pilot; verify existing Gazebo assets can support the small transfer suite. |
| Dec 4–7 | Complete asynchronous communications, reproduction accounting, conventional and fixed-protocol LLM baselines, and the separate-process harness. Run fidelity checks. |
| Dec 8–10 | Implement generative protocol evolution and matched ablations; finish disjoint pilot, calibration, tuning, sample-size assessment, and protocol freeze. |
| Dec 11–16 | Run independent search seeds, held-out evaluation, process tests, and the frozen independent-engine scenarios. |
| Dec 17–19 | Analyze performance, uncertainty, swarm interventions, cost, and failed cases; write the manuscript around observed results. |
| Dec 20–22 | Reproduce headline tables, review claims and anonymization, package sources, and submit through the official portal. |

If the December 3 prototype cannot execute asynchronous generative behavior within the planned budget, reduce the training arena and development sweep first. Preserve private memory, real communication constraints, measured latency, and fair baselines. If the December 10 correctness gate fails, do not claim a high-fidelity validated swarm merely to meet the deadline. New platforms, photorealistic rendering, online weight training, and large swarms are stretch work.

## Relationship to the motivating topic

The [DON27BZ02-NV012 topic](https://www.navysbir.us/n27_2/DON27BZ02-NV012.htm) motivates bounded software reproduction, adaptive teaming, evolution, and guardrails. This civilian paper could provide evidence about generative local coordination, recovery under communication faults, software-agent lineage, and stable permission boundaries. The physical simulation provides a demanding test of the software teaming layer; building physical platforms is outside the deliverable.

The study still does not establish the full solicitation's requirements, real decentralized edge deployment, or unrestricted online self-evolution. The useful transfer artifact is an evaluated interface for observations, messages, generated plans, authorized descendants, and execution audit. Keep the military topic in the motivation and transfer discussion; the experiments and results remain civilian environmental monitoring.

## Completion criteria

The paper is ready when the generative plans materially affect executed behavior, the novel search mechanism survives its matched ablation, any claimed advantage over non-generative alternatives is supported, the information and resource boundaries hold, and the fidelity claim matches the completed validation. All supported and failed hypotheses, costs, model versions, and reproducibility artifacts must be reported.
