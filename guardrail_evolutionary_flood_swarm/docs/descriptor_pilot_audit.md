# Closed descriptor pilot evidence audit

`analysis/audit_descriptor_pilot.py` is a read-only, CPU-only audit for the declared 19-proposal pilot. It refuses access unless `pilot/result.json` reports the entire fixed cohort complete, with the exact ordered indices and no unknown work. That gate precedes any per-stage outcome read. Preparing and unit-testing this auditor does not inspect the running pilot or authorize optional stopping.

After closure, use the exact declaration and frozen source:

```bash
OMP_NUM_THREADS=1 TOKENIZERS_PARALLELISM=false PYTHONDONTWRITEBYTECODE=1 .venv/bin/python analysis/audit_descriptor_pilot.py --run work/descriptor_pilot_v1/20261201T141000Z --declaration data/manifests/descriptor_pilot_v1/execution.json --out data/manifests/descriptor_pilot_v1_independent_audit.json
```

If the separate CPU edge procedure has already written its output, add `--edges data/manifests/descriptor_pilot_v1/post_completion/empirical_edges.json`. Otherwise the audit independently reconstructs the expected edge outcome and records that no published artifact was joined. Neither command invokes inference, reruns an engine or constructs replacement archive edges.

The audit checks original-versus-captured configuration semantic equality, exact module/launcher hashes, all referenced readiness and allocation documents, initial installation and fresh full-batch storage admission, and all 19 candidate JobStore seals. Each of the 152 stage stream sets is decompressed through its explicit recorded layout and verified against sealed artifact bytes. Local policy failures remain terminal measured outcomes. Unknown physical work and unsealed or repeated attempts fail the audit.

Every physical submission is joined across transport lifecycle intent, retained exact HTTP body, terminal raw record and immutable completion journal. The exact messages and insertion-ordered schema are reconstructed from the captured v4 source and candidate genome. The pinned local tokenizer independently counts each prompt. Actual returned usage, truncation and compiler classifications are retained. A local prompt rejection is an owned decision attempt with zero physical HTTP requests; it is never silently discarded or charged as an actual model response.

For every branch, the snapshot's exact prefix and submitted private contexts are checked. Inherited pending responses retain their parent completion offsets and immutable references. Each branch debits its own simulated usage once, while only the physical owner contributes model cost. This checks the registered causal counterfactual timing assumption; it does not claim independently measured branch latency for an inherited result or exact observational replay of the parent's polling time.

Task scores are reconstructed from trusted acquisition events, exact evidence-message queue joins in FIFO call order, including multiple agents sharing one host, tick and byte count, delivery events, sensor identities, freshness, location and measurement tolerances. Ordinary tasks remain in each branch. Probe scores use only the fixed probe task IDs and their complete denominators. Role changes and actual live-agent seconds are reconstructed in event order. Charged occupancy is reconstructed from timed reservations and retirements joined to the conserved ledger; quarantined actors remain charged after host loss. Forks begin with snapshot counters and integrate only suffix ticks, preventing prefix double counting.

The audit recomputes all ordinary/probe score fields and aggregate quality, rho, recovery and switch descriptors. It reconciles each unique physical attempt and the final physical ledger, verifies finite dispatch ordering and at most two concurrent workers, nonoverlapping GPU allocation windows, sampled peak memory, energy counters and their observed intervals, and keeps the prior 24 mutation calls in their separate historical charge. Duplicate canonical children retain their repeated observations and generation seeds; they are not treated as independent seed replicates.

Six-bin type-7 marginal edges are reconstructed from every ordered observation. Any required axis with collapsed interior edges produces a failure with no usable edges. The auditor neither drops duplicates nor adds candidates, jitter or alternative bins. Finite edges would establish exploratory operational feasibility, not archive coverage, policy superiority or generalization.

Missing energy remains null; complete observed power samples may support an explicitly labeled trapezoidal estimate. Known partial energy is reported separately, never silently substituted for complete measured coverage. Historical `audit_panel_integration.py` remains byte-for-byte unchanged; the new FIFO scorer belongs to this auditor.

The11 focused tests exercise actual ledger transitions and branch restoration, same-initializer/different-source imports, exact transport/journal records with intercepted synthetic HTTP, local policy rejection accounting, closed-only access and duplicate/collapse handling. These tests issue zero model requests and do not validate the still-running 152-stage pilot. Continuous physical contacts are not independently replayed by this audit; reported process CPU/wall counters are reconciled rather than independently regenerated.
