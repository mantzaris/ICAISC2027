# Self-contained paper with the private-memory extension

Completed December 3, 2026. `paper.pdf` is the reviewed 15-page single document, including the original recorded host-failure storyboard, five figures, three tables, seven equations, two algorithms, two conditional propositions and fourteen references. No research supplement is needed. The earlier reviewed 13-page paper and every original figure remain preserved.

All 72 primary memory episodes were independently audited. Means for current/no retrieval/greedy/evidence sets are 0.238/0.423/0.369/0.383. The primary evidence-set-minus-greedy contrast is +0.013889, with 9/4/5 positive/zero/negative paired realizations. There were zero live joint-set advantage opportunities; the intended mechanism was not demonstrated. The synthetic selector exceeded greedy in 17/128 constructed views, which are not swarm-performance evidence.

The outcome-blind timing-race recovery retained 64 original-source episodes and ran eight corrected-source episodes, using one version within each four-arm block. Three superseded completions and one failed partial attempt remain retained and charged. All 76 attempts used 6,926 calls, 3.801 allocation hours, 2.288 MJ measured GPU-board energy and 0.166 GiB of retained run evidence. No new training was performed. Shared weights/environment, earlier evidence and reporting/backup copies are excluded from that storage figure.

Build from the audited inputs using a fresh work directory:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/memory_selfcontained_v1/build.py \
  --out work/memory_reporting_v1/new-build \
  --results data/manifests/compact_study_results_v1.json \
  --resources work/compact_reporting_v1/run2/resource_census.json \
  --figures figures/compact_selfcontained_v5 \
  --memory-results data/manifests/memory_study_results_v1.json \
  --memory-resources work/memory_reporting_v1/run1/resource_census.json \
  --memory-figures figures/memory_study_v1
```

Verify the reviewed PDF, all aggregate arithmetic, retained pages and complete raw-run census:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/memory_selfcontained_v1/verify.py --local
```

The portable source archive under `work/memory_reporting_v1/portable0/` independently rebuilds all 15 page images and extracted text identically. Its receipt is `portable_rebuild.json`. `visual_review.json` binds every reviewed artifact and records the all-page inspection, including image-identical pages from the preceding layout review.

The official ICAISC instructions were checked December 3, 2026: they prefer around twelve pages, without a stated hard maximum. This complete 15-page document exceeds that preference. Author identities remain placeholders; non-anonymized sources and submission remain the authors' responsibility. The original confirmatory experiment remains unfulfilled. No upload, push or submission was performed.
