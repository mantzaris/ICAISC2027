# Reduced exploratory manuscript

This source is separate from the preserved original development manuscript. It describes `configs/compact_study_v1.json` and the prospective missing-data clarification. The original confirmatory margins remain untested by this smaller study.

The actual experiments are still running at this checkpoint. `work/compact_reporting_v1/run0` contains the immutable reporting capture. Its queued runner consumes only the complete audited experiment matrix, creates a separate resource census and publication figures, builds and renders the paper, and verifies closed-evidence backups. It leaves visual review explicitly pending. Never label a pending preview as the completed study.

The first two MAPPO checkpoints use 360,000 transitions each, with no additional training. All 1,180,800 transitions actually spent by the stopped three-seed queue remain charged. Search has 36 proposal attempts. Core evaluation has 80 episodes; the complete reduced evaluation has 148 declared rows, including three unavailable Cumberland event rows that never receive fabricated scores.

For an internal layout preview with no experimental outcomes, run from the project directory with a **new** output directory:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/build.py \
  --preview --out work/compact_paper/NEW-PREVIEW
```

The production builder requires the audited results JSON, complete resource census and matching figure manifest. It refuses incomplete outcomes and never substitutes preview content. `build.json` records source/PDF/render hashes and warnings but does not assert visual review. The final PDF must be inspected page by page after every relevant correction. Do not reuse the old development PDF's review receipt.

The official ICAISC 2027 site was rechecked December 1, 2026: submission December 22, approximately 12 pages preferred, double-blind review, anonymized PDF plus non-anonymized source. The deadline timezone is unspecified. Authors and submission packaging remain user responsibilities; nothing is submitted or pushed by these scripts.
