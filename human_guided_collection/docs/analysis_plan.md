# Prospective analysis specification

This specification is written during development, before held-out scoring. `protocol.json` will freeze the exact source hashes, settings, runs and model/data resources.

## Estimands and independence

The primary loss is terminal binary Brier score. Comparisons pair the same latent synthetic world or the same real catchment/date across methods. A synthetic world's report-condition variants share a statistical cluster. Native real episodes share calendar-fortnight clusters across all three catchments; these are not asserted to be independent identified storms. Repeat the native primary comparison with 28-day blocks.

The point estimate is the mean paired episode difference. For 10,000 CUDA bootstrap draws, sample whole clusters and divide the resampled sum of episode differences by the resampled episode count. This retains episode weighting when real blocks have different coverage. Do not average unequal blocks and report that result as an episode-weighted mean. Report percentile bounds at 2.5% and 97.5%; each endpoint is a one-sided 97.5% bound.

## Claims

- H1 requires the full method to improve Brier by at least 0.02 against the development-selected strongest automatic-integration/direct-agent comparator, separately on useful-report synthetic episodes and native real episodes. Both components must pass to support the general H1 claim.
- H2 requires at least 0.01 improvement over the otherwise matched zero-coefficient arm on all assigned misleading synthetic reports. Accepted harmful annotations are a post-treatment subgroup and cannot replace this primary population.
- The protection claim requires all three +0.02 noninferiority guards to pass: irrelevant reports, misleading reports, and genuine process changes.

An upper bound below the specified threshold supports the claim; a lower bound above it rules out the targeted margin; otherwise the result is inconclusive. A smaller beneficial effect can coexist with a ruled-out practical target. A zero selected coefficient must be reported and retained: the new term is not forced into the final method.

The H1 conjunction and the protection conjunction are intersection-union decisions. H2 is reported separately at the same one-sided 2.5% level. All results and intervals remain visible; do not substitute a successful subgroup for a failed primary claim. Pairwise secondary method comparisons use one-sided cluster sign-randomization p-values with Holm adjustment across domains and methods. Cluster-sign symmetry is an additional assumption, so these tests are secondary to the intervals.

## Development selection

Use corrected development episodes only. The verification grid remains {0, 0.25, 0.5, 1}. Compare true on-policy full-method rollouts. Rank settings by the equally weighted mean of synthetic and native development Brier scores, including all synthetic report conditions. Break ties within 1e-6 in favor of the smaller coefficient. The zero-coefficient full method has the same visible schema and actor role as the `eig` ablation.

For each domain, choose automatic integration or direct agentic selection using development loss in the corresponding primary population (useful synthetic or all native), with ties favoring automatic integration. Preserve both held-out comparator results. The main cohort size and all secondary subsets are frozen before evaluation. No increase is allowed in response to held-out significance.

## Mechanisms, resources and limitations

Report annotation acceptance, exact-citation failures, no-op retractions, actual collection changes, graph/list differences, compute tokens, cache reuse, resource consumption and complete replay. An exact quote establishes provenance, not semantic entailment. Any manual or scripted annotation-content audit is diagnostic and must remain outcome-blind.

Repeat the critical comparisons with an independent model family and three decoding seeds on a fixed subset; nested repeats do not create more independent worlds. Report pre-mission, display-only, fixed-window, grouping, expiry/influence, reliability, lexical and analytical-likelihood controls. Label real report delays as semi-synthetic. All uncertainty, posterior calculations, acquisition scoring, graphs and statistical resampling execute on CUDA. Parsing, model tokenization, orchestration, serialization and figure rendering may use the CPU.

Primary synthetic likelihoods follow the declared sensor model analytically on CUDA. The initial generated table failed an outcome-independent consistency audit and remains a separately labeled control; it is not used to select the primary method. No held-out hidden state is supplied to generation. Native likelihoods use a finite mixture of calibration trajectories; reports are interpreted generatively. Missing real measurements remain missing and contribute no evidence; the binary acquisition model does not explicitly forecast the missingness outcome. Report this approximation.

The reliability update is a bounded generalized update, not a proof of Bayesian calibration. It uses precommitted predictive comparisons and later observations; adaptation and observation likelihoods can reuse evidence, motivating the fixed-reliability control. Agreement between a full and report-removal model is not truth. Agent substitution does not establish human cognitive benefit, and serialization of a graph does not test visual comprehension. Chronological evaluation cannot prove that public historical material was absent from model pretraining.
