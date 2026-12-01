# GPR-ME civilian flood-monitoring research

Implemented development prototype; **research incomplete and protocol not frozen**. All 74 automated checks pass. Twelve 180-second CPU-reference episodes at 8/16/24 bodies completed, with independently checked raw evidence arithmetic. These are untuned conventional-controller integration checks, not generative performance results. No GPU jobs or real model requests have run.

Start with [progress.md](progress.md) for the current state, exact resume commands, evidence paths, local GPU setup and outstanding gates. The repository is on `main`; commits are local and must not be pushed automatically.

Implemented modules cover private actor contexts, asynchronous plans, packet transport, physical evidence identity, bounded software births, a durable reference ledger, temporal evidence bounds, ordinary/recovery/scalar archive bookkeeping, real vLLM client and mutation transport, crossed bootstrap, immutable job records, and conservative pilot/cost summaries. The ledger is a centralized trusted reference and the dynamics are preliminary CPU dynamics. MAPPO, VMAS/Gazebo, fully executable genome rules and full-state recovery-probe integration remain unfinished.

From the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 -m unittest discover -s guardrail_evolutionary_flood_swarm/tests -q
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 guardrail_evolutionary_flood_swarm/analysis/check_reference_evidence.py
bash guardrail_evolutionary_flood_swarm/manuscript/build.sh
```

The compiling [manuscript source](manuscript/main.tex) and `manuscript/draft.pdf` contain methods, algorithms, conditional propositions, actual bounded verification results, two design/status tables and one conceptual multi-panel figure. They are labeled incomplete. Measured figures 2–4, practical-results table, frozen comparisons and a submission-ready paper do not exist.

Execution now uses the locally connected **NVIDIA RTX 5000 Ada Generation 32 GB**. Host-level inspection verified 32,760 MiB and driver 590.48.01; select this device rather than the separate 4 GB Quadro T2000. Start with two concurrent Qwen3-8B requests and CPU physics, then measure feasibility. Read [local GPU execution](local_gpu_execution_plan.md). The 650,000-request workload and legacy 250–700-hour range remain unmeasured on this GPU. Model compatibility and the pilot remain pending.

Detailed design: [methodological plan](methodological_plan.md), [simulation/compute plan](simulation_compute_plan.md), [figure/submission plan](paper_figures_submission_plan.md), [draft manifest](protocol_draft.json). Read [implementation audit](docs/implementation_audit.md) for scientific limits and [closest-work audit](docs/related_work_audit.md) for the narrowed novelty claim. The official https://icaisc.eu/ page rechecked on November 30, 2026 lists December 22, 2026 for submission. No paper has been submitted.

Copy-paste handoff: [start local research prompt](START_LOCAL_RESEARCH_PROMPT.md).
