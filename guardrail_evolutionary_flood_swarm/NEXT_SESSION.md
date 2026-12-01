# Start here for research execution

> Execution update (November 30, 2026): the user authorized the existing **RTX 6000 Ada** Pod only. Historical L40S choices, alternative GPU recommendations, quoted prices and multi-worker calculations below are superseded planning history, not current hardware or provisioning instructions. Hardware, persistent storage, installed software and the actual rate remain unverified until SSH access is restored. Do not create additional paid resources or terminate the Pod. See `progress.md` for current execution status.

This project now has a tested CPU-reference implementation, research infrastructure, development episode evidence and an incomplete LNCS manuscript. Read **progress.md first**: this original planning handoff is retained as design context. No actual GPU/model pilot, confirmatory results or measured generative gains exist yet. No RunPod jobs have been launched.

## Read in this order

1. [Research direction](research_plan.md) for the application, motivation, and scope.
2. [Methodological protocol](methodological_plan.md) for equations, algorithms, theoretical claims, baselines, and analysis.
3. [Simulation and compute protocol](simulation_compute_plan.md) for numerical settings, exact run matrix, gates, and cost assumptions.
4. [Figures and submission plan](paper_figures_submission_plan.md) for four rich figures, two tables, manuscript structure, and result-dependent claims.
5. [Machine-readable planning manifest](protocol_draft.json) for initial values and workload arithmetic.

The new methodological and simulation protocols take precedence over the earlier rough implementation/compute details. The JSON file is a **draft**, not a frozen preregistration or runnable implementation. Freeze a separate version after the disjoint pilot, using actual model revisions, datasets, timings, and spending limits.

## First execution steps

- Inspect repository status and applicable instructions. Preserve the existing sibling research projects and all user changes. Work inside this research directory; do not reuse sibling test results to tune the new study.
- Recheck the current date and official ICAISC deadline. Do not assume the original twenty-two-day window still exists.
- Establish execution authorization, available RunPod access, actual selected rate, and spending limit when research execution is requested. The planning cost range is not a purchase authorization. Never put credentials into genomes, model prompts, source files, or logs.
- Implement the minimal causal simulator, trusted ledger, and one complete generative episode before a large search. Add tests for information leakage, source identity, asynchronous time, duplicate starts, and resource ownership.
- Implement conventional and fixed-protocol LLM baselines early. A fair comparison is a required deliverable, not something to add after optimizing FULL.
- Run the 1,000-request pilot and complete representative episodes. Measure calls, latency, memory, simulator throughput, and costs before deciding GPU count or search size.
- Implement GPR-ME, ordinary generative MAP-Elites, scalar evolution, and MAPPO; use disjoint development banks. Verify the two theoretical propositions' implementation assumptions and the temporal-graph bound.
- Freeze protocol, analysis, split manifests, comparator selection, figure-selection rules, and run matrix before viewing confirmatory outcomes.
- Execute required suites with immutable job keys and resume-safe records. Complete analysis and produce figures/tables from actual logs. Prepare the manuscript according to supported findings.

## Files and directories to create during implementation

Use `src/` for simulator/agents/ledger/search/baselines, `configs/` for versioned configurations, `tests/` for meaningful invariants and causal checks, `data/manifests/` for source/split hashes, `protocol/` for frozen protocols, `runs/` for execution manifests and metrics, `analysis/` for aggregation, `figures/` for reproducible figure bundles, and `manuscript/` for LaTeX. These are proposed locations, not existing executables. Keep bulky raw artifacts out of ordinary Git history and retain their hashes.

Create a small persistent `progress.md` recording current phase, completed gates, exact resume command once it exists, running job IDs, artifact locations, budget used/remaining, failures, and next action. Do not claim that a command is available until implemented and tested. Keep a job ledger rather than relying on chat memory to resume work.

## Scientific decisions to preserve

- Physical bodies and sensors remain fixed; only bounded software agents replicate.
- Shared GPU weights do not imply shared agent context. Every request must be causally local.
- The proposed novelty is recovery-guided protocol search, not generic LLM swarms or credit conservation.
- Primary targets remain H1 +0.05, H2 +0.02, H3 +0.03, G1 -0.02, and zero executed structural violations, subject to registered uncertainty.
- Theory consists of the conditional conserved-credit result and a deadline-aware evidence bound. The bound is common across methods only with common fixed mobility.
- Include five independent searched-policy seeds and separate stress, composition, healthy, and external suites; do not count agents or timesteps as independent trials.
- The detailed subtotal is 507,936 estimated model requests, with a provisional 650,000-request envelope and 250–700 GPU-hours. Four fixed training episodes per candidate and the matched eight-body scaling reference are included. Replace estimates with the pilot, not undocumented optimistic assumptions.
- Deliver four rich figures and two compact tables by default, with explicit negative findings and fidelity limits.

## Completion test

Research is complete only when the frozen required runs, theory checks, fidelity validation, cost accounting, and analysis are finished; the figures/tables regenerate from recorded inputs; and the manuscript states what the results support. If work is blocked or the budget/deadline prevents completion, leave a precise resume state and identify incomplete claims. Never synthesize successful results, hide failed runs, or call a simulation a field deployment.
