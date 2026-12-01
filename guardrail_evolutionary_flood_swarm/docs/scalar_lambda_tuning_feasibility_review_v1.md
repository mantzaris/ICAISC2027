# Scalar-lambda tuning feasibility review

This is a static design review, not an adopted protocol, executed experiment, selected lambda or resource allocation. It reads no descriptor, validation or confirmatory performance outcomes. The current final twelve VALIDATION blocks remain unevaluated.

The scalar objective is ordinary training quality plus lambda times recovery. In the present implementation, parents are sampled uniformly from the retained population and lambda affects elitist population truncation only after more than36 distinct eligible genomes accumulate. It can also change replacement of repeated measurements of the same genome before that point; differing retained measurements or feedback must therefore be audited. Finalists are ranked by ordinary quality. A16- or32-proposal sweep cannot establish normal population-truncation selection pressure; a64-attempt run can also fail to exercise that mechanism if too few distinct eligible candidates survive. Rescoring the common descriptor-pilot genomes under different lambda values would not demonstrate what different scalar searches discover.

One concrete sizing proposal would prospectively divide the unchanged48TRAIN bank into32search and16inner-validation worlds, balanced8/4 per regime, while preserving all12final VALIDATION worlds. Compare lambda values0,0.25,1 across two paired tuning replicates, each with64proposal attempts. Labels6300/6301 are proposed identifiers only; actual panels, random roots, disjoint model ranges and environmental-realization records would need separate declarations before any draw. The three lambda settings share each tuning replicate's panel and explicitly declared common random numbers. This creates six searches, but only two independent tuning replicates.

Each search supplies up to four ordinary-training-ranked finalists. All finalists receive16inner-validation worlds×2registered environmental realizations, irrespective of intermediate performance. A fully specified rule would select the lambda by ordinary inner-validation performance, then ordinary deployment cost and a deterministic lambda tie. It must specify aggregation across finalists and replicates before execution. Recovery-probe values and costs do not break ordinary-validation ties. Once selected, the lambda is fixed; tuning genomes are excluded from deployment candidates, and the original five fresh scalar searches still run.

| Additional tuning work | Maximum count |
|---|---:|
| Searches | 6 |
| Proposal attempts / mutation calls | 384 / at most384 |
| Ordinary training episodes | 1,536 |
| Training recovery forks | 1,536 |
| Ordinary inner-validation episodes | 768 |
| Runtime stages | 3,840 |
| Conservative96-call-per-stage allowance plus mutations | 369,024calls |
| All-eligible180s ordinary/30s fork horizon sum | 128hours |

The loose96-call fork allowance does not assume fresh resource budgets; inherited budgets usually reduce actual branch calls. The obsolete32-call ordinary/4-call fork assumptions would give80,256calls, but are not a measured forecast. The conservative additional allowance exceeds the113,648 unallocated contingency by255,376calls. This does not allocate either number or prove the original650,000 provisional envelope cannot ever fit; it shows why a complete measured allocation is required. More time is needed for mutation, drains, setup, audits and failures; invalid proposals may skip rollouts. Storage is additional to the current core scenario.

Unresolved choices are the grid and its adequacy, the exact inner split, the all-finalist/all-replicate ordinary ranking rule, source/random/environment identities, and common total development GPU ceilings. Lambda tuning must be charged to SCALAR rather than treated as free. Equal64-proposal main comparisons alone do not establish equal total development effort; an explicit equal-time rule must include tuning charges. This note selects no rule to repair that mismatch.

Before any future tuning result can identify a lambda, a prospectively defined audit must distinguish objective-dependent population truncation from duplicate-genome measurement replacement and demonstrate that the intended search selection pressure operated. An incomplete grid or nonoperative objective leaves lambda unidentified, with all costs retained and no automatic extra trials or convenient fallback value. No narrower study, altered margin, additional search count or reallocated reserve is authorized by this review.
