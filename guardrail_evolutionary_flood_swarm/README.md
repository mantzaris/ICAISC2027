# Generative Partition-Recoverability MAP-Elites for flood monitoring

**Research incomplete; protocol not frozen.** The current prototype passes 170 tests and has run a pinned local Qwen3-8B BF16 pilot: 1,000 mixed requests plus seven real 8/16/24-body episodes. All seven generative episodes completed zero tasks; an independently audited, untuned conventional feasibility check completed 14/16, 14/16 and 15/16 on the same development worlds. These are development observations, not registered comparative results.

Start with [progress](progress.md) for exact costs, failures, artifacts, job IDs and resume commands, then [NEXT_SESSION](NEXT_SESSION.md) and the [GPR-ME integration handoff](docs/gprme_integration_handoff.md). The [implementation audit](docs/implementation_audit.md) separates completed work from remaining scientific gates.

Implemented components include executable typed genomes, private state, asynchronous plans, trusted observation identities, bounded software credits, shared obstacle routing/braking, durable evidence streams, local serving provenance and telemetry. Full-state recovery forks/search integration, tuned baselines/MAPPO, external replay, independent physics validation and confirmatory experiments remain unfinished.

The [local execution plan](local_gpu_execution_plan.md) uses only the connected RTX 5000 Ada 32 GB, selected by UUID. The measured configuration is BF16, two concurrent requests, 4,096 total context and CPU physics; no Quadro/cloud inference was used. The server is stopped. The full study's 650,000-request envelope has no measured complete RTX forecast.

The reviewed 14-page manuscript and four development figure bundles are under `manuscript/` and `figures/`. They retain failed outcomes and missing confirmatory claims. Read the current build/visual audit before using the PDF; it is not submission-ready. All raw attempts are ignored, checksum-audited and retained with a verified same-filesystem second copy; weights, caches and environments stay out of Git.

From the repository root:

```bash
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=guardrail_evolutionary_flood_swarm/src \
guardrail_evolutionary_flood_swarm/.venv/bin/python -m unittest discover \
  -s guardrail_evolutionary_flood_swarm/tests -q
```

Work on `main`, preserve unrelated projects, stage explicit files, and do not push or submit. Historical 74-test/12-episode reference evidence remains unchanged and is re-audited using its exact recorded source.
