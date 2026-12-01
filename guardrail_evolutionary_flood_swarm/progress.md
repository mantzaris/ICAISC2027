# Research execution progress

## Current state — December 1, 2026

**Implementation and local-pilot milestone completed; research incomplete and protocol still DRAFT.** Work remains on `main`; no branch/worktree, push, cloud inference, or submission occurred. All project work is inside `guardrail_evolutionary_flood_swarm/`.

The pinned local Qwen3-8B BF16 server executed **1,697 actual requests**: 687 across seven generative episodes, plus a 10-request smoke and the required 1,000-request mixed workload. All seven generative episodes completed 1,800 physics steps but **zero of 16 tasks**. Generated primitives did execute; this is a failed development policy, not a scripted-controller substitution or a failed registered hypothesis. The conventional feasibility check completed 14/16, 14/16 and 15/16 tasks on the same three development worlds with the same pilot genome. It is untuned and does not establish a fair comparative effect.

The full current project-environment suite passes **170 tests**. Seven focused analysis tests, final raw-evidence/provenance audits, historical re-audit, installed-decoder acceptance checks and server-counter reconciliation also pass. No confirmatory bank was accessed; H1/H2/H3/G1/G2 remain unevaluated.

**No model server or experiment is running.** API PID 566875 was identity-checked and stopped; verification at 2026-12-01 07:38:22 UTC found no compute processes and RTX memory back at 11 MiB. The Quadro desktop allocation was preserved. See `data/manifests/local_shutdown.json`. The final manuscript is **14 pages**, with four multi-panel development figures, two native tables, five equations, two algorithms and two conditional propositions. Every page was visually reviewed at 110 dpi; all fonts are embedded and no overfull/underfull boxes or undefined references remain. `manuscript/verify_reviewed_build.py` verifies 61 source/evidence/PDF hashes and all 14 page-image hashes. PDF SHA-256: `449de6e4ab4662d88a7974ada8fb87297cc363d459a3a8f8a189a548869155ec`. Fourteen pages exceeds the conference’s preferred approximately twelve; this remains a submission-length gate, not an invented hard-limit violation.

## Measured local evidence

The 1,000-request workload used 800 runtime, 100 reflection and 100 mutation requests, two concurrent HTTP requests, and independent concurrent CPU physics. It completed in **1,963.738 s (32.729 min)**. All requests overlapped advancing physics; measured physics rate was 9.9988 steps/s. There were no HTTP failures, **38 reflection-validator rejections including one truncation**, and no runtime/mutation compiler rejections. Compilation is not actor admission or semantic correctness. Overall request latency was mean 3.914 s, median 3.617 s and type-7 p95 6.838 s. Sampled peak device memory was **24,455,020,544 bytes (22.775 GiB)**; board-counter energy was **386,880.424 J**.

This is one serving workload that cycles 91 private contexts from the preceding eight-body episode. Prompt reuse/prefix caching can make it optimistic for novel search or probe prompts. Runtime outputs in this mixed workload were not executed. Reflection checks cover structure, length and reference membership, not factual entailment or a completed runtime reflection mechanism. The broader feasibility gate remains incomplete because of reflection truncation, unexecuted inference-failure bursts and missing row-specific workload profiles.

| Run | Actual requests | Admitted plans | Valid tasks | Measured GPU s | Board kJ |
|---|---:|---:|---:|---:|---:|
| E8-0: initial interface | 96 | 0 | 0/16 | 180.100 | 19.303 |
| E8-1: stricter grammar | 42 | 6 | 0/16 | 225.728 | 18.448 |
| E8-2: faster masking/sample handle | 91 | 20 | 0/16 | 196.180 | 37.026 |
| E8-3: compact JSON server | 96 | 22 | 0/16 | 180.278 | 34.266 |
| E8-4: predeclared prompt diagnostic | 96 | 38 | 0/16 | 180.173 | 34.284 |
| E16-0: mixed faults | 126 | 17 | 0/16 | 204.430 | 40.249 |
| E24-0: mixed faults | 140 | 15 | 0/16 | 213.882 | 42.282 |

These episodes use per-body budgets; fixed-total scaling remains unrun. E8 rows are successive development revisions on healthy seed 100, not independent replicates. E16 uses mixed seed 101; E24 uses mixed seed 102, so these rows do not estimate a scaling effect. The first three E8 attempts had zero sampled travel. Later aggregate sampled travel was 3.99 m (E8-3), 3.65 m (E8-4), zero (E16-0), and 0.48 m (E24-0); trajectory chords are lower bounds on actual paths. A completed move command can target the current position. Rejection events during execution are not a mutually exclusive partition of issued requests.

Across **all nine measured stages**, including failed policies and terminal drains: **3,364.435133593 GPU allocation seconds (56.0739 min)**, **616,054.063 J (616.054 kJ)** selected-board counter energy, **1,552,143 prompt tokens** and **183,396 output tokens**. Both ready server launches' counters independently reconcile these totals and all 15 length-truncated responses. Allocation seconds are collector wall intervals, not GPU-active kernel time. Unsampled setup/idle intervals and whole-system electricity are excluded; modeled robot/token energy remains uncalibrated. No rental price was invented. The 650,000-request envelope remains a planning value; neither it nor the old 250–700-hour sensitivity range is a measured RTX forecast.

Principal evidence: `data/manifests/local_pilot_analysis.json` and its four panel/table CSVs; full audited join at `work/local_pilot/final_analysis.json`; `local_mixed_pilot_audit.json`; `server_counter_reconciliation.json`; `classical_feasibility{,_audit}.json`; `final_prompt_diagnostic_audit.json`. Input hashes, source versions and raw paths are recorded there.

## Final prompt diagnostic and stop rule

Commit `2d050b2` predeclared exactly one additional eight-body episode in `configs/prompt_timing_task_context_development.json`, before its start. Only two runtime prompt passages changed: task-local references/waiting when taskless/moving before sampling, and longer expiry guidance based on measured eight-body delay. Model, precision, context, concurrency, output cap, genome, world, executor, deadlines and evidence freshness were unchanged. The separate mutation-accounting fix is unused by runtime episodes.

Late plans changed from **74/96 to 58/96**. Unknown-task request primitives changed from **56/94 (59.57%) to 47/78 (60.26%)**; that rate did not improve. Both episodes completed zero tasks. The revised run had 36 sample bindings and seven causal `$sample` resolutions. All hosts exhausted 12 calls, with final submissions between 150.8 and 165.5 s. These are descriptive results from one development world and a two-instruction package, not a causal ablation or confidence interval.

The +30-second prompt instruction was ignored by 74 revised proposals. It is guidance, not a new admission rule. The unchanged schema carries +10..+90 numeric metadata, but an earlier output escaped that minimum; numeric schema compilation does not prove enforcement. Runtime independently checks finite expiry and actual-time validity, not this relative range. The revised run had no output outside the unchanged schema range. Installed grammar checks accept wait-only and move→sample→transmit(`$sample`) plans and reject an invalid sample argument, with zero model calls. The decoder did not force request primitives or four-step plans.

The fixed stop rule is complete: **no more tuning/reruns within this diagnostic**. See `docs/prompt_diagnostic_outcome.md`. The revised dense tokenizer fixture uses 3,782 prompt tokens (3,974 with output cap), leaving 122 tokens of tested headroom; this is not a guarantee for every future evolved genome/context.

## Implemented and still incomplete

Implemented and tested: executable typed genome-v2 scheduling/retrieval/message priorities; private request snapshots; shared obstacle routing and bounded ordinary braking/coasting; explicit collision-stop exceptions; fixed physical sensor identities; bounded software credits; plan-local trusted sample handles; fsynced evidence/submission/dispatch streams; precise failure classification; independent final accounting; pinned process/file/model provenance; and sampled GPU telemetry. `ModelMutation` now appends complete terminal usage/allocation/failure records rather than mutating a previously frozen record. Its dispatch WAL and full search orchestration remain open.

The larger temporal implementation check covers 24 contact graphs, 207,061 directed contacts and 96 source/task comparisons, all matching an independent oracle. The historical 16,104-state credit abstraction and 12 tiny temporal fixtures remain unchanged. Neither establishes deployed distributed safety, an independent physics validation, or registered controller completion versus bound results.

Before any large or confirmatory run:

1. Resolve the actual generative policy's semantic/reference and latency failures on disjoint development data; account for request budgets and finite freshness. Reconcile reflection output budgets and demonstrate the planned inference-failure burst. An unexecuted gateway draft is retained at `work/gateway_503_draft/`; it is not validation.
2. Implement and test complete engine snapshots/restoration/forks with pending inference, network queues, credits, randomness, private memory and **probe-only** denominators. Integrate actual LLM mutation, four ordinary episodes and four recovery continuations with archive search. See `docs/gprme_integration_handoff.md` for concrete functions, gaps and invariant tests.
3. Finish runtime reflection/commitments and resource/energy accounting; tune a strong conventional and fixed-LLM baseline and implement/train MAPPO on disjoint banks. The feasible current conventional controller is not the final tuned comparator.
4. Acquire/hash event-based USGS data and splits; implement independent VMAS/Gazebo and separate-process validation. Collision projections and multi-body deadlocks remain reference-model limitations.
5. Measure search/probe/mutation/training/fidelity workload rows, assess feasibility/power, and freeze source/environment/data hashes, comparator selection, bins, lambda, matrix, costs and analysis **before test access**.
6. Execute and analyze the registered matrix and interventions. Planned confirmatory service/mechanism/comparative cost/fidelity evidence is absent. The four current figures document design and development checks, not those missing effects.

## Environment and retained failures

Only RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf` was exposed to CUDA. Hardware: RTX 5000 Ada, 32,760 MiB, driver 590.48.01. Quadro UUID `GPU-3f5529e2-cb0a-d0ae-42ef-900bb3b35e04` was not used. No driver reinstall or reboot occurred.

Pinned model/tokenizer revision: `Qwen/Qwen3-8B`, `b968826d9c46dd6066d109eabc6255188de91218`. All 16,397,461,266 model bytes were upstream-verified and rehashed before launches. Environment: project `.venv`, Python 3.10.13, vLLM 0.11.0, PyTorch 2.8.0+cu128, Transformers 4.57.1. Complete lock: `configs/local_gpu_requirements.lock`. Serving stayed BF16, two requests, 4,096 total context, 0.70 memory utilization and CPU physics. See `configs/serving_local_development.json` and immutable installation history.

Retained setup failures: checksum-rejected truncated dependency download; vLLM UUID handling failure; excessive Unix-socket path. The project-only two-file UUID backport is reproducible and hash-checked; relative `VLLM_RPC_BASE_PATH=cache/tmp` fixes the socket path. Failed startup logs remain under `work/local_gpu_setup`. No failed source/episode was overwritten. A measured generic-string grammar-mask bottleneck was removed while independent compiler bounds remained; optional JSON whitespace was disabled through effective **engine-level** xgrammar configuration. These development changes remain separate source versions.

## Storage, jobs and Git

Raw live runs: `work/local_pilot/episode-n8-healthy-seed100-attempt{0,1,2,3,4}`, `episode-n16-mixed-seed101-attempt0`, `episode-n24-mixed-seed102-attempt0`, `mixed-10-attempt0`, and `mixed-1000-attempt0`. Matched classical feasibility lives under the source-keyed `work/classical_feasibility/` directory named by its manifest. Every run retains its exact source/genome/installation evidence; original failed attempts remain present.

Completed tool session IDs: model launch 3474; mixed smoke 66978; mixed1,000 74920; E8-2 81007; E8-3 58459; E16-0 29525; E24-0 37001; E8-4 59146; classical feasibility 95589. Final server PID 566875 and earlier server PID 489648 are stopped historical identifiers: never signal a PID without its recorded start-time/argv check. The terminal source snapshots and run IDs, not transient tool sessions, are the durable resume identities.

All **679 files / 73,149,072 source bytes** in the selected live/setup/diagnostic/classical/historical evidence sets have a verified second copy: `work/verified_backups/local-evidence-20261201T074848749821Z.tar.gz` (7,102,576 bytes). Archive SHA-256: `acfd8542a89dcc8cc82ce9b5d6aeb05dda85298c8a7996c9e48a2a0b29961215`. Every member was read back and checked. See `data/manifests/local_evidence_backup.json` for the detailed inventory hash. This is a **same-filesystem** backup, not off-device disaster protection; weights/environment/caches are excluded. No originals were deleted. Approximately 39 GiB of disk remained after execution; model weights and environment remain ignored.

The original 74-test/12-episode evidence retains its source hashes and manifests. Re-auditing with today's generator correctly failed its source guard; the repaired auditor now loads the exact hash-matched nine-file historical package from retained Git, without changing current runtime or the original audit. All twelve re-audits pass in `reference_evidence_reaudit.json`; snapshots are under `work/historical_source/`.

Verified continuation milestones include `a529144`, `6e35364`, `b418736`, `2badb01`, `c8db11b`, `b3d4a01`, `2d050b2`, and `b30adf6`; final evidence/manuscript commits are recorded by the project Git log below. The source-snapshot fixture failure following `6e35364` was corrected by `b418736` before later model episodes. Use `git log --oneline -- guardrail_evolutionary_flood_swarm` for final commit identities. No history rewrite or push. Source-code whitespace checks pass; standard generated CSV CRLF and SVG path whitespace were preserved byte-for-byte so their audited hashes remain valid.

## Exact offline verification and regeneration

Run from `/home/meow/Documents/repos/ICAISC2027`:

```bash
project_dir=guardrail_evolutionary_flood_swarm
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$project_dir/src" CUDA_VISIBLE_DEVICES=""
"$project_dir/.venv/bin/python" -m unittest discover -s "$project_dir/tests" -q
"$project_dir/.venv/bin/python" "$project_dir/scripts/validate_project.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/check_reference_evidence.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/audit_classical_feasibility.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/audit_prompt_diagnostic.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/check_retained_plan_grammar.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/reconcile_server_counters.py"
python3 "$project_dir/manuscript/verify_reviewed_build.py"
```

The complete exact nine-run analysis command is retained as `resume_command` in `data/manifests/local_pilot_analysis.json`. It writes full analysis to `work/local_pilot/final_analysis.json` and compact panel/table data to `data/manifests/local_pilot_analysis*`. Then regenerate figures and the draft:

```bash
"$project_dir/.venv/bin/python" "$project_dir/analysis/plot_development_theory.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/plot_development_results.py"
bash "$project_dir/manuscript/build.sh"
```

A rebuild can change PDF metadata/hash. Render and visually inspect every page, then refresh the build audit; do not reuse a previous visual-review claim for new bytes. The current generation fixtures and old raw source are development evidence, not a frozen protocol.

For future **separately predeclared** live work, first inspect the current GPU and recorded server state:

```bash
bash "$project_dir/scripts/inspect_local_gpu.sh"
"$project_dir/.venv/bin/python" "$project_dir/scripts/local_server.py" status
"$project_dir/.venv/bin/python" "$project_dir/scripts/local_server.py" start
```

The launcher discovers/isolates the RTX UUID, checks memory, rehashes model files, tests BF16, and refuses an occupied port or existing matching server. `scripts/run_local_stage.sh` supports `smoke`, `mixed`, `n8`, `n16`, `n24` with an explicit new attempt label; existing outputs are refused. Its smoke/mixed workload intentionally replays attempt2 contexts. Do not rerun the completed one-shot prompt diagnostic as an undeclared tuning loop. Stop only through the identity-checked launcher when finished.

## Manuscript and conference

Four figures now cover conceptual design, bounded verification, serving performance, and generated-policy execution; two tables cover planned method matching and measured development attempts. Native equations/algorithms and all prospective margins remain. These do not substitute for the missing registered comparison. The manuscript is an incomplete research draft, not a submission package.

Official ICAISC 2027 instructions were rechecked December 1: deadline **December 22, 2026**, approximately twelve pages preferred (no verified hard cap), double-blind anonymized PDF plus non-anonymized sources, Springer LNAI and LaTeX camera-ready. Deadline timezone/cutoff was not stated. See `docs/conference_requirements.md`. Author details, final length/anonymity, completed scientific evidence and submission packaging remain later gates. No submission occurred.
