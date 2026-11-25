# Research execution status

Status: full held-out evaluation running on the Runpod GPU, started November 25, 2026, 20:34 UTC. Protocol freeze commit: `190c55b`; scientific implementation: `e2a2a35`.

- Connected to the authorized Runpod RTX PRO 4500 Blackwell; frozen Qwen3-8B inference, simulation, acquisition, and statistics use CUDA.
- Completed the 768-episode corrected development suite; retained all earlier failures and source snapshots.
- Identified a nearly inactive reserve alarm and a stronger temporal BED comparator. The final declared 288-episode sweep is complete and selected source attenuation beta=6, additional shortening gamma=0; no evaluation seed has been opened.
- Passed 26 scientific checks. Fixed and smoke-tested GPU power logging; development energy from earlier missing telemetry is unavailable.
- Prepared the expanded prospective protocol: 4,032 episodes, 277,248 decision epochs, five confirmatory contrasts, eleven stress settings, and 432 same-history probes.
- Implemented complete-run extraction, paired CUDA statistics, every-decision replay, trace selection, and five multi-panel figure scripts. These have not yet produced held-out results.
- Author details have been supplied for the named source package; the review PDF will remain anonymous.
- Manuscript methods, literature, and protocol are drafted. Results, conclusions, final figures, and submission PDF await completed experiments and verification.

Everything is in this directory. Work stays on `main`; nothing is pushed.
