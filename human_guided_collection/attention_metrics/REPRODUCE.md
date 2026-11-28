# Reproduce the additional attention diagnostics

This is a post-hoc saved-trace analysis, requested after the original study
window closed. It requires no new LLM inference or policy trajectories.
The original three protocols, archives and primary results remain unchanged.

1. Follow the [third-stage restoration guide](../repair/REPRODUCE.md) to restore
   `artifacts/repair_exact_reproduction.tar.gz`. Its SHA-256 is
   `fb6f16244b84644f87cb2e24da0ef4b0bd95ce851dae05db15987cb51581def9`.
   It contains the original raw sources, audited native cache, report
   interpretations and complete trajectory chunks. Verify it before extraction.
2. Restore this revision's code and the separately ignored
   `artifacts/attention_metrics_exact_reproduction.tar.gz`, verified against
   [the compact manifest](artifact_inventory.json). The small supplement includes
   all four per-episode metric files, complete results and the current paper.
   The named source ZIP can also independently rebuild both PDFs and supplement.
3. In `human_guided_collection`, with the existing CUDA Python environment, run:

   ```bash
   source runtime/env.sh
   .venv/bin/python -m unittest attention_metrics.test_metrics -v
   .venv/bin/python -m attention_metrics.analyze
   ```

   Do not run `repair.run`, `repair.generate`, either freeze entry point or a
   development-selection stage. Those belong to the closed original experiment.
   `attention_metrics.analyze` only reads immutable original trajectories and
   recomputes the nine diagnostics and their specified cluster inference.
   It checks the native cache before calling the original input reconstruction
   function, preventing a changed inventory from being written.
4. With Matplotlib and Ghostscript available, render with
   `python3 -m attention_metrics.present`, inspect all contrasts, and
   run `python3 -m attention_metrics.package_checks`. Rendering is CPU work;
   scientific posterior calculations, metric reductions and resampling require
   CUDA. These commands are intended for a separate restoration directory:
   result timestamps and gzip/PDF timestamps may change on rerun.

The analysis lock is an audit record, not a claim of prospective preregistration.
The known original results were already available. All 54 raw tests remain in
the recorded family, including three native forecast-movement tests detecting
floating-point roundoff. The later reporting rule uses a 1e-12 numerical floor
for display/interpretation and undefined ratios; it does not change raw tests,
the original primary claim or the acquisition policy.

Verify the small archive without CUDA or extraction:

```bash
python3 -m runtime.verify_archive artifacts/attention_metrics_exact_reproduction.tar.gz \
  --manifest attention_metrics/artifact_inventory.json
```

No publication, push, model download or new paid compute allocation is performed
by these reproduction instructions. CUDA recomputation uses an already available
device. Human fatigue, workload and visual clutter were not measured.
