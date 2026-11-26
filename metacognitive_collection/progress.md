# Research status

The [follow-up](followup/README.md) adds two approaches and a chronological real-data evaluation after the first study. Its 556 development episodes have completed; development replay and a separate prospective freeze precede the new held-out runs. The completed first-study record below remains unchanged in substance.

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
