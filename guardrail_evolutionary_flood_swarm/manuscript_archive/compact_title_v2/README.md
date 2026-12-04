# Proposal-aligned paper title revision

This manuscript revises the title to **Generative Evolutionary Agentic Swarms with Embedded Guardrail Enforcers for Civilian Flood Monitoring**, following the working title in `research_plan.md` and the user's request to remove the small-budget wording. The running title is **Generative Swarms with Embedded Guardrails**. The earlier reviewed paper remains unchanged under `manuscript/compact/`.

The title retains the proposal's generative, evolutionary, swarm and guardrail themes. It omits the unexercised self-replication claim and does not claim successful resilience improvements. The reduced exploratory design and all limitations remain in the abstract and methods. Numerical results, figures, analysis and experiment bytes are unchanged.

Build from the project directory into a new ignored folder:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/build.py \
  --source-dir manuscript/compact_title_v2 \
  --results data/manifests/compact_study_results_v1.json \
  --resources work/compact_reporting_v1/run2/resource_census.json \
  --figures figures/compact_publication_v3 \
  --out work/compact_paper/NEW-TITLE-BUILD
```

The final revision receipt records the new PDF and page review. Rebuilding requires review of the new PDF bytes. No new inference, training, policy selection or experiment is involved. A prospective anecdotal illustration is separate until its evidence and presentation are verified.
