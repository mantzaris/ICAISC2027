# Research execution progress

## Current state

**Research incomplete. The pinned local BF16 server and required 1,000-request mixed workload have run; protocol remains DRAFT.** Updated December 1, 2026.

The 1,000-request workload completed 800 runtime, 100 reflection and 100 mutation calls in 1,963.738331857 seconds, with CPU physics advancing during all 1,000 calls. No HTTP request failed. The reflection validator rejected 38 outputs, including one truncation; all runtime/mutation outputs passed their respective compilers, which does not establish useful execution. Sampled peak VRAM was 24,455,020,544 bytes and selected-board NVML counter energy was 386,880.424 J. These values are one repeated-context development workload, not a study-wide forecast or independent policy comparison. The compact audit is being finalized; raw evidence is in `work/local_pilot/mixed-1000-attempt0`.

The three earlier eight-body generative attempts remain retained, including their zero-task/zero-displacement outcomes. Representative episodes under the final serving configuration are next. The current environment passes 163 tests. Full-state recovery probes/search integration, tuned baselines/MAPPO, inference failure bursts, external replay, independent physics validation, row-specific forecasts and confirmatory runs remain incomplete. No test-bank performance has been accessed.

## December 1 continuation milestone

### Live serving established; first policy failure retained

The pinned BF16 Qwen server is ready locally on 127.0.0.1:8000. PyTorch 2.8.0+cu128 BF16 matrix checks passed on the RTX alone. vLLM 0.11.0 required a small documented UUID-compatibility patch (source/backups/script hashes in `data/manifests/vllm_uuid_patch.json`) and relative `VLLM_RPC_BASE_PATH=cache/tmp` to fit Linux Unix-socket limits. Both failed startup attempts remain in `work/local_gpu_setup`; no model/dtype/context/concurrency reduction occurred. Current server PID 489648, engine PID 490054, launch log `server-20261201T055110096490Z.log`; use identity-checked `scripts/local_server.py status/stop` rather than signaling an unverified PID.

First complete actual-model episode: `work/local_pilot/episode-n8-healthy-seed100-attempt0`, 1,800 physics steps, 96 HTTP completions, 65,081 prompt / 5,355 output tokens. **All 96 plans were rejected; no primitive or task completed.** Independent audit distinguishes 89 grammar-invalid outputs, one late plan, six unavailable-precondition rejections. Mean end-to-end latency 7.490 s includes mean worker queue 5.563 s; mean HTTP stage 1.922 s. Selected-board energy 19,303.013 J from NVML counter over the sampled interval; GPU allocation wall interval 180.100 s is not GPU kernel-active time or host electricity. Raw artifacts and exact-hash source snapshots are retained; `data/manifests/local_episode_attempt0_audit.json` independently reconciles hashes/counts. This is a failed development policy/interface attempt, not a confirmatory comparison.

Before the next attempt, the generation schema now has per-primitive argument counts, numeric coordinates, bounded references, and request-local expiry 10–90 s after context time. HTTP JSON preserves schema property order (operation before arguments), and the prompt explains tool semantics without symbolic example placeholders. The model still chooses every action/target; no scripted-controller fallback exists. Pilot genome 8/8/4 records with 32 recent receipts was chosen prospectively from tokenizer stress checks; revised prompt maximum 3,703 tokens leaves 201 below 3,904 in tested fixtures. All prior measurements are retained. Reflection and mutation use the same ordered serialization going forward. These are development revisions that must be applied consistently and frozen before any confirmatory run.

The 151-test project-environment suite passed after the schema correction. A subsequent source-snapshot addition exposed two relocated-project fixture failures; the runner now copies its own actual script path, and all 151 tests passed on rerun before the next episode. Actual xgrammar compilation/admission checks use synthetic inputs. Exact current-source snapshots are captured before subsequent episode/pilot execution. The first implementation milestone is commit `a529144`; no push.


- Compiled version 2 trigger scheduling, private memory selection, and message priorities now affect execution. Legacy v1 evidence remains untouched; explicit migration rejects undefined free-text semantics. See `docs/executable_genome.md`.
- Shared CPU low-level navigation uses visibility-graph obstacle routes and integrated bounded braking; 100 seeded route regressions pass. Abrupt collision safety projections remain explicitly logged exceptions, and multi-body deadlocks/independent-engine fidelity remain open.
- Evidence streams fsync each complete record, including model context before enqueue and HTTP dispatch intent before sending. Interrupted UTF-8/JSON tails are recoverable with an explicit invalid-line count. This is crash evidence retention, not automatic episode resume or an external backup.
- Future assertions/programming errors retain their correct classifications and drain other issued work. Local prompt caps are policy failures. Actual HTTP attempts are distinguished from decision submissions.
- Extended temporal bound check: 24 contact graphs, 207,061 directed contacts, 96 task comparisons with an independent time-expanded oracle; all matched. Original 12 tiny-graph evidence remains unchanged. New compact manifest: `data/manifests/temporal_layout_checks.json`.
- Current host inspection: RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf`, 32,760 MiB, driver 590.48.01; Quadro excluded. Available host RAM about 83 GiB, initial disk about 64 GiB. Weights total 16,397,461,266 bytes, upstream revision `b968826d9c46dd6066d109eabc6255188de91218`; see `data/manifests/local_model.json`.
- First dependency install rejected a truncated `nvidia-cufft-cu12` download on checksum mismatch. Retained log `work/local_gpu_setup/install.log`. A pinned pip 26.3 retry succeeded; no checksum override, system package changes or driver changes. Logs and caches remain ignored.
- Prospective mixed workload in `configs/local_pilot.json`: 800 runtime, 100 reflection, 100 mutation requests at two HTTP requests, concurrent independent CPU physics, plus separate actual-model 8/16/24-body episodes. Reflection workload validates references only and does not establish runtime reflection/commitment mechanisms. A mixed throughput cannot replace missing row-specific workload forecasts.
- Local launcher owns only its recorded PID/start-time/argv, selects GPU UUID, hashes all model files, uses loopback, and archives immutable installation snapshots. Current launch job/log: `work/local_gpu_setup/launch-attempt1.log`; inspect `server.json` for PID only once launch exists. No external services, branches, worktrees, push or submission.

These entries describe a verified implementation milestone; live request and final manuscript updates will be appended with measured evidence.


Repository: `/home/meow/Documents/repos/ICAISC2027`, branch `main`. No branches/worktrees created, no reset, no push, no submission. Initial HEAD `3c505ec`; only this project was untracked. Sibling projects and unrelated changes were preserved. Required plans and README were read; no applicable AGENTS.md was found in repository/ancestors.

## Committed milestones

- `cc063e8`: original plans, ignore rules, authorized hardware correction, access gate.
- `5ad8abf`: causal CPU-reference runtime, conventional controller, real-model transports, search/statistical/job infrastructure and verification.
- `8d24d75`: caught-failure evidence retention, non-retryable correctness classification, twelve complete reference runs and independent evidence audit. **Latest verified implementation/results commit.**
- The manuscript, conceptual figure, scientific audits and this handoff are committed in the subsequent documentation milestone. Resolve the latest project commit from the root with `git log -1 --oneline -- guardrail_evolutionary_flood_swarm` rather than expecting a self-referential hash inside its own commit.

## Historical completed evidence (before the December 1 continuation)

- **74 automated tests pass** on Python 3.10.13. Tests include actor information isolation, immutable provenance, physical sensor identity, asynchronous futures, stale-plan rejection, actuator ownership, remote startup, request/token accounting, depleted-energy controls, durable credits, temporal bounds, search resume, crossed bootstrap, job idempotency, pilot accounting, and caught failure retention.
- Two spawn-isolated actor processes verify private histories and exact serialized local decisions. This is a small IPC check, not the registered 4/8-body process/fault/model suite.
- Conserved-credit abstraction: **16,104 states** across B=1..4, two hosts, no invariant violation in the abstraction. The deliberately faulty timeout-refund variant produces a counterexample. The production reference ledger is centralized/single-writer; distributed host guarantees remain assumptions.
- Temporal evidence bound: twelve tiny graphs agree with an independent exhaustive-path oracle. Larger fixed-mobility suite remains undone.
- **Twelve complete CPU-reference development episodes:** 8/16/24 bodies × healthy/mixed conditions × seeds 0/1, 180 simulated seconds and 1,800 steps each (21,600 steps total). Untuned deterministic conventional controller only. Raw evidence arithmetic independently checked. No performance hypothesis tested, no test-bank access.
- One additional full 8-body episode verifies the CLI failure-handling fix's normal success path; not an independent scientific replicate.
- LNCS draft `manuscript/draft.pdf`: **12 pages**, all pages rendered/visually inspected, embedded fonts, no undefined references/overfull boxes. Methods, native algorithms/equations, conditional propositions, actual bounded verification, one conceptual multi-panel figure, two design/status tables. **Not a submission-ready paper.** Empirical Figures 2–4 and the practical service/cost table remain absent.
- Closest-work audit identifies QED and SMBO/SMBO-Dec as important predecessors. Novelty is narrowed to counterfactual partition-recoverability coordinates for generative evidence-coordination protocols; no generic claim to invent recovery-oriented swarm QD.

## Exact local resume commands

Run repository commands from `/home/meow/Documents/repos/ICAISC2027`:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 -m unittest discover -s guardrail_evolutionary_flood_swarm/tests -q
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 guardrail_evolutionary_flood_swarm/scripts/validate_project.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 guardrail_evolutionary_flood_swarm/analysis/check_reference_evidence.py
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 guardrail_evolutionary_flood_swarm/analysis/theory_checks.py --output guardrail_evolutionary_flood_swarm/data/manifests/theory_checks.json
python3 guardrail_evolutionary_flood_swarm/analysis/plot_method.py
bash guardrail_evolutionary_flood_swarm/manuscript/build.sh
```

These entry points were executed successfully. Rebuilding the PDF can change creation metadata/hash; refresh `manuscript/build_audit.json` after a new rendered visual review. The evidence audit reads the retained raw batch and validates actual runtime source hashes against a retained commit (initial batch corresponds to `5ad8abf`).

To create/reuse a new development-only batch with the current source:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src python3 guardrail_evolutionary_flood_swarm/scripts/run_reference_checks.py
```

Source changes receive a new batch key. Correctness/programming failures are not retryable infrastructure. Unresolved attempts require inspection; an explicit `--retry-infrastructure` permits only a recorded infrastructure failure. Never delete failed evidence to rerun. This runner is not the full experimental orchestrator.

## Raw evidence and job locations

Use the local project filesystem; no remote project path is needed. Local ignored evidence is retained:

- Batch ID `856474dda47d619a`: `guardrail_evolutionary_flood_swarm/work/reference_checks/856474dda47d619a/`.
- Episode directories: `n{8,16,24}-{healthy,mixed}-seed{0,1}-attempt0`, each containing source hashes, metrics, journal, compressed events/network/trajectories/completions, and runner output.
- Post-fix episode: `guardrail_evolutionary_flood_swarm/work/cli_failure_fix_smoke/`.
- Paper build/render intermediates: `guardrail_evolutionary_flood_swarm/work/paper/`.
- Compact tracked evidence: `data/manifests/{theory_checks,reference_checks,reference_evidence_audit,validation_status,pilot_status}.json`.

All source, selected figures/PDF, compact summaries and provenance stay in this project. Raw logs are ignored, preserved, and need a verified backup where available; do not assume ignored files are backed up by Git. No background local or remote jobs remain at handoff. Initial smoke tests exposed syntax/timing/provenance bugs; these were corrected before the recorded batch. The scientific implementation audit records resolved and remaining issues.

## Historical local GPU migration (before live serving)

On December 1, 2026 the user replaced remote execution with their local **NVIDIA RTX 5000 Ada Generation 32 GB**. Host-level `nvidia-smi` verified **32,760 MiB**, driver **590.48.01**, and 11 MiB used at inspection. A **Quadro T2000 4,096 MiB** was also visible; do not use it for this study. Device indexes can change: discover the RTX 5000 UUID before setting `CUDA_VISIBLE_DEVICES` for each model/training process.

The initial sandboxed GPU query failed to communicate with the driver; the permitted host-level query succeeded. This is not evidence of a broken driver or permission to reinstall drivers/reboot. Model execution, CUDA/PyTorch compatibility, available RAM/disk and full serving throughput remain unverified. No training or inference was launched during the migration.

Run the read-only local inspector from the repository root:

```bash
bash guardrail_evolutionary_flood_swarm/scripts/inspect_local_gpu.sh
```

The previous SSH blocker is obsolete. No credentials or remote access are required. Follow [local_gpu_execution_plan.md](local_gpu_execution_plan.md): one model, two initial concurrent requests, 4,096-token total context, CPU physics first, and sequential memory-heavy GPU stages. Cloud services are outside the current execution scope.

The earlier CPU batch elapsed time remains **156.523 s**, with **149.785 s** summed episode runtime; those measurements and provenance are unchanged. Project GPU model jobs and requests remain **zero**. The 507,936-request subtotal and 650,000 envelope are unchanged workload estimates. The old 250–700 GPU-hour range is not an RTX 5000 measurement. Local rental pricing is not applicable; electricity/energy are unmeasured. Historical missing-evidence manifests remain dated records, not a completed pilot.

The manuscript source hardware paragraph has been updated. The retained `draft.pdf` and its original build/visual-review hashes describe the earlier source revision; `manuscript/build_audit.json` explicitly marks that PDF stale. Rebuild and visually inspect before using the PDF. Historical implementation and reference-run hashes remain intact.


Migration validation: all **74 existing automated tests passed**; source syntax, workload arithmetic, shell syntax and document links passed. The twelve retained reference episodes were re-audited with unchanged evidence values/hashes; the historical manifest was preserved. No model weights were downloaded and no GPU experiment was started.

## Remaining work, in gate order

1. Inspect the local RTX 5000, host resources and workloads; select its UUID and pin the actual environment/model/tokenizer revisions. Preserve unrelated jobs and desktop GPU headroom.
2. Complete the prototype contract: executable genome scheduling/retrieval/message rules, faithful dynamics/navigation, full energy/resource-request accounting, reflection/commitment behavior, durable streaming of raw evidence through abrupt process loss. Current CLI preserves caught failures; generic JobStore and episode runner are not fully integrated.
3. Execute a real generative episode and the 1,000-request mixed serving pilot with concurrent physics plus 8/16/24-body episodes/burst conditions. Actual live transport exists but is untested; no calibrated replay latency mode is claimed. Benchmark actual RTX hardware and record row-specific costs before any concurrency revision.
4. Integrate full-state recovery probes and LLM mutations with archive search; tune conventional/fixed-LLM and implement/train MAPPO on disjoint development data. Implement VMAS/Gazebo/process adapters, independent event-based USGS manifest, fidelity checks and theory larger-layout suite.
5. Assess feasibility/power on pilot data only. Freeze protocol, all source/environment/data hashes, comparator selection, bin edges, lambda, exact matrix, costs, analysis and figure selection before confirmatory performance access. Generic freeze gates already reject the draft.
6. Run the complete registered matrix with immutable attempts, cost reconciliation and retained failures. Analyze actual results and produce empirical Figures 2–4 plus the practical table. Revise claims to supported/failed hypotheses, then finalize and re-inspect the manuscript.

See `docs/implementation_audit.md` for exact distinctions between intended methods and implemented behavior. The external replay, MAPPO, generative search/probes, physical fidelity, calibrated cost/latency, and all H1/H2/H3/G1/G2 conclusions remain **unevaluated**. Zero violations in the development fixtures is not the registered G2 result.

## Conference

Official https://icaisc.eu/ rechecked November 30, 2026: **December 22, 2026** paper deadline; full papers preferably approximately twelve pages; Springer LNAI formatting; double-blind review; anonymized PDF together with non-anonymized sources. This is the Artificial Intelligence and Soft Computing conference in Zakopane, not the similarly named smart-cities conference. No submission performed. Author details and final package remain later work.

## Decoder and compound-plan correction before the mixed pilot

The second same-world development attempt, `work/local_pilot/episode-n8-healthy-seed100-attempt1`, completed 42 actual requests and 1,800 physics steps, with 35,109 prompt / 3,395 output tokens. Six plans executed six samples and two requests; all completed move targets were current positions, so actual displacement remained zero. Twenty-seven responses were late and one was truncated; no task completed. The independent joined audit is `data/manifests/local_episode_preliminary_audit.json`. Both attempts total 138 requests, 405.828 measured allocation seconds and 37,751.420 J of selected-board counter energy; these are development failures, not independent method replicates.

A CPU-only diagnosis using retained response text and checksum-reconstructed HTTP schema order found about 4.1 seconds of token-mask work per 75-token output from generic-string length constraints. Omitting those decoder-only bounds reduced the measured CPU work to about 0.0034 seconds. Exact compiler/admission bounds remain enforced; numeric coordinates, argument counts, tool permissions and output caps are unchanged. Unsupported generation-only `uniqueItems` was also omitted for mutation compatibility, while duplicate genome rules still fail compilation. See `data/manifests/decoder_mask_diagnostic.json` and `analysis/decoder_mask_diagnostic.py`. This isolated diagnostic is not itself a measured end-to-end speedup. New requests retain exact serialized HTTP bodies as well as their hashes.

The common executor now supports a plan-local `$sample` return-value reference. Only a trusted sample acquired earlier by the same actor in the same admitted plan can resolve it. Binding clears at all plan boundaries; inherited observations retain their original physical identity and do not inherit bindings. The model still selects whether, where and when to sample/transmit; no scripted controller is substituted. This permits a generated sample→transmit sequence without inventing an ID or waiting for a second model request. Seven causal tests cover reference ownership and lifetime. Full current project-environment suite: 161 passing tests. Revised prompt stress maximum is 3,737 tokens; 4,096 total context and BF16/two-request settings remain unchanged.

## Compact JSON serving milestone (before mixed workload)

Third 8-body development attempt `episode-n8-healthy-seed100-attempt2` completed 91 actual HTTP requests / 1,800 physics steps, 89,992 prompt / 11,542 output tokens. Twenty admitted plans executed primitives, but all bodies still had zero displacement and zero task completions. There were 53 late plans and 13 truncated model outputs: 10 triggered in-simulation rejection events and 3 arrived during terminal drain. The three retained attempts sum to 229 requests, 602.008645563 measured GPU allocation seconds and 74,777.410 J of selected-board counter energy. See the independently hash-checked `local_episode_preliminary_audit.json`; these are revisions of the same development world, not independent replicates.

Repeated optional JSON whitespace consumed output caps in the third attempt. Installed vLLM 0.11 V1 reads this option only from engine configuration, so the launcher now sets `--structured-outputs-config '{"backend":"xgrammar","disable_any_whitespace":true}'`; the live process and immutable installation attestation must agree. No ineffective request flag is used. Meaningful whitespace inside JSON strings remains permitted (verified against installed xgrammar). BF16, two requests, 4,096 context and 0.70 memory utilization are unchanged; runtime admission, expiry bounds and task freshness rules are unchanged. The old owned server was identity-stopped and a fresh model-rehashed launch is retained at `work/local_gpu_setup/launch-attempt4.log`. The full project-environment suite passes **163 tests** before mixed-pilot execution. The refreshed larger-layout manifest still records all 96 oracle comparisons matching.

## Representative fleet runs and one predeclared prompt diagnostic

The compact-JSON serving revision completed 8/16/24-body live episodes, each with 1,800 physics steps and zero valid tasks. Paths are `episode-n8-healthy-seed100-attempt3`, `episode-n16-mixed-seed101-attempt0`, and `episode-n24-mixed-seed102-attempt0` under `work/local_pilot`. Actual HTTP counts were 96, 126 and 140; late-plan counts were 74, 93 and 101. Measured GPU allocation intervals were 180.278444851, 204.430070036 and 213.882130973 s, including terminal drain; board counter energies were 34,266.175, 40,248.791 and 42,281.693 J. These are individual development worlds, not scaling-effect estimates.

The next and final policy revision in this continuation is predeclared in `configs/prompt_timing_task_context_development.json`: exactly one further eight-body diagnostic, measuring late plans and request primitives referring to task IDs absent from private context. The reference is 74/96 late plans and 56/94 generated request primitives with unknown task IDs. Two prompt replacements ask for waiting when no task is known, task-local references, moving before sampling where needed, and +30..+90-second expiry guidance with about 17 seconds allowed for measured eight-body queue/inference. The model still chooses all primitives/arguments. The schema's +10..+90 numeric metadata is unchanged and is **advisory**: an observed decoder output escaped its numeric minimum. The executor independently checks finite expiry and actual-time validity, not that request-relative interval. Task deadlines/freshness are unchanged. Preflight: 3,782 dense-context prompt tokens, 3,974 with output cap, leaving 122 prompt tokens. No additional policy tuning follows this diagnostic, regardless of outcome.

A separate unused-by-episode `ModelMutation` bug was fixed: durable terminal records now include final usage/allocation or failure details before their immutable append. Assertions/programming errors no longer become routine transport failures. A dispatch WAL and end-to-end search adapter remain unfinished. Eleven mutation tests and the full **170-test** project-environment suite pass. A three-world conventional feasibility check with the same pilot genome is running separately; it is untuned development evidence, not a fair method comparison. Full-source recovery/probe requirements are documented in `docs/gprme_integration_handoff.md`.
