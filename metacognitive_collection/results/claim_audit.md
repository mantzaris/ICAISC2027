# Completed-study findings and claim audit

The tested question is whether a frozen generative agent can use **source-attributed committed forecast errors** to improve collection under sensor faults while preserving responsiveness to genuine environmental change. The study proposes a source/common-error likelihood-weighting equation, builds on BED-LLM and established likelihood tempering, and tests prompt feedback and diagnostic reservation as separate alternatives.

**Conclusion:** feedback tempering is substantially better than the tested reserve controller, but its incremental benefit over the strengthened temporal BED adaptation is unresolved. The original attributed-memory target is unsupported. These results do not establish robust operational collection or an advantage over all prior methods.

## Confirmatory evidence

The endpoint is mean world-state Brier score during the first 24 post-event epochs. Each corruption contrast pairs 84 worlds. Differences are first minus second; negative favors the first method. Intervals are the frozen two-sided 99% world-bootstrap intervals for five comparisons. The Holm-adjusted sign-flip values are secondary summaries, with the symmetry assumption described in the paper.

| Comparison | Mean scores | Difference [99% interval] | Holm p | Supported interpretation |
| --- | --- | --- | --- | --- |
| Attributed versus aggregate prompt memory | 0.1937 versus 0.2044 | −0.0107 [−0.0471, +0.0272] | 0.479 | No established improvement; the 15% relative target is unsupported. |
| Reserve versus attributed joint | 0.2440 versus 0.1937 | +0.0503 [+0.0026, +0.1002] | 0.0408 | The reserve controller performs worse. |
| Feedback BED versus BED cost | 0.0788 versus 0.1133 | −0.0345 [−0.0782, +0.0114] | 0.137 | Favorable point estimate, without confirmatory superiority. |
| Feedback BED versus BED recent | 0.0788 versus 0.0929 | −0.0141 [−0.0325, +0.0036] | 0.137 | 15.2% lower point mean, with uncertainty spanning no improvement. |
| Feedback BED versus reserve | 0.0788 versus 0.2440 | −0.1652 [−0.2217, −0.1103] | 0.00025 | Clear improvement over this weaker alternative. |

Feedback's relative reduction against BED recent has a 99% interval of **−4.4% to +31.9%**. Its stable and genuine-change specificity guards also fail: upper 99.5% difference bounds are 0.0303 and 0.0435, above the +0.02 margin. Failure to establish noninferiority is not proof of harm of at least that size. Both guards pass against BED cost and reserve. Exact values are in [claims.json](claims.json) and [the guard table](../figures/data/specificity_guards.csv).

## Useful application findings

- **Corruption-only evaluation can reward stale beliefs.** BED soft, without likelihood-age discounting, has the lowest pooled corruption score (0.0220), but a genuine-change score of 0.645. BED recent and feedback score 0.192 and 0.210 on genuine change. All thirteen methods are reported in the supplement.
- **A quiet monitor can withhold all independent checks.** The reserve controller makes zero D requests in every primary regime. Its gate exceeds its 0.1 floor by more than 0.0001 in only 0.72% of epochs. A positive gate floor does not guarantee exploration.
- **Early accuracy and sustained recovery disagree.** By the end of the 36-epoch follow-up, 72/84 feedback worlds and 73/84 temporal BED worlds have not achieved final sustained recovery. Both methods spend all 96 energy units in every primary corrupted world. Budget depletion and temporal evidence decay are plausible contributors, but the experiment does not isolate their causal effects.
- **The proposed mechanism is not established.** All three component-ablation intervals include zero. In 432 same-history generations, attributed versus aggregate memory has difference +0.0029, with descriptive 95% interval [−0.0103, +0.0159]. Correct attribution is not shown to explain the point improvement.
- **Unrepresented faults and repeated exposure remain difficult.** Feedback error is 0.268 under two-source faults, with unresolved mass only 0.084; 5% exploration does not clearly rescue it. Across five repeated exposures its error increases from 0.053 to 0.226. Stress conditions have only twelve corrupted worlds each and do not establish broad robustness.
- **Numeric explanations are reproducible without proving correctness.** Every recorded decision replays, including feasibility masks and rejected alternatives. The [worked example](decision_example.md) explains why the agent still chooses the affected source. Reproducibility is not evidence that generated prose is faithful internal reasoning or that the decision is optimal.

## What is new, and what is not established

The domain-specific contribution combines noise-centered, source-linked committed errors with common-error subtraction and temporal likelihood powers inside a generative collection agent. The controlled asynchronous benchmark tests this combination against prior-method adaptations, distinguishes faults from genuine changes, and preserves failed approaches and complete traces. Information gain, power likelihoods, adaptive forgetting, residual feedback, and generative experimental design already exist; the paper does not claim to invent them or inherit their robustness guarantees.

The study uses binary semantic proxies, one frozen Qwen3-8B backbone, an approximate generated likelihood model, a finite cause vocabulary, and abstract sensing costs. It does not demonstrate performance on raw satellite/SIGINT/acoustic/AIS streams, model-family discovery, emissions-aware field deployment, operator benefit, or the necessity of an LLM for this small binary problem. It does not establish the more ambitious improvement hypothesis merely because a point estimate is favorable.

## Execution and provenance

The protocol was frozen locally before evaluation in commit `190c55b`; it was not registered with an independent public registry. Scientific implementation `e2a2a35` is unchanged. Held-out totals are 4,032 episodes, 277,248 decisions, 75,072 rollout generations, and 432 additional probes. All 26 scientific checks passed before evaluation; [replay](replay_audit.json) covers every decision and rollout prompt with maximum numeric difference zero.

Inference, simulation, acquisition, metrics, and bootstrap reductions ran on the authorized RTX PRO 4500 Blackwell with CUDA. No model weights were updated or offloaded to the CPU. CPU work handled orchestration, tokenization, files, and rendering. Sampled gross rollout GPU energy was 0.534 kWh, excluding startup, probes, development, postprocessing, and other hardware. The [execution summary](execution_summary.json) records exact totals and exclusions.

No outcome-driven parameter changes or additional experiments followed the held-out results. [Analysis amendments](../docs/analysis_amendments.md) document integrity checks, descriptive accounting, and presentation repairs. Full raw runs, including development failures, are retained in the local run-record archive; compact data and manifests accompany the source commits.
