# Selected-method ordinary native-fidelity runner

This milestone implements prospective evaluation orchestration and CPU fixtures. It contains no selected research policy, independent evaluation-world allocation, actual native episode or model request. The original native development outcomes and failures remain unchanged. The default command `scripts/run_native_fidelity.py --stage check` reports blocked inputs and makes zero native steps/model calls.

## Exact planned matrix

The detailed compute plan specifies FULL and ORDINARY_QD, the first two registered policy seed IDs for each, twelve independent worlds, and VMAS/Gazebo. Six worlds have four bodies and six have eight. There is one realization per listed world:2methods×2seeds×12worlds×2engines =96generative episodes. The original2,304-request estimate assumed16calls per four-body episode and32per eight-body episode. The present hard ceilings48/96 imply at most6,912calls for the same matrix; no request allocation is created by this implementation.

Add the development-selected conventional comparator without retuning. A deterministic CLASSICAL comparator has one sentinel policy/generation seed0 and24paired episodes; MAPPO uses its first two registered trained policy seed IDs and48episodes. The generative96 are retained in either case. Native-engine order alternates deterministically by world/policy index. Each engine receives a fresh actual private-model execution with the same declared generation seed; outputs are not replayed as though native contexts remained identical.

## Freeze and independence gates

`configs/selected_native_fidelity_v1.json` deliberately leaves all selections, worlds, installation/native contracts and allocations unset. A full `require_frozen` protocol is mandatory for every actual NATIVE_FIDELITY JobStore claim; the global JobStore bypass list is unchanged. CPU orchestration fixtures use FIXTURE. There is no implicit PILOT performance substitute for the selected-method matrix.

The frozen protocol additionally binds:

- `native_design_sha256`: canonical digest of the complete native configuration excluding only its `frozen_protocol` reference, avoiding a self-hash cycle.
- `native_matrix_sha256`: canonical digest of the complete ordered job rows.
- `native_source_sha256`: exact package `.py` filename/hash inventory; `native_runner_sha256`: exact launcher bytes.
- Global model/tokenizer revisions matching the native execution contract.

The checksum-bound selection manifest has status `frozen_selected_methods`, evidence class `actual_development_selection`, `registered_policy_seed_order`, `conventional_comparator`, and `policies`. Each policy contains method, policy seed, paired generation/action RNG seed, complete executable genome and canonical genome hash, plus a selection-evidence file reference. That receipt must identify the same method/seed/genome with status `selected_frozen` and selection split `VALIDATION`. These records must come from completed development selection, not from changing this template's status. No validation worlds are accessed by the runner.

For CLASSICAL the frozen entry includes exact `ClassicalConfig` parameters. For MAPPO it includes checkpoint/metadata, training-bundle and training-genome references, the exact training contract and deployment module hash. The join requires the registered training budget of at least2million joint transitions to be completed, no pending rollout, matching training seed/genome, original actor source, and the exact training context-counter contract. Loading is CPU-only; training RNG/optimizer are not resumed, and no centralized critic input is constructed at deployment. Trusted project-generated checksum-bound PyTorch files are required; arbitrary remote checkpoints are not supported.

The world manifest has status `frozen_before_native_outcomes`, evidence class `independent_native_world_design`, twelve unique world IDs/seeds, and complete explicit World/Body/Task fields with hashes. No layout is generated from a guessed seed. The manifest supplies hash-bound excluded seed banks covering training, selection, native development, other diagnostics and confirmatory worlds. Recognized seed fields in those declared artifacts are checked for overlap. This verifies the declared exclusion inventory, not an omniscient assertion that every historical seed was listed; the coordinator must audit inventory completeness before freeze. Coverage retains turning/obstacles, sensing, physical relay removal and delayed decisions.

## Actual model, native physics and evidence

The production lane uses the existing exact `VLLMBackend`, private v4 plans, Qwen revision/tokenizer, BF16/concurrency2/context4096/output192, temperature0.7/top-p0.8/top-k20/nonthinking contract and shared exact context projection. A checksum-bound ready-installation reference and GPU UUID belong to the design/protocol. Captured installation bytes, live local attestation and NVML collector UUID must agree. No alternate GPU or unpinned command-line installation may substitute silently.

The pinned `MotorBoundedVmasWorld` and `CalibratedGazeboWorld` adapters receive unchanged shared controller commands. The launcher copies the entire package, native worker/geometry scripts, configuration, installation and recursively referenced evidence into one immutable bundle before execution and reexecutes its captured runner. Complete installed VMAS and project-local Gazebo file inventories are verified before and after the stage. Actual per-world backend identities must match the frozen contracts. The runner makes no native snapshot or recovery-probe claim.

Every ordinary tick retains native states, body states, recorded VMAS force extrema, endpoint penetration and geometric radio links. The trace explicitly marks its phase as **after native physics, before network and controller bookkeeping**, rather than end-of-tick state. Raw network/events/requests/trajectories, terminal-drained model records, dispatch lifecycle, hash-chained inference/credit journals and selected-board telemetry are retained. Gazebo's separate native raw files are hash-bound and reverified when sealed rows are read. Physics instrumentation does not copy reference-integrator poses into native state.

Jobs seal numeric policy failures and their metrics. Execution/correctness failures remain distinct from infrastructure failures; neither receives an implicit retry. A result without its completion seal requires explicit reconciliation and is not automatically sealed on resume. Sealed resumes verify exact job/source identity, artifact hashes, native external hashes and metrics/cost/classification joins before skipping work. Changed inputs cannot silently continue an earlier job.

Submitted/dispatch-intent WAL IDs are reconciled against raw completion IDs. Missing completions or unknown token usage cannot be interpreted as zero model work or sealed success. Failed unresolved attempts conservatively charge known server flags, durable dispatch intents and unaccounted submissions while marking token totals partial/unknown. A conservative attempted-dispatch count is not falsely presented as a verified number of HTTP completions. Native close/hash failures retain known costs and a failed attempt. All source/setup/launch failures are retained, including failures before job claims.

Native physics and conventional decisions stay on CPU. Main-process and separately reaped native-child CPU times are recorded; CPU energy is unmeasured. The selected GPU collector meters each live row's exclusive allocation, including loaded-server idle time for conventional rows, while their model calls/tokens remain zero. Server idle/setup outside row intervals requires separate stage accounting. Admission ceilings must be finite, and admitted work drains. Slow native integration may extend wall allocation and affect real decision availability; it is measured rather than replaced by a calibrated timing shortcut.

## Remaining physical blocker and scope

The original relay-removal requirement is not software-only. Engine marks the body and hosted agents dead, quarantines credits and removes its radio/sensing endpoint. CPU physics ignores that body's motion/collision; VMAS disables movement/rotation/collision and zeros only the failed host's lifecycle state. The current Gazebo worker assumes every native model remains present and returns every body's state. Deleting Python agents would leave native collision and actuation behavior different.

The runner therefore rejects any physical host-failure case before constructing a transport, and it cannot execute the complete original twelve-world matrix yet. A faithful future Gazebo revision needs a native entity/model removal or collision-plus-actuation-disable operation, an acknowledgment from measured native state, and separately declared development tests proving later contact/actuator absence. CPU protocol mocks cannot establish that DART removed a body. No native experiment was run to settle this issue during the descriptor GPU stage.

Other limits remain: VMAS angular motor torque is uncapped; Gazebo motor-force compliance is unmeasured; endpoint trajectory chords do not equal continuous path length; native comparative ranking/discrepancy needs an independent artifact audit. Even a complete ordinary job matrix never sets `full_fidelity_gate_passed:true` automatically. Selected policies, baselines, independent worlds, full protocol gates, resource allocation and the host-removal capability remain prerequisites rather than implied completed results.
