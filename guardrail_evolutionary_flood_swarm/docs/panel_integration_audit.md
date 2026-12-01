# Real mutation and panel integration audit

The terminal development integration passed independent evidence and accounting checks. All four ordinary episodes and all four recovery continuations scored zero. The one model mutation exactly copied its parent. This demonstrates the measured mutation–evaluation–snapshot continuation path for one genome, not useful mutation, an archive search, descriptor diversity, or task performance.

The retained run is `work/panel_integration/20261201T104807085576Z`, source commit `51ce2e1d2be87f64bf847f26761eb21c3a03f1d4`, contract `private_plan_v3`. Its source digest is `94c1a7d624e7514e27898d14007d249479940309aeb7fda6cf1f485f356f52d8`; parent and returned genome share digest `944ace48cc7e02cbd89cc17e65950c1e30d841b926b069501400b67c9032706e`. The audit loads that frozen package under an isolated import name, rather than using the newer runtime compiler.

| Stage | New physical runtime calls | Valid tasks | Score |
| --- | ---: | ---: | ---: |
| Healthy ordinary, 180 s | 81 | 0 | 0 |
| Partition ordinary, 180 s | 86 | 0 | 0 |
| Fault ordinary, 180 s | 80 | 0 | 0 |
| Mixed ordinary, 180 s | 81 | 0 | 0 |
| Partition snapshot at 60 s, cut 0, 30 s continuation | 18 | 0 | 0 |
| Partition snapshot at 60 s, cut 1, 30 s continuation | 18 | 0 | 0 |
| Mixed snapshot at 120 s, cut 0, 30 s continuation | 15 | 0 | 0 |
| Mixed snapshot at 120 s, cut 1, 30 s continuation | 14 | 0 | 0 |

The ordinary denominator is weight 28 per world. Each probe has four registered tasks of total weight 8, retains the ordinary task bank and uses only the registered probe denominator for recovery. Both cuts at each selector use exactly the same parent snapshot hash. Independent descriptor arithmetic gives quality 0, charged fraction 0.5, type-7 lower-decile recovery 0 and role-switch descriptor 0. The direct driver does not call `Search.run` or insert an archive cell.

Every fork inherits eight pending inference tickets. The 32 branch entries represent repeated counterfactual use of 16 unique parent tickets, not 32 additional model calls. The audit verifies each inherited context and dispatch/completion hash, original response availability, exact first eligible collection tick, and exactly one simulated token debit per branch. Inactive-host responses are terminal-only where recorded. No inherited request ID appears in a branch's new HTTP records. Initial branch ledgers, log prefixes, ancestry, resource counter baselines and deltas match the parent snapshot.

The 393 new runtime requests used 512,061 input and 54,272 output tokens. The separate identity mutation used 290 input and 210 output tokens. Rollouts and forks allocated 962.446786066 GPU seconds; mutation allocated 6.580617800 seconds, for 969.027403866 seconds and 394 physical model requests overall. Dedicated, nonoverlapping telemetry windows use the same verified GPU UUID. The board energy counter delta totals 190,682.528 J. These are allocated GPU wall intervals and board energy, not estimates of per-kernel active compute. CPU process times remain reported measurements.

The audit reconstructs immutable observations and evidence transmission payloads, joins them to network queues by exact serialized byte count, sender, receiver, priority and time, and follows recorded deliveries into gateway stores. It independently checks release/deadline, freshness, distance, modality, distinct sensors and the synthetic truth tolerance. This reproduces zero completed tasks at every stage. It also recompiles every admitted plan against its exact submitted context using the frozen v3 compiler. It does not independently rerun continuous contact physics or packet loss. Credit occupancy is constant at eight in this candidate and verified against every ledger state; the auditor deliberately fails nonconstant cases until event-time accounting is extended.

Reproduce without model requests or engine execution, using a new output path:

```sh
PYTHONDONTWRITEBYTECODE=1 nice -n 10 .venv/bin/python analysis/audit_panel_integration.py --panel work/panel_integration/20261201T104807085576Z --out work/panel_integration/audit-reproduction.json
```

The final compact evidence is `data/manifests/panel_integration_independent_audit.json`, including all inherited ticket availability receipts and the analysis SHA. The audit also verifies exact HTTP bodies and response usage, durable mutation dispatch/terminal records, inference hash chains, candidate artifact hashes, JobStore completion seals, source/genome bindings and telemetry allocation arithmetic. It requires the registered integration configuration to remain byte-identical; if that tracked file changes, reproduce from its recorded source commit. Earlier successful audit output remains in `work/`; no prior evidence was replaced.
