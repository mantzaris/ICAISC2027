# Simulation and compute protocol for the ICAISC swarm study

> Execution update (November 30, 2026): the user authorized the existing **RTX 6000 Ada** Pod only. Historical L40S choices, alternative GPU recommendations, quoted prices and multi-worker calculations below are superseded planning history, not current hardware or provisioning instructions. Hardware, persistent storage, installed software and the actual rate remain unverified until SSH access is restored. Do not create additional paid resources or terminate the Pod. See `progress.md` for current execution status.

Prepared November 30, 2026. This is the detailed execution design, not evidence that runs have occurred. It supersedes the earlier rough request and GPU-hour totals in [runpod_execution_plan.md](runpod_execution_plan.md). Method definitions and statistical claims are in [methodological_plan.md](methodological_plan.md); the executable planning manifest is [protocol_draft.json](protocol_draft.json).

## Hardware and serving configuration

Use only the existing user-reported RunPod RTX 6000 Ada; verify GPU identity and VRAM on connection. Use a pinned Qwen3-8B BF16 model, pinned tokenizer and vLLM release, approximately 16 vCPUs, at least 64 GB host RAM where available, and a 100 GB persistent network volume. One GPU fits the proposed model and small VMAS batches. Additional GPUs provide independent workers, not one model per swarm agent.

Initial serving limits are 4,096 total prompt-plus-output context tokens, eight concurrent requests, 192 maximum runtime output tokens, and a separately metered 1,024-token mutation limit. Thus runtime prompts fit at most 3,904 tokens and mutation prompts at most 3,072. Use non-thinking mode, temperature 0.7, top-p 0.8, and top-k 20 initially. Freeze settings after the pilot. Start vLLM memory allocation around 0.65–0.70 and measure actual peak use before enlarging simulation batches. These are configuration hypotheses, not a tested compatibility matrix. [Model card](https://huggingface.co/Qwen/Qwen3-8B), [vLLM configuration](https://docs.vllm.ai/en/latest/configuration/engine_args/)

Run physics and discrete event logic in small vectorized batches; increase batch size only when inference contention and private-state isolation remain correct. Use ordinary separate processes for the process harness. Do not assume Docker-in-Docker, Docker Compose, or publicly exposed UDP is available on RunPod. Keep credentials outside prompts, logs, and committed files. [Pod documentation](https://docs.runpod.io/pods/overview)

Keep models, checkpoints, requests, genomes, metrics, and manifests on persistent storage and export essential artifacts. Network volumes persist independently of a Pod; ordinary volume-disk data do not survive Pod termination. [Storage documentation](https://docs.runpod.io/pods/storage/types)

## Numerical simulation specification

These are initial synthetic engineering settings. Replace them with calibrated values only during the pilot, then freeze both values and units. They are not measurements of a deployed disaster-response system.

| Item | Initial specification |
| --- | --- |
| World | 40 m × 40 m, static obstacles, registered traversability mask; 180 s episodes; 0.1 s integration step. |
| Body dynamics | Differential-drive approximation; radius 0.25 m; maximum speed 0.5 m/s; acceleration 0.25 m/s²; turning rate 1 rad/s. |
| Sensing | 2 m radius, one sample/s, normalized noise sigma 0.02; explicit independent and correlated bias/dropout events. |
| Communication | 12 m nominal range with line-of-sight; 2 KiB/s total transmitter budget/body; 512-byte packets, fragmentation/reassembly, queueing, delay, duplication, loss, and expiry. |
| Transport settings | Initial delay range 0.1–2 s and loss 0–10%; distinguish hard imposed partitions from geometry-driven loss of contact. |
| Energy | 100 normalized units initially; idle drain 0.05 units/s and motion drain 0.2 units/m; log sensing, communication, and inference charges separately and sweep uncalibrated coefficients. |
| Task population | 12–24 tasks, release in the first 90 s, 45–90 s deadlines within the episode, weights 1 and 3, source requirement one or two, initial freshness limit 15 s. |
| Initial software | N agents on N bodies for primary and per-body-scaled runs; global credits B = 2N; at most four agents/body. |
| Requests | At most one pending request/agent, two-second trigger debounce, team cap 12N requests/episode; reflections, repairs and rejections count. |
| Token allowance | Initial team output cap 192 × 12N tokens and runtime prompt allowance 3,904 × 12N tokens; actual use and tighter pilot-derived caps are recorded. Descendants cannot expand these caps. |
| Roles | Minimum ten-second live-time hold after birth or a committed role change, reset on process restart and common to all methods; initial assignments are not counted as switches. |
| Body control | One actuator owner/body; common fixed low-level controller and arbitration across methods. |
| Recovery probes | Exactly two snapshots per four-world candidate panel: partition world at 60 s and mixed-condition world at 120 s. Two cuts per snapshot, four forks total; 30 s continuation; fixed nonempty probe task denominator. |

Check task geometry against speed and deadlines before selecting scenarios. Keep deliberately impossible cases in a separately labeled regime. Invalid world generation, such as an inaccessible mandatory location caused by a map bug, is rejected before any policy runs under a method-independent rule.

For the initial development bank use 48 independent worlds spanning healthy conditions, sensor faults, one-host/process loss, and communication cuts. Start cut durations at 20 and 40 seconds and place faults at registered times, such as 70–100 seconds. Freeze exact distributions after inspecting only the pilot. Novel-combination tests should combine primitive faults and requirements seen individually during development; label greater-severity tests separately so composition is not confused with severity.

## Dataset and split structure

Use independent seed namespaces and manifests for PILOT, TRAIN, VALIDATION, STRESS_TEST, COMPOSITION_TEST, HEALTHY_TEST, EXTERNAL_REPLAY, and DIAGNOSTICS. The development validation bank has twelve independent worlds and two realizations each. It is shared across method selection to avoid giving one method an easier validation set.

For each search seed, draw one balanced four-world training panel and keep it fixed across candidates and incumbents; use matched panels across methods. The other training-bank worlds support disjoint development checks. Ordinary candidate evaluation uses four episodes, not changing two-episode panels with incomparable fitness. Never randomly shuffle adjacent hydrological windows between train and test. Split external records by basin/event and time, retaining quality flags and original timestamps. Record public-data checksums and retrieval metadata. If twelve independent external blocks cannot be obtained, report the actual event count and descriptive uncertainty; do not manufacture independence through extra windows.

Test manifests are sealed before confirmatory execution. The next session may inspect scenario-generation correctness using synthetic fixtures, but must not use test performance to choose prompts, genomes, thresholds, or budgets. Every adaptive development decision must identify the development data that informed it.

## Run matrix and estimated inference work

Method IDs are FULL, ORDINARY_QD, SCALAR_EVOLUTION, FIXED_LLM, MAPPO, and CLASSICAL. Three searched LLM methods are FULL, ORDINARY_QD, and SCALAR_EVOLUTION. The four LLM evaluation methods include FIXED_LLM. Policy seeds are independent searches; fixed protocols use generation seeds, not invented training seeds.

Average request counts below are planning assumptions. Initial estimates are 32 calls per eight-body full episode, 16 at four bodies, 64 at sixteen bodies with per-body resources, and 96 at twenty-four. Probe forks average four calls. Every request type is metered, including longer mutations. The experiment manifest contains the same arithmetic.

| Stage | Design | Estimated requests |
| --- | --- | ---: |
| Pilot and tuning | Metered allowance including 1,000-request serving pilot, fixed-prompt tuning, and preliminary lambda selection | 12,000 |
| Base search | 3 methods × 5 seeds × 64 proposals × 4 fixed-panel episodes × 32 calls | 122,880 |
| Search probes | 960 candidates × 4 forks × 4 calls | 15,360 |
| Mutation | At most 960 primary mutation requests; output lengths separately metered | 960 |
| Finalist validation | 3 methods × 5 seeds × 4 finalists × 12 worlds × 2 realizations × 32 calls | 46,080 |
| Finalist fresh probes | 60 finalists × 8 fresh forks × 4 calls | 1,920 |
| Confirmatory evaluation | 4 LLM methods × 5 seeds × (60 stress + 60 composition + 60 healthy + 12 external) × 2 realizations × 32 calls | 245,760 |
| Mechanism interventions | 6 LLM arms × 2 policy seeds × 24 worlds × 2 realizations × 32 calls | 18,432 |
| Scaling | Matched eight-body reference plus four cells detailed below | 24,576 |
| Separate processes | Two sizes and two execution modes, detailed below | 2,304 |
| Gazebo transfer | Twelve worlds, two engines, detailed below | 2,304 |
| Wall-clock timing | 4 LLM methods × 2 seeds × 12 worlds × 2 timing modes × 32 calls | 6,144 |
| Operating conditions | 2 methods × 3 seeds × 8 worlds × 3 conditions × 32 calls | 4,608 |
| Fixed-mobility theory | 2 methods × 3 seeds × 12 layouts × 2 realizations × 32 calls | 4,608 |
| **Planned subtotal** | Before metered reserve | **507,936** |

Use a provisional **650,000-request envelope**, leaving 142,064 requests for fair equal-GPU-time extensions, pilot-driven revisions, invalid proposals, additional tuning, and reruns under the registered infrastructure rule. This reserve must be allocated and logged, not treated as an invisible search advantage. Base estimates include invalid proposals conservatively; do not bill the same failed request twice.

Search at equal candidate counts isolates the descriptor. The practical equal-GPU-time comparison may let cheaper methods evaluate additional candidates from the reserve. Freeze its rule using pilot timings and common development GPU-hour caps. Preserve both equal-candidate and equal-time checkpoints. Reserve requests must cover any extra finalist selection and test evaluation of additional deployed checkpoints; otherwise show only development compute curves and explicitly identify the confirmatory comparison as equal-candidate.

### Exact diagnostic designs

Use the first two registered policy seed IDs for two-seed diagnostics and the first three for three-seed diagnostics. Do not select the best-looking test seed. All diagnostics use independent worlds unless a paired reference run is explicitly reused by immutable run ID.

- **Mechanisms:** FULL, no memory, no replication, no communication, meaning-shuffled communication, and zero modeled inference latency. Add deterministic generation-replacement controls at actual and latency-matched timing; these require simulator work but no LLM calls. Main inference-aware claims never use the zero-latency arm.
- **Scaling:** FULL and ORDINARY_QD, two seeds, twelve worlds, two realizations, giving 96 episodes per cell. Add a matched N = 8 reference on the same scaling worlds (3,072 calls), then N = 16 with per-body resources (6,144), N = 24 with per-body resources (9,216), N = 16 with fixed totals (3,072), and N = 24 with fixed totals (3,072). In fixed-total runs set B = 16, team request cap 96, and **eight initial agents on eight predetermined hosts**. Starting one agent on every one of 24 bodies would violate B. Inactive hosts become useful only through authorized deployment; report this as a distinct resource-limited condition. The eight-body reference serves both budget regimes because their initial budgets coincide there.
- **Processes:** FULL and ORDINARY_QD, two seeds, six worlds, simulator versus separate-process modes. Run this at N = 4 and N = 8: 48 episodes at each size, totaling 768 + 1,536 requests. First replay identical recorded completions to check state transitions; then perform the counted fresh-generation runs. Replays add simulator time but zero model calls.
- **Gazebo:** FULL and ORDINARY_QD, two seeds, twelve worlds, VMAS and Gazebo. Six worlds have four bodies and six have eight; 96 total LLM episodes give 2,304 estimated requests. Run the selected conventional comparator too. Freeze adapters using development primitive tests and keep protocols unchanged between engines.
- **Wall clock:** Compare calibrated simulated inference timing with measured real queue timing. Record response latency, queue depth, expired plans, and missed deadlines. Do not stop physical evolution while waiting for a response.
- **Operating conditions:** Baseline; inference latency doubled with radio unchanged; radio bandwidth halved with latency unchanged. This supports three-condition plots. It is not a dense two-dimensional performance surface.
- **Theory:** FULL and ORDINARY_QD plus the selected conventional method receive common prescribed body trajectories in twelve layouts. Use three policy seeds and two realizations. The 144 LLM episodes require 4,608 calls; conventional runs require zero. Separately enumerate twelve tiny temporal graphs on CPU to validate the evidence bound.

## Non-generative work and learning budgets

Confirmatory MAPPO evaluation requires 5 × 192 × 2 = **1,920 episodes**. One deterministic conventional controller requires 192 × 2 = **384 episodes**. Do not run an identical deterministic controller five times and call the copies independent policy seeds. Pair its per-world result with each learned seed during analysis.

Start MAPPO development at two million joint environment transitions per seed, five seeds, and record learning curves. A joint transition advances the whole swarm once; it is not eight independently counted robot samples. Keep network architecture small, observations local at execution, and actuators/primitives common. Expand training before freeze if the baseline has not stabilized. Charge centralized-critic training, hyperparameter trials, and any discarded models to development compute.

Meter classical tuning, template-interpreter tuning, ledger/model-checking tests, zero-LLM interventions, plotting, and physics transfer separately. They are not free because their model-request count is zero. Provisionally reserve 40–140 GPU-hours within the overall envelope for non-generative training and other work, then replace this with measured estimates. CPU-side checks and Gazebo may be better run on suitable CPU resources while the GPU performs independent jobs.

## GPU hours, cost, and concurrency

At 650,000 mixed requests, a measured aggregate rate of 0.5–2 requests/second would imply **90–361 hours** for requests. A 1.5× planning allowance gives **135–542 hours**, before all non-generative work is known. Use an initial **250–700 total GPU-hour planning range**. Neither the request estimate nor this range is a guaranteed ceiling; the pilot must measure full-episode call distributions and the actual mutation/runtime mixture.

If the mixture averages 1,500 input and 192 output tokens, it implies approximately 975 million input tokens and 124.8 million output tokens. Measure these averages; mutation contexts can be longer. Do not divide token-equivalent work by a throughput measured only for short runtime requests.

The public RunPod page checked for this plan displays L40S 48 GB at $1.09/hour. At that illustrative rate, 250–700 GPU-hours is approximately **$273–$763 before storage and other charges**. Use the actual selected Pod quote and an explicit execution spending limit before launching paid work. This document is not a purchase or a promise about availability. [RunPod pricing](https://www.runpod.io/pricing)

Calculate required workers as

\[
n_{\mathrm{GPU}}=\left\lceil\frac{H_{\mathrm{remaining}}}{\eta W_{\mathrm{remaining}}}\right\rceil,
\]

where H is remaining measured GPU-hour demand, W is available wall-hours, and eta is scheduling utilization. In a six-day window at eta = 0.85, 250 GPU-hours requires three workers and 700 requires six. One 48 GB GPU fits the model; start the pilot with one, then choose worker count from the measured schedule rather than promising that two will meet the deadline. More GPUs should execute independent jobs rather than an unnecessary distributed 8B model.

Forecast the remaining matrix from measured row-specific averages and upper quantiles. The 96-call cap at eight bodies is three times the initial 32-call estimate, so worst-case request use can substantially exceed the forecast. Ring-fence confirmatory resources before expanding development. If resources cannot complete a frozen suite, report it as incomplete; never discard adverse outcomes to make the budget fit.

## Execution gates and stopping rules

1. **Correctness:** unit and transition checks pass for evidence identity, causal contexts, credits, actuator ownership, delays, and the graph bound; deliberately faulty mutants are detected. No performance win is required.
2. **Pilot:** benchmark 1,000 mixed requests and complete episodes at 8/16/24 bodies, including simultaneous inference bursts. Record peak VRAM, p50/p95 latency, calls/tokens, truncation, rejection, throughput, and storage growth.
3. **Method feasibility:** inspect archive coverage, descriptor variance, invalid-genome rates, and learning curves. Adjust grammar or development effort before accessing test performance. Do not redefine success margins to match a promising pilot effect.
4. **Freeze:** lock code/environment/model revisions, schemas, all datasets/seeds, method selection, margins, sample size, analysis code, figure selection rules, cost limits, and run matrix in a hashed protocol manifest. Record any unresolved model assumptions.
5. **Execution:** queue jobs with unique keys and append-only status/cost records. A worker writes a temporary result then an atomic completion marker. Resume only missing/incomplete infrastructure jobs; avoid duplicate billing and double-counting.
6. **Analysis:** run the frozen analysis after the required matrix is complete. Invalid model plans, deadlock, timeout from policy, and budget exhaustion remain failures. Infrastructure loss has a separately registered retry rule and retained original logs.
7. **Paper:** regenerate figures/tables from frozen outputs, perform independent-engine discrepancy review, and match every abstract claim to a completed test. Missing evidence narrows claims.

Recalculate dates when the new session begins. The planning schedule targets protocol freeze around December 10, evaluation during December 11–16, and analysis/writing before the currently listed December 22 ICAISC deadline. If measured throughput does not support that window, change scope and compute allocation prospectively; never assume the deadline has been extended.

## Storage, provenance, and deliverables

Use one immutable job key containing method, suite, world, realization, policy/generation seed, engine, timing mode, and protocol hash. Store prompts/completions compressed, metrics in a structured table, trajectories/events in Parquet or equivalent, and large assets outside ordinary Git history. Preserve hashes and retrieval provenance in the repository. Do not include credentials or private account metadata in paper artifacts.

Required outputs are a frozen protocol, implementation and dependency lock, data/seed manifests, run ledger, protocol genomes, request/response logs, metrics, theory checks, fidelity reports, analysis, four figure bundles, two tables, and a LaTeX manuscript. Exact filenames and manuscript mapping are in [paper_figures_submission_plan.md](paper_figures_submission_plan.md).
