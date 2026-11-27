# Human guided collection through adaptive evidence graphs

This project develops an ICAISC 2027 paper on how an analyst can contribute report-derived domain knowledge to collection orchestration. A linked network diagram and ranked list let the analyst inspect evidence, annotate nodes and relationships, challenge assumptions, and change which observation the system requests next.

**Both studies are complete and validated.** The five follow-up runs completed **28,945 rollouts**; independent audit and exact replay passed **347,340 decisions** and **79,514 actor/checker inputs**, with zero numerical discrepancy. Fresh entailment execution checked all 1,148 distinct pairs without changing any of 34,671 recorded acceptance decisions. The [follow-up report](followup/results/study_summary.md) separates its results from the first stage. Its protocol was frozen and committed as `086d73e` before evaluation; the [analysis specification](followup/analysis_plan.md) and [checkpoints](followup/progress.md) preserve that sequence. No test-based retuning was performed. The revised anonymous/named main manuscripts each have 13 pages; the supplement has 31.

The new **influence-weighted predictive verification (IPV)** equation combines target information gain with report-deletion predictive disagreement weighted by squared target influence. Its boundedness and zero cases are proved; its .005 Brier-improvement margins are ruled out in both follow-up cohorts. State-dependent agent review remains inconclusive. A secondary Phi synthetic comparison supports semantic gating (.08784 to .07405 Brier loss, Holm-adjusted p=.0244); native gating and graph-over-list advantages are not established. Human performance has not been measured.

**Preserved first stage:** Its **27 GPU evaluation runs and 26,427 rollouts** passed independent audit and full numerical replay across **317,124 decisions** and **91,893 actor inputs**, with zero numerical error and no resource violations. The [first-stage report](results/study_summary.md) records native improvement against the preselected Agentic comparator, failed useful-synthetic and contraction-equation margins, and the unsupported joint claim. Superiority over automatic native annotation was not established. Its protocol was frozen before evaluation at 20:30 UTC on November 26, 2026. The follow-up changes the target and collection schedule, so the stages are not a direct before/after accuracy comparison.

**Working paper title:** Human-Guided Collection Orchestration with Report-Grounded Graph Annotations

Start with the [research plan](research_plan.md). The [bibliography](references.bib) contains the foundational paper, related interaction research, official topic and conference sources, and dataset references.

The [local workbench](interface/README.md) supports report citations, typed annotations, score previews, feasible collection choices, linked graph/list inspection and GEXF export. The [manuscript source](paper/main.tex) defaults to anonymous submission; the named author list is maintained separately.

Review files are generated under `artifacts/submission/` and excluded from Git:

- [Anonymous main paper](artifacts/submission/ICAISC2027_anonymous.pdf)
- [Named author version](artifacts/submission/ICAISC2027_named.pdf)
- [Anonymous supplement](artifacts/submission/supplement_anonymous.pdf)
- [Named manuscript source ZIP](artifacts/submission/ICAISC2027_named_source.zip)

The named version lists Alexander V. Mantzaris, Haley Stinebrickner and James H. Korris, with Korris at Creative Technologies Inc. The author retains submission and publication decisions; see [delivery notes](docs/submission_notes.md).

The original [exact reproduction archive](artifacts/exact_reproduction.tar.gz) is **395.7 MB**, ignored by Git, and retained unchanged locally and on the authorized Pod. All **99,541 evidence files** passed checksum verification on both copies; see the [inventory](runtime/artifact_inventory.json) and [local verification](results/archive_verification_local.json). The separate [follow-up archive](artifacts/followup_exact_reproduction.tar.gz) is **492.1 MB**; all **136,363 evidence files** passed verification on both machines, with matching archive hashes. Its [inventory](followup/artifact_inventory.json), [local check](followup/results/archive_verification_local.json) and [reproduction guide](followup/REPRODUCE.md) document the snapshot. Model weights and environments are excluded. Post-snapshot transfer/completion records remain alongside the archive in the repository.

All study-owned queue, monitor, workbench and GPU jobs have stopped. **The Pod itself remains running.** Both stages and delivery completed within the original 28-hour limit; [session metadata](followup/session.json) records the elapsed time. Nothing has been submitted or pushed.

The revised main manuscript has four figures, including two expanded development provenance networks, each with **36 nodes**: [synthetic diagram, 66 links](figures/network_followup_synthetic.pdf) ([GEXF](figures/network_followup_synthetic.gexf)) and [native diagram, 62 links](figures/network_followup_native.pdf) ([GEXF](figures/network_followup_native.gexf)). Their [provenance manifest](followup/results/network_figures.json) records fixed development identifiers and checksums. These publication views expand the recorded history; the agent experiments use the compact graph representation described in the methods. The revised human workbench passed seventeen scripted browser checks, without claiming participant evaluation.

Primary numerical sensor calculations execute on CUDA. Report interpretation and sequential analyst substitution use frozen generative models. An early generated probability table failed a hypothetical consistency check and remains a separately labeled control. Model weights, original data, full rollouts and the exact reproduction archive are excluded from Git. The archive preserves original bytes and saved generations; [reproduction instructions](REPRODUCE.md) explain verification and replay. All source commits remain on `main`; pushing is manual.

The proposed contribution combines:

- Adaptive event networks extending [Mantzaris et al. (2019)](https://link.springer.com/article/10.1186/s40537-019-0187-2), with synchronized graph, evidence, and collection-option views.
- Generative AI that interprets reports, proposes structured hypotheses, and serves as the experimental analyst substitute.
- A proposed new acquisition equation that values both information about the task and opportunities to check influential analyst annotations.
- GPU computation for model inference, graph construction, probabilistic updates, candidate scoring, simulation, and statistical analysis.
- Paired synthetic experiments and a real-data replay combining river measurements, weather observations, and contemporaneous forecast discussions.

The first-stage falsifiable target was a **0.02 terminal Brier reduction**, with a separate .01 contraction-equation target. The follow-up prospectively tests **.005 reductions** for IPV versus matched EIG and for agent review versus shared extraction, separately on synthetic and native data. Four primary contrasts use 98.75% cluster-bootstrap intervals; all 61 secondary contrasts remain visible with Holm correction. The new evaluation uses 512 synthetic worlds in three report conditions and 257 fresh 2026 native cases, with thirteen main arms, exact-text controls and a second model.

The intended interface serves a human operator. Experiments initially substitute a frozen reasoning agent with the same permitted observations and actions. Those experiments can establish properties of the intervention mechanism; human usability, cognitive workload, and trust remain questions for a later human study.

This is a sibling of [metacognitive_collection](../metacognitive_collection/README.md). That project supplies useful collection and replay infrastructure, but its completed results are not evidence for this new method.

DARPA topic [DPA27BZ02-DV002](https://www.darpa.mil/research/programs/amcom-di) explicitly limits operator interaction to mission entry and exit. During-mission intervention is therefore an intentional research extension. The plan includes a pre-mission-only mode to distinguish that extension from the topic's specified interaction model.

The official [ICAISC 2027 instructions](https://icaisc.eu/) list **December 22, 2026** for paper submission. The [SBIR opportunity](https://www.darpa.mil/work-with-us/opportunities/dpa27bz02-dv002) closes **January 6, 2027, at noon ET**. These are separate deadlines; the plan works backward from the conference date.
