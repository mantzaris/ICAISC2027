# Generative evolutionary agentic swarms with embedded guardrails

[Current paper](manuscript/main.pdf) · [LaTeX source](manuscript/main.tex) · [Bibliography](manuscript/references.bib) · [Named LaTeX source ZIP](manuscript/named-source.zip) · [Study results ZIP](submission/study-results.zip)

The four figure PDFs sit beside the source. To rebuild `main.pdf` and keep temporary files in `work/`, run this command from `manuscript/`.

```sh
latexmk -pdf -emulate-aux-dir -auxdir=../work/latex main.tex
```

For ICAISC, use the anonymous review PDF and the named source ZIP. The separate study results ZIP contains the episode records for both studies, their pilots and controls, the deadline analysis and the code and data used to redraw all four figures.

The author list is in comments below the anonymous header in `main.tex`. The [ICAISC author requirements](docs/conference_requirements.md) describe the review PDF and the separate named source package.

Earlier manuscripts and build records are in [the archive](manuscript_archive/). The historical commands below use the original layout at commit `7196abc`.

## Earlier reduced exploratory study

**The user-authorized reduced exploratory study is complete.** The reviewed [13-page self-contained paper](manuscript_archive/compact_selfcontained_v4/paper.pdf) contains five multipanel figures, two tables, six equations, two algorithms and two conditional propositions. [Audited aggregate results](data/manifests/compact_study_results_v1.json), [selected policies and frozen matrices](data/manifests/compact_selected_inputs_v1/), and the [visual review receipt](manuscript_archive/compact_selfcontained_v4/visual_review.json) accompany it. The earlier full confirmatory protocol remains unfulfilled; this smaller study does not test its margins.

Across eight held-out core worlds, mean weighted completion was GPR-ME 0.205, ordinary QD 0.203, scalar evolution 0.217, fixed LLM 0.232, classical 0.750 and MAPPO 0.560. Both QD methods occupied one archive cell in both cohorts. These findings do not demonstrate useful recovery-guided illumination or a generative advantage. Replication and role-change removals were unexercised; their observed paired differences do not identify those mechanisms. Three of four gauge events had usable data; Cumberland remains explicitly missing.

The reduced design used **36 search attempts instead of 960**, 32 validation episodes and 148 evaluation rows (145 executed episodes and three prospectively unavailable rows). It reused two existing 360,000-transition MAPPO checkpoints with **no further training**. All prior training, failed attempts, original descriptor collapse and unused checkpoints remain retained and charged. The smaller study conditions on its realized policies and worlds and has no population superiority, confidence-interval or power claim.

The compact search, selection and evaluation consumed 25,091 actual model calls, 13.760 GPU allocation hours, and 8.624 MJ of metered GPU-board energy. Its primary evidence inventory is **1.345 GiB**; weights, environment/cache, earlier research, later manuscript files and backup copies are additional and explicitly excluded from that figure. The pinned local RTX 5000 Ada server is stopped; no cloud inference or additional training is needed to use the results. Model weights and raw evidence stay local and ignored. Verified backup receipts describe same-filesystem copies, not off-device protection.

The reduced-study paper keeps the proposal-aligned title and includes the selected recorded-episode storyboard as Figure 1 on page 2. The original search plots are now Figure 2 on page 9 in the same PDF; no separate supplement is required. All numerical results and figure images are unchanged. ICAISC's published instructions prefer around 12 pages but give no explicit research-supplement policy; see [the verified requirements](docs/conference_requirements.md). The integrated version is 13 pages including references, with no reduced fonts or omitted results. Previous reviewed papers and the former supplement remain preserved. At commit `7196abc`, the following commands verify that revision and its audited artifacts.

```bash
python3 manuscript/compact_selfcontained_v4/verify.py --local
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/verify_reviewed_build.py --include-local-evidence
```

For manuscript regeneration and scope boundaries, read [the compact manuscript README](manuscript_archive/compact/README.md), [NEXT_SESSION](NEXT_SESSION.md) and [progress](progress.md). The latest entry supersedes historical running-job notices. [Final completion](data/manifests/compact_study_complete_v1.json) binds the review, costs, process closure and verified backup. Original runtime source captures and failures remain immutable; the disclosed post-closure analyzer repair only distinguishes physical LLM timestamps from reference-clock baseline responses.

Conference submission is handled by the authors.
