# Training-free private-evidence memory extension

The user authorized this study after reviewing the completed exploratory swarm paper. The existing 13-page paper, its frozen policy results and all raw evidence remain unchanged. This is a new, prospectively declared extension, not a retrospective repair of the old results or a renewed full confirmatory experiment.

The question is whether a selector that preserves complete sets of structurally eligible sensor evidence improves ordinary weighted task completion over a strong greedy source-coverage selector. We retain the first registered GPR-ME cohort (FULL:3100), Qwen3-8B BF16, two concurrent local requests, 4096 total context tokens, 192 output tokens, CPU physics, eight physical robots and the original executor/ledger. No weights, MAPPO policies, evolutionary search or prompts are trained or tuned.

## What the previous trace audit actually establishes

Across the four earlier base mechanism episodes, 348 requests contained 231 observation-record occurrences, of which 22 were structurally eligible for a currently known task. Thus 209/231 (90.5%) were ineligible under that local, current-time definition. Such records are not necessarily false or useless for every future task. There was no prompt-token trimming, no eight-record cap hit, and no complete two-source support in a request. The old no-retrieval intervention removed observations, model/peer assertions and recent sent history jointly. The observed performance difference does not isolate any one component or exclude generation/timing variation.

Those facts motivate a test of filtering, and also show why any new claim about joint set preservation must be gated on actual exercise. We will not describe a filtering benefit as a demonstrated joint-memory mechanism if the two selectors never differ on a complete-support opportunity.

## Fixed design

`configs/memory_study_v1.json` contains the machine-readable declaration. Six new seeds (9120200 through 9120205) use the unchanged world generator: two healthy worlds, two communication-partition worlds and two host-failure worlds. There are three generation realizations per world and four memory arms, giving 72 sequential 180-second episodes. The model's actual completion times determine action availability. The 18 world/repetition blocks are shuffled before execution; cyclic arm order balances positions to within one occurrence. Generation seeds are paired across arms within a block, without assuming that divergent request streams become identical.

The common observation limit is eight. Current retrieval retains the selected policy's recent-record rule. No retrieval removes observations/assertions/sent history from the prompt, preserving the raw stores, live task queue, trigger detection and execution checks. Greedy coverage and evidence sets both consider the same currently eligible local records and leave assertions and sent history unchanged. Thus their primary contrast concerns observation selection, not removal of the other stores.

Both optimizing selectors group structurally equivalent records by physical sensor and eligible-task signature, keeping the newest, and use the same deterministic twelve-candidate cap. Greedy coverage maximizes marginal weighted fractional source coverage. The proposed selector enumerates subsets up to eight records and maximizes completed task weight, then fractional coverage, then fewer records and stable IDs. This exhaustive implementation is deliberately bounded; it is not presented as a new general-purpose combinatorial optimizer. Candidate truncation is measured. Every selected record remains byte-equivalent to an available private record. Freshness, release, location, modality and sensor identity are checked, without access to truth, future faults or other agents' stores.

Every arm still uses the unchanged exact 3904-token prompt projection. Its support losses are counted. Optimality applies to the declared candidate pool and record cap before that projection, not to physical truth, future delivery or arbitrary larger stores.

A separate fixed 128-case synthetic static-memory suite exercises source duplication, freshness, competing tasks and record scarcity at 2/4/8 records. An independent exhaustive oracle checks the set objective. These are explicitly synthetic selector diagnostics, not measured robot trajectories, LLM reasoning outcomes or swarm recovery results. They cannot replace missing mechanism exercise in the real generative runs.

## Analysis and operational limits

The primary result is the evidence-sets-minus-greedy difference in weighted task completion, averaging the three realizations within each world and then the six worlds equally. All 18 paired world/repetition differences are shown. Current and no-retrieval comparisons are secondary. We also report one/two-source completions, candidate/final support, opportunities where the joint complete-set objective differs from greedy coverage, token-projection losses, candidate truncation, tokens, latency, selector CPU time, model requests, GPU allocation and measured board energy. These are finite-world, fixed-policy descriptive results; no population confidence interval, power claim or p-value is planned.

Source, policy, world bytes, order, analysis and synthetic cases are captured and hashed before any new model outcomes. Infrastructure/unknown-usage failures stop the queue for inspection. Policy failures remain outcomes. There is no automatic retry, dropped world, extra seed or extension to obtain a positive result. Outcome analysis waits for all 72 rows; operational counts can be monitored.

The request ceiling is 6912 (72 times 96); no extra pilot is required because the unchanged model serving/plan contract was already qualified. The allocation admission ceiling is 21600 seconds, with 600 seconds reserved before each episode. New primary and backup admission allowances are 2 GiB each, while preserving a 20 GiB OS reserve. They are allowances, not measured final sizes. Evidence is streamed and compressed; originals and backups are retained. Only RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf` is authorized; no remote service, Quadro workload, new training or cleanup is involved.

## Novelty boundary

Sufficient-context detection already exists in [Joren et al., Sufficient Context](https://arxiv.org/abs/2411.06037). Training-free, set-based evidence optimization is already studied by [Ye et al., MORSE](https://doi.org/10.1007/s40747-026-02520-z). We do not claim first context selection, first joint evidence optimization or first provenance guardrail. The candidate contribution is the explicit combination and evaluation of private physical-source support, expiring observations and asynchronous swarm execution, including a check of whether the intended mechanism is actually exercised. Positive novelty/performance claims depend on the observed evidence.

The final extension must report failed hypotheses honestly and remain readable in one PDF with the earlier study. Earlier PDFs and results remain preserved; nothing is submitted or pushed.
