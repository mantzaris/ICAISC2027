# Current self-contained paper

The latest reviewed manuscript is [compact_selfcontained_v4/paper.pdf](compact_selfcontained_v4/paper.pdf): one 13-page PDF containing all five figures, two tables, methods, measured results, limitations and references. Figure 1 remains the selected recorded-episode storyboard; Figure 2 now integrates the former supplementary search plots. All figure images and numerical results are unchanged, with consistent internal references. The proposal-aligned title remains.

All 13 pages were visually reviewed. A portable LaTeX rebuild reproduces every rendered page and the extracted text. Verify with `python3 manuscript/compact_selfcontained_v4/verify.py --local` from the project directory (omit `--local` in a source package). No new model inference, simulation or training ran. ICAISC prefers around 12 pages; its published instructions do not explicitly settle research-supplement acceptance. This paper does not require a separate supplement. Earlier versions below remain historical.

---

# Current illustrated paper

The latest reviewed12-page manuscript is [compact_storyboard_v3/paper.pdf](compact_storyboard_v3/paper.pdf). It retains the proposal-aligned title and now opens with the user's chosen recorded-episode storyboard as Figure1 on page2. The original search plots are preserved unchanged in [the one-page supplement](compact_storyboard_v3/supplement.pdf). All numerical results, two tables and three other main figures are unchanged. See [the review receipt](compact_storyboard_v3/visual_review.json) and verify with `python3 manuscript/compact_storyboard_v3/verify.py --local` from the project directory.

The anecdotal case uses checked recorded events/counts and schematic robot positions. It includes the full3/16task outcome and explicitly limits any resilience interpretation. Earlier entries below describe preserved historical versions; the figure-choice question has been resolved.

---

# Current proposal-aligned title

The latest reviewed12-page paper is [compact_title_v2/paper.pdf](compact_title_v2/paper.pdf): **Generative Evolutionary Agentic Swarms with Embedded Guardrail Enforcers for Civilian Flood Monitoring**. Only the title/running headers changed; all page bodies, results and figures remain identical. Its separate visual-review receipt preserves the earlier paper and all audit bindings. The high-level anecdotal figure options are recorded but have not yet been inserted.

---

# Current completed paper and preserved development draft

The completed, reviewed **12-page reduced-study manuscript** is [compact/compact_study.pdf](compact/compact_study.pdf). See [compact/README.md](compact/README.md) for hashes, completed results, costs and rebuild commands. The new paper reports negative and limited findings honestly; the original confirmatory study remains unfulfilled. No additional training is needed. Nothing has been submitted.

Everything below describes the **historical development draft** `draft.pdf` and its earlier evidence. That PDF and its review lineage are intentionally preserved; its statements about running training or missing compact results are no longer current.

---

# Manuscript draft

**December 1, 2026:** `draft.pdf` is a 15-page LNCS development research draft with four figures, two native tables, five equations, two algorithms and two conditional propositions. It is incomplete and has not been submitted. Fifteen pages exceeds ICAISC's preferred approximately twelve pages; no official hard maximum was established. Final authors, anonymity, length editing and the submission package remain pending.

The figures show conceptual architecture, bounded verification, the actual 1,000-request serving workload, and closed development qualification/tuning/mutation/process evidence. Table 1 describes six planned methods. Table 2 summarizes seven closed development stages, including four mutation pilots and the 24-episode paired timing screen. Costs retain rejected outputs and identities; the outage row distinguishes 32 actual model forwards from 96 HTTP attempts. Earlier failed episodes and serving workloads remain in the reproducibility archive.

The fourth mutation pilot passed its bounded operator gate after three retained failures. Its target coverage is controlled by a balanced emitter, and its model-facing feedback digest was corrected to exclude provenance/probe hashes. No v5 child runtime or search improvement is inferred. The timing screen did not demonstrate completion equivalence: the approximate 90% interval was not contained within ±0.02. Subsequent policy experiments use measured wall-clock timing; global calibration remains false. Full MAPPO training is active. The six-candidate fixed-LLM tuning factorial is prepared but unlaunched and has a separate 13,824-call reserve allocation; fresh resource/source checks still precede launch.

Closed synthetic calibration found 88–89% coverage in some nominal 95% finite-five-policy scenarios. The separate 8-ULP comparison correction preserves interval bits and scientific margins; it does not repair coverage or qualify empirical power. The estimator remains unqualified for confirmatory freeze. An unlaunched tuning WAL correction retains unresolved request charges and blocks completion/retry; original prepared sources are archived. Three Gazebo host-removal API checks and their independent artifact audit establish narrow CPU capability only.

All H1/H2/H3/G1/G2 remain unevaluated. The planned confirmatory service, mechanism, comparative cost and fidelity figures/table remain missing. The implemented mechanism interventions have CPU correctness checks but no experimental outcomes. Native development checks do not establish selected-method transfer or field validation. See `claim_evidence_map.json` for exact boundaries.

Run from `/home/meow/Documents/repos/ICAISC2027`:

```bash
bash guardrail_evolutionary_flood_swarm/manuscript/build.sh
python3 guardrail_evolutionary_flood_swarm/manuscript/verify_reviewed_build.py
```

The build regenerates evidence text/tables after verifying their audit inputs and retained artifacts. `verify_figure_evidence.py` rejects changed plot sources, panel data or exports. A rebuild changes the PDF hash and requires a refreshed visual-review audit, even if page pixels remain identical. Render into a new project `work/paper/` directory, inspect changed pages and verify any retained unchanged pages against inspected render bytes; the guard does not perform visual inspection.

`build_audit.json` records the final PDF/source/evidence hashes, all page-image hashes and review lineage. The preceding 15-page/92-input reviewed build is preserved under `work/paper/historical-build-before-bootstrap-wal-native-v4` and the verified 110-file backup receipt `data/manifests/closed_evidence_backup_20261201T150038098485Z.json`. Earlier 83-input review history remains under `work/paper/historical-build-before-timing-v5`. These are same-filesystem copies, not off-device protection. Native figure labels remain at least 8 points, with no font reduction to accommodate new evidence. The sole accepted LaTeX warning concerns an unused `amsmath` vector accent.

Requirements include Python, TeX Live with `newtxtext`/`newtxmath`, `pdflatex`, and Poppler. Figure regeneration uses the plotting environments recorded in provenance manifests. LNCS class version 2.25 is unchanged; alternative text is written to `work/paper/DescriptionTexts.txt`. Regeneration requires ignored raw evidence and pinned software, not Git files alone. The historical 74-test/reference-batch checkpoint retains its original scope and hashes.

The official deadline is December 22, 2026, verified on December 1. Primary author-format sources are retained in `../docs/conference_requirements.md`; recheck them before submission. No portal upload, submission, payment or consent signature has occurred.
