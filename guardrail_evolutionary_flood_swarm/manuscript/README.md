# Manuscript draft

**December 1, 2026:** `draft.pdf` is a rebuilt and visually reviewed 14-page LNCS research draft. It contains four multi-panel figures, two native tables, five equations, two algorithms, and two conditional propositions. This is an incomplete research draft, not a submission package. Fourteen pages still exceeds ICAISC's preferred approximately twelve pages; the official site did not establish a hard page cap. Author details, final anonymity, and length editing remain pending.

The figures show conceptual architecture, bounded verification, the actual local 1,000-request serving workload, and versioned generated-policy execution. Table 1 is a planned-methods design table; Table 2 retains all nine measured development intervals, including all seven zero-service generative episodes, with source versions, admissions, task scores, request latency, allocation time, and board energy. Mixed-workload actor admissions and task cells are n/a. The separate conventional feasibility check confirms realized opportunities, not a fair generative comparison. No registered hypothesis is evaluated.

The original confirmatory service, mechanism, comparative cost, and engine-fidelity figure set remains missing. Protocol freeze, searched/trained baselines, complete startup/transfer/reflection semantics and costs, confirmatory comparisons, and VMAS/Gazebo transfer remain unfinished. See `claim_evidence_map.json` for the exact claim boundaries.

Run from `/home/meow/Documents/repos/ICAISC2027`:

```bash
bash guardrail_evolutionary_flood_swarm/manuscript/build.sh
python3 guardrail_evolutionary_flood_swarm/manuscript/verify_reviewed_build.py
```

The build regenerates native evidence text and tables only after verifying their audit inputs and retained raw artifacts. `verify_figure_evidence.py` rejects changed plot sources, analysis/panel data, or figure exports. Rebuilding changes the PDF hash and therefore invalidates the old visual-review audit, even if layout stays identical. After every substantive source/figure change, render every page to a new project `work/paper/` review directory, inspect it, and explicitly refresh `build_audit.json`; the guard does not perform visual inspection.

The final review is recorded in `build_audit.json`, with the exact PDF/source/evidence hashes and all 14 page-image hashes. All pages were inspected at 110 dpi; corrected pages were inspected again, and the other final renders were checked byte-for-byte against their inspected versions. No clipping, overlaps, overfull/underfull boxes, or undefined references remain. All fonts are embedded. The sole LaTeX warning concerns an unused `amsmath` vector accent. The four figures retain native text-width labels of at least approximately 8 points; no font reduction was used to reach 14 pages.

Requirements include Python, TeX Live with `newtxtext`/`newtxmath`, `pdflatex`, and Poppler. Figure regeneration additionally needs the plotting environment recorded in each provenance manifest (Matplotlib for development panels; Inkscape for the conceptual diagram). The included LNCS class is unchanged version 2.25. Figure alternative text is emitted to `work/paper/DescriptionTexts.txt`.

Regeneration requires the preserved ignored raw runs, analysis artifacts, and pinned software, not Git files alone. Small tracked manifests and adjacent figure provenance connect native tables/plots to those artifacts. The source distinguishes the historical 74-test/reference-batch checkpoint from the later development evidence. Neither finite centralized checks nor local process/file attestation proves a distributed deployment.

The official deadline remains December 22, 2026, verified from the primary source on December 1; author-format sources are retained in `../docs/conference_requirements.md`. No paper has been submitted.
