# Execution handoff — December 2, 2026

Implementation, bounded development, protocol freezes, experiments, analysis,
numerical/generative audits and manuscript preparation are complete. Research
ran on RunPod. The user clarified that paper editing, figure production and
LaTeX compilation run locally. All commits are on `main`; nothing was pushed
or submitted, and no paid resource was provisioned.

## Current paper

Presentation source: `50f61289ad5c6a26f61999136c192abe296ad4be`.

**From Generative Models to Dispatch Exercises: Configurable Operators with
Auditable Decision Traces** is compiled in [main.pdf](paper/main.pdf).
Both anonymous and identified versions are **13 pages**. [main.tex](paper/main.tex)
is the sole LaTeX text source; its bibliography, five figure PDFs and official
Springer class/style are alongside it. All 11 paper files are tracked in Git.
A clean build using only those committed files reproduces the current PDF text.

All five figures were rendered locally from saved results. Scientific sources,
findings, case selection and manuscript body are unchanged; only the title and
running title changed in `main.tex`. The local pipeline loads no model checkpoints
and runs no experiments. Its [delivery verification](results/extension_v2/local_presentation_verification.json)
and [format checks](results/extension_v2/conference_format.json) pass. The official
LNCS 2.25 files are unmodified, Times fonts are embedded, all references resolve,
and there are no overfull boxes. The unused amsmath `\vec` compatibility warning
remains. Historical generative reviews retain their original image hashes.

Alexander V. Mantzaris is first/corresponding author, followed by Haley Stinebrickner
and James H. Korris. No competing interests were confirmed. Review output remains
anonymous; identified sources enable the supplied author block by default.
Author editing/review and the previously identified AI-use disclosure remain
submission tasks. See [paper format details](docs/paper_format.md).

## Scientific state

- Extension scientific source: `d99c1872daf035d0f9544d4f249e7e7da4368ec5`.
- Extension protocol: `74dc6eca17fe558ab97f0e25c5baf6556689c802fdc6799473fde5edadd2a3c7`;
  lock `e2d97f3` preceded October extraction and confirmation access.
- Original scientific source: `8a4050f7a5355bcbfcd7cce723b995b7604a5d35`;
  protocol `a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
- Fresh inventory: 12,960 exactly replayed episodes; 43,200 snapshots;
  24 synthetic worlds/two adapters; 12 October days; 426 observed requests,
  425 retained inputs; 120 selected traces/52 eligible; 1,024 teacher draws.
  Decisions, service and outcomes are simulated.
- Supported: 22.2% lower KL distortion than the matched adjacent comparator;
  zero tested canonical menu/transport error; 1,200/1,200 faults rejected;
  numerical evidence cards for 52/52 eligible traces.
- Not established: semantic trace superiority, original fidelity/mixed-data
  improvements, municipal service gains or human learning. Ministral detects
  32/48 semantic corruptions and fails its gate. Controls worsen teacher
  fidelity; service misses remain near ceiling. Coverage validation is limited
  to four artificial problems. All judge disagreement and null results remain.
- Failures retained: NYC HTTP errors, one model-load failure, development
  prompt/calibration failures, truncated/invalid judgments and presentation
  revisions. No failed gate was relabeled.
- All 48,293 model attempts are complete (4,544 extension); layout work added
  none. Extension server time was 2,184.97 seconds; scenario CPU time 956.96
  seconds. Archived [RunPod verification](results/extension_v2/verification.json)
  includes 120 ledgers/247 interventions and the JSON-interface replay check.

## Artifacts and exact next command

Durable root: `/home/resort/Documents/ICAISC2027-operator-evidence/`.
Current immutable supplement: `capability-local-paper-50f61289ad5c.tar.gz`
(5,658,467 bytes, 18 entries, SHA256
`8973aa61ec0789b0b4e838f16355e7326485c9024f6ed1e31b257ef69aba5ceb`).
Four verified PDF/source packages are in `presentation-50f61289ad5c/`.
The [local artifact manifest](results/extension_v2/local_presentation_artifacts.json)
records their hashes, the source snapshot and the clean committed-file build.

Editable delivery copies, logs and retained publisher snapshots are in
`local_presentation/`. Raw research remains in `study-complete-v1.tar.gz` and
`capability-extension-v2-de600c784441.tar.gz`; prior presentation supplements
remain documented in [paper_layout_artifacts.json](results/extension_v2/paper_layout_artifacts.json).
Restore those archives and the appropriate source snapshot into fresh directories
for research reproduction on a new Pod. The former `/workspace` was ephemeral.
Direct SSH now refuses connections and the old gateway rejected the key; paper
work needs neither connection. No further study is required for current claims.

To rebuild all figures and the paper locally:

```bash
cd ~/Documents/repos/ICAISC2027/configurable_operator_models
.runtime/paper/bin/python extension_v2/report_local.py
```

Use `--paper-only` after prose edits to reuse the figures. Initial environment
setup is in the [README](README.md). Keep datasets, raw generations, checkpoints,
trajectories, build logs and source ZIPs outside Git. Push manually when ready.
