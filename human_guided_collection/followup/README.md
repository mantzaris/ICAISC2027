# Prospective strengthening study

**Evaluation completed November 27, 2026:** all five runs and 28,945 rollouts are
finished. Full replay, raw reconstruction, independent audit and fresh entailment
execution passed by 08:49:16 UTC. See the
[complete findings](results/study_summary.md), [frozen protocol](protocol.json)
and [reproduction guide](REPRODUCE.md). The planning text below is retained as
the prospective rationale; it is not a statement that the new equation succeeded.

This study was requested after the completed first study was inspected. It is a
separate, explicitly motivated follow-up, not a replacement of the original
registered claims. The original protocol, scientific source, results and reproduction
archive remain unchanged. The original 28-hour deadline, November 27, 2026 at
22:13:07 UTC, also applies to this work.

The first study left three concrete gaps: a verification term with no demonstrated
benefit, native sensing that ended before later interventions, and an annotation
contract that could accept exact but unsupported quotations. This follow-up
addresses those gaps before another evaluation is opened.

## Method to develop and freeze

The proposed **influence-weighted predictive verification** equation is

\[
 S_t^{\mathrm{IPV}}(a)=I_{p_t^K}(Z;Y_a)+\lambda
 \frac{\sum_g\omega_{t,g}\Delta_{t,g}^{2}
       \operatorname{JS}(p_t^K(Y_a),p_t^{-g}(Y_a))}
      {\max(1,\sum_g\omega_{t,g})},\qquad
 \Delta_{t,g}=p_t^K(Z=1)-p_t^{-g}(Z=1).
\]

The predictive Jensen--Shannon term is information about a fair binary selector
between the full and report-removed models. The squared target difference weights
this established disagreement quantity by the decision's sensitivity to the
report. Unlike the first equation's contraction, the extra term is nonnegative.
It vanishes for a target-irrelevant report or a measurement whose predictive
distributions agree. These properties do not imply better empirical performance.
The new contribution is the provenance-specific, influence-weighted construction,
not Jensen--Shannon disagreement or robust experimental design in general.

All mathematical arrays, simulation, acquisition, generation and resampling use
CUDA. Native repeated measurements use an explicit correlated residual model;
they must not be counted as independent copies of unchanged readings. Collection
capacity recurs through the horizon so a report arriving later can affect a
subsequent action. Resource costs and access windows are simulated and identical
between compared arms.

Generative extraction chooses an existing passage identifier and a bounded
domain predicate, with the full output schema visible in the prompt. Procedural
source roles cannot instantiate current event predicates. The complete semantic
gate combines a separately prompted scope check with a pinned CUDA DeBERTa
content-entailment check (threshold 0.70); neither is human ground truth. Document
metadata stays in the ledger and is represented compactly in model inputs.
Shared report-only extraction holds annotation content fixed for equation
comparisons. State-dependent agent review tests interventions separately.

## Data separation

- Synthetic development and evaluation use new, disjoint seeds. Evaluation
  crosses useful, misleading and irrelevant reports, including sensor faults
  and genuine change. A diagnostic channel can test source mechanisms.
- Native calibration remains in 2021--2022; development uses 2023 only. The
  original 2024--2025 evaluation is not reused for selection or claimed as a
  fresh test. A new 2026 environmental replay will combine original USGS, ASOS
  and NWS records on a fixed calendar grid, with a longer forecasting horizon.
- Development may change the implementation and choose coefficients. All such
  runs and decisions are retained. Before evaluation, a new protocol will record
  exact data, source, models, configurations, sample sizes, comparisons and
  stopping rules. No coefficient or prompt may be selected on follow-up test
  performance.

## Required comparisons and evidence

1. New equation versus target EIG and the original contraction equation, with
   identical report proposals. Include a predictive-disagreement comparator
   without the target-influence factor, and a Brier-risk acquisition comparator.
2. Interactive agent review versus automatic report extraction and pre-mission
   intervention, with equal information access and collection resources.
3. Sensor-only and simple rule baselines, a semantic-gate ablation and a second
   model check where feasible before the unchanged time limit.
4. Paired terminal Brier loss, temporal block uncertainty for native episodes,
   resource use, actual post-review action differences, and invalid/unsupported
   annotation rates. Distinguish representation effects from human usability.
5. Exact trace replay, availability checks and an audit that selected actions
   never depend on future reports or uncollected values. A same-history action
   comparison isolates score changes from later trajectory divergence.

The final protocol will identify a small multiplicity-controlled primary family
and practical improvement margins. Mixed or negative results will remain visible.
The manuscript will present both stages and will not describe the follow-up as
independent confirmation of a hypothesis invented before the first study.

## Related primary sources reviewed

- [Houlsby et al., predictive-information active learning](https://arxiv.org/abs/1112.5745).
- [Abdulsamad et al., maximin robust experimental design](https://arxiv.org/abs/2603.14094v3).
- [Harikumar et al., decision-aware robust design](https://arxiv.org/abs/2607.08590v2).
- [USGS instantaneous-value API](https://waterservices.usgs.gov/docs/instantaneous-values/instantaneous-values-details/).
- [IEM original NWS product archive](https://mesonet2.agron.iastate.edu/info/datasets/afos.html).

Checkpoints are recorded in `progress.md`; compact results will be committed on
`main`. Bulk observations, generations and traces stay in ignored directories.
