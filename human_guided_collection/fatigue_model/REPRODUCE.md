# Reproduce the conditional fatigue-load model

This separately locked post-hoc analysis uses saved task features. It does not
retrain agents, rerun policies, fit human parameters or reset the original study
deadline. The model tests conditional effort assumptions; it does not establish
that operators experienced less cognitive fatigue.

Restore `artifacts/fatigue_model_exact_reproduction.tar.gz` in a separate working
directory, after checking it against [the compact manifest](artifact_inventory.json):

```bash
python3 -m runtime.verify_archive artifacts/fatigue_model_exact_reproduction.tar.gz \
  --manifest fatigue_model/artifact_inventory.json
python3 -m fatigue_model.package_checks
```

The archive includes all four compact input files, their extraction manifests,
the locked model and analysis, complete GPU grid, figures, tables and manuscript
bundle. These suffice to rerun this model. For the upstream extraction from raw
trajectories, restore the separately verified [attention diagnostics archive](../attention_metrics/REPRODUCE.md)
and its immutable third-stage base archive. The previous four archives remain
unchanged; no weights or Python environments are included.

In a separate restoration directory with PyTorch and an available CUDA device:

```bash
python -m unittest fatigue_model.test_model -v
python -m fatigue_model.analyze
python -m fatigue_model.present
python -m fatigue_model.package_checks
```

The recorded execution used Python 3.12, PyTorch 2.8 with CUDA 12.8 and an RTX
6000 Ada. Rendering uses Matplotlib and Ghostscript on CPU; model reductions,
the 12,915-setting sensitivity grid and cluster resampling run on CUDA.
Do not rerun either freeze entry point or any original policy evaluation.
Fresh timestamps and serialization metadata can change file hashes on reruns;
the original archive is the immutable record. Compare numerical outputs as well
as the frozen input and source hashes.

All 24 contrasts, the convex-effort counterexample and the high-rejection-cost
reversal remain reported. Expected accumulation curves are analytic transforms
of observed proxy means, not independent psychological evidence. Common
retention changes their scale but not the relative expected incremental load.
Use the full sensitivity results rather than interpreting grid frequency as a
probability of human benefit. The manuscript source ZIP independently builds
the named paper and anonymous supplement; the repository defaults to anonymous
main-paper authors. No push, submission or fresh compute allocation occurs.
