# Research status

Both the original study and the two-approach follow-up are complete. The submission is now one main paper with five figures, ten labeled equations, and two tables containing every primary corruption contrast, specificity guard, and native-data contrast. Essential definitions and baseline updates have been integrated into the main text. There is no supplemental manuscript in the submission package or reference to one in the main source/PDF. Original study artifacts remain historical records under `followup/first_study/`.

The November 26 page-length revision reduces both anonymous and named versions to **12 pages including references**, using standard Springer fonts and margins. Redundant prose was condensed, conference names in references abbreviated, and float placement improved; every primary table block, displayed equation, and figure asset is unchanged. The current conference instructions prefer around twelve pages without stating a hard maximum. Packaging and fresh-source delivery checks enforce a conservative twelve-page ceiling for both author modes.

The manuscript title is **Autonomous Metacognitive Collection Orchestration for Multi-Domain Intelligence: Generative Temporal Explanations**. The introduction defines autonomy, metacognition, and orchestration operationally and distinguishes multi-sensor evidence from operational multi-domain validation. All submission content resides in `paper/main.tex`, with one separate `references.bib`; the three primary-comparison blocks update inline. These editorial and source-layout revisions change no scientific methods, data, results, or frozen success criteria.

## Completed follow-up

- Used the existing RTX PRO 4500 and frozen Qwen3-8B BF16, with CUDA inference, temporal updates, simulation, statistical reductions, and replay. There was no model retraining.
- Passed seven CUDA scientific checks and replayed all 556 development episodes before freezing the separate protocol in commit `85ce47a` at 2026-11-26 01:48:59 UTC. The original scientific implementation and all frozen resources remain unchanged.
- Completed 4,236 evaluation episodes: 2,304 primary synthetic, 384 component-control, 480 stress, and 1,068 real/semi-synthetic episodes. The real source is the public UCI occupancy dataset, split chronologically into calibration, development, and five held-out dates (89 windows).
- Completed 286,464 decisions and 71,616 rollout generations. All 1,543 invalid generations remain in the endpoints.
- Replayed every decision and rollout prompt: exact actions and prompt hashes, largest numerical difference 8.8364e-6 within the frozen 1e-5 tolerance. The complete pipeline finished at 2026-11-26 05:13:59 UTC.
- Temporal explanations reduce early/late synthetic corruption error by approximately 88.9%/89.0% against concurrent temporal BED, and native equal-date error by 82.3%. Pacing alone does not establish primary improvement. Neither approach meets full joint success because genuine-change noninferiority is unresolved.
- Native bootstrap contrasts favor temporal explanations, while secondary five-date sign-flip tests do not reject. Only one native window contains an occupancy transition; both frozen transition-illustration rules therefore select it. One recording-date mean is unfavorable. The additional transition diagnostic is descriptive and does not change the success criteria.
- Component removals do not establish a benefit from generated proposal weights. Small stress tests are favorable for the full temporal-explanation system; all negative and uncertain comparisons remain in the manuscript and [claim audit](followup/results/claim_audit.md).
- Produced five main and one additional historical follow-up figure in PDF/SVG/PNG, with exact input/code manifests. Only the five figures referenced by the main manuscript enter the submission archive. The native-transition enlargement duplicates the main trace and is not included as another example.

The [short summary](followup/results/summary.md), [reproduction instructions](followup/REPRODUCIBILITY.md), and [submission guide](paper/submission_guide.md) describe the final evidence and artifacts. Delivery verification is recorded in [runtime/delivery_validation.json](runtime/delivery_validation.json). All changes stay on `main`; pushing and conference submission remain with the user.

## Preserved first-study completion record

The frozen research evaluation and all analysis stages completed on November 25, 2026 (UTC); figures, manuscript, and submission packaging were finalized on November 26 UTC. Protocol freeze commit: `190c55b`; scientific implementation: `e2a2a35`. The scientific source checksum remains identical to the freeze.

- Used the authorized Runpod RTX PRO 4500 Blackwell with frozen Qwen3-8B BF16. Inference, simulation, acquisition, metrics, and bootstrap reductions used CUDA, without CPU weight offload or model retraining.
- Retained development failures, the corrected 768-episode development suite, and the 288-episode feedback sweep. All parameter selection preceded held-out evaluation.
- Passed 26 scientific checks before evaluation. Completed 2,184 primary episodes, 528 ablation episodes, and 1,320 episodes across eleven stress conditions: 4,032 episodes and 277,248 decisions in total.
- Completed 75,072 rollout generations and 432 additional same-history probes. Invalid responses remain in the analysis under the frozen fallback rule.
- Replayed every decision and checked every rollout prompt against the saved generations. Maximum recomputed numeric difference was zero. This verifies recorded execution, not identical fresh language-model sampling.
- Completed the prespecified paired analyses, specificity guards, component comparisons, stress tests, resource accounting, and trace selection. The [claim audit](results/claim_audit.md) reports mixed and negative findings without changing the hypotheses after evaluation.
- Produced five main figures and two supplementary figures, each with PDF/SVG/PNG versions, plotting data, source-run identifiers, and checksum manifests.
- Wrote the 13-page anonymous main paper and six-page supplement, with new domain-specific equations, prior-method comparisons, actual results, failures, and limitations. The named sources contain the supplied author details.
- Preserved full compressed run records locally, including development history. Packaging validates source/data hashes, complete coverage, figure inputs, PDF anonymity, and named-source compilation.

The main conclusion is bounded: feedback tempering improves substantially over the failed reserve controller, but its incremental benefit over temporal BED is uncertain and sustained recovery is poor. The reusable output is the controlled benchmark, explicit evidence update, and reproducible decision audit, rather than an established operational collection system.

Everything is in this directory. Changes are committed only on `main`; no push or conference submission is performed.
