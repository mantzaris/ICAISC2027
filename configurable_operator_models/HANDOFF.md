# Execution handoff — December 2, 2026

The study is complete through implementation, bounded development, prospective
locks, confirmation, analysis, automated numerical/generative audits, four
empirical figures, the application storyboard, manuscript and delivery checks.
All substantive computation ran on the authorized RunPod. No conference upload
or Git push was made; all commits are on `main`.

## Current paper

[main.tex](paper/main.tex) is the sole LaTeX text source; `references.bib`, all
five figure PDFs and the official Springer class/style are in the same directory.
[main.pdf](paper/main.pdf) is the latest anonymous draft, titled **Configurable
Operator Decision Models for Constructive Test and Evaluation**. Clean builds
of the repository, anonymous and identified source packages are all 13 pages.
The [format checks](results/extension_v2/conference_format.json) verify the
official LNCS 2.25 class/style, Times fonts, print area, captions and descriptions.
ICAISC prefers around 12 pages and publishes no hard maximum. There are no
overfull boxes or unresolved references; the retained amsmath `\vec` compatibility
warning does not affect any equation in this manuscript.

Alexander V. Mantzaris is first and corresponding author, followed by Haley
Stinebrickner and James H. Korris. The author confirmed no competing interests.
Identified sources compile with all authors by default; the review PDF stays
anonymous. The directory migration preserved the old rendered text exactly
before font, heading and declaration changes. Scientific findings and figure
bytes are unchanged. The 13-page revision condenses prose while preserving the
complete results block, every equation/table/citation, all figure environments
and all numerical tokens; [page-reduction checks](results/extension_v2/page_reduction.json)
record the comparison. Details: [paper layout](docs/paper_format.md).

Current presentation source: `6a447ae925466263d2300c0faa4b3fd84ecd07bb`.
Its 28,736,272-byte supplement contains 103 verified entries. The archive, base
dependencies and all four current PDF/source packages have verified durable
SHA256 copies. Locations and hashes are in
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
  Fresh scenario CPU time remains 956.96 seconds. The current
  [verification](results/extension_v2/verification.json) includes numerical replay
  of 120 ledgers/247 interventions and a separate-process JSON interface check.

## Artifacts and next command

Working evidence: `/workspace/operator_models_evidence/extension_v2`.
Current PDF/source ZIP packages: its `delivery/` directory. Official template
snapshots and the small TeX font archives: `sources/conference_format/`.
Durable copies: `/home/resort/Documents/ICAISC2027-operator-evidence/`.
Restore the original archive, then the base extension, then the latest
presentation supplement and its tracked source snapshot:
Extract the latest tracked source snapshot into a fresh source directory so
superseded paper fragments are not mixed into the current build.

- `study-complete-v1.tar.gz`: SHA256
  `a9f2a3d2e6faf1a955e2bdeabff062427b5eb901d1296a79e5a3eb0cba8e6773`.
- `capability-extension-v2-de600c784441.tar.gz`: SHA256
  `fb6aa85f757e7ea4bb2c21905fa7bed06107c77863a937c310428c24da3def94`.
- Latest supplement and four packages: paths, hashes and source commit in
  [paper_layout_artifacts.json](results/extension_v2/paper_layout_artifacts.json).

The original scientific source is `8a4050f7a5355bcbfcd7cce723b995b7604a5d35`,
protocol `a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
Its manuscript and old multi-file layout remain in Git history and the archive.
Restore its source separately before using first-study reporting scripts.

No experiment or audit driver remains active. The public model cache is empty;
irreplaceable evidence, fitted checkpoints and runtimes remain outside Git.
No paid resources were provisioned. Exact next command on the existing Pod
(verification only, no new model sampling):

```bash
cd /workspace/ICAISC2027/configurable_operator_models
/workspace/operator_models_runtime/bin/python extension_v2/report_verify.py
```

SSH: `root@213.192.2.89`, port `40130`, `~/.ssh/id_rsa`; session host file
`/tmp/runpod-ssh.seUm8b/known_hosts`.
