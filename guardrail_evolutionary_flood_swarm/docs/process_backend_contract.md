# Separate policy processes: implemented adapter and prospective gate

`process_backend.ProcessBackend` is an actual multiprocessing **spawn** adapter. Every actor gets its own process and private submitted-context history. Only copied actor-facing JSON, the fixed serving configuration, and that actor's history cross its pipe. The parent remains the trusted physical simulator, enforcer, ledger, and authoritative private-store service; this is not a decentralized-memory or consensus implementation.

Live mode uses the existing real `VLLMBackend` inside each child. A common parent dispatcher permits at most two outstanding generations, with one unresolved request per actor and one worker-side serving thread. Submission, queueing, process startup, child HTTP, IPC receipt, failure, explicit termination/restart and shutdown are retained. Child raw records and lifecycle entries are streamed to parent `DurableRecords`; the child waits for an acknowledgement after parent persistence before initiating HTTP. Live mode refuses dispatch if durable raw/lifecycle sinks were not attached. The causally available completion timestamp is parent receipt; the child model-completion timestamp remains separately recorded. No schema repair, action selection, evidence construction, or hidden world lookup occurs in the process adapter.

A worker crash never silently restarts or reissues its request. Unknown HTTP work remains recorded with null unknown token usage and retains a global serving slot until explicit completion/fencing evidence releases it. Restarting a policy worker alone does not release that slot. Completed or failed request IDs cannot be reused. An authorized restart restores only the actor's submitted private history, resets its role-hold clock and startup trigger through the parent, and preserves credits, request/token budgets, observations and physical sensor identity. This does not automatically resume a failed scientific episode; the evaluator's immutable attempt rules still apply. The gate must report incomplete serving cost if unknown server work remains after its sampled window.

Recorded mode accepts immutable request IDs, submitted-context hashes, exact completion/error values and original simulation availability. It performs real child IPC, but waits synchronously inside submission so nondeterministic CPU scheduling cannot alter replay's simulated state. It is explicitly a zero-new-model-call correctness mode, not a throughput result. Both direct and separate-process replay enforce the same request budgets. Unknown/mismatched contexts fail rather than receiving a convenient new response. Parent/child histories and simulation state are compared separately; implementation-specific process PIDs and physical wall-clock cost do not masquerade as simulator state.

## Runner and declared scope

`configs/process_fidelity_gate.json` prospectively freezes a four-case development live gate: 4 and 8 bodies, one fixed healthy world at each size, direct then separate-process fresh generation, 180 seconds and two global outstanding generations. The maximum is 288 HTTP attempts. All policy/model/tokenizer/sampling/source settings stay fixed within each pair. Before each fresh process episode, its direct run's immutable completion bank must pass an actual same-input direct/process replay. The runner verifies that lineage, hashes, source/configuration equality and zero replay calls before allowing the fresh process case.

Use `scripts/run_process_fidelity.py` from a **frozen source copy** with the project virtual environment. It copies source/provenance, writes exclusive durable files, verifies the live installation, samples the selected GPU including process startup and terminal drain, exports an immutable completion bank and records all failures. Parent tokenizer/environment startup outside the telemetry interval is explicitly excluded. It rejects source drift during a run.

```bash
# Root schedules these individually; this documentation launches no model work.
python scripts/run_process_fidelity.py --mode live-direct --bodies 4 --seed 2026120104 \
  --genome frozen_genome.json --serving-config local_serving.json \
  --installation-manifest installation.json --output work/process-gate/direct4
python scripts/run_process_fidelity.py --mode replay --bodies 4 --seed 2026120104 \
  --genome frozen_genome.json --bank work/process-gate/direct4/completion_bank.json \
  --output work/process-gate/replay4
python scripts/run_process_fidelity.py --mode live-process --bodies 4 --seed 2026120104 \
  --genome frozen_genome.json --serving-config local_serving.json \
  --installation-manifest installation.json --paired-direct work/process-gate/direct4 \
  --replay-audit work/process-gate/replay4 --output work/process-gate/process4
```

The serving configuration contains the existing `VLLMBackend` constructor fields: loopback endpoint, model, pinned model revision, tokenizer path and pinned tokenizer revision; the runner inserts the frozen genome and declared seed. Repeat with 8 bodies/seed 2026120108. Actual fresh-generation trajectories need not be identical: startup, IPC, asynchronous availability and model-server nondeterminism are precisely what the diagnostic reports. No post-hoc success/noninferiority threshold is introduced. This bounded gate is **not** the registered multi-world, multi-seed FULL-versus-ORDINARY_QD process study.

## Tested boundary

The CPU tests execute real spawned workers, matched full trusted-domain replay with nonzero task service, the actual durable runner, the global cap, private-history hashes, idle/in-flight crash and explicit restart, context rejection, duplicate-ID refusal and unknown-work slot conservation. One HTTP protocol fixture uses a tiny local WordLevel tokenizer and a fake loopback response to verify real child client transport and durable-before-HTTP acknowledgement. That fixture performs **no model execution and no GPU work**; it is never included as model-serving evidence. Fresh 4/8-body actual-model results remain absent until root runs and audits the declared gate.


## Observational replay repair and source separation

The retained N8 replay failure was caused by using earliest physical completion availability as if it were the actual Engine collection tick. Four observed responses were collected one tick later. A new immutable bank is derived from the original checksummed journal, completion log and events; every raw response, private-context hash, error and token count is unchanged, and the original physical times are preserved separately. Terminal-drained results remain ineligible through the final physics step. The original failed run and bank are not overwritten.

`configs/process_replay_observation_repair_v1.json` binds the exact old direct manifest/runner, unchanged frozen v4 module inventory, exact repaired runner and pure derivation code. The runner accepts `--derived-bank` only after recomputing it from those source receipts. Its source-equality check remains strict; the runner-version exception is restricted to the two explicitly declared hashes. The repaired N8 zero-HTTP direct/process replay passed exact terminal equality. It also reproduced the live trace's738 non-initialization events,92 completions,180 trajectories and1491 network events exactly. This is a replay result, not a new fresh-generation outcome or proof of identical future stochastic trajectories.

Separately, future main-source recorded-mode adapters now reject context mismatch synchronously before IPC/history mutation, with the child independently rechecking it. Recorded error types and due times survive IPC; an archived ConnectionError is not misclassified as a new child-process crash. These changes have focused CPU tests and were **not** substituted into the frozen v4 runtime used by the repaired N8 gate.
