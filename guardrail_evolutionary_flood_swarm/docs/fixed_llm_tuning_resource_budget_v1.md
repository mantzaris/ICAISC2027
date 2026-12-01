# Fixed-LLM tuning resource assessment

This is a prospective resource assessment, not launch approval or an adequacy result. The original reviewed factorial config and paper remain unchanged. `configs/development_request_reserve_v1.json` allocates 13,824 possible calls to the complete 144-episode grid, separately from descriptor evaluation. No calls were made by this audit. Its inputs, measurements, and limitations are retained in `data/manifests/fixed_llm_tuning_resource_audit_v1.json`; `analysis/audit_fixed_llm_resource_budget.py` reproduces the calculation using closed development streams and a timestamped snapshot of active training file sizes.

## Serving allocation

The 12 closed measured-wall timing cases made 1,070 calls in 2,163.208213 allocated GPU seconds. Their episode intervals range from 180.202 to 180.304 seconds. Repeating their mean duration for 144 episodes gives 7.210694 GPU hours. This is an original-retrieval v4 reference scenario, not a measurement of the six new factorial candidates. The complete grid has a 7.2-hour nominal horizon, with up to 53,968,896 input and 2,654,208 output tokens under the request/token ceilings; these are caps, not expected consumption.

A 51,840-second (14.4-hour) **admission budget** matches 144 existing reservations of 360 seconds each. Keep the full grid, paired seeds, output cap, concurrency two, and actual measured-wall timing. Stop admitting at an episode boundary if the reservation would exceed the declared GPU allocation, a controlled stop is requested, or disk falls below the 20 GiB guard. A partial grid yields no selected prompt. An admitted episode drains its calls; the 180-second HTTP timeout excludes thread-pool waiting, so neither a 360-second reservation nor the aggregate admission ceiling is a hard execution timeout. Setup and server-idle intervals require separate accounting. Failed or unknown attempts remain charged and block implicit retries.

Run tuning only after descriptor evaluation has closed and its costs, artifacts, and disk use have been reconciled. The allocation ledger alone does not launch either stage. A new allocated launch config can bind the ledger and this receipt without changing the reviewed unallocated design.

## Storage measurements and scenarios

All seven existing timing streams were sized as independent level-six gzip members, preserving every original record. The tuning writer also retains an uncompressed hash-chained inference journal and credit ledger. The journal estimate counts the actual context, request contract, and response sizes plus 4,096 bytes per request for envelopes/receipts; it is an explicitly estimated journal, not invented journal evidence. A 512 KiB per-episode allowance covers metadata and initialization differences, and 4 MiB covers the common source/declaration bundle.

| Storage scenario | Primary GiB |
|---|---:|
| 144 episodes at the measured mean sizes | 0.388 |
| 144 episodes at the largest observed case size | 0.410 |
| Half the candidates have three times the raw/lifecycle/journal sizes | 0.618 |
| Recommended working allowance | 1.000 |

The threefold expansion is a sensitivity scenario for the 24/24/8 retrieval candidates. It is not a size bound: different policy behavior can change observations, messages, schemas, and trajectories; prompt token caps do not directly bound schema JSON bytes. Reserve an additional 1 GiB for a verified lossless backup. Preserve existing evidence; do not rewrite or delete earlier streams to fit this stage.

At the recorded snapshot, free space was 37.097 GiB. The active three MAPPO seeds had 251 closed episodes and 0.412 GiB already written. Their mean completed-episode size projects the five full seeds to 9.044 GiB, close to the earlier 9.034 GiB forecast. The larger forecast less already-written bytes leaves 8.632 GiB of projected primary growth. These file-size rates are estimates; later policies and the two queued seeds remain unmeasured.

After the 20 GiB reserve, remaining MAPPO primary growth, and both tuning copies, 6.465 GiB remains. A conservative **full byte-copy** MAPPO backup would exceed that headroom by 2.569 GiB. A different, lossless compressed-backup scenario—first/middle/latest closed episode from each running seed, individually gzipped with a tar allowance—projects 5.113 GiB and leaves 1.352 GiB before descriptor evidence and all other growth. This is not a completed full backup, and existing partial backups are conservatively not subtracted from the future full-archive allowance. Current backup archives and active primary files already reduce the observed free-space figure.

Thus this tuning stage has a practical local allowance, but the combined full-study storage gate is **not established**. Recheck disk and descriptor growth before launch; retain episode/update admission guards throughout both training and tuning. A compressed archive must be verified byte-for-byte against its selected closed sources. All mentioned backups are on the same filesystem and provide no off-device disaster protection. The guard is an admission threshold, not a guarantee that free space cannot dip slightly below it while already-admitted work finishes.
