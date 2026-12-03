# Execution handoff — December 2, 2026

The study is complete through implementation, bounded development, prospective
locks, confirmation, analysis, automated numerical/generative audits, four
empirical figures, the application storyboard, manuscript and delivery checks.
Research computation ran on the authorized RunPod. On December 2 the user
clarified that paper editing, figure production and LaTeX compilation belong
on the local workstation. The current presentation is built locally from saved
results. No conference upload or Git push was made; all commits are on `main`.

## Current paper

[main.tex](paper/main.tex) is the sole LaTeX text source; `references.bib`, all
five figure PDFs and the official Springer class/style are in the same directory.
The title is **From Generative Models to Dispatch Exercises: Configurable
Operators with Auditable Decision Traces**; the running title is **From Generative
Models to Dispatch Exercises**. [main.pdf](paper/main.pdf), the anonymous source
package and the identified package all compile locally to **13 pages**.

All five figures were rendered locally. The four empirical plots use saved
coordinates/summaries and the overview retains its prospectively selected case.
The local pipeline imports no research/model runtime. Scientific files, findings
and manuscript body are unchanged; only the title/running title changed in
`main.tex`. The [local delivery checks](results/extension_v2/local_presentation_verification.json)
pass independently of the archived RunPod scientific checks. Historical generative
reviews retain their old image hashes; no new model review was run.

The [format checks](results/extension_v2/conference_format.json) verify the
unmodified official LNCS 2.25 class/style, embedded Times fonts, print area,
captions and descriptions. Local font versions are recorded. There are no
overfull boxes or unresolved references; the retained amsmath `\vec` compatibility
warning does not affect an equation in this manuscript. All paper dependencies,
PDFs, figure generators and compact plot inputs are included in Git.

Alexander V. Mantzaris is first and corresponding author, followed by Haley
Stinebrickner and James H. Korris. The author confirmed no competing interests.
Identified sources compile with all authors by default; the review PDF stays
anonymous. The directory migration preserved the old rendered text exactly
before font, heading and declaration changes. Scientific findings are unchanged; the local renderer
changes figure bytes, with values and case selection preserved. The 13-page revision condenses prose while preserving the
complete results block, every equation/table/citation, all figure environments
and all numerical tokens; [page-reduction checks](results/extension_v2/page_reduction.json)
record the comparison. Details: [paper layout](docs/paper_format.md).

Current presentation source: the local-title revision on `main` (recorded in
the next artifact-verification commit). The previous RunPod presentation source
was `6a447ae925466263d2300c0faa4b3fd84ecd07bb`; its immutable 28,736,272-byte
supplement remains verified at the durable destination. Its historical paths
and hashes are in
[paper_layout_artifacts.json](results/extension_v2/paper_layout_artifacts.json).
Backup-verification metadata follow the archived presentation source snapshot.
The preceding 14-page source is `844336b7947ab746a9e1147b556d4ebc5724fc79`;
its verified archive remains at the durable destination.
The earlier storyboard revision is `0b6fe3779015c9bb6dd0fa970b6d2571bc5df6be`;
its immutable supplement remains recorded in
[presentation_artifacts.json](results/extension_v2/presentation_artifacts.json).

## Scientific state and limitations

- Scientific source: `d99c1872daf035d0f9544d4f249e7e7da4368ec5`.
- Confirmation protocol:
  `74dc6eca17fe558ab97f0e25c5baf6556689c802fdc6799473fde5edadd2a3c7`;
  lock `e2d97f3` precedes October extraction and confirmation access.
- Fresh inventory: 12,960 exactly replayed episodes, 43,200 snapshot rows,
  24 synthetic worlds in two adapters, 12 October days, 426 extracted observed
  requests/425 retained inputs, 120 selected traces/52 eligible, and 1,024 fresh
  teacher draws. Decisions and service outcomes are simulated.
- Supported: 22.2% lower mean KL distortion than the adjacent exact-target
  comparator; zero tested canonical menu/transport error; 1,200/1,200 injected
  faults rejected; exact numerical cards for 52/52 eligible traces.
- Not established: semantic trace superiority, original fidelity/mixed-data
  improvements, municipal service improvement, or human-training gains. Ministral
  detects 32/48 semantic corruptions and fails its gate. Controls worsen teacher
  fidelity; miss fractions remain near ceiling. Artificial interval-coverage
  validation is limited to four declared problems. Judge disagreement is retained.
- Failures retained: transient NYC HTTP errors, one model-load failure,
  development prompt/calibration failures, truncated/invalid judgments, and
  presentation-check revisions. No failed scientific gate was relabeled.
- All 48,293 model attempts are complete (4,544 extension attempts); recorded
  extension server time is 2,184.97 seconds. Layout work added no model calls.
  Fresh scenario CPU time remains 956.96 seconds. The archived RunPod
  [verification](results/extension_v2/verification.json) includes numerical replay
  of 120 ledgers/247 interventions and a separate-process JSON interface check.

## Artifacts and next command

Current local PDF/source ZIP packages and build logs:
`/home/resort/Documents/ICAISC2027-operator-evidence/local_presentation/delivery/`.
Retained official-source snapshots: sibling `sources/conference_format/`.
The locally produced draft and all of its direct source assets are tracked in
`configurable_operator_models/paper/`. Local environment/cache files are ignored.

Durable research evidence remains under
`/home/resort/Documents/ICAISC2027-operator-evidence/`:

- `study-complete-v1.tar.gz`: SHA256
  `a9f2a3d2e6faf1a955e2bdeabff062427b5eb901d1296a79e5a3eb0cba8e6773`.
- `capability-extension-v2-de600c784441.tar.gz`: SHA256
  `fb6aa85f757e7ea4bb2c21905fa7bed06107c77863a937c310428c24da3def94`.
- Prior RunPod presentation supplements:
  [paper_layout_artifacts.json](results/extension_v2/paper_layout_artifacts.json).

For research reproduction on a new Pod, restore original, extension and relevant
presentation evidence in order. Extract the selected source snapshot into a
fresh directory so historical manuscript fragments cannot contaminate a build.
Research was under `/workspace/operator_models_evidence/extension_v2` and
`/workspace/ICAISC2027/configurable_operator_models`; the container overlay was
not durable. Direct SSH now refuses connections and the old gateway rejected
the available key. Neither connection is needed for local paper work.

The original scientific source is `8a4050f7a5355bcbfcd7cce723b995b7604a5d35`,
protocol `a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
Its manuscript and old multi-file layout remain in Git history and the archive.
Restore its source separately before using first-study reporting scripts.

No further experiment is required for the current scoped claims. No paid
resources were provisioned. The original null results, failed semantic-auditor
gate and limitations remain in the manuscript. Author editing/review and the
previously identified AI-use disclosure remain submission tasks.

Exact next command for a local rebuild of figures, paper and packages:

```bash
cd ~/Documents/repos/ICAISC2027/configurable_operator_models
.runtime/paper/bin/python extension_v2/report_local.py
```

Use `--paper-only` after prose edits to reuse the existing figure files. Initial
presentation-environment setup is in the [README](README.md). Research commands
remain guarded for RunPod; local paper commands never load model checkpoints.
