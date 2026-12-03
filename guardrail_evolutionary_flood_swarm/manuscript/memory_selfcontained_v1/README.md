# Self-contained paper with the private-memory extension

Status: reporting implementation prepared while the prospectively frozen 72-row live study runs. No completed new-results paper exists yet. Preview builds are visibly incomplete and are retained only under project work/. The earlier reviewed 13-page paper remains unchanged.

The result writer requires both the complete original analysis and the independently audited 72-episode memory result, a closed resource census and verified figure manifests. Its six figures, three tables, methods, conditional propositions, equations, references and actual episode storyboard are intended for one PDF. The 128 constructed static-memory cases remain explicitly separate from live swarm evidence; no supplemental document is required for the scientific narrative.

Build after closure, using a fresh project work directory:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/memory_selfcontained_v1/build.py \
  --out work/memory_reporting_v1/paper0 \
  --results data/manifests/compact_study_results_v1.json \
  --resources work/compact_reporting_v1/run2/resource_census.json \
  --figures figures/compact_selfcontained_v5 \
  --memory-results work/memory_evaluation_v1/run0/measurements/analysis/results.json \
  --memory-resources work/memory_reporting_v1/run0/resource_census.json \
  --memory-figures work/memory_reporting_v1/run0/figures
```

The build renders every page but does not claim visual review. Final delivery requires reviewing all pages, verifying numerical/figure bindings, making a verified closed-evidence backup and recording those artifacts. Earlier evidence is not overwritten. The conference prefers around twelve pages; the integrated final length must be inspected. Nothing is submitted or pushed.
