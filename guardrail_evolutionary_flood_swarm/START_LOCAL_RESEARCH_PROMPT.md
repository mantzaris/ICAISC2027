Continue the existing ICAISC 2027 research project through implementation, experiments, analysis, figures, and manuscript preparation. Take action; do not stop after making another plan.

REPOSITORY AND EXISTING WORK

Start at /home/meow/Documents/repos/ICAISC2027. Keep all project-specific work inside guardrail_evolutionary_flood_swarm/. Preserve sibling projects and unrelated user changes.

Read applicable AGENTS.md instructions and inspect Git status. Then read these project files in order:
1. progress.md — implemented work, remaining gates and working resume commands.
2. NEXT_SESSION.md and docs/implementation_audit.md.
3. research_plan.md and methodological_plan.md.
4. simulation_compute_plan.md and local_gpu_execution_plan.md.
5. protocol_draft.json and configs/serving_draft.json.
6. paper_figures_submission_plan.md and docs/related_work_audit.md.

A CPU-reference prototype, tests, development evidence and incomplete manuscript already exist. Continue them; do not restart from scratch or treat historical prototype checks as confirmatory results.

LOCAL GPU ONLY

Use my connected NVIDIA RTX 5000 Ada Generation 32 GB GPU. Host inspection on December 1, 2026 verified 32,760 MiB and driver 590.48.01. The machine also has a Quadro T2000 4 GB: do not use it for this study.

Run scripts/inspect_local_gpu.sh from the repository root using its project path. Discover the RTX 5000 UUID and expose only that device through CUDA_VISIBLE_DEVICES; do not assume physical GPU index zero. A previous sandboxed query failed while host-level inspection succeeded, so do not infer a broken driver from a sandbox-only failure.

Use local execution. Do not connect to RunPod, use the old SSH commands, rent GPUs, or use remote inference. Preserve unrelated workloads. Do not reinstall drivers or reboot without a demonstrated need and my approval.

Start with one pinned Qwen3-8B BF16 model, two concurrent requests, 4,096 total context tokens, provisional vLLM memory utilization 0.70, and CPU physics. Verify actual free VRAM and compatibility. Reduce concurrency before changing precision; increase to four only after profiling. Schedule GPU-heavy stages sequentially. Any quantization/model/context change must be documented during development and applied fairly across compared methods before protocol freeze.

Implement one real generative episode and the planned mixed 1,000-request pilot before large runs. Measure memory, latency, tokens, full-episode calls and storage. Replace legacy timing assumptions with local measurements. The 650,000-request envelope and old 250–700 GPU-hour range are provisional; the latter is not a measured RTX 5000 forecast. Report GPU time and measured energy where available, without inventing rental prices.

RESEARCH AND SUBMISSION

Implement and evaluate GPR-ME for civilian flood monitoring, preserving private agent information, asynchronous physics/communication, bounded software replication, fixed physical sensors, executable generated plans, fair baselines and held-out tests.

Follow the planned theoretical checks, mechanism interventions, fidelity validation and falsifiable performance margins. Freeze protocol and analysis before viewing confirmatory results. Never fabricate results, tune on test outcomes or disguise a scripted controller as a generative agent.

Produce four rich multi-panel figures and two tables by default, the planned equations/algorithms, and an ICAISC 2027 manuscript whose claims match measured evidence. Recheck the official deadline and requirements; the prior plan recorded December 22, 2026. The current manuscript PDF predates the hardware-source edit: rebuild and visually review it before use. Do not submit the paper for me.

GIT, STORAGE AND CONTINUITY

Work directly on main. Do not create branches or worktrees. Preserve existing changes, commit each meaningful verified milestone with explicit file staging, and do not push; I will push manually. Never force/reset away work or rewrite history.

Keep project environments, caches, models, raw runs and logs in ignored project directories. Commit important code, tests, configurations, protocols, small manifests/aggregate results, selected publication figures and manuscript sources. Do not commit model weights, checkpoints, raw logs, full trajectories, temporary plots or sporadic artifacts. Monitor local disk as well as Git size; preserve evidence with checksums and verified backups rather than deleting it to save repository space.

Update progress.md with completed gates, exact resume commands, job IDs, artifact locations, compute usage, failures and next steps. Proceed autonomously on routine implementation choices and provide concise progress updates. If blocked, document the precise issue and continue independent work. Leave an honest, reproducible handoff if time or resources prevent completion.
