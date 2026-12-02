# Generative evolutionary agentic swarms with embedded guardrails

**The user-authorized reduced exploratory study is complete.** The reviewed [12-page paper](manuscript/compact_storyboard_v3/paper.pdf) contains four multipanel figures, two tables, six equations, two algorithms and two conditional propositions. [Audited aggregate results](data/manifests/compact_study_results_v1.json), [selected policies and frozen matrices](data/manifests/compact_selected_inputs_v1/), and the [visual review receipt](manuscript/compact_storyboard_v3/visual_review.json) accompany it. The earlier full confirmatory protocol remains unfulfilled; this smaller study does not test its margins.

Across eight held-out core worlds, mean weighted completion was GPR-ME 0.205, ordinary QD 0.203, scalar evolution 0.217, fixed LLM 0.232, classical 0.750 and MAPPO 0.560. Both QD methods occupied one archive cell in both cohorts. These findings do not demonstrate useful recovery-guided illumination or a generative advantage. Replication and role-change removals were unexercised; their observed paired differences do not identify those mechanisms. Three of four gauge events had usable data; Cumberland remains explicitly missing.

The reduced design used **36 search attempts instead of 960**, 32 validation episodes and 148 evaluation rows (145 executed episodes and three prospectively unavailable rows). It reused two existing 360,000-transition MAPPO checkpoints with **no further training**. All prior training, failed attempts, original descriptor collapse and unused checkpoints remain retained and charged. The smaller study conditions on its realized policies and worlds and has no population superiority, confidence-interval or power claim.

The compact search, selection and evaluation consumed 25,091 actual model calls, 13.760 GPU allocation hours, and 8.624 MJ of metered GPU-board energy. Its primary evidence inventory is **1.345 GiB**; weights, environment/cache, earlier research, later manuscript files and backup copies are additional and explicitly excluded from that figure. The pinned local RTX 5000 Ada server is stopped; no cloud inference or additional training is needed to use the results. Model weights and raw evidence stay local and ignored. Verified backup receipts describe same-filesystem copies, not off-device protection.

The current paper keeps the proposal-aligned title and includes the selected recorded-episode storyboard as Figure1 on page2. Original search plots remain in the [one-page supplement](manuscript/compact_storyboard_v3/supplement.pdf); all quantitative results are unchanged. Previous reviewed papers remain in their original directories. Verify the current revision and original audited artifacts from this project directory:

```bash
python3 manuscript/compact_storyboard_v3/verify.py --local
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/verify_reviewed_build.py --include-local-evidence
```

For manuscript regeneration and scope boundaries, read [the compact manuscript README](manuscript/compact/README.md), [NEXT_SESSION](NEXT_SESSION.md) and [progress](progress.md). The latest entry supersedes historical running-job notices. [Final completion](data/manifests/compact_study_complete_v1.json) binds the review, costs, process closure and verified backup. Original runtime source captures and failures remain immutable; the disclosed post-closure analyzer repair only distinguishes physical LLM timestamps from reference-clock baseline responses.

Work stays on `main`, with explicit project-only commits. Nothing has been pushed or submitted. The original development manuscript remains unchanged under `manuscript/`; the current illustrated paper is under `manuscript/compact_storyboard_v3/`.
