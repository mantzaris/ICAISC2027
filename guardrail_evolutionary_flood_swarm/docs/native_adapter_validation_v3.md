# Revisioned native adapter validation and policy transfer

All nine separately predeclared arrival/turn/obstacle cases passed, and all six matched 180-second policy episodes completed. This is actual local native-engine development evidence. **The full fidelity gate remains incomplete:** the batch covers two healthy seeds, Gazebo motor forces are unmeasured, Gazebo exact snapshots/host removal remain unsupported, and no method ranking or external flood/robot validity is established.

## What changed

The legacy adapters remain unchanged. `MotorBoundedVmasWorld` in `src/gprme/fidelity_vmas_v3.py` uses four external native microsteps per shared 0.1 s control tick, with VMAS internal substeps fixed at one and contact-force multiplier 800. It recomputes native forces from actual native states each microstep. The shared old-to-endpoint speed intent is interpolated, and only commanded translational motor force is capped at mass × 0.25 m/s². Native contact force is separate and uncapped; impact velocity is not clipped or replaced with reference state. Actual native velocity feeds the next shared controller tick. This bounded-motor realization differs from the previously calibrated uncapped primitive servo and was therefore evaluated anew.

`CalibratedGazeboWorld` in `src/gprme/fidelity_gazebo_v3.py` retains the original physical wheel geometry but uses effective kinematic track 0.400 m and heading feedback gain 2 s⁻¹. At each shared command boundary its heading phase begins from the actual measured heading; native 0.01 s steps then integrate the desired yaw and interpolate the bounded shared speed intent. Feedback uses the shortest angle and caps the actuator yaw command at 1 rad/s. Commands drive native wheel joints; native measured poses and velocities are returned. This per-command phase differs from the cumulative phase used in primitive calibration, so it also required new validation. Native joint-velocity actuation does not expose motor-force compliance here, and no such claim is made.

Both revisions use the unchanged shared navigation, sensing coordinates, radio and high-level controller. No reference-integrator position or velocity is injected into a native engine. VMAS numeric state/snapshot continuation is tested; Gazebo hidden solver state is not reconstructed from measured poses.

## Prospective cases and outcomes

`configs/native_adapter_validation_v3.json` was written before outcomes. Its three new cases are a bounded straight arrival, a quarter-turn followed by arrival, and an obstacle route. Each is run under the reference, bounded-motor VMAS and calibrated Gazebo implementations, for nine cases total. The predeclared goal tolerance is 0.02 m and penetration tolerance 0.05 m; the VMAS motor-acceleration audit limit is 0.250001 m/s², allowing only declared floating-point precision around the 0.25 cap.

All nine cases passed. Final goal-distance errors were 0.0100 m for the reference, about 0.01010 m for VMAS, and 0.00985–0.01010 m for Gazebo. These new cases were not used to select the primitive calibration coefficients. They remain internal development validation rather than externally validated physical ground truth.

The six full episodes use the two previously unused development seeds 4202 and 4203, eight bodies, a healthy regime, 180 seconds and 1,800 shared physics ticks. All three engines execute the same default `ClassicalController`, the same 24-observation/24-task/8-assertion genome and the same exact pinned context-token projection. The common counter contract is `d6b6f8f7bee7581baa00f355a0276324344e030041afa7eddcde24c3c4cd7c6c`. Policies remain closed loop: native physical state may change later private contexts and actions; the controller code is shared, not the resulting action sequence.

| Engine | Seed | Valid tasks /16 | Priority-weighted completion | Sum of 0.1 s trajectory chords (m) |
|---|---:|---:|---:|---:|
| Reference | 4202 | 11 | 0.678571 | 79.765 |
| Reference | 4203 | 12 | 0.785714 | 76.285 |
| Bounded-motor VMAS v3 | 4202 | 12 | 0.785714 | 97.693 |
| Bounded-motor VMAS v3 | 4203 | 14 | 0.928571 | 103.977 |
| Calibrated Gazebo v3 | 4202 | 12 | 0.785714 | 101.558 |
| Calibrated Gazebo v3 | 4203 | 9 | 0.678571 | 75.264 |

These six outcomes are descriptive paired development observations. They are not a fair generative-method comparison or a reliable ordering of engines. Trajectory chord sums are sampled displacement measures, not exact continuous path lengths.

Recorded VMAS commanded motor acceleration never exceeded 0.250000030 m/s². Requested pre-cap acceleration reached 5.259 and 11.396 m/s², while separately recorded native contact forces reached 2.060 and 5.428 N. Thus the motor cap was active, and physical disturbances were not disguised as motor compliance. The greatest recorded native microstep pair penetration across this batch was 0.00678444 m. Full-episode VMAS microstep force extrema are instrumented meters; the full force vectors were not retained at every microstep, so the artifact audit does not claim independent reconstruction of those force vectors. Primitive-calibration force vectors remain separately retained. Gazebo records every native microstep state/control and makes no motor-force bound claim.

## Reproduction and retained evidence

The entire run executed one immutable Python source bundle and copied native worker/geometry scripts at `work/fidelity/native-adapter-validation-v3-20261201T123136000816Z`. Every package file, worker, config, genome, tokenizer manifest and output is bound by recorded SHA256 identities. All earlier native source versions, failed primitive trials and full episodes remain retained. The running MAPPO bundle was untouched.

The main outcome is `data/manifests/native_adapter_validation_v3.json`. `analysis/audit_native_adapter_validation_v3.py` independently checks archived source identities, all raw hashes, native times, native-to-parent state equality, complete episode accounting, goal errors, sampled travel, penetration and recorded force extrema. Its result is `data/manifests/native_adapter_validation_v3_audit.json`; it reconciles all nine cases and six episodes. Gazebo's parent and worker microstep arrays match exactly.

Three focused tests passed in 1.875 s: reference integration is never called by the native adapter and commanded motor force is bounded; native contact impulses can produce visible impact velocity above the motor speed setting; and native numeric/snapshot continuation is exact. The log is `work/fidelity/native_adapter_tests_v3.log`. The earlier two primitive integration/contact regression tests remain retained separately.

The one-worker batch used 347.964 wall seconds and 227.875 main-process CPU seconds, with zero model calls and no GPU work. Gazebo subprocess CPU was not separately metered; the main-process total is not presented as total CPU cost. No reserved USGS outcomes were loaded. Broader fault/probe fidelity, learned/generative policy transfer, motor-force validation for Gazebo, and external validity remain outstanding.
