# Verified native host removal and gated selected-policy integration

Gazebo v4 recursively removes a failed host's native model during paused updates. The worker verifies that the model is absent before resuming the next ten0.01-second physics steps. The original v3 actuator, worker and evidence remain unchanged. Model removal does not inject a survivor pose or velocity. Exact hidden-state snapshot restoration and Gazebo motor-force certification remain unsupported.

The implementation follows the installed8.15.0 interfaces: [UserCommands](https://github.com/gazebosim/gz-sim/blob/gz-sim8_8.15.0/src/systems/user_commands/UserCommands.cc), [Physics](https://github.com/gazebosim/gz-sim/blob/gz-sim8_8.15.0/src/systems/physics/Physics.cc), and [SimulationRunner](https://github.com/gazebosim/gz-sim/blob/gz-sim8_8.15.0/src/SimulationRunner.cc). The asynchronous remove service queues recursive removal. A paused physics update processes that removal without a physical integration step; simulation time advances after verified absence and resume. These source semantics motivated the checks; actual local traces provide the evidence below.

## Closed correctness evidence

The prospectively committed API checks (`42bce5a`) executed exactly three cases: moving-host removal with a live survivor, removal of the last host, and removal before the first step. All passed. Independent artifact audit (`2977ad6`) reconciles56 captured modules, five native processes,215 outer ticks and2,150 microsteps, including zero-time paused removal. The survivor matches the host-absent control exactly in every retained native state and passes the former failed-host x coordinate by1.489888m. Actual batch wall time13.010816s; zero model calls and GPU work. See `data/manifests/gazebo_host_removal_v4_independent_audit.json` and the referenced raw inventory.

The separately committed lifecycle declaration (`9aa3268`) executed one six-second scripted fixture under reference, VMAS v3 and Gazebo v4. All three passed. Independent audit (`a96171a`) reconciles180 physics ticks,15 scripted requests and ledger hash chains. After failure at2s, the failed host produces no new observation, inference request or radio transmission; nine queued fragments per engine are discarded. Two hosted live allocations and a timed-out pending launch remain quarantined, ending at F0/P0/A1/Q3. No delayed child starts on the failed host. Batch wall3.784707s, parent CPU1.036367s, native-child CPU0.593901s; setup separately used1.701406wall/1.690687parent CPU seconds. See `data/manifests/native_host_lifecycle_v4_independent_audit.json`.

These are capability/correctness fixtures, not selected-method performance. Raw per-tick software alive flags were not serialized; software death is supported by executed source assertions, quarantine and absence of later actions. All scripted responses finished before the horizon, so this batch did not stress actual terminal draining. Reference body's unused speed scalar remains stale after death while its physical pose is stationary. Original native primitive failures remain retained.

## Prospective native-v2 runner

`configs/selected_native_fidelity_v2.json` names the audited Gazebo v4 capability alongside unchanged VMAS v3. It preserves the original96 generative episodes, with24 CLASSICAL or48 MAPPO comparator episodes. The separate capability receipt binds the API/lifecycle outcomes, their independent audits, executed runtime sources and backend identities. Changing tested capability source or backend identity blocks preparation.

The v1 configuration remains intact. Both versions still require actual frozen selected policies, twelve independent explicit worlds, full protocol freeze, complete installed-file inventories, resource allocation and current local model/GPU attestation. No selected-policy native matrix has run, and the full fidelity gate is false. This offline check currently reports missing inputs with zero calls/steps:

```bash
.venv/bin/python scripts/run_native_fidelity.py --config configs/selected_native_fidelity_v2.json --stage check
```

Captured selected-policy references may be absolute project paths. The revised preparer copies them beneath `bundle/inputs/` using their project-relative location, preserves every original document byte/hash, and records an immutable origin-root mapping. Runtime resolution checks that absolute references belong to that origin and resolve inside the captured tree. It never writes to the original absolute target. The full bundle manifest binds this mapping; each referenced-file copy also preserves the20GiB storage reserve.

Six new CPU fixtures cover capability joins, changed source/identity rejection, explicit adapter routing, nested absolute-reference capture and escape rejection. Seventeen existing runner fixtures also pass. The first discovery pass executed40 tests because the17-case class was imported twice; this is23 unique tests, not40 independent cases. After fixing discovery, the six new tests pass separately in0.344s. No native or model performance experiment was launched by these fixture tests.
