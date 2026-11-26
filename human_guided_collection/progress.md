# Study execution checkpoints

Execution authorized November 26, 2026. All commits stay on main; the user handles pushing.

The execution clock began at **2026-11-26 18:13:07 UTC**. The absolute 28-hour deadline is **2026-11-27 22:13:07 UTC**. Research claims will follow measured outcomes, including failed hypotheses. Long jobs must check this deadline, save partial checkpoints, and exit before it.

## Checkpoint 0

- Reviewed the research plan and existing autonomous study.
- Confirmed main branch and no tracked modifications.
- Confirmed direct SSH access to the authorized RunPod.
- Pod: NVIDIA RTX 6000 Ada, 49,140 MiB reported VRAM, Python 3.12.3.
- Local disk has about 2.4 GB free. Store raw data, weights, environments, and full runs on the Pod; copy only compact evidence and manuscript assets locally.
- Next: install a bounded CUDA environment, verify native report/measurement availability, and record any prospective protocol refinements before held-out evaluation.

## Execution budget

| Elapsed target | Milestone |
| --- | --- |
| 0–2 hours | Data and CUDA feasibility; source provenance |
| 2–6 hours | Numerical method, generative operator, interface, scientific checks |
| 6–8 hours | Disjoint development, scope freeze, runtime estimate |
| 8–20 hours | Paired evaluations and required ablations |
| 20–26 hours | Analysis, replay, manuscript, figure and source validation |
| 26–28 hours | Final archive manifests, compact commits, delivery |

These are upper scheduling targets, not a requirement to wait. Reduce exploratory runs before weakening the core comparisons.
