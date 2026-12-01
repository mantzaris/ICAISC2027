# Storage scenario from five sealed descriptor candidates

Storage update at 2026-12-01T15:58:43.275050+00:00: after the user's cleanup, approximately99.59GiB is available on the existing local drive (about63GiB more). The historical listed-core primary/backup scenario plus20GiB reserve requires95.722GiB and now fits with about3.87GiB headroom. Its additional diagnostic/lambda/uncertainty exclusions remain; this is not full-study admission. Existing jobs continue unchanged. The earlier shortfall figures below describe the earlier disk snapshot.


The fixed-prefix operational inventory verifies475 artifact hashes across the first five completed candidate evaluations. It reads only closure, hashes, costs and sizes for its decisions; it does not inspect descriptor values or use candidate quality. The five complete-job markers were independently checked against their result SHA256 values after the producer ran. All five are sealed. They total2,088 physical model calls and4,368.792037 GPU allocation seconds; active work is excluded.

`data/manifests/core_storage_scenario_five_panels_v1.json` records a same-size sensitivity, not a forecast bound or launch authorization. It applies the observed mean candidate size to960 eligible search candidates, including each candidate's four ordinary episodes and four forks exactly once. It separately accounts for1,440 searched-finalist ordinary episodes,120 fixed-baseline validation episodes,480 fresh forks,7,680 LLM confirmatory episodes,144 fixed-tuning episodes and14 remaining descriptor candidates. Ordinary-stage proxies exclude the pilot snapshots. The earlier MAPPO primary and compressed-backup scenarios are retained, with already-written primary files subtracted once.

At the recorded36.650GiB free-space snapshot, listed future primary evidence is39.482GiB. Preserving the20GiB floor leaves a22.832GiB shortfall even before future backups. Allowing the earlier full compressed MAPPO backup and a full byte-copy allowance for the other listed future evidence gives a59.072GiB shortfall. These arithmetic results and all475 artifact joins were independently reviewed. Current live run sizes and free space naturally change after the recorded non-atomic snapshot.

The scenario excludes validation snapshot and administration overhead, MAPPO/CLASSICAL deployment and confirmatory logs, lambda tuning, equal-time extensions, all additional diagnostic matrices, future shared bundles, new failures and unrelated disk growth. Future learned policies and compression ratios can differ, and invalid proposals may skip evaluations. The full byte-copy allowance is a conservative storage convention, not a claim that future archives already exist or that their actual compression is known. A later full-study admission calculation must use actual complete-pilot and baseline measurements.

The existing20GiB reserve and current job admission guards remain unchanged. No evidence was deleted. Additional free local storage is required for this scenario. The user permits local disk use as needed without disrupting the OS; read-only host inspection found one512GB physical drive with approximately39.3GB/36.6GiB available and no second local data drive. This authorization does not create more capacity or authorize deleting unrelated files or research evidence. Already-admitted jobs continue under their existing guards. No request-envelope or scientific-scope change follows from this arithmetic.

Reproduce hash/cost/size inspection with a new ignored output path. Free space and current MAPPO size will reflect the new observation time:

```sh
PYTHONDONTWRITEBYTECODE=1 python3 analysis/closed_panel_storage_scenario_v1.py --operations work/five-panel-operations-recheck.json --scenario work/five-panel-storage-recheck.json
```

The original small receipts remain immutable and are the cited observation. The script itself does not check the separate complete-job markers; the subsequent independent closure review is retained in `data/manifests/five_panel_storage_independent_review_v1.json`.
