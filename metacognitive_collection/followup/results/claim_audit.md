# Follow-up findings and claim boundaries

This is a separate follow-up to the completed first study. Its two new methods, code, data split, endpoints, multiplicity families, and illustration rules were frozen in commit `85ce47a` before held-out execution. No held-out result was used to tune or extend the experiment. [Machine-readable decisions](evaluation/claims.json) apply the original rules, including unsuccessful criteria.

## What was tested

- **Paced collection with evidence retention:** spread spending across the known horizon, reserve funding for later verification, and retain the evidence-conditioned belief while no new nonmissing report arrives.
- **Generative temporal explanations (Segmented):** use the same controller, but compare explicit hypothetical state changes and single- or two-source faults using frozen Qwen3-8B proposals and generated response likelihoods. The numerical scaffold has at most 1,390 hypotheses; it does not generate arbitrary executable models.
- **Data:** fresh synthetic potential-outcome worlds, untouched UCI room-occupancy recordings, and separately labeled injections into those real recordings. Real motion, CO2, light, and sound are measurements; occupancy labels after calibration remain evaluator-only. Native and injected results are never pooled to claim real-data success.
- **Computation:** 4,236 evaluation episodes, 286,464 decisions, and 71,616 rollout generations on the RTX PRO 4500. Model weights remain frozen. The 1,543 invalid generations remain in all endpoints under the declared fallback.

## Primary evidence

All differences below are new method minus comparator, so negative favors the new method. Brier error is squared probability error; lower is better. Relative changes are point estimates, not independent accuracy percentages.

| Endpoint | Temporal BED | Feedback BED | Paced | Segmented |
| --- | ---: | ---: | ---: | ---: |
| Synthetic corruption, first 24 post-event epochs | 0.10158 | 0.09134 | 0.09036 | 0.01132 |
| Synthetic corruption, post-event epochs 24–35 | 0.19860 | 0.19176 | 0.16441 | 0.02187 |
| Genuine state change, first 24 epochs | 0.19771 | 0.20064 | 0.20036 | 0.19641 |
| Untouched real recordings, equal-date mean | 0.16357 | 0.14709 | 0.18267 | 0.02903 |

**Strong corruption improvements for Segmented.** Against temporal BED, early error is 88.9% lower, difference −0.09027 with corrected 99.375% interval [−0.11452, −0.06706]. Late error is 89.0% lower, difference −0.17674 [−0.20530, −0.14888]. Both endpoints also improve against feedback BED; all four secondary Holm-adjusted sign-flip p values are approximately 0.0004. Each contrast pairs 192 corrupted worlds, not individual timesteps.

**Genuine-change noninferiority remains unresolved.** Both methods pass every stable-state guard but fail both genuine-change guards. Segmented's genuine-change point errors are slightly lower than the references; this is not evidence of demonstrated worsening. However, upper difference bounds 0.02902 and 0.02547 exceed the predeclared +0.02 noninferiority margin. The study cannot establish sufficiently small harm with its sampled worlds and corrected uncertainty.

**Promising but limited native real-data evidence.** Segmented reduces equal-date mean error by 82.3% against temporal BED and 80.3% against feedback BED. Corrected 98.75% difference intervals are [−0.19345, −0.02615] and [−0.18221, −0.04763]. It therefore passes the frozen native bootstrap rule. Secondary Holm-adjusted sign-flip p values are 0.384 and 0.249, which do not reject. Only five dates from one room are the primary uncertainty units. This is episodic replay with assigned resource costs and availability, not a live deployment or a validated physical sensor-fault detector.

**Paced does not establish primary improvement.** All four synthetic bootstrap contrast intervals cross zero; neither native comparison improves conclusively. Its late synthetic comparison against temporal BED has secondary Holm p=0.0296, but the prespecified bootstrap rule remains unmet. It does preserve later checks and reduces secondary nonrecovery, showing that resource protection alone does not guarantee accurate decisions.

**Neither approach meets joint success.** Segmented passes the native bootstrap criterion and all four synthetic corruption improvements, but fails the genuine-change guards. Paced fails both the improvement and genuine-change requirements. The paper reports this explicitly; successful components are not substituted for the declared overall hypothesis.

## What the mechanism experiments do and do not establish

The exploratory component tests use 24 paired corrupted worlds and unadjusted 95% intervals. Removing generated proposal weights improves early corruption error: full-minus-uniform difference +0.00585 [0.00095, 0.01371]. Removing segmentation also improves early corruption error: +0.01213 [0.00352, 0.02299]. However, the static alternative's genuine-change mean is 0.476 versus 0.211 for the full method on twelve component worlds. Explicit temporal structure has a trade-off; it is not uniformly beneficial.

Pacing and two-source-support removal contrasts are uncertain. The full system changes support, clipping, likelihood timing, retention, and acquisition together; its gains cannot be assigned exclusively to one component. The uniform-proposal arm retains generated likelihoods and the same generation schedule, so no experiment establishes that an LLM is necessary for this small binary task. A simpler non-generative likelihood model is an appropriate future comparator, not an unperformed result.

## Robustness and remaining application gaps

Exploratory Segmented-versus-temporal intervals are favorable under halved energy/bandwidth, 20% missing readings, dependent verification, two faulty sources, and both injected real-fault conditions. Those synthetic contrasts use only twelve corrupted worlds each. Paced is worse under injected real drift: +0.05475 [0.01282, 0.08068]. Across five repeated exposures, Segmented's mean corruption error stays between 0.00861 and 0.01975; the fifth-exposure means are 0.23339 for temporal BED, 0.22602 for feedback BED, and 0.09979 for Paced. These are twelve-world descriptive trajectories with coupled memory and resources, not an isolated learning-rate test.

There is one frozen model/backbone, one controlled real room, a binary encoding, known finite horizons, and abstract sensing costs. Real light is highly informative under the calibration prefix. Energy and bandwidth caps are not independent bottlenecks for this cost matrix. Native records have no physical fault labels; conditional independence is approximate. Hypotheses do not cover arbitrary repairs, joint state change and faults, or adaptive deception. No operational intelligence, emissions, analyst-efficiency, or cross-site claim is established.

The original negative study remains in [first_study](../first_study/) and the supplementary comparisons. Complete tables, generated text, policy/evaluator separation, record hashes, and replay make the bounded positive findings and their limitations inspectable.

## Native transitions, date variation, and replay

The separately labeled [transition diagnostic](real_transition_diagnostic/summary.csv) finds **only one transition window** among 89 held-out native windows; the frozen episode metadata likewise identifies only one transition anywhere within these windows. In that case, Segmented's scored Brier is 0.13789 versus 0.41008 for temporal BED, with confidently wrong fractions 0.10417 versus 0.33333. The remaining 88 windows have no within-window occupancy change. This is evidence about predominantly stable occupancy, not a replicated real-change recovery test.

The single transition causes both frozen illustration rules to select window 1700105 on 10 January 2018. Its Segmented-minus-temporal effect is −0.27219. The enlarged supplementary figure is the same window, not an independently adverse example. The full recording date is a genuine unfavorable comparison: Segmented's 10 January mean is 0.14290 versus temporal BED's 0.12301. All five dates remain in the primary equal-date estimate.

[Recorded-generation replay](replay.json) passed all 4,236 episodes, 286,464 decisions, and 71,616 prompt checks. Every action and prompt hash matched exactly. The largest numerical difference was 8.8364e−6, within the frozen 1e−5 tolerance. All 1,543 invalid generations were retained and matched. The pipeline completed at 2026-11-26 05:13:59 UTC. The additional diagnostic is descriptive and does not modify the frozen success decisions.
