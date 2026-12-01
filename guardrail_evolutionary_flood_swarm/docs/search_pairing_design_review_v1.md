# Unresolved training-panel pairing gate

Status: **actual search launch blocked pending a prospective declaration**. This read-only review does not modify the bank, random streams, estimator, scientific margins or existing descriptor pilot. No policy outcomes or held-out data were inspected.

The methodological plan (lines 117 and 177) and simulation compute plan (line 45) require a fixed balanced four-world panel per search-seed index, matched across FULL, ORDINARY_QD and SCALAR_EVOLUTION. The analysis independently resamples each method's policy seeds unless actual matching is preregistered. Those requirements are not yet reconciled into an explicit inferential/randomization contract.

The current development bank fixes panels for 3100–3104. The panel values are genuinely shared across the three searched methods, beyond mere equality of numerical seed labels. Panels also overlap across indices: 3100/3102 share train-2328 and train-2311; 3101/3103 share train-2324. The bank records explicit panel values and a world generator, but no source-bound panel-sampling law/seed/provenance sufficient to infer an independently sampled panel population. This review must not retrofit such a provenance claim.

Search currently seeds parent-selection RNG with the policy seed. Mutation separately uses its declared base seed plus proposal index; the balanced target emitter has another explicit seed; runtime generations use per-world seeds plus request indices. Identical numerical IDs do not establish identical random streams or corresponding semantic mutation trajectories after methods choose different parents and archives. Actual search configurations have not yet bound these stream relationships across methods.

A future declaration must specify all of the following before the first actual search:

- Exact panel-block IDs and panel-generation provenance, including whether panels were sampled, how they were sampled, and whether the analysis conditions on the realized bank/panels.
- The target estimand: conditional performance for these exact panels/policies or generalization over a declared training-panel and independent-search population.
- Explicit method-specific mappings for parent selection, mutation sampling, target-emitter scheduling and runtime generation seeds, identifying any deliberately shared streams.
- Which factors are shared versus independent and how the inference preserves that dependence. If inference includes a shared random panel draw, separate method-seed resampling discards its covariance. A jointly resampled matched-search/panel factor may be required, subject to prospective review. One search per differing fixed panel does not identify separate within-panel search-RNG and between-panel variance.
- Separate treatment for searched-method pairs and comparisons with MAPPO, FIXED_LLM and CLASSICAL. MAPPO uses the 48-world training bank; fixed LLM uses generation replicates; CLASSICAL has one deterministic configuration. A blanket paired-seed assumption across all methods would be unjustified.

No pairing resolution is selected here. The 19 same-parent descriptor proposals (13 distinct children and repeated generation/world seeds) cannot resolve this dependence or estimate independent search variance. The finite-five-policy bootstrap coverage limitation and empirical power gate remain open independently of this pairing gate. The current fixed descriptor pilot may complete unchanged; an actual search declaration must cite a separately declared and reviewed resolution before launch.

Reviewed source bytes:

| Path | SHA256 |
|---|---|
| methodological_plan.md | `d56f595f7d5ec56c5beb92b885f7c49093ee1833b232756251d2bcd772d0f177` |
| simulation_compute_plan.md | `24b284e4ec84f630466c8929d1f1820b683cdca174951b1617e8b7ee94c467e6` |
| protocol_draft.json | `8f2ebe94778c47115949433300ae308328a16c399b2d579b34abff1b3df88584` |
| configs/development_banks.json | `90ea6471343c65f029aae9bd068959a00a353480dc0fcdf20d01c183277c928a` |
| src/gprme/statistics.py | `e741cdbe013acfb4d48d0e1645aec1c73d665b029a75cb7b04c8bbe996712f0e` |
| src/gprme/search.py | `c1826d309826ccd48d3d576b64fb145e48b0622360e7ff28b6bfda5dfc98772a` |
| src/gprme/mutation.py | `07ea50a432240ac0ca96cb98cc950d9b80df181fab42d6a11c77d648999339e3` |
| src/gprme/mutation_emitter.py | `c16f1a31207f407d8262e78dad8497e5e05ffa8410de16e8d997598f6fec0440` |
