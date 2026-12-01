# Independent native physics validation

Actual native **VMAS1.5.2 CPU** and **Gazebo Harmonic8.15/DART** primitive runs are complete. These are independent dynamics implementations: no positions were copied from the CPU reference integrator, and no CPU-reference result was relabeled as an independent engine result. Native source/package hashes, raw trajectories, procedural SDFs, timing, and every discrepancy are retained in the adjacent manifests.

`configs/fidelity_primitive_validation.json` freezes seven development cases and tolerances before their execution. One simple VMAS compatibility smoke preceded the contract. The tolerances are0.02m unobstructed endpoint error,0.02rad heading error,0.05m contact penetration, and0.0001m displacement before a delayed command. They were not relaxed after failures.

| Native engine | Cases passing | Retained failures |
|---|---:|---|
| VMAS differential-drive RK4/planar disks |6/7|Two-body penetration0.09861m exceeds0.05m.|
| Gazebo/DART wheel robot |5/7|Turn heading error0.09432rad; curve position error0.13711m and heading error0.16503rad exceed limits.|

VMAS wall contact penetration was0.04333m. Gazebo wall and pair penetrations were0.00445m and0.01125m. The latter robot has actual wheel joints, gravity, ground contact and caster links, so it differs physically from planar disks. These discrepancies are calibration evidence, not justification for silently changing a controller, tolerance, or confirmatory test. The procedural embodiment is not measured flood-response hardware.

The primitive runs took0.269s and15.683s wall time respectively, excluding environment acquisition/startup outside their recorded intervals. Both used zero model calls and no GPU. Full unchanged-policy VMAS/Gazebo runs, discrepancy tolerances for matched episodes, and method-rank transfer remain separate unfinished gates. Passing individual primitives is not proof of complete system fidelity or sim-to-real transfer.

## Local runtime and reproduction

VMAS packages are isolated in `cache/fidelity_packages`; package/source information is in `data/manifests/local_vmas_environment.json`. The existing Torch environment was not replaced. Gazebo's official OSRF and Ubuntu dependencies were downloaded, SHA256 checked against package metadata, and extracted into `cache/gazebo/root`; no system package or driver was installed. The dependency resolver downloads only runtime packages and recognizes Ubuntu's declared t64 providers. `local_gazebo_dependencies.json` records exact files and versions.

```bash
python3 scripts/prepare_local_gazebo.py --download
PYTHONPATH=src .venv/bin/python scripts/run_vmas_primitives.py
python3 scripts/run_gazebo_primitives.py
```

Validation runners create a new contract-hash directory and refuse to overwrite retained attempts. A deliberate repeated run needs a separately named output/contract revision while preserving the original evidence. Gazebo runs headless through its native `TestFixture` and actual DART engine; project-local configuration/library paths and a distinct transport partition are supplied explicitly. Logs preserve setup failures as well as the successful executable checks.

Primary implementation references: [VMAS repository](https://github.com/proroklab/VectorizedMultiAgentSimulator), [Gazebo Harmonic package documentation](https://gazebosim.org/docs/harmonic/install_ubuntu/). The installed Gazebo Python runtime uses Ubuntu's Python3.12; the main Torch/VMAS environment is separate.
