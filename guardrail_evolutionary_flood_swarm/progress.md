# Closed timing and mutation milestone — 2026-12-01T13:49:28.657529+00:00

This checkpoint supersedes older active timing/mutation statements below. The study is **not complete**; protocol DRAFT, no confirmatory outcomes accessed, all H1/H2/H3/G1/G2 unevaluated.

- Fixed-policy timing panel **closed, equivalence not demonstrated**. All 24 paired cases completed from immutable source. Completion calibrated-minus-wall mean −0.005952; approximate 90% interval [−0.053571, +0.047619] exceeds the declared ±0.02 bounds. Request-relative bias and late-fraction gates pass. This is inconclusive equivalence, not evidence of a nonzero timing effect. No automatic retest, extra cases or threshold change. Subsequent policy experiments use **measured wall-clock**, with global calibration false. Audit: `data/manifests/timing_validation_v1_independent_audit.json`; 2147 calls, 3970.190987 GPU allocation seconds, 723114.060 J.
- Target-emitter mutation v5 **closed and independently audited; both unchanged diversity gates pass**. Typed 10/12 eligible, four executable variants; text 9/12 eligible and nine distinct variants. Exactly 24 calls, 25298 input/1035 output tokens, 34.814812 GPU seconds, 6604.605 J. The seeded emitter controls target coverage; each changed typed target produced only one replacement value, and both trigger proposals were identities. All earlier v2/v3/v4 failures and five v5 identities remain charged. No runtime usefulness is inferred. Nineteen eligible original proposals represent 13 distinct genomes and must all enter the descriptor pilot in order, including duplicates. Audit receipt SHA `41a5ad6ea3fbef53b26626cb2131fa748fae2789656cb649ae4e00d77010fe06`; original/intermediate audit receipts retained under `work/` after independent review strengthened provenance checks.
- V5 immutable source: `work/mutation_target_v5/20261201T134017328440Z/source`, 51 modules, digest `63a0040c3761c93856b67c930cb7a2376de83673c02be90e96ad64f0694ca766`, captured at `6a39596`. Full CPU regression **398 tests passed**; the subsequently strengthened auditor has **four separately passing tests**. Receipts under `data/manifests/v5_immutable_cpu_regression_20261201T134017328440Z.json` and `v5_mutation_audit_cpu_followup_20261201T134017328440Z.json` explicitly retain test drift rather than claiming a new combined full-suite count.
- Verified source milestones: `3f02cb1` strict complete-matrix statistics/provenance/retry analysis; `5c86cb6` explicit lossless gzip streams with startup/fork prefixes; `9a0a24e` plus `8b33d1e` prospective mechanisms and honest deterministic diagnostics; `6a39596` ordinary-only fixed-LLM tuning runner. No intervention or confirmatory experiment has run.
- Fixed-LLM tuning is fully prepared but unlaunched: current plan plus two alternatives crossed with 8/8/4 versus 24/24/8 retrieval, 12 DEVELOPMENT_TUNING worlds and two paired generation seeds; 144 episodes, maximum 13824 calls, at least 7.2 episode hours before setup/drains. It requires explicit allocation from the existing request reserve. VALIDATION worlds remain untouched. See `docs/fixed_llm_tuning_v1.md`.
- All closed GPU stages through v5 total **5157 model calls, 10500.072481959 allocated GPU seconds, 1879916.973 J board energy**. Exact nonoverlapping collector-window inventory: `data/manifests/closed_development_costs_through_v5.json`. Host electricity and unobserved server setup/idle are excluded, not zero. All failures remain included.
- Timing/v5 backup verified all 1668 files: 344855818 source bytes, 41569280 archive bytes; archive SHA `e3fe0d16e40b0ec8aa407b3bf9b6b2be227ba9082809510aecef17b9ac5bf4b1`. Receipt `data/manifests/closed_evidence_backup_20261201T134756727278Z.json`. Same filesystem only; originals retained.
- Full MAPPO is still running, session12968, same immutable bundle and three CPU workers. Completed episodes at this checkpoint: 3100: 72, 3101: 72, 3102: 74, of 1112 per seed; seeds3103/3104 queued. No adequacy claim. Available disk 37.2 GiB; 20 GiB reserve unchanged. GPU server is active/owned on the verified RTX UUID; timing session27213 and mutation session63840 have exited successfully.
- Manuscript is being updated from the previously reviewed 15-page development draft to include both closed stages. Its old PDF/review inputs are preserved under `work/paper/historical-build-before-timing-v5`. Require the new all-page review before using the new PDF. It is not a submission package.

Next: commit a concrete disjoint measured-wall PILOT declaration bound to the final v5 audit and all 19 eligible indices; inspect readiness/source/cost/storage; execute it without optional stopping; derive six-bin edges only if all required axes are noncollapsed. Then complete search, all baselines/selection, remaining scientific gates and exact protocol freeze before confirmatory access. Original requested scope remains unchanged; no cloud, Quadro compute, branch/worktree, push or submission.

---

# Active checkpoint — 2026-12-01T13:12:42.791349+00:00

Additional closed-evidence backup at 13:16 UTC verified all 923 members: 217,576,458 source bytes, 40,614,299 archive bytes; archive SHA256 `ee98dd86d9a7534d6b2ae66c1cf3e0a142eadbb3f4ae92da38fef2b78a83fab1`. Receipt `data/manifests/closed_evidence_backup_20261201T131617080863Z.json` covers native calibration/validation, mutation v4 and reviewed page renders. Same filesystem only. The corrected eight-episode MAPPO pilot manifest was independently checksum-joined to its result, learning curve and final checkpoint; it remains implementation evidence, not baseline adequacy.

This entry supersedes older running-job and paper statements below. The study is **incomplete**, protocol DRAFT, and all confirmatory hypotheses remain unevaluated. No held-out policy outcomes have been accessed.

- Full five-seed MAPPO remains active, session **12968**, immutable bundle `work/mappo_full_bundles/20261201T120329351154Z`; three CPU-only workers, seeds 3103/3104 queued. Completed episode counts at this checkpoint: 3100: 48, 3101: 46, 3102: 47, of 1112 per seed. First three full-training checkpoints were independently restored and their first 60 episode records backed up with member-by-member verification. Receipts: `mappo_first_full_checkpoints_audit.json` and `closed_evidence_backup_20261201T124845513324Z.json` under `data/manifests/`. No adequate-baseline claim yet.
- The fixed-policy paired timing panel is active, session **27213**, `work/timing_validation_v1/20261201T122920012562Z`, with **15/24** cases closed. Do not inspect intermediate outcomes or launch another GPU client. Frozen runner invokes its declared analysis only after all 24 cases; even a pass cannot establish global timing calibration or search-wide equivalence.
- Three mutation pilots are closed and fail typed diversity. The newest sampling-only v4 has 4/12 eligible typed outputs, one executable signature; text has 11/12 eligible and 10 unique. All 24 calls cost 34.546897 GPU allocation seconds and 6361.015 J. No identity repair or repeated-outcome stopping occurred. V5 is prospective: seeded target assignment plus an ordinary-only prompt digest; full provenance remains metadata-only to prevent probe-only changes from altering mutation prompt tokens. Wait for reviewed source/preflight commit and timing completion before exactly 24 v5 calls.
- All four direct/process cases now pass independent causal reexecution using observed owner collection times. Original failed N8 replay is retained. Counterfactual branches still use causal physical/assigned availability. Audit: `data/manifests/process_fidelity_v4_audit.json`; 277 calls, 722.609435 GPU seconds, 99449.287 J. One case per mode/body count does not demonstrate real-time equivalence.
- Native v3 development validation is closed: all nine declared goal/turn/obstacle cases passed. Two full healthy worlds gave valid tasks reference 11/12, VMAS 12/14, Gazebo 12/9, each of 16. These are untuned conventional development cases, zero model calls. VMAS motor translation force is bounded separately from native contacts; Gazebo force compliance remains unmeasured. Full selected-method fidelity remains open.
- Closed GPU inventory **before the active timing panel** is 2986 physical model calls, **6495.066682511 allocated GPU seconds**, **1150198.308 J** measured board energy. Regenerate with `python3 analysis/closed_development_costs.py`. All historical failures are included; reused latency-fit responses are not double counted. CPU work, active/later GPU stages, unobserved setup/idle, and host electricity are explicitly outside this inventory.
- Two new verified same-filesystem backups exist: closed evidence `closed_evidence_backup_20261201T122552468460Z.json` and first full MAPPO checkpoints `closed_evidence_backup_20261201T124845513324Z.json`. They supplement the preserved earlier archive; no evidence was deleted. Available disk about 37.5 GiB; 20 GiB reserve remains. User storage/scope questions have no answer, so original study scope is unchanged.
- Manuscript rebuilt and all **15 pages** visually reviewed at 110 dpi, with four multi-panel figures, two tables, five equations, two algorithms and two conditional propositions. `python3 manuscript/verify_reviewed_build.py` verifies **83 source/evidence/PDF hashes** plus all page images. New Figure 4/Table 2 show closed development evidence. Theory checks were actually rerun after source drift and reproduced all prior bounded outcomes. Mechanism amendments are prospective/unexecuted. Fifteen pages exceeds preferred approximately twelve; this is not a submission package.
- Owned Qwen server remains active on the RTX UUID only. Recheck `.venv/bin/python scripts/local_server.py status` before signaling; last known API 877759 / EngineCore 878054. No cloud, Quadro compute, branch/worktree, push or submission.

Next: close fixed timing analysis and independently audit; launch only committed v5 after exclusive source capture; if its unchanged diversity gate passes, evaluate every eligible proposal in order under a declared descriptor pilot (duplicates retained), reject collapsed bin edges, then complete real search and baseline selection. Finish tested intervention machinery before experiments. Original full-matrix current-policy forecast remains 602–794 GPU hours, with substantial development and storage requirements beyond this checkpoint.

---

# Live continuation checkpoint — 2026-12-01T12:23:20.708813+00:00

The full study remains active development; protocol DRAFT, no confirmatory outcomes accessed. This dated checkpoint supersedes earlier running-job statements below. All failed attempts remain retained.

- Full MAPPO training **IS RUNNING**, session12968, three one-thread CPU workers; seeds3100–3102 active,3103/3104 queued. Immutable bundle `work/mappo_full_bundles/20261201T120329351154Z`, source48bb1686b38fa20871401670194e920511aa28024312e0ff595d7cc39f844c9e, bundleSHA d173e63b3623aa6b80c6ae9c0666eaf41a7c46d746fd78820fdd49f1652a9901. Five×1112episodes=10,008,000 joint transitions required. Queue and seed logs are under `queue/`. Current progress/PIDs are recorded in `work/active_continuation_checkpoint.json`; no retry or learning-score stopping. Checkpoints every10updates/final/controlledstop;20GiB reserve. Measured pilot forecast45–52h with3workers is provisional; primary9.034GiB/fullbackup18.067GiB. Adequacy requires completed runs, curves and final selection validation.
- Common48 conventional tuning finished all288 CPU episodes. Selected distance_priority, priority_power1, assignment_spread10; mean weighted completion0.8474702381.3007.771 CPU seconds,2381.269wall seconds; setup CPU103.138s/wall102.241s retained separately. Independent raw sensor/evidence/denominator audit passed. Final selection worlds2200..2211 remain untouched.
- V4 qualification is closed/audited (a7968de): seed1004/16tasks,6/28weighted,92calls;seed20011/16tasks,3/28weighted,88calls. Both1800ticks,zero structural/late/infrastructure errors. Minimum service feasibility only; no superiority claim.
- Controlled503 case is closed/audited (79b1b0a):96attempts=32physicalmodelrequests+64injected503;0tasks,1800ticks,zero structural violations. All admission budgets exhausted beforeoutageend; no post-outage request and no recovery demonstration.180.822711GPU seconds,11854.876J. Raw infrastructure failures remain.
- All four process/direct live cases completed (277physicalcalls): N4direct48calls,4tasks,C=.285714;N4process47calls,2tasks,C=.142857;N8direct92calls,4tasks,C=.142857;N8process90calls,5tasks,C=.25. Independent aggregate audit is underway. N4recorded replay passed. OriginalN8physical-availability replay failed atcontext r35 because owner actually polledr29one ticklater. A separately declared observed-time bank preserves alloriginal92responses/physicaltimes and reproduces direct/process terminal behavior. Observational identity and causal counterfactual availability are now explicitly distinct; do not relabel the old physical-time probe integration as exact live replay.
- Closed latency supplement issued160realrequests,333389input/12354output,234.883801**telemetry allocation**seconds,46021.110J. Its inner request-stage summary234.904393s has a different wall boundary and must not replace telemetry cost. Kernel804e548314acc25ca917f917bbf0778ad162cf36507b2379d8597a9b2456ec8a uses all340responses includingtwoqualificationruns; bucketcounts57/203/40/40. Independent exact-body/token/WAL/context/energy audit passes. Eighty highprompt contexts are synthetic service padding;129distinct supplementalcontexts. Fit is **unvalidated**. The12newdevelopmentworld timing panel is prospectively specified in `configs/timing_validation_v1.json`, notyetlaunched atthischeckpoint; it cannot validate search-wide effect margins evenif its fixed-policy screen passes.
- Mutationv2 closed failure: typed5/12eligible,1execution signature;text7/12eligible,5unique;24calls,161.158532GPU seconds,33269.587J. Delta v3 also closed: typed4/12eligible,1unique (FAIL);text9/12eligible,7unique(PASS);24calls,24926input/980output,33.232382GPU seconds,6248.037J. Typed outputs allselectedtriggers andcopiedparentoraddedonlynew_assertion. No identities repaired or silentlyreplaced. Next separatelydeclared exploration revision will change only offline mutationsampling temperature/top_p/top_k, notruntime or values.
- Native numerical/actuator calibration has progressed under unchanged primitive tolerances, but full high-level native transfer and bounded-motor fidelity remain pending. See separate finitecalibration manifests. Keep old failures and all traces; no pose injection.
- Knownphysicalmodelcall census before nextmutation/timingstage:2962. This includes allpriorfailures and counts real503forwards once; CPUbaselines/replays contribute0. Exact GPUwindows/energy remain source-manifest scoped; setup/idleunsampled work isnotzero. No cloud, Quadro, branch/worktree, push orsubmission.
- Owned local server is active, last verified API877759/EngineCore878054. Recheck `scripts/local_server.py status` before signaling. RTX UUIDGPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf only, Qwen3-8B BF16 revisionb968826d9c46dd6066d109eabc6255188de91218,2workers,4096context,.70memory. Older shutdown manifests are historical.

Remaining: close typeddiversity and descriptor/bin/lambda gates; implement andexecute actualsearch; complete MAPPO/comparatorselection; validate timing/native fidelity; freeze exact confirmatory/analysis matrices beforeoutcomes; execute requiredhypotheses/interventions/scaling/theory/transfer; update fourfigures/twotables/manuscript andvisuallyreviewrebuiltPDF. Original fullmatrix currentpolicy scenarios remain602–794GPUh (notlowerbounds orqualifiedall-rowforecast), excludingremainingdevelopment. No automaticrescoping. Newverifiedbackup is stillrequired; previous07:48archive predatescurrentevidence. About39GiBfree andGitobjects≈9MiB atlastcheck.

---

 Active continuation: complete the study (2026-12-01)

The user explicitly resumed the project with **“complete the study.”** Work is ongoing; this is a live checkpoint, not a claim of completion. No confirmatory performance bank has been inspected and no protocol has been marked frozen. Preserve the detailed earlier handoff below as dated historical evidence.

## New verified milestones

- `1e89d8c`, `143e773`: six conventional configurations, all72 development episodes executed from immutable source; independent raw sensor/task audit passed. Selected distance/priority policy with visible-neighbor allocation spread10 has mean weighted completion0.848214 on12 development worlds. Total456.881 CPU seconds/309.362 wall seconds, zero model requests. Selection validation with final shared projection remains required.
- `3782cac`, `57ee5a1`: genuine parameter-sharing MAPPO/private actors/central training critic and measured trainer implemented. First14,400-joint-transition pilot (8episodes,9,172actor decisions,4updates) retained with checkpoints,459.368CPU seconds/544.676wall seconds. Independent review found interval reward timing and post-death team-credit errors; both corrected with timestamped rewards and tests. This first pilot is affected engineering evidence, not baseline adequacy. A corrected pilot is running. One intermediate source-capture attempt failed before training; its source and traceback remain, CPU startup time unmeasured. New fail-closed source capture prevents this race.
- `e86e29a`: full versioned Engine snapshot/restore, immutable inference dispatch/completion journal, independent branch ledgers, pending-request availability, probe-only task scoring, shared exact token projection, private-reference/expiry admission, optional untrusted cited reflection, and four-world/four-fork evaluator. Full suite212 tests passed before subsequent reviewed additions. Exact four-world/four-fork CPU fixture and checksum-verified reuse passed. Live one-candidate integration is predeclared but not yet executed at this checkpoint.
- `110a6e4`: official USGS raw acquisition and causal previous-only replay adapter. Two development events and12 usable reserved independent event/HUC8 blocks; unavailable original Nashville2010 retained and coverage-only Midland2020 amendment documented. Confirmatory loader requires exact frozen data hash. Dataset lock SHA256 `89616acd7780becd50fa6030efbc1eec578244a0777ceba39d44a87d35a5caa5`. No heldout policy outcomes loaded.
- Native VMAS1.5.2 and Gazebo8.15/DART acquired locally without system installation, cloud, or GPU computation. Native primitive validation retained failures (VMAS pair penetration; Gazebo turn/curve errors). All9 prospective VMAS contact-calibration settings failed the unchanged joint tolerance; no passing parameter was invented. Two actual USGS development conventional episodes completed15/16 and12/16.
- Full native development episodes on seeds4200/4201 initially gave reference15/16,12/16; VMAS15/16,12/16; Gazebo0/16,0/16. A shared exact-zero-speed turn condition prevented Gazebo rotation at tiny native residual velocities. Prospectively shared stopped-speed tolerance0.001m/s fixes that portability defect without modifying native poses/velocities. Same six episodes rerun: reference15/16,12/16; VMAS15/16,12/16; Gazebo8/16,9/16. Native discrepancy remains, not a passed fidelity gate. Raw audits and manifests are being finalized.

## Closed private-plan v3 qualification

The fixed two-episode batch is complete from `work/private_plan_v3/frozen_source` (source copied aftere86e29a). Both remain zero-service failures. Seed100:83actual requests,99,425input/11,330output tokens,199.951871allocatedGPU seconds,37,884.245J board energy. Seed2001:81requests,96,620input/11,285output,197.714406GPU seconds,38,228.148J. Both1800physics steps, zero late-arriving plans, zero structural violations, all issued requests drained. Max prompts1697/1667tokens; no context pressure. Generated semantic errors remain. Optional prior private reflections appeared in later contexts; no reflected text became trusted evidence.

The independent audit found10 numeric expiry escapes across all raw outputs, rejected at admission where collected before the horizon. The initial offline rejection was a property-order mismatch caused by replaying a sorted record mapping. Corrected replay of exact request_body bytes ACCEPTS the same illegal values. Exhaustive0..300 CPU checks localize holes to the installed grammar/tokenizer acceptance for both numeric and numeric-string enums; switching quotes alone does not fix it. This correction is retained in the audit. The closed batch is not to be tuned or rerun.

`c2a4ab8` predeclared and executed exactly10 schema-isolation requests: two fixed offending bodies under five serial/concurrent/name/API variants. All10 reproduced invalid expiry;12,670input/1,282output tokens,35.983allocatedGPU seconds,6,523.787J. No engine actions executed. Installed serving internals are under CPU-only investigation; no workaround has been demonstrated. Large performance searches remain gated by actual service feasibility. A separately labeled one-candidate integration remains allowed by the predeclaration.

## Active jobs and source ownership at this checkpoint

- Local server ready, API PID877759, selected RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf`, BF16/context4096/concurrency2/memory.70. Quadro untouched. Log `work/local_gpu_setup/server-20261201T100823800879Z.log`; launch log `resume-study-launch.log`. Do not interpret historical local_shutdown.json as current state. Stop only this verified owned server when finished.
- Corrected MAPPO pilot session8872, log `work/mappo-v2-pilot-attempt1-launch.log`, immutable run `work/mappo/20261201T102543933823Z-seed3100-71b9b22ff590`. First episode completed1800ticks/1301decisions/0.714286completion; eight-episode pilot still in progress. CPU-only,1thread. Do not restart/overwrite it.
- Earlier failed corrected-pilot source bundle `work/mappo/20261201T102141368322Z-seed3100-2bfd5131666b`; launchlog `work/mappo-v2-pilot-launch.log`; tracked `mappo_v2_startup_failure.json`. No training transition/model call; unknown unsampled startup CPU time is not zero.
- Full current regression session30774, log `work/integration-ready-suite.log`. Check completion before live panel.
- Schema isolation session52945 finished; raw `work/private_plan_v3/schema-isolation-attempt0`. GPU now free for next explicitly declared stage.
- Agent dynamics owns common drive extraction/tolerance and process backend; paper_verification owns native adapters/data and fidelity audits; genome_runtime owns serving/gateway/mutation WAL and qualification/schema audits. Root owns evaluator/trainer/source capture/compressed evidence. All writes remain in project; explicit commits on main, no push/worktree/submission.

## Immediate remaining work

1. Reconcile current tests; commit reviewed source/data milestones explicitly. Patch evaluator setup/telemetry cleanup (implemented, tests running), bind production ModelMutation to mandatory fresh journal_dir and close it, then execute declared one mutation→four ordinary180s worlds→four30s forks. Never invent pilot archive edges from one candidate.
2. Diagnose live structured-output masking without weakening independent admission; prospectively fix service behavior. Do not treat optional reflection, valid JSON or admitted movement as task completion. Execute controlled503 burst using new owned loopback gateway only after declaration; distinguish proxy attempts, actual model forwards, and unknown-cost attempts.
3. Finish native/process adapters and paired evidence. Gazebo snapshot/host-failure support remains explicitly unsupported; never silently substitute reference state. Validate beyond primitive tests and keep observed discrepancies.
4. Corrected MAPPO pilot and full five2M-transition runs, tuned fixed-LLM and selected classical validation, disjoint descriptor/bin/lambda pilots, actual evolutionary search and finalist validation remain uncompleted. No baseline adequacy claim yet.
5. Complete row-specific compute/storage forecasts and calibrated timing; freeze exact source/environment/data/banks/comparators/analysis/matrix only after all measured gates. Required confirmatory/mechanism/scale/theory/fidelity matrices and registered margins remain unevaluated. Existing14-page manuscript is historical development draft; new evidence must be incorporated and all pages re-reviewed.

All raw failures are retained. Lossless independently framed gzip evidence and fail-closed source capture have been implemented/tested for future long runs; neither has deleted or reinterpreted old evidence. Monitor free disk and Git size. Current outputs are not a finished study.

---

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
