# Research execution progress

## Current state

**Research incomplete. Local GPU hardware verified; model environment/pilot pending. Protocol remains DRAFT.** Updated December 1, 2026 (America/New_York).

Implementation exists, development episodes ran, and an incomplete manuscript compiles. No live Qwen request, actual GPU pilot, protocol freeze, confirmatory comparison, MAPPO training, or VMAS/Gazebo validation has run. Do not treat this handoff as a completed GPR-ME study.

Repository: `/home/meow/Documents/repos/ICAISC2027`, branch `main`. No branches/worktrees created, no reset, no push, no submission. Initial HEAD `3c505ec`; only this project was untracked. Sibling projects and unrelated changes were preserved. Required plans and README were read; no applicable AGENTS.md was found in repository/ancestors.

## Committed milestones

- `cc063e8`: original plans, ignore rules, authorized hardware correction, access gate.
- `5ad8abf`: causal CPU-reference runtime, conventional controller, real-model transports, search/statistical/job infrastructure and verification.
- `8d24d75`: caught-failure evidence retention, non-retryable correctness classification, twelve complete reference runs and independent evidence audit. **Latest verified implementation/results commit.**
- The manuscript, conceptual figure, scientific audits and this handoff are committed in the subsequent documentation milestone. Resolve the latest project commit from the root with `git log -1 --oneline -- guardrail_evolutionary_flood_swarm` rather than expecting a self-referential hash inside its own commit.

## Completed evidence (limited scope)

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

## Local GPU migration and usage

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
