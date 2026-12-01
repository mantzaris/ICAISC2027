# Figures and ICAISC submission plan

Prepared November 30, 2026. This plan specifies how the future research results become a conference paper. It does not contain results or fabricated figure data.

Use **four rich figures and two compact tables** by default. Richness should come from linked spatial, temporal, statistical, theoretical, and cost evidence. Add a fifth figure only when the transfer study yields enough substantive material to justify it; use three figures only by combining or moving secondary content without hiding failed results.

The working paper title is **Generative Self-Replicating Evolutionary Agentic Swarms with Autonomous Embedded Guardrail Enforcers for Civilian Flood Monitoring**. A shorter result-dependent title may foreground recovery-guided protocol evolution if that is the demonstrated contribution.

## Scientific narrative

The paper should answer four questions in order:

1. What changes relative to previous generative swarm and evolutionary methods?
2. Does the method deliver more valid environmental evidence on time under fair budgets?
3. Which local interactions and methodological components cause the benefit or failure?
4. What are the compute cost, operating limits, and fidelity limitations?

Place the evidence objective and recovery descriptors, the bounded-credit proposition, and the deadline-reachability proposition in the method/theory section. Include the offline GPR-ME algorithm and the asynchronous execution algorithm from [methodological_plan.md](methodological_plan.md). Keep equations and algorithms as native LaTeX; they should not be screenshots embedded in figures.

## Figure 1 Generative local coordination and recovery-guided evolution

**Purpose:** explain the actual system and novel search mechanism. This is a method schematic, not measured performance.

- **Panel A, local architecture:** Show one physical platform with its sensor, radio queue, private agent stores, generated plan, deterministic executor, and single actuator authority. Show a second platform connected only through delivered messages. Draw shared model weights separately from private contexts, and make evaluator-only state visibly inaccessible.
- **Panel B, offline evolution:** Show typed genome mutation, compilation, ordinary rollout, partition probes, archive insertion, and validation selection. Label the 6 × 6 archive axes charged-credit fraction and recovery score. If actual archive cells are shown, use saved development data and identify the seed/checkpoint; otherwise draw an explicitly schematic empty archive.
- **Panel C, theoretical limit:** A small communication cut illustrates a task needing two physical sensors and a gateway. Software descendants retain the same sensor identities and cannot bypass a missing temporal path. Reference the evidence-bound proposition without implying optimality of the method.

**Inputs:** final architecture/schema, frozen grammar, algorithm definitions, and optionally a declared development archive checkpoint. **Output:** `figures/fig01_method.pdf`, `.svg`, and a preview PNG. The caption distinguishes conceptual elements from any measured archive data.

## Figure 2 Service benefit and practical operating range

**Purpose:** establish the registered performance claims, including uncertainty and failure to meet margins.

- **Panel A, paired-effect forest:** Plot mean paired differences and two-sided 95% intervals for H1, H2, H3, and G1. Use an absolute completion-fraction horizontal axis. Show zero and each claim's own +0.05, +0.02, +0.03, or -0.02 threshold; label comparators chosen on development data. Report independent block and policy-seed counts.
- **Panel B, operating-condition small multiples:** Plot FULL and ORDINARY_QD completion for baseline, doubled inference latency, and halved radio bandwidth, using the registered operating suite. Overlay paired changes and uncertainty or plot them in an adjacent compact axis. There are three measured conditions: do not invent a dense heatmap or interpolate into untested regimes.
- **Panel C, external replay:** Show paired outcomes per basin/event, with clear event labels, counts, and raw/weighted completion distinction. Use event-level points rather than implying that adjacent windows are independent. Mark a descriptive result as such when the event count is small.

**Inputs:** confirmatory paired-effect table, operating-condition metrics, external event aggregation, frozen comparator choices, bootstrap outputs. **Outputs:** `fig02_service.pdf/svg/png`, panel CSV/Parquet files, and `fig02_provenance.json`.

**Caption claim:** improvement under specified faults and latency, if supported. A favorable point estimate below the registered confidence margin does not establish the target.

## Figure 3 Mechanisms and collective recovery

**Purpose:** show how local interactions relate to team performance, rather than treating generated dialogue as evidence of swarm intelligence.

- **Panel A, matched spatial sequence:** At fixed times before failure, during the partition, and after reconnection, show FULL and ORDINARY_QD on the same world. Overlay physical trajectories, sensing locations, gateways, and actual delivered contact links. Software descendants appear as small labels attached to their hosts, never as extra robots.
- **Panel B, aligned event timeline:** Align role changes, model-pending intervals, failed commitments, software lineage/credit states, and valid evidence deliveries with the spatial sequence. Highlight one failure and one recovery transition using actual event IDs. Keep body and software-agent IDs distinct.
- **Panel C, intervention effects:** Show paired changes for memory removal, replication disabled, communication removed, meaning-shuffled messages, and generation replacement. Label zero-inference-latency results as diagnostic. Use the two registered seed IDs and twenty-four independent mechanism worlds; do not inflate uncertainty estimates using time samples.
- **Panel D, theoretical ceiling:** In the fixed-mobility suite, show common reachability bound U, achieved completion C, and their absolute gap for FULL and the matched ablation across registered cut conditions. Explain that the bound relaxes bandwidth, energy, and inference costs. A realized-trajectory bound from freely moving agents is not a common optimum and must not be substituted here.

**Inputs:** selected trajectory and event logs, exact request/message IDs, lineage records, mechanism effects, temporal-graph bound outputs. **Outputs:** `fig03_mechanisms.pdf/svg/png` plus a short replay video for inspection. The paper's evidence is in the measurements and interventions; the video is supplementary.

Select the illustrated recovery episode by the paired effect nearest the median within the registered partition/relay-loss regime, with stable scenario-hash ties. Select a failure example by the first stable hash among runs meeting the frozen failure definition. Save the selection script and all eligible IDs. If no case meets the definition, report that rather than staging a failure. A development illustration must be labeled development.

## Figure 4 Cost, scale, and fidelity

**Purpose:** help a practitioner decide when the system is worth using and reveal dependencies on simulator or runtime assumptions.

- **Panel A, performance versus cost:** Plot valid completion against measured runtime GPU-seconds per episode (optionally measured electrical energy with its own units), with uncertainty and method labels. Keep development-search cost in a separate inset or clearly separate axis. Include failed episodes in aggregate cost. Only mark a Pareto frontier among the measured configurations; do not infer an untested optimum.
- **Panel B, scaling:** Show 8-, 16-, and 24-body completion and p95 decision latency. Separate per-body-scaled resources from fixed-total resources. Label the fixed-total condition's eight initial agents and B = 16 so additional inactive bodies are not mistaken for additional initial reasoning capacity.
- **Panel C, fidelity transfer:** Show paired VMAS/Gazebo outcomes for the same frozen scenarios and protocols, together with a compact travel-time/contact-opportunity discrepancy summary. Include process-harness and measured-wall-clock results in an adjacent inset or caption-level summary. Report rank reversals visibly.

**Inputs:** metered runtime cost ledger, diagnostic scaling metrics, separate-process comparison, paired VMAS/Gazebo metrics, wall-clock timing metrics. **Outputs:** `fig04_practical.pdf/svg/png` with complete panel data and provenance.

If Panel C requires substantial discussion, split it into **Figure 5, fidelity and implementation transfer**, leaving Figure 4 for cost and scale. With five figures, reduce the main tables to one combined practical-results table and move detailed method settings to allowed supplementary material. Do not shrink every label to fit more panels.

## Two main tables

**Table 1, methods and matched resources.** Six methods, with columns for runtime generation, search method, descriptor, execution information, and the relevant compute matching. State common model/primitives/enforcer once in the caption rather than repeating checkmarks. Distinguish equal-candidate and equal-GPU-time comparisons and identify which is confirmatory.

**Table 2, practical service and cost.** For main methods report raw valid on-time tasks per 100 issued, weighted completion, unrecovered-run fraction, p95 latency among valid completed reports, radio KiB per valid report, runtime GPU-seconds/episode, and structural violations as a count over evaluated runs/operations. Show completion beside conditional latency. If no valid report exists, latency and per-report ratios are undefined, not zero; retain the run in completion and cost totals. If width is excessive, move the radio or latency column to Figure 4 or the supplement. Keep confidence information legible; do not report excessive decimal places.

Do not convert weighted completion into extra real tasks without raw counts. Keep energy in normalized model units unless calibration supports physical units. A zero violation count is finite empirical evidence under stated checks, not a universal safety certificate.

## Figure production and audit contract

Produce figures with a reproducible scientific plotting stack such as Matplotlib. No image-generation model should manufacture result charts or favorable swarm scenes. An architectural diagram can be drawn programmatically; screenshots and videos must come from actual identified runs.

Every figure bundle must include a deterministic plotting entry point, panel data, caption draft, source-table hashes, protocol/code revisions, aggregation units, bootstrap seed and procedure, and any representative-run selection IDs. Use a shared style configuration: consistent method colors, colorblind-safe palette, redundant markers/line styles, common units, and meaningful legends. Export vector PDF/SVG and a 300–600 dpi raster preview when needed.

At final manuscript size, target legible 8–9 point labels and embedded fonts. Avoid 3D charts, misleading axis truncation, hidden failed runs, unmeasured interpolated surfaces, or aesthetic rescaling that conceals differences. Use full-width panels where spatial information needs room. Render the final PDF and inspect every page for clipped figures, illegible text, caption placement, and equation overflow.

Maintain an artifact manifest mapping every figure/table cell to its input runs and analysis query. Recomputing the manuscript from the frozen manifest must regenerate headline numbers without manually edited plot values. Verify at least one headline table independently from raw episode records.

## Manuscript assembly

The official ICAISC site currently lists a December 22, 2026 submission deadline, full papers preferably around twelve pages, double-blind review, an anonymized PDF with non-anonymized source files, and Springer proceedings formatting. Final camera-ready files must be LaTeX. Recheck the official instructions and submission portal at execution time; twelve pages is a preferred length, not a verified hard cap. [ICAISC author instructions](https://icaisc.eu/)

Suggested allocation, including figures and tables:

| Material | Approximate pages |
| --- | ---: |
| Abstract, civilian motivation, contributions | 1 |
| Closest prior work and novelty boundary | 1 |
| Problem, theory, and algorithms | 2.5 |
| Simulator, fidelity contract, baselines, statistics | 1.5 |
| Results with four figures and two tables | 3.5 |
| Practical implications and limitations | 0.5 |
| References | 2 |

Write introduction and methods during implementation, but leave result claims as explicit placeholders until analysis is complete. Use public civilian motivation in the main paper. The later funding relevance belongs in a limited transfer discussion and should not turn the results into unsupported claims about military operation.

The final abstract should contain the tested application, precise method change, primary comparison and effect with uncertainty, one practical cost/robustness result, and the scope of fidelity validation. Do not say the system is autonomous, self-evolving, or physically validated beyond what was actually implemented. Evolution here is offline protocol search; runtime plans and roles are generated from local context.

## Result-dependent claims

| Observed outcome | Appropriate manuscript treatment |
| --- | --- |
| H1 and H2 pass | Claim practical benefit and evidence for the recovery descriptor under registered conditions. |
| H1 passes, H2 fails | Present a useful system; do not claim demonstrated improvement from the new archive mechanism. |
| H3 fails | Do not claim superiority over the tested non-generative alternatives. |
| Generation replacement matches FULL | Discuss limited marginal value of runtime generation; do not use eloquent plans as a substitute for task benefit. |
| G1 fails | State the healthy-operation regression and discuss the measured tradeoff. |
| Structural violations occur | Correct the implementation, version the protocol, and rerun affected comparisons before claiming validated invariant compliance. |
| Gazebo ranking reverses | Report simulator dependence and narrow transfer claims. |
| Superiority targets fail | Reframe as an honest benchmark, failure analysis, or cost/robustness study if scientifically justified; do not keep a success-oriented abstract. |

Before submission, prepare the anonymized paper, required source bundle, and any permitted supplement. Remove author/repository/account identifiers from review PDFs, metadata, visible paths, videos, and anonymous artifact links. Do not alter the private provenance archive to anonymize it; generate a separate review package. Check all citations, figure readability, results reproducibility, and portal requirements. Submission itself is a later action, not performed by this planning session.
