# Scientific implementation audit

## Current implementation continuation — December 1, 2026

This paragraph supersedes the old missing-implementation lists below, without changing their historical evidence. Full causal snapshots, completion journals, 4+4 panel evaluation, durable mutation/request accounting and sealed search orchestration are implemented. A real target-emitter pilot passed the unchanged mutation diversity gates; all19eligible observations/13distinct genomes are now in a running descriptor pilot. Actual Search and final policy performance are still absent. Timing equivalence was not demonstrated, so current model experiments use measured wall time.

Native-v4 physical host removal and the three-engine scripted lifecycle checks are independently audited. Selected-native v2 capability routing and full deployment-policy identity are implemented; full selected-method fidelity, native snapshots and Gazebo force certification remain open. The final selection coordinator now requires complete six-method ordinary matrices, exact task-weight ties, separate eight-probe diagnostics, source-bound environmental realizations and explicit cohort/random-stream registries. The12×2environment records are constructed without policy execution; final inputs and resource allocation are still missing.

Five matched TRAIN-panel draws are sealed and independently reproduced, conditional on fixed development banks. Explicit matched-factor statistics and exact comparator ranking are implemented, but separate synthetic calibration exposes finite-five-policy interval undercoverage. Empirical variance/power, a qualified confirmatory estimator and all selected-method outcomes remain unresolved. Native fixture passes, synthetic interval checks and source audits are development evidence, never confirmatory results. See the newest `progress.md`, `data/manifests/search_panel_assignment_v2_independent_audit.json`, `data/manifests/bootstrap_matched_calibration_v1.json` and `data/manifests/validation_realizations_v1/independent_audit.json` for exact scope/source bindings.


## December 1, 2026 continuation delta

The November 30 review below is retained as a historical audit, with its original source digests. Several of its blockers have since been addressed in development:

- Genome version 2 compiles allowlisted triggers, private-memory selection rules and radio priorities into executable behavior (`runtime_policy.py`, `engine.py`, `network.py`). Legacy version 1 requires explicit migration. Evolutionary selection and reflection/commitment behavior remain unfinished.
- A real, pinned Qwen3-8B BF16 model now serves locally through vLLM 0.11.0 / PyTorch 2.8.0+cu128 on the RTX 5000 UUID alone. Files were checked against upstream checksums and rehashed before each launch. Exact source patches, launch arguments, process identity, model root and environment lock are attested. The provenance checks are local process/file evidence, not hardware-backed attestation.
- Seven completed actual-model development episodes at 8/16/24 bodies and the 1,000-request mixed serving workload now exist. Generated primitives execute and later runs show small sampled displacement, but all seven episodes completed zero tasks. Repeated eight-body rows are successive revisions, not independent replicates. The mixed workload had 38 reflection-validator failures including one truncation. Consult current progress and aggregate manifests for exact counts, costs and scope.
- Raw private contexts, dispatch intents, responses, events, trajectories and communication records stream to fsynced files. Complete records survive interrupted tails; original failures remain retained. Assertions/programming errors are separated from transport failures. This does not implement automatic episode recovery or a distributed durable credit service.
- Common routing follows obstacle-aware visibility paths with swept body clearance, integrated acceleration/braking and coasting. Stop-turn-go corners and emergency collision projections are explicit approximations; multi-body deadlocks and independent physical fidelity remain open.
- RTX device memory, allocation wall intervals, power and NVML energy-counter deltas are measured during live stages, including terminal request draining. Allocation time is not GPU kernel-active time. Device-board energy excludes host electricity; simulated robot/token coefficients remain uncalibrated.
- The temporal reachability oracle now agrees on 24 development contact graphs, 207,061 directed contacts and 96 source/task comparisons. This closes a larger-layout implementation check, not the registered controller-completion versus bound comparison.

Still required before protocol freeze: real full-state recovery forks and end-to-end GPR-ME search; disjoint baseline tuning and MAPPO; runtime reflection/resource accounting; inference-failure bursts; row-specific cost profiles; independent VMAS/Gazebo/process validation; acquired event-based USGS replay and split manifests; feasibility/power and the exact frozen matrix. No H1/H2/H3/G1/G2 conclusion has been evaluated. See `data/manifests/local_pilot_analysis.json`, `final_prompt_diagnostic_audit.json`, and `classical_feasibility_audit.json` for current independent evidence; `progress.md` records exact failures and resume commands.

## Historical November 30 review

Reviewed November 30, 2026 (America/New_York). Scope: the current standard-library CPU reference, live-serving client source, proposed manuscript, dependency metadata, and development runner. This was a read-only runtime review; fixes were performed by the runtime owner. The source digests below identify the reviewed state. Passing fixtures do not establish a completed generative study.

## What the reference currently supports

- `Engine.actor_context` constructs a JSON value snapshot containing own-host state, static map, current idealized neighbors, locally stored task/observation records, and received assertions. It does not pass `World`, evaluator completion, future fault configuration, or another agent's private dictionary to the serving backend. The backend copies this projection again before submitting independent model calls.
- Task announcements enter through the modeled network after release. Every issued task remains in the denominator. Evidence received at a gateway retains immutable physical sensor identity and is checked against the trusted acquisition registry. The scorer checks task release, deadline, location, modality, observation age, accuracy against hidden synthetic truth, and distinct sensor counts. Copied observations do not create extra sources.
- The event loop advances physics/network while futures remain pending. A corrected completion timestamp prevents wall-clock catch-up from executing a response in earlier simulation time. Expired plans are rejected; replacing an agent's plan clears its previous actuator command. Events and queued payloads are copied so later mutable-state changes cannot rewrite recorded history.
- At most one model request is pending per agent. Live-generative execution checks both the per-host 12-request cap and shared team cap; fixture/classical decisions are intentionally not presented as model requests. Response token counts, including rejected over-cap responses and responses arriving after the horizon or host failure, are metered. No submitted pending request is silently canceled at episode end.
- Descendants receive explicit inherited evidence records and independent dictionaries, use the same physical sensor identity/sampling period, and consume exclusive credits and host capacity. Remote startup incurs modeled transport and startup delay. The credit service is a trusted single-writer reference with an optional durable journal, not a validated partition-tolerant distributed authority.
- New actions and inference requests are denied on depleted hosts. Inference token charging is explicit and configurable; it is labeled as uncalibrated normalized energy.

These are source-inspection conclusions with limited regression support, not a proof that all causal or resource bugs are absent. Neighbor discovery is an idealized instantaneous local service; received packets are distributed to every live agent on the receiving host. Those conventions must remain explicit and common to all baselines.

## Issues found and resolved during review

The runtime owner fixed mutable event/packet payload aliasing, stale motion after plan replacement, remote startup timing, over-cap response under-accounting, terminal request accounting, wall-clock completion admission during CPU backlog, and depleted-host action admission. The second reviewer independently ran:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src \
python3 -m unittest discover -s guardrail_evolutionary_flood_swarm/tests \
  -p 'test_runtime_review.py' -v
```

All **21 runtime-review tests passed** in the audited state. This includes withholding a completed future until its measured completion time, retaining usage while rejecting over-cap output, and preventing independent-source inflation through software children. It does not test a real Qwen/vLLM request or establish measured Pod performance.

## Scientific blockers before protocol freeze

1. **The intended genome is only partly executable.** Roles are enforced, and the complete genome is supplied to the model. However, trigger scheduling, the top-24 observation/task selection, and transport service are currently hard-coded. Genome `triggers`, `memory`, and `message_priorities` are prompt instructions, not compiled scheduling or retrieval programs. Either implement the intended executable rules and interventions or prospectively narrow the evolved-object definition. Do not claim evolved trigger/memory mechanisms from changing text alone.
2. **End-to-end GPR-ME has not run.** Generic search bookkeeping validates panels, descriptors, probes, ties, and checkpoints, but no real model mutation client and full engine snapshot/probe adapter have been demonstrated. Pending futures, network queues, credit state, exogenous randomness, and probe-only task denominators must survive actual forks before a recovery-descriptor claim is testable. Fixed LLM has a real transport implementation but no executed model episode; MAPPO training and the strong tuned conventional baseline remain unfinished.
3. **Timing calibration and serving compatibility are absent.** The completion-timestamp fix addresses a concrete causality error; it does not measure the model/simulator mixture, queue tails, schema acceptance, burst behavior, VRAM, or request counts. The live client does not verify that the server actually hosts the supplied model revision; the development manifest correctly records `model_revision_verified=false`. Pin and verify server/model/tokenizer/container provenance before the mixed pilot.
4. **Failure classification and durable evidence need integration.** At the reviewed state, CLI raw events, network traces, completions, and requests are buffered until a successful `run()` return. The broad exception path labels every exception `infrastructure_failed`. An invariant assertion is a correctness failure, not a routine infrastructure retry; it must preserve evidence and trigger versioned correction/rerun rules. `structural_violations` is initialized to zero while failed assertions abort execution, so its completed-run value alone cannot establish G2. The generic JobStore's careful attempt ledger does not yet make the episode CLI crash-resumable or durably preserve every raw attempt.
5. **Reference dynamics are not the numerical fidelity contract.** The current CPU body model has obstacle avoidance by rejecting a step, no common route planner, and a no-target branch that reduces stored speed without integrating continued displacement. Thus its advertised acceleration bound is not a complete physical braking model. VMAS, Gazebo, and separate-process adapters are unimplemented/unvalidated. Stuck conventional motion is not evidence that generative coordination outperforms a strong baseline.
6. **Energy is a modeled diagnostic.** The new token coefficient is an arbitrary normalized parameter, not a GPU/robot measurement. Startup and memory transfer energy, budget reservation while inference is pending, coefficient sweeps, and complete stage-specific energy records remain undeveloped. Do not infer joules or deployment battery lifetime from the current values.
7. **The task/environment and external suite remain preliminary.** The field is a smooth synthetic function with limited task locations and fault types. There is no acquired/hashed basin-event replay corpus, hydrographic calibration, realistic gauge validation, or full fault-composition bank. Development fixture values must not select confirmatory claims or stand in for USGS evidence.
8. **The experiment/analysis interface is incomplete.** Episode metrics and the practical table aggregator use different record fields, and the latter requires every valid-report latency. The current CLI metrics provide a p95 summary, so a documented extraction of raw events is needed before analysis; do not manufacture missing per-report records. The frozen run matrix, figure provenance joins, power assessment, comparator selection, and full cost allocation are still required. Protocol-gate hashes are operator attestations, not automatic proof that each underlying evidence file exists or satisfies its scientific gate.

### Follow-up to failure-classification finding

The root added caught-failure preservation after this read-only review. The CLI now drains submitted requests, saves available event/network/completion/raw-model records on caught failures, labels invariant assertions `correctness_failed`, increments their observed violation count, and marks them ineligible for automatic infrastructure retry. Programming failures are `execution_failed`; the reference runner refuses both categories. Two injected-failure regression tests pass, followed by a successful full episode and the 74-test integrated suite. Abrupt OS/process loss still requires streaming evidence integration; this does not close the entire durability gate. The digests below deliberately retain the originally audited state.

## Dependency audit

The inspected executable environment has Python **3.10.13** and setuptools **65.5.0**. `torch`, `vmas`, `transformers`, `vllm`, `matplotlib`, and `pytest` are absent. Core checks use standard-library `unittest` through an explicit `PYTHONPATH`; they do not demonstrate an installed package or GPU environment.

The initial `pyproject.toml` required Python >=3.11 and setuptools >=68 despite these local tests. The owner adjusted the core declarations to Python >=3.10 and setuptools >=65.5 during review. GPU extras remain broad candidate constraints (`torch>=2.6`, `vmas>=1.5`, `transformers>=4.51`, `vllm>=0.8.5`), not a lockfile or tested compatibility matrix. `configs/serving_draft.json` correctly retains null revisions/digest and `compatibility_verified=false`. Preserve that status until actual installation and measurements. The plotting extra is unused by the current SVG/Inkscape method figure.

## Manuscript claim audit

The draft correctly marks itself incomplete, leaves service/cost measurements unavailable, identifies the CPU implementation as neither VMAS nor Gazebo, and bounds the theoretical state exploration as centralized and finite. It does not claim actual generative service gains or field validation.

Several method paragraphs describe the **intended protocol**, not all implemented behavior: genome-driven trigger/memory selection, explicit proposal resource requests (the current plan schema has no separate resource-request field), reflection/commitment mechanisms, and complete startup/transfer energy charging. Before submission, reconcile every such sentence to the frozen implementation or label the component as absent. “All methods use the same interface” is a prospective comparison rule until MAPPO and the remaining baselines exist. “All costs” must wait for error-attempt and remote billing reconciliation. The theory section's measured counts come from a hash-checked manifest, but the invariant proposition remains conditional on trusted durable ownership and fencing assumptions not validated by a physical distributed deployment.

No additional literature search was performed for this implementation audit; the previously verified primary-source audit remains in `docs/related_work_audit.md`.

## Audited source digests

```json
{
  "pyproject.toml": "d950e413e73b67a0220f250d6d0f631d2288dc4c7d7f8180ffb49db10f03a639",
  "src/gprme/engine.py": "e8b873b2ab040c3b7deec2d3d5e9af218ba0c61671e440edb96d80f6055e9957",
  "src/gprme/world.py": "650f6823a372426e3d86526d643978cf985fca159b868fc84084a271a69af631",
  "src/gprme/network.py": "a070e8d32a5cce337cd29e3f2fe89ea965ce506b18de40514832e3f28bf7e5e2",
  "src/gprme/schema.py": "ef02aa6f76d3bba91a708d3a4743f77a33ddb10ab7b8ba11c8c30e1072565339",
  "src/gprme/serving.py": "60c8ddee0c6774910914b63e2a79a6aedc73d40a1e9cb2381cb0a8d0b83f4b41",
  "src/gprme/cli.py": "c0ea38e0bedfe9ad7d3c1b277d9e8bdb72003a94dde73e0d541b56caf2fe0440",
  "src/gprme/search.py": "fdd7731a75a31f07fa2f9a7f5d5243cd30d12d8911ab42d6ad2d94f6ae1e0893",
  "src/gprme/statistics.py": "c34c13ced77d00c79aeca8d99b031652d68d0099f9a2f5050e8788dc566d8628",
  "src/gprme/protocol.py": "43d3a96d74f20087c627085a7d04bf866f8a8ddfff6e1c64f2008cb3f08b70d3",
  "tests/test_runtime_review.py": "65b8092acd006c4baeed102463ba88926dd3bb50ddc9ac9566e2b112b327b8a6",
  "manuscript/main.tex": "9205c890971a52b114b2500a9490b626215aca0bff264dd6ecab4727cae3af4d"
}
```
