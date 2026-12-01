# Allocated fixed-LLM tuning, still unlaunched

`configs/fixed_llm_tuning_allocated_v1.json` preserves all six candidate genomes,144ordinary DEVELOPMENT_TUNING rows, paired generation seeds, production v4 contract, caps, and selection rules from the original paper-bound config. It changes only four existing fields: status, request-reserve allocation, GPU admission budget, and per-episode free-space guard. Additional metadata binds the original config, request ledger, and resource audit by SHA256. The original config and reviewed manuscript remain unchanged.

The allocation is13,824requests and51,840GPU seconds, with360seconds reserved before admitting each episode. This is an admission limit; admitted requests drain and no partial-grid winner is selected. There are no automatic retry calls.

The per-episode free-space guard is25,803,358,208bytes (24.03125GiB):20GiB retained reserve,4GiB for projected MAPPO primary growth across the full14.4-hour allocation, and16MiB each for the next episode's primary and backup evidence. The observed three-worker growth over the resource snapshot, extrapolated to14.4hours and inflated25percent, is3.698GiB; rounding upward gives the4GiB buffer. Policy-dependent growth may change, so this remains a prospective buffer rather than a proven bound.

Before capture or launch, the coordinator must retain a fresh post-descriptor receipt showing:

- Descriptor evaluation is closed, independently audited, and its actual costs and evidence storage are reconciled.
- Original-config, ledger and resource-receipt hashes match, and the reserved allocation remains available.
- At least34,359,738,368bytes (32GiB) is free:20GiB reserve+4GiB concurrent MAPPO growth+1GiB tuning primary+1GiB tuning backup+6GiB for the future complete lossless MAPPO archive.
- Current MAPPO growth and pending backup obligations still fit that forecast; otherwise reassess prospectively before launch.
- The GPU stage is exclusive, the source bundle and installation are verified, and launch is explicitly scheduled after descriptor closure.

The existing runner enforces the24.03125GiB threshold before each episode. Descriptor closure, cross-file reference checks and the32GiB whole-batch assessment are coordinator prerequisites, not new automatic checks in the unchanged runner. Do not create the future full MAPPO archive concurrently with tuning; schedule and verify it at a separately checked boundary. These same-filesystem archives provide no off-device protection, and full-study storage feasibility remains unestablished.

`data/manifests/fixed_llm_tuning_allocated_v1_preflight.json` records CPU-only validation with the production design/allocation validators, exact scientific-grid preservation, input hashes, and buffer arithmetic. It records zero model calls, zero constructed worlds and `launch_ready:false`. No frozen tuning source bundle or live tuning run has been created.
