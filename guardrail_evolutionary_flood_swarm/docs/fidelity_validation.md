# Independent native physics validation

Actual **VMAS 1.5.2 CPU** and **Gazebo Harmonic 8.15 / DART** primitive and full development episodes have executed. Positions are integrated by the independent engines, never copied from `World.physics`. The common high-level classical actor, public navigation, desired drive limits, sensing coordinates, and radio code are shared. Source/package hashes, native trajectories, procedural SDFs, measured wall time, and failures are retained. This work does **not** establish passed system fidelity, selected-method ranking, or sim-to-real validity.

## Fixed primitive tolerances and retained calibration failures

`configs/fidelity_primitive_validation.json` froze seven cases before execution, following one simple VMAS compatibility smoke. Limits remain 0.02 m endpoint error, 0.02 rad heading error, 0.05 m contact penetration, and 0.0001 m movement before a delayed command.

| Native engine | Cases passing | Retained failures |
|---|---:|---|
| VMAS differential drive, planar disks | 6/7 | Pair penetration 0.09861 m exceeds 0.05 m. |
| Gazebo/DART procedural wheel robot | 5/7 | Turn heading error 0.09432 rad; curved-drive position error 0.13711 m and heading error 0.16503 rad. |

The primitive intervals took 0.269 s and 15.683 s wall time, excluding environment acquisition and unmetered startup. Gazebo includes real wheel joints, gravity, ground and caster contact; this embodiment differs from planar disks and reference collision projection. It is not measured flood-response hardware.

A subsequent prospective development grid (`vmas_contact_development.json`) evaluated all nine combinations of substeps 1/2/4 and collision force 100/200/400 against all seven original cases, retaining every trace. **No combination passed all fixed tolerances.** More substeps improved pair contact but introduced curved-drive endpoint discrepancies. No passing configuration was selected. Full episodes therefore retain the original native setting, substeps 1 and force 100. The primitive calibration is not a policy-performance search; full-adapter speed bounding is also explicit in its source.

## Full unchanged-policy development episodes

`native_episode_development.json` predeclared healthy eight-body, 180-second episodes on development seeds 4200 and 4201 in all three engines. The first six complete runs yielded reference 15/16 and 12/16 tasks, VMAS 15/16 and 12/16, and Gazebo 0/16 and 0/16. There were no infrastructure, policy, or execution errors. Gazebo retained residual physical speeds near 10^-8 to 10^-7 m/s after its initial turn, while the shared controller required speed at most 10^-12 m/s before turning again. Native poses and velocities were preserved; they were not rounded to zero.

`common_drive_stop_v2.json` and `native_episode_development_v2.json` prospectively declared a common stopped-speed tolerance of **0.001 m/s**, applied to all engines, and the same six matched reruns. High-level policy and other episode parameters were unchanged. The original results remain separate.

| Engine | Seed 4200 valid tasks | Seed 4201 valid tasks | Rerun batch wall time |
|---|---:|---:|---:|
| Reference | 15/16 | 12/16 | 22.500 s |
| VMAS | 15/16 | 12/16 | 55.592 s |
| Gazebo/DART | 8/16 | 9/16 | 60.701 s |

Weighted completion was 0.9643/0.7143 for reference and VMAS, and 0.5000/0.5357 for Gazebo. Actual 0.1-second trajectory chord sums were 67.96/98.61 m, 61.13/98.41 m, and 31.82/36.54 m respectively; these sampled chords are not exact continuous path length. VMAS's largest recorded pair penetration was 0.03018 m in seed 4200. No obstacle penetration occurred at the measured tick boundaries. None of these full-episode observations overrides the earlier primitive failures.

Every rerun tick has an fsynced body/native-state record. `audit_native_development.py --label _v2` independently reconciled 10,986 checks, including source archives, metrics and event files, native engine identities, all 10,800 physical ticks, motion/pair-contact/speed rederivation, and Gazebo's 18,000 native steps per episode. The earlier six-run audit records 178 checks and explicitly notes that original reference/VMAS poses were retained only at 1 Hz, limiting retrospective rederivation of their 0.1-second summaries. All runs used zero model calls and no GPU. These are unpaced conventional-controller executions with fixture decision latency, not measurements of generative serving latency.

## Adapter correctness and limits

Eight focused adapter checks pass, including actual native motion while the reference integrator is forced to raise, VMAS snapshot continuation through motion and contact, shared route geometry, and stopped failed hosts. The final log and exact source hashes are in `native_adapter_correctness_reviewed.json`. One additional test fixture initially let contact resolve before the asserted end-of-tick observation; that failed log is preserved. The current fixture proves force-induced native separation and nonzero velocity under zero actions before checking exact snapshot continuation; it does not require overlap to persist after an impulse.

VMAS supports explicit numeric native-state snapshots and failed-host disappearance. Gazebo explicitly refuses hidden-solver-state snapshot restoration and host-failure worlds because those native capabilities are not implemented in this adapter. Healthy, partition, and bias geometry can use its native process; only healthy full episodes were evaluated here. Native simultaneous integration, soft contact, and wheel dynamics differ from reference sorted sequential integration and exceptional projection. Native actual velocities remain unchanged, including floating-point residuals around the nominal speed limit. Movement energy is debited from each 0.1-second endpoint displacement, not a substep-integrated continuous path length. Gazebo rejects nonfinite, nonpositive, and nonintegral native timesteps before starting a worker. Native snapshot envelopes additionally pin the external backend source/version identity.

Two development seeds cannot establish method-rank transfer or external flood generalization. The broader fidelity gate, full fault/probe coverage, learned/generative policy transfer, real robot calibration, and flood hydrodynamics remain unfinished. No reserved USGS event was loaded or used for tuning.

## Local runtime and reproduction

VMAS packages live in `cache/fidelity_packages`; exact versions/source hashes are in `local_vmas_environment.json`. Existing Torch was not replaced. Official OSRF and Ubuntu Gazebo runtime packages were downloaded, checked against package SHA256 metadata, and extracted into `cache/gazebo/root`; no system package or driver was installed. `local_gazebo_dependencies.json` identifies all packages. Native Gazebo uses project-local headless configuration and Ubuntu Python 3.12 in a separate process, with JSON messages carrying desired wheel commands and measured native states.

```bash
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p 'test_fidelity_*.py' -v
PYTHONPATH=src .venv/bin/python scripts/run_native_development.py --engine vmas --contract configs/native_episode_development_v2.json --report-label _v2
.venv/bin/python scripts/audit_native_development.py --label _v2
```

Experiment runners refuse to overwrite source/contract-keyed raw directories. Deliberate repeats require a separately declared revision and preservation of earlier artifacts. The actual runs used immutable copies of all project Python modules; tracked manifests identify exact sources and raw paths.

Primary implementation references: [VMAS repository](https://github.com/proroklab/VectorizedMultiAgentSimulator), [Gazebo Harmonic package documentation](https://gazebosim.org/docs/harmonic/install_ubuntu/).
