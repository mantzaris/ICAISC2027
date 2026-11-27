# Human guided collection through adaptive evidence graphs

This project develops an ICAISC 2027 paper on how an analyst can contribute report-derived domain knowledge to collection orchestration. A linked network diagram and ranked list let the analyst inspect evidence, annotate nodes and relationships, challenge assumptions, and change which observation the system requests next.

**Status:** Both main GPU evaluation cohorts are complete; registered controls and full replay are continuing. The [frozen primary analysis](results/primary_analysis.json) supports the native improvement against the preselected Agentic comparator, rules out the useful-synthetic improvement margin, and rules out the new equation's misleading-report target. The joint improvement claim is therefore not supported. The protocol was frozen at 20:30 UTC on November 26, 2026, with verification weight 1.0 and Automatic as the synthetic comparator. The immutable [registry](protocol.json) contains all 27 evaluation runs and 26,427 episode-method rollouts. Follow the [checkpoints](progress.md), [prospective refinements](docs/prospective_refinements.md), and [analysis specification](docs/analysis_plan.md).

**Working paper title:** Human-Guided Collection Orchestration with Report-Grounded Graph Annotations

Start with the [research plan](research_plan.md). The [bibliography](references.bib) contains the foundational paper, related interaction research, official topic and conference sources, and dataset references.

The [local workbench](interface/README.md) supports report citations, typed annotations, score previews, feasible collection choices, linked graph/list inspection and GEXF export. The [manuscript source](paper/main.tex) defaults to anonymous submission; the named author list is maintained separately.

The main manuscript has four figures, including two expanded development provenance networks: [44-node synthetic diagram](figures/network_synthetic.pdf) ([GEXF](figures/network_synthetic.gexf)) and [32-node native-data diagram](figures/network_native.pdf) ([GEXF](figures/network_native.gexf)). Their [provenance manifest](results/network_figures.json) records source traces, node/link counts and checksums. These publication views expand the recorded history; the agent experiments use the compact graph representation described in the methods.

Primary numerical sensor calculations execute on CUDA. Report interpretation and sequential analyst substitution use frozen generative models. An early generated probability table failed a hypothetical consistency check and remains a separately labeled control. Model weights, original data and full rollouts stay on the authorized RunPod and are excluded from Git. All source commits remain on `main`; pushing is manual.

The proposed contribution combines:

- Adaptive event networks extending [Mantzaris et al. (2019)](https://link.springer.com/article/10.1186/s40537-019-0187-2), with synchronized graph, evidence, and collection-option views.
- Generative AI that interprets reports, proposes structured hypotheses, and serves as the experimental analyst substitute.
- A proposed new acquisition equation that values both information about the task and opportunities to check influential analyst annotations.
- GPU computation for model inference, graph construction, probabilistic updates, candidate scoring, simulation, and statistical analysis.
- Paired synthetic experiments and a real-data replay combining river measurements, weather observations, and contemporaneous forecast discussions.

The main falsifiable target is an absolute reduction of at least **0.02 in terminal Brier error** against a strong autonomous system with the same report access and resource envelope. A separate experiment tests the new equation against its information-gain-only ablation. Neither improvement is assumed.

The intended interface serves a human operator. Experiments initially substitute a frozen reasoning agent with the same permitted observations and actions. Those experiments can establish properties of the intervention mechanism; human usability, cognitive workload, and trust remain questions for a later human study.

This is a sibling of [metacognitive_collection](../metacognitive_collection/README.md). That project supplies useful collection and replay infrastructure, but its completed results are not evidence for this new method.

DARPA topic [DPA27BZ02-DV002](https://www.darpa.mil/research/programs/amcom-di) explicitly limits operator interaction to mission entry and exit. During-mission intervention is therefore an intentional research extension. The plan includes a pre-mission-only mode to distinguish that extension from the topic's specified interaction model.

The official [ICAISC 2027 instructions](https://icaisc.eu/) list **December 22, 2026** for paper submission. The [SBIR opportunity](https://www.darpa.mil/work-with-us/opportunities/dpa27bz02-dv002) closes **January 6, 2027, at noon ET**. These are separate deadlines; the plan works backward from the conference date.
