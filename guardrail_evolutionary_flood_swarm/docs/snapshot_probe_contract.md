# Engine snapshot and recovery-probe contract (version 1)

This implements the CPU-reference engine adapter needed by the four-ordinary / four-fork evaluator. It does not by itself execute a search, establish a recovery descriptor, or validate the planned higher-fidelity models. Existing development evidence is retained unchanged.

## Adapter usage

```python
journal = CompletionJournal(output / 'inference.jsonl')
owned = JournaledBackend(make_backend(), journal, 'ordinary-partition')
engine = Engine(world, owned, wall_clock=True, genome=genome,
                context_token_counter=counter)
engine.advance_until(60.)
snapshot = engine.snapshot()
snapshot.write(output / 'snapshot-60.json')
engine.run()                  # continues to ordinary horizon, then drains
engine.close()                # closes only this backend and ledger

# Repeat for two prospectively frozen cuts, from exactly the same snapshot.
branch = fork_probe(snapshot,
    JournaledBackend(make_backend(), journal, 'partition-cut0'),
    ProbeSpec('partition-cut0', 60., frozen_probe_tasks, cut_x=18.),
    journal=output / 'cut0-ledger.jsonl', expected_genome=genome,
    context_token_counter=counter,
    record_paths={name: output / ('cut0-'+name+'.jsonl') for name in
                  ('events', 'requests_log', 'trajectory', 'network_events')})
branch.run()
score = probe_score(branch)    # only declared probe IDs enter this denominator
branch.close()
journal.close()               # only after all owning backends and forks finish
```

The evaluator supplies the four ordinary worlds, selectors at 60/120 seconds, two cuts per selected state, frozen task bank, branch identifiers, provenance and cost allocation. `ProbeSpec` requires a nonempty immutable tuple of uniquely identified `Task` values, positive finite weights, and releases/deadlines within its exact 30-second window. It checks structural validity; it cannot prove that the evaluator selected the bank prospectively.

## State, timing and isolation

`Engine.advance_until(target)` reaches a completed physics-tick boundary without closing or draining. Targets must align exactly with `world.dt`. Successive ordinary advances retain their original wall origin. A restored branch establishes a new wall origin at its inherited simulation time, so a 60-to-90-second branch allocates 30 seconds rather than repeating the first 60 seconds. `run()` continues from the current boundary and drains only at its configured horizon.

The canonical JSON snapshot contains all Engine domain fields, every Agent field except its external future, all World/Body fields (including navigation state and the dynamic radio-energy counter), task/evidence values, Network queues/buckets/in-flight heap/reassembly/delivered IDs/counters, and ledger capacity/data/journal ancestry. Host references are rebuilt to the identical restored Body objects. Neither backend pools nor locks/files are copied. Source and genome hashes are checked; unknown types fail closed. Plugins register trusted class types explicitly with `register_snapshot_type` before capture and restore. Raw class state is preserved; plugin implementations and their module hashes must remain available.

A branch ledger begins with one `branch_restore` record containing the actual charged state and parent ancestry. It does not reserve initial agents again. Parent journals are never opened or closed by the child. `DurableRecords` values export under their lock as ordinary immutable record lists. Restored optional stream paths are exclusive new files containing the inherited prefix and new suffix; `_snapshot_log_offsets` identifies that prefix. Closing a restored branch closes only its newly created evidence sinks.

All actor memory, pending triggers, debounce clocks, role hold/startup clocks, request/token ceilings and counters, battery state, physical sensor periods and identities remain inherited. Ordinary tasks continue consuming the same resources. Probe records are not injected into agent memory: they must arrive through the ordinary announcement/transport path.

## Pending inference and actual cost

Use `JournaledBackend` **before the first live dispatch**. Its dispatch record is durable before backend submission. A completion callback serializes and seals either the exact response or an explicitly classified error, including the original simulation availability time. The immutable core snapshot holds the dispatch ticket and hash; separately retained completion records may be sealed later. Restoring an inherited request verifies its dispatch hash and never reconstructs its context or issues another HTTP request.

Forks read independent `JournalFuture` views; each result read returns a new value. Original completion monotonic timestamps are not incorrectly compared against the new branch's wall origin: the engine gates on the sealed simulation availability. Queued, running, finished-but-uncollected and failed requests remain distinct from absent requests. A recovered dispatch without a seal and without its original running callback raises `UnresolvedInference` immediately. It is unknown work, not permission to retry. A failed journal write poisons admission until inspection/recovery; malformed or truncated chain records fail closed.

The physical model request and board cost belong once to the branch that originally issued it. Each counterfactual child still debits that pending result once to its inherited simulated token/energy state, because that cost has not yet occurred in that state. `JournaledBackend.fork_evidence()` distinguishes owned and inherited ticket hashes and completion seals. Branch `metrics.model_requests` reports physical calls owned by the fresh backend, while `decision_requests` and simulated token totals include the inherited prefix. The evaluator must not sum those prefix totals as independent physical work. Terminal drain records every issued result without executing it after the horizon.

Each fresh backend must declare `snapshot_contract()`. Restoration compares the exact contract, including the pinned live transport/model/tokenizer/genome/seed/sampling configuration. Optional `snapshot_state()` / `restore_state(state)` preserve declared stochastic policy state; arbitrary undeclared stateful policies cannot be cloned. The built-in pure-function `FixtureBackend` exception is explicitly non-generative correctness evidence and assumes no mutable global policy state. A live model server's private kernels/RNG/scheduling are not snapshotted. Fixed per-request seeds do not establish bitwise deterministic future live completions. Deterministic replay identity is established by the stateful/non-generative fixture tests, while inherited already-issued live responses are exact immutable values.

## Cut and score semantics

A probe adds a new vertical radio cut to `World.additional_cuts`; it preserves the ordinary partition and all other exogenous faults. The cut is checked at transmission, exactly as in ordinary network service. Already in-flight packets retain their pre-cut delivery fate; queued crossing packets encounter the new cut. Packet randomness remains keyed to the unchanged world seed and transmission opportunity. Future cuts/tasks/truth are not added to actor context.

`probe_score` requires the full 30-second continuation and computes only the fixed weighted task subset declared by the probe. Ordinary completions cannot improve recovery. Unannounced, unreachable, expired and budget-exhausted probe tasks remain in the denominator. It exports parent snapshot, task-bank, cut and specification hashes, inherited counters, continuation deltas, and separate inference evidence. The ordinary `Engine.metrics().completion` is intentionally not used as a recovery score.

## Validation and limits

`tests/test_snapshot_probes.py` exercises deterministic replay with private memory, sample binding, residual motion, fragmented traffic, pending local launch and quarantined credit; sibling isolation and independent durable ledgers; corruption/source/genome/backend rejection; explicit stochastic policy replay; immutable pending availability/no resubmission/exhausted budgets; error and crash boundaries; all four actual durable record streams; transmission-only cut causality; and a probe denominator unaffected by ordinary completion. These are implementation invariants, not measured model success. Full live four-ordinary/four-fork evidence and any search archive remain evaluator responsibilities.


## Collection receipts and distinct inherited clocks (journal revision 2)

`JournaledBackend` now pins `inherited_clock` in its snapshot contract. The default `causal_availability` retains the physical completion offset in wall-clock episodes, or the submission-assigned due time in calibrated/zero modes. It is the recovery-probe rule. A parent can poll a completed response a tick later because its callback/seal was not yet visible; the default therefore does **not** claim exact reproduction of the parent's observed wall-clock trace. Historical real wall-clock panel evidence remains physical-availability counterfactual evidence, not exact unchanged-continuation evidence. Old raw files and frozen sources are retained.

Every new journal has separate immutable dispatch, completion, and observer collection records. The completion seal keeps physical completion timestamps and causal availability. Collection records add observer identity, controller/terminal phase, simulation tick/time, actor liveness, and observational eligibility. The original owner and each branch have distinct keys; a child cannot overwrite the owner receipt. The engine charges a successful response before attempting collection-receipt persistence, so receipt failure cannot silently drop known token usage.

The explicit `owner_observation` option is for observational replay only. Construct the original parent and fresh replay backend with that same inherited-clock contract, finish the original parent's collection, then restore its earlier snapshot. Missing owner receipts fail closed. Inherited references bind the immutable owner receipt hash. Consumed `ready`/completion-clock bookkeeping is normalized to the actual observed tick in this replay-only mode; physical timestamps remain in the completion seal. This makes an unchanged continuation match even when a completion callback becomes visible just after a parent poll.

Terminal/inactive collection is a crucial distinction: an inactive owner may not collect a physically available response until its final drain. Observational replay keeps that response ineligible through the owner's final physics step, preserving the observed trace. A causal counterfactual actor that remains active must instead receive it at physical/assigned availability. `fork_probe` therefore rejects `owner_observation`; it cannot be used to suppress useful counterfactual responses until the owner's terminal drain. No historical panel is retroactively assigned the new observational rule.

Tests cover a synthetic0.299s physical completion observed at0.4s: owner-observation replay matches the full behavioral digest, while causal replay correctly admits at0.3s and differs. A separate inactive-parent fixture drains at1.0s while its active causal child admits at0.3s. Receipt recovery, mutation rejection, separate child receipts, request/token inheritance and the probe guard are tested. These are CPU correctness fixtures, not additional live-model episodes.
