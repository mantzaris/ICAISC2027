# Final development extension: feedback-tempered generative evidence

This extension is specified before any held-out evaluation. The 768-episode development suite showed that the reserve controller's selected mean gate was approximately 0.100014, almost identical to its floor of 0.1. The attributed nominal calibration threshold was too high to activate regularly under that controller's different sampling distribution, and uncertain forecasts can make the centered error exactly zero. The stronger temporal BED adaptation also outperformed the reserve controller on corrupted development worlds. These are documented failures, not evidence of a successful new controller.

The additional hypothesis is that forecast feedback is more useful when it adjusts the **evidence update**, instead of only the acquisition score. Start from the stronger temporal BED adaptation, keep its generated candidate support and LLM-elicited likelihoods, and separate a common discrepancy from source-specific discrepancies. Using the same received-error residual `r_s` as the original monitor, define

```math
\begin{aligned}
c_t&=\operatorname{median}(r_{A,t},r_{B,t},r_{C,t}),&
d_{s,t}&=[r_{s,t}-c_t]_+,\\
\omega_{i,t}&=\frac{2^{-(t-\tau_i)(1+\gamma c_t)/h_B}}
{1+\beta d_{s_i,t}},\\
b_t^{\mathrm{FB}}(z,h)&\propto
\mathbf 1\{(z,h)\in\mathcal C_t\}
\exp\!\left\{\sum_{i\in D_t}\omega_{i,t}
\log L_t(y_i\mid z,h,s_i,t-\tau_i)\right\}.
\end{aligned}
```

Here `C_t` is exactly the positive-support candidate set used by BED recent, `D_t` is the same common received history, and `h_B` is its development-selected half-life. Common disagreement shortens the effective half-life to `h_B/(1+gamma*c_t)`. Excess disagreement at one source reduces that source's likelihood power. This is a continuous update without the inactive high-quantile gate. The ordinary fixed 2% support mixture follows belief construction, and the next action uses ordinary cost-normalized joint EIG. There is no added attributed summary in the LLM prompt for this method: the only difference from BED recent is the numerical use of committed forecast errors.

The proposed novelty is this source/common-error decomposition within budgeted, asynchronous **generative** experimental design and its controlled empirical effect. Power likelihoods and adaptive forgetting are established. See [Bissiri, Holmes and Walker](https://doi.org/10.1111/rssb.12158), [Moens and Zénon](https://doi.org/10.1371/journal.pcbi.1006713), and [Shinohara et al.](https://arxiv.org/abs/2609.10927) on ambiguous prediction-error attribution. This history-recomputed, data-dependent rule does **not** inherit a coherence, order-invariance, calibration, or optimality theorem from those works. A majority of faulty routine sources can make `c_t` misleading, and sparse observation coverage can conceal a genuine common change. Both are tested, not assumed away.

Limiting cases are executable: beta=gamma=0 recovers BED recent; a single discrepant source with all other residuals zero only attenuates that source; equal positive residuals shorten memory without introducing a source penalty. CUDA tests verify these cases. Gamma=0 removes common-change adaptation; beta=0 removes source-specific attenuation. A source-permuted residual ablation tests provenance in the update itself. Qwen3-8B remains frozen and supplies the hypotheses, evidence-linked revisions, and conditional response probabilities; this is not a fitted sensor classifier.

One final development round evaluates five declared settings `(beta,gamma) = (0,4),(2,0),(2,4),(6,0),(6,4)` plus BED recent, using the same 12 development worlds per regime, batch size 48, and the previously selected `h_B=4`. Select lowest corruption Brier subject to +0.02 stable and genuine-change mean guards versus the concurrent BED recent reference; otherwise minimize guard violation first. Preserve every setting. No further outcome-driven method redesign follows this round. Irrespective of which component or method wins, the reserve controller remains in the final evaluation and its failures remain reportable.


## Selected final setting and ablation clarification

The declared selection rule chose beta=6 and gamma=0. Corrupted development Brier was 0.09270 versus 0.10503 for the concurrently run BED recent reference; stable/genuine-change means were 0.00705/0.19435 versus 0.00511/0.18285. These are tuning results, not confirmatory evidence. All five candidates and the reference are preserved. The chosen method therefore retains the fixed four-epoch half-life and uses **source-specific attenuation after subtracting common error**; it does not activate additional common-error shortening. The general gamma term is a tested development option, not an asserted contribution of the selected method.

Before evaluation, the no-common ablation is clarified to set the common residual to zero in both the centering and the half-life expression. Merely setting gamma to zero would duplicate the selected method and would not test the common-versus-isolated distinction. No-source sets beta to zero; with selected gamma=0, this recovers BED recent. The shuffled ablation permutes all four residual-source links before constructing the routine-source median. This clarification changes only an ablation, not any evaluated development method or its selection.
