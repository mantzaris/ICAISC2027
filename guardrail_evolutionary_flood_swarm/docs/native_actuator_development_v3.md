# Native actuator development revision 3

The prospectively bounded VMAS and Gazebo calibration trials have executed on local CPU with no model calls or GPU work. All original failures remain retained. These new results pass development primitive checks for selected configurations; **they do not establish independent validation, common actuator-force fidelity, full-policy transfer or method ranking**. The current full-episode World adapters have not been changed by this calibration batch.

## Declared trials and actual results

`configs/vmas_microstep_development_v3.json` was written before its six trials. The grid uses 4 or 10 external microsteps per 0.1 s control interval, native internal substeps fixed at one, and contact-force multipliers 400, 800 or 1600. Native DiffDrive forces are recomputed from native state at every microstep. Each setting runs all seven original primitive cases with the original 0.02 m endpoint, 0.02 rad heading, 0.05 m contact-penetration and 0.0001 m pre-release displacement tolerances. Penetration is checked at every microstep.

| External microsteps | Contact-force multiplier | All seven cases pass | Maximum pair penetration (m) |
|---:|---:|:---:|---:|
| 4 | 400 | No | 0.0500000023 |
| 4 | 800 | Yes | 0.0250000060 |
| 4 | 1600 | Yes | 0.0249985754 |
| 10 | 400 | No | 0.1249999592 |
| 10 | 800 | No | 0.0624999612 |
| 10 | 1600 | Yes | 0.0312499917 |

The declared ascending-order selection is **4 external microsteps, contact-force multiplier 800**. The borderline 0.0500000023 m result remains a failure; no numerical tolerance was added after seeing it. More frequent velocity-servo updates alone do not guarantee less penetration because their restoring force also grows with inverse timestep. Across all six settings, the actual grid used 12.687 CPU seconds and 16.726 wall seconds. Every commanded force, torque, total native force, contact contribution, native pose and native velocity is retained.

At the selected setting, contact recovery includes approximately 20 N of actuator force for a 1 kg disk. This exceeds the nominal 0.25 m/s² shared speed-change bound. It is not hidden as a contact impulse: the raw force decomposition records the actuator separately. The original straight and turn primitives command instantaneous velocity changes from rest, so their pass cannot certify a globally acceleration-bounded actuator. Revisioned full-controller adapters need separate noncontact ramp and contact-recovery audits before any stronger fidelity claim.

Gazebo instrumentation was separately declared in `configs/gazebo_instrumentation_v3.json` and kept the original robot geometry and wheel conversion. Native wheel joint measurements matched the commanded turn velocities ±1.1 rad/s within 1.02×10⁻⁹ rad/s, while body yaw was 0.549980443 rad/s for a desired 0.5. Physical wheel-center spacing remained 0.44 m. The inferred effective rolling track was 0.400014224 m. Thus the discrepancy is not a failure to apply the joint-velocity command. Contact-point locations are unavailable through the installed measurement APIs; the proposed inner-wheel-edge explanation remains an inference.

The first instrumentation attempt lacked the `gz.math7` Python type registration needed to convert a measured Pose3 and aborted its callback. Its source, contract, logs and failed-attempt manifest remain retained; no completed case from it informed calibration. Importing the existing type registration fixed only measurement compatibility. The unchanged physical instrumentation cases then completed in a new source-hash directory.

After inspecting those measurements, `configs/gazebo_actuator_development_v3.json` declared exactly two trials: effective wheel-conversion track 0.400 m, unchanged physical geometry, and heading-phase feedback gains 2 or 4 s⁻¹. The phase comes only from integrating the desired yaw command; feedback reads the previous measured native heading and uses the shortest angle. Wheel commands are applied to native joints. No reference pose or velocity is injected, and the actuator yaw command is bounded by 1 rad/s.

Both settings passed all seven unchanged primitive checks. The declared first choice is **gain 2 s⁻¹**. Its turn heading error is 0.000100533 rad; curve endpoint error is 0.014931564 m and heading error 0.000028108 rad. Wall and pair penetration are 0.004509730 m and 0.011258173 m. The largest actuator yaw command is 0.559329 rad/s. All 14 cases, including the unselected gain 4 results, are retained. The batch used 31.761 wall seconds; aggregate native subprocess CPU time was not separately metered and is not claimed to be zero.

## Provenance and verification

Compact outcome manifests:

- `data/manifests/vmas_microstep_development_v3.json` — six configurations, 42 cases, native force audit and selected setting.
- `data/manifests/gazebo_instrumentation_v3_failed_attempt.json` — retained measurement compatibility failure.
- `data/manifests/gazebo_instrumentation_v3.json` — actual joint/body/geometry measurements for two original cases.
- `data/manifests/gazebo_actuator_development_v3.json` — two configurations, 14 cases and selected setting.
- `data/manifests/native_actuator_v3_raw_audit.json` — separate recomputation of all 56 case gates directly from raw microstep traces, exact identities, native elapsed times, force decomposition and causal prior-state feedback.

The archived runner and contract in each raw output directory identify exact executed bytes. Original geometry source and VMAS source identities are pinned. `analysis/audit_native_actuator_v3.py` reproduces the raw audit without running either simulator. Two focused native regression tests passed in 1.445 s: the corrected microstep realization removes the analytically predicted heading lag, and contact separation/force arises from native integration under zero action. All test evidence is retained in `work/fidelity/native_microstep_tests_v3.log`.

The reused seven-case bank is development calibration. A separately predeclared validation bank, revised full-episode adapters, matched policy transfer, and actuator-force compliance remain outstanding. Gazebo's exact snapshot and host-removal limitations also remain. No reserved USGS outcomes or policy evaluation scores were used for these repairs. The running MAPPO source bundle was untouched.
