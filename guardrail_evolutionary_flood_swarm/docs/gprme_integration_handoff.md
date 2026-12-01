# GPR-ME integration handoff

Read-only source audit, 2026-12-01, commit `c8db11b85fd468b12cb7a5015b37a76683b872b4`. Written during the local mixed serving pilot; no runtime edits or experiment launches accompany this audit. This document is an implementation handoff, not evidence of an executed evolutionary search or recovery probe.

## Current executable boundary

| Component | Implemented behavior | Missing integration |
| --- | --- | --- |
| `search.Search.run` / `retry_pending` | Calls injected mutation/compiler/evaluator; retains archive, proposal costs and pending failed evaluation; supports FULL, ORDINARY_QD and SCALAR_EVOLUTION. | No supplied evaluator runs the four ordinary episodes and four simulator forks. Retry authorization and costs of failed callback attempts remain external. |
| `search.Evaluation.descriptors` | Checks the fixed four-world panel, partition/60 s and mixed/120 s selectors, two cuts each, positive probe weight, 30 s horizon and matching paired hash strings; computes type-7 0.1 recovery quantile. | Does not read snapshot artifacts or prove equal state, cut validity, task denominator, causal continuations or measured cost. A 64-character hash alone is bookkeeping. |
| `search.Search.state_dict` / `from_state` | Serializes search RNG, history, archive, population and pending genome. | Does not serialize an `Engine`, backend request, or environment. |
| `engine.Engine.step` / `run` | Executes private-context causal episodes with wall-clock completion admission and terminal request drain. | No snapshot/restore/fork API. `run` resets `wall_start` and ends by closing/draining the backend, so calling it on a partial episode is not a valid continuation adapter. |
| `ledger.Ledger.snapshot` / `recover` | Copies credit-domain data; recovers one hash-chained, exclusively locked journal. | Not an engine snapshot or a branch operation. Capacity, journal ancestry and separate child journals need explicit preservation; parent journal ownership must never be copied. |
| `mutation.ModelMutation.__call__` | Makes actual bounded local model proposals, invokes a required cost allocator, and returns the callback shape expected by `Search.run`. | No durable full-search orchestrator joins mutation, ordinary episodes, forks, telemetry and `jobs.JobStore` attempts. |
| `jobs.JobStore.begin` / `finish` / `infrastructure_failure` | Immutable job identity, attempt locking, completed-result checksums and explicit infrastructure retry. | Not wired to the Engine/search lifecycle; it cannot restore simulator state or validate snapshot evidence. |

The current 1,000-request runtime/reflection/mutation workload exercises serving. It neither supplies this missing evaluator nor estimates a recovery descriptor. The CPU reference is also not the planned VMAS/Gazebo implementation.

## Required state and unresolved semantics

The method requires preserving memories, in-flight packets, generation requests, credits and physical state, then adding a fixed nonempty probe workload and counting **only probe tasks** for recovery (methodological plan, paragraph beginning “For c_f”). Ordinary work must remain and continue consuming resources. The current `Engine.metrics` counts all `world.tasks`; assigning its `completion` to `ProbeScore.completion` would be wrong.

An explicit versioned codec needs at least:

- World/task definitions, exogenous seed and fault schedule; all `Body` fields including route/navigation target, residual speed and the dynamic `_last_bytes` radio-energy counter. Preserve body identity shared by `world.bodies` and `Engine.hosts`.
- Every `Agent` private store, plan, `$sample` binding/generation, role clock, trigger history, request identifiers and admission clock. A snapshot must not deliver another actor's memory or expose future faults via `actor_context`.
- Observation registry, gateway evidence, completed tasks, announcement/release state, spawn/local-start schedules, actuator ownership, resource counters and ceilings, simulation tick, accumulated ordinary integrals and log offsets.
- `Network.queues`, token buckets, in-flight heap with tie sequence, fragment reassembly, delivered IDs, message counters and per-sender byte counts. Serializing only delivered messages loses causality.
- Ledger data, supply/capacity, and authoritative journal ancestry, restored into a new independent branch journal without reserving initial agents again. Do not copy locks, open files, thread pools or futures.

Two design decisions precede an honest generative fork:

1. **Pending inference:** `Agent.pending` is a live `Future`; `VLLMBackend` owns a thread pool and real completion timestamps. Specify how both branches inherit an already-issued request's context, response, availability time and cost. Draining at the snapshot changes the state; resubmitting introduces extra stochastic work; sharing a mutable future/backend permits one branch to close another's service. A completion journal with immutable results and explicit branch-relative availability is needed. Timing mode and attribution of shared pre-fork requests must be registered, not inferred from convenient test fixtures. Calibrated simulated inference is not yet implemented (`Engine.__init__` rejects live non-wall-clock generation).
2. **Probe interventions:** freeze actual probe tasks, cut generators and exact snapshot tick phase independently of candidate performance. `World.partition` currently encodes one time interval and one vertical x-cut. `Network.tick` applies link checks at transmission; an already in-flight packet is not rechecked against a new partition. Preserve that behavior or prospectively specify a different cut rule, with tests. “fault” is a panel role in `Search`, whereas `development_world` uses `sensor`/`host` regimes; a manifest must make the mapping explicit.

## Smallest defensible implementation sequence

1. Add a versioned domain-state codec plus restore constructor and explicit `advance_until` boundary. First prove round-trip identity and deterministic continuation with non-generative fixtures, including queued packets and uncertain credits. This is useful and bounded work, but closes only the simulator-codec gate.
2. Add an immutable inference-request/completion journal and the registered fork/timing/cost rule. Exercise requests queued, running, completed-but-uncollected, late and failed at the snapshot. Real backend provenance and terminal drain must survive all branches. This is not a small serialization adapter.
3. Add a probe specification/scorer: immutable task IDs/weights and cut artifacts, separate probe completion numerator/denominator, parent snapshot hash, 30 s continuation, inherited resource budgets, and branch-local evidence. Keep old tasks active. At 60/120 s, create both children from the same pre-intervention bytes.
4. Implement `evaluate(genome, panel)` for `Search.run`: run four registered ordinary worlds, capture the two selected states without pausing physics for inference, execute four branches, and construct `EpisodeScore` from raw `charged_integral`, `role_changes`, `live_seconds`, credit supply and ordinary horizon. Construct `ProbeScore` from the probe scorer. Join each scalar to immutable evidence and an attempt-aware cost ledger; telemetry allocation must not double-count inherited requests or omit failed attempts.
5. Run an explicitly labeled development integration with a real mutation and the full four-episode/four-fork callback. Retain malformed proposals and poor outcomes. Only after this evidence, calibrated timing, valid task/cut banks and pilot descriptor edges exist can search be treated as implemented end to end. FULL and ORDINARY_QD must both pay for probes in the equal-candidate comparison; scalar tuning also needs counted development cost.

## Invariant tests that can actually establish integration

| Test | Required observation |
| --- | --- |
| Snapshot plus no intervention | Restored continuation matches uninterrupted run: decisions, physical state, trusted observation IDs, messages, credits and resource integrals. Include nonempty private stores, a partly executed plan, a bound `$sample`, fragmented packets, a pending spawn and quarantined credit. |
| Independent paired children | Mutating one branch's private store/packet/ledger cannot affect parent or sibling; both parent hashes are identical and corruption of bytes/source/genome is rejected. |
| Pending request boundary | An already-submitted result is visible only at its registered availability; no new model request or context reconstruction for that inherited result, and no duplicate token/energy/budget debit. A finished-but-uncollected result is distinguished from an absent request. |
| Cut causality | A queued crossing packet and a pre-cut in-flight packet follow the registered rules; same-cut replay uses the same exogenous randomness. No topology or task oracle enters actor context. |
| Probe denominator | Unannounced, unreachable, expired and budget-exhausted probe tasks stay in the fixed denominator; an ordinary task completion cannot raise recovery. Empty/duplicate/invalid probe specifications fail before policy execution. |
| Budget inheritance | At a fork, exhausted team/host requests stay exhausted; credits, startup timers, role hold, token totals and physical sensor identities do not reset. Probe work cannot create a new sensor through replication. |
| Cost and crash boundary | Shared pre-fork requests are charged according to one explicit rule; every post-fork attempt and terminal drain is counted. Retry only registered infrastructure failures; assertions/programming errors stop evaluation and preserve evidence. `Search.retry_pending` must not repeat mutation or erase earlier costs. |
| End-to-end evidence join | One real proposal reaches four ordinary runs plus four real branches, with distinct immutable branch outputs and verified source/task/cut/snapshot hashes; archive values recompute from those outputs. Fabricated `EpisodeScore`/`ProbeScore` records do not satisfy this test. |

## Adjacent concrete accounting issue

The audit found that `ModelMutation.__call__` appended its response record before parsed usage and cost allocation, so `evidence.DurableRecords.append` froze an incomplete snapshot; its transport catch-all also mislabeled arbitrary exceptions as infrastructure failures. After the base timed episodes completed, a narrow correction moved terminal append into `finally`, after available usage/accounting or error details, and preserved assertion/programming/infrastructure classification while propagating exceptions. Seven real durable-file regression tests plus four existing mutation tests passed. This resolves terminal-settlement ordering and classification; it does **not** supply a durable dispatch WAL, recover unknown in-flight model work, authorize retries, or provide full-search cost allocation. Those integration gates remain open. The mutation hash below records this post-audit correction; other rows retain the originally audited state.

Audited source SHA-256 values (commit above is the primary source reference):

| File under `src/gprme/` | SHA-256 |
| --- | --- |
| engine.py | `12cc7fa2ded1ac54c04ea88bddede5daf47abe6cd7666b4db56eaedcf108b5e0` |
| search.py | `fdd7731a75a31f07fa2f9a7f5d5243cd30d12d8911ab42d6ad2d94f6ae1e0893` |
| mutation.py | `45ff252627bbef2d1597df53122b0fb177d65e298018e1c83ae401b8dae6547f` |
| jobs.py | `749385dafa70a6f95705d0f641e8253f2b899f4e96c15ac26d026030dc18fd2e` |
| ledger.py | `7d1dac4ec59c539b0c7af749256ce648e1a11b90b099a86c1aeb9d0709cf6767` |
| network.py | `b9664574ae711beb5e85bc7559f7eb7a97243ca2ab122408f6ab70e1e96a702d` |
| world.py | `155131e9a3a1336a22d440610b06b66d66e8713e2e57d2ccc0cc49c7ea26ad04` |
| serving.py | `5fd1abbd04a2cc92ef8644ff4440ccc79a82f6e93036a676beb4087f77e7a6ab` |
| evidence.py | `1d150612b5afe410fcd46234a430169ad501ded33a5fe625b9a07242e8ce5cad` |
