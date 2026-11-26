# Two follow-up approaches: paced collection and generative temporal explanations

This study is designed **after** inspecting the completed first study. It is a separate follow-up, not part of the original local preregistration. The original code, results, and unsuccessful hypotheses remain preserved. Development and evaluation use fresh worlds. All inference and numerical evaluation use CUDA; no model weights are trained.

## Approach 1: paced collection with evidence retention

The first study spent diagnostic checks early, exhausted sensing budgets, and weakened old evidence toward an uninformative belief. The new controller retains the last evidence-conditioned belief when no new nonmissing report arrives. It paces energy and bandwidth across the horizon and releases scarce verification requests across equal horizon segments. A released check is issued when feasible, including during a quiet monitor period. Ordinary requests must leave enough resources for the remaining verification allowance. These choices depend on elapsed time, resources, and received evidence, not the hidden event time.

Let initial resources be B_j, cumulative expenditure C_j(t), burst allowance b_j, verification cost c_D,j, and remaining verification count K_t. Ordinary actions must satisfy

    C_j(t) + c_a,j <= B_j min((t+1)/T, 1) + b_j,
    R_j(t) - c_a,j >= K_t c_D,j.

The cumulative number of released checks is floor(K_0 (t+1)/T + 1/2), capped at K_0. The burst is one verification request's energy/bandwidth cost. Waiting does not erase the base belief: b_t = b_(t-1) if the set of received nonmissing measurements has not changed. This is a policy heuristic with hard feasibility, not a regret theorem. Separate controls remove pacing and retention.

## Approach 2: generative segment explanations

The second approach adds explicit hypothetical change times to the same paced controller. The frozen LLM supplies cause/state proposals and counterfactual reporting probabilities. CUDA evaluates a finite family of nominal, genuine-change, single-source-fault, two-source-fault, and unresolved explanations. A hypothetical genuine change changes the state before/after its time; a hypothetical fault changes only the affected channel. Acquisition times and public response lags determine which segment generated a report. No true change point or fault label is exposed.

Within a bounded recent window, let h denote a temporal explanation and g(h) its state/cause category. With generated category weights G_t, a positive mixture epsilon_G, and N_g explanations in a category, use

    pi_t(h) proportional to [(1-epsilon_G) G_t(g(h)) + epsilon_G/14]^eta / N_g
                         * product_i L_theta(y_i | h, source_i, acquisition_i).

Likelihoods come from the frozen generative model. Event time and fault severity are marginalized instead of replacing evidence age with likelihood decay. The generated proposal is tempered because it uses the same data as the likelihood; this is a heuristic generalized update, not a calibrated Bayesian posterior. New evidence triggers rebuilding; otherwise the posterior is retained. Acquisition uses full mutual information over temporal explanations under the same sensing caps. Controls remove generated proposal weights, multi-source explanations, pacing, and temporal segmentation.

The fixed initial design uses a 32-epoch evidence window, generated-proposal power eta=0.25, proposal mixture epsilon_G=0.2, and fault strengths 0.5 and 1. The development record will report any corrections before freezing the final evaluation. No evaluation-driven parameter selection is allowed.

## Synthetic and real measurements

1. **Synthetic:** retain the first study's potential-outcome generator and four regimes. Compare both approaches with feedback BED, temporal BED, BED without age discounting, and fixed probing. Evaluate both the original 24-epoch score and late follow-up error/recovery, with stable and genuine-change guards. Fresh primary seeds, component controls, and missing/dependent/two-fault/repeated-exposure stress tests are declared in the final protocol.
2. **Real:** use the public UCI Room Occupancy Estimation recordings, with manually observed occupancy as evaluator-only truth. Motion, CO2, light, and sound provide actual heterogeneous measurements. A chronological calibration prefix supplies source descriptions and calibration summaries to the frozen LLM; later nonoverlapping windows are held out. Fixed binary sensor encodings permit the same collection interface. Source availability, delays, and costs are benchmark choices, not measurements of the physical deployment. Sound verification is not assumed independent or infallible. This experiment is explicitly a monitoring proxy, not operational intelligence validation.
3. **Semi-synthetic:** separately label any injected faults in real recordings. These must not be described as naturally observed sensor faults. Native real-data results remain separately visible.

Real-data primary uncertainty is clustered over the five held-out recording dates, with contiguous-block and window summaries retained as descriptive sensitivities. Individual timesteps are not independent replicates. A single room and a few recording days cannot establish broad field generalization. Synthetic success alone will not justify a claim of success on real data.

## Success and reporting

Before held-out execution, freeze exact configurations, seeds, data split, code hashes, comparisons, and intervals. Require an improvement over the existing strong comparators, acceptable stable/change behavior, and improvement in late error before calling an approach successful. Retain both new approaches and all failures in the comparison record. A successful method will enter the main paper with a clearly labeled follow-up comparison; unsuccessful controls remain reported, avoiding selective publication. No tuning continues after opening held-out results.

## Relation to earlier approaches

- [BED-LLM](https://arxiv.org/html/2508.21184v3) supplies the generative hypothesis/response model and information acquisition foundation.
- [Bayesian online changepoint detection](https://arxiv.org/abs/0710.3742) motivates explicit temporal alternatives. The proposed finite segment mixture is not an exact implementation of its run-length recursion.
- [Active multi-fidelity changepoint detection](https://proceedings.mlr.press/v161/gundersen21a.html) already connects information about changes with sensing cost. The novelty must concern the tested generative extension and its failure-aware evaluation, not the idea of active change detection.
- [Dual mirror descent for online allocation](https://proceedings.mlr.press/v119/balseiro20a.html) provides prior context for budget pacing; our release rule is simpler and inherits none of its guarantees.
- [Robust online changepoint detection](https://proceedings.mlr.press/v202/altamirano23a.html) and [online design for partially observed dynamics](https://proceedings.mlr.press/v306/perez-vieites26a.html) establish stronger theoretical frameworks. We do not claim their robustness or convergence results.

Dataset: Singh and Chaudhari (2018), [Room Occupancy Estimation](https://doi.org/10.24432/C5P605), UCI Machine Learning Repository, CC BY 4.0. Download provenance and hashes are in `data/provenance.json`.
