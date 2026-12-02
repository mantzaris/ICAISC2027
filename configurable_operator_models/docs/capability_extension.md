# Broader operator-capability study

Fresh inventory: 12,960 simulated episodes across 24 synthetic worlds in two adapters and 12 October days, all exactly replayed; 426 observed requests were extracted (425 observed records retained as simulation inputs). These are finite inventory and replay-check counts.

At identical target settings, controlled P has 22.2% lower mean KL distortion than adjacent replacement: absolute means 1.293 versus 1.661; their signed difference is -0.368 [-0.374, -0.362] nats. Conformance is structural; this measures distribution preservation, not novelty of projection.

Interface: 1,200/1,200 injected faults rejected. After canonicalization, wrapped P and wrapped D both have zero tested transport/reordering error. Native unwrapped D and P retain menu-order sensitivity. This is a finite engineering conformance check.

Trace: executable numerical checks support 52/52 eligible exact-card outputs, with zero rendering-model calls. Separate semantic-judge support is 47/52 and 51/52 for cards and 13/52 and 43/52 for long free text. The semantic comparative headline is not established; numerical support is not semantic certification.

Teacher fidelity tradeoff: P clipped CE 2.166, controlled P clipped CE 2.890 nats on 32 fresh paired probes (probability floor 1e-8; hard policy zeros can imply infinite unmodified log loss). Corrected errors 0.0039 [0.0002, 0.0092] and 0.0441 [0.0319, 0.0557].

Uncertainty: corrected studentized coverage 94.5–95.25% in four artificial development settings. Both the failed nested and under-covering corrected-percentile alternatives remain reported.

The proposal-facing use is configurable synthetic actors for training exercises, repeatable scenario exploration and interface testing. Human learning gains and human behavioral validity were not measured. The original paired-distillation and mixed-data improvement hypotheses remain unestablished. Minimum-KL projection, common random numbers and removal-based explanations are inherited methods; the contribution is the scoped integration and empirical evaluation.

| Capability | Development decision | Fresh confirmation |
|---|---|---|
| configuration control | Showcase | supported |
| interface repeatability | Showcase | supported |
| trace delivery | Retain, not selected | not established |

All nonnominal controlled-P scenario effects are retained:

| Profile | Miss change [95% interval] | Independent/paired variance |
|---|---|---|
| Novice/slow | +0.0030 [+0.0018, +0.0042] | 3.12 |
| Careful | +0.0014 [+0.0003, +0.0026] | 4.21 |
| Low information | +0.0008 [-0.0012, +0.0029] | 1.71 |
| Quick | -0.0090 [-0.0112, -0.0068] | 2.59 |
| Fast/policy | -0.0045 [-0.0065, -0.0026] | 3.05 |

All six operator outcome summaries (equal world/day weighting) remain visible. Misses are near ceiling even for the rule baseline, limiting service-sensitivity evidence:

| Operator | Mean miss fraction | Unfinished requests | Soft-policy violation rate |
|---|---|---|---|
| D | 0.9931 | 44.37 | 0.0557 |
| P | 0.9930 | 44.33 | 0.0539 |
| R | 0.9746 | 42.31 | 0.0364 |
| override_P | 0.9918 | 44.26 | 0.0074 |
| project_D | 0.9921 | 44.44 | 0.0075 |
| project_P | 0.9921 | 44.42 | 0.0074 |

Auditor limitations remain part of the result:

- Gemma: raw detection 85.4%, raw false alarms 0.0%; combined detection 100.0%, false alarms 0.0%; semantic detection 100.0%. Pipeline calibration: pass.
- Ministral: raw detection 53.1%, raw false alarms 0.0%; combined detection 86.5%, false alarms 0.0%; semantic detection 66.7%. Pipeline calibration: fail.

All development prompt failures, invalid generations, fallbacks and disagreement remain in the evidence. No human ratings or adjudication were used. Plot and source paths are relative to this report:

- [Application storyboard](../figures/extension_v2/application_storyboard.pdf): a schematic scenario/configuration/run/review workflow with an inset from the prospectively selected synthetic trace. The paper presents this overview before the four empirical figures below.
- [Figure 1](../figures/extension_v2/figure1.pdf): Declared behavior and distribution preservation on fresh confirmation snapshots. (a) Requested versus realized mean decision delay; the adjacent replacement attains the same means as the controlled model. (b) KL divergence from native P, with both controllers evaluated at identical settings. (c) Stale-assignment budget exceedance in applicable states, including component ablations. (d) Joint action-delay entropy by profile. Error bars are 95% whole-world bootstrap intervals. Meeting an analyst specification is not evidence of human validity or a novel optimization principle. Can. means canonical menu; Adj. adjacent replacement; Ctrl. controlled.
- [Figure 2](../figures/extension_v2/figure2.pdf): Scenario analysis on fresh worlds and observed October arrivals. (a) Profile-induced simulated miss-fraction changes relative to nominal, with paired whole-world intervals. (b) Absolute simulated miss fractions for the controlled operator by demand stress. (c) Estimated independent-to-paired variance ratios at equal rollout inventory; ratios above one favor pairing and are descriptive. (d) Observed category-filtered NYC request counts, extracted records and records retained for simulation. Request attributes are observed; decisions, urgency, service and outcomes are synthetic. Heatmap rows are categorical profiles, not a numerical probability axis; arrival ticks are the 12 selected calendar dates.
- [Figure 3](../figures/extension_v2/figure3.pdf): Trace delivery and auditor failures, retaining all five rendering conditions. (a) Eligible-case numerical and two independently judged support rates. (b) Raw-model and executable-check-plus-model corruption detection by error type; false alarms and semantic gates are reported in the text. (c) Invalid delivered renderings and model attempts per selected trace, including retries. (d) Eligible-case support for native and controlled operators, with Wilson intervals. Eligibility does not drive selection or replacement. A failed auditor gate prevents a semantic-improvement headline. G/M denote Gemma/Ministral; Card/Guard denote exact cards/guarded selection. Native/controlled eligible counts are 29/23. Heatmap rows are categorical error types.
- [Figure 4](../figures/extension_v2/figure4.pdf): Interfaces, cost and uncertainty diagnostics. (a) Menu-reordering probability error; exact zeros are displayed at the stated plotting floor. JSON transport and injected faults are separately checked. (b) Five warmed interleaved complete-episode CPU timings, with all blocks shown; offline ledger construction, rendering and auditing are excluded. (c) Coverage in four development-only artificial Bernoulli settings (worlds/draws per endpoint), 400 repetitions each, with binomial Wilson intervals; this is limited validation, not universal coverage. (d) Fresh latency-pair teacher-response error with signed finite-reference correction and studentized whole-world intervals. Negative estimates remain visible. Explicit controls need not preserve teacher fidelity when their targets differ.

[Current manuscript](../paper/main.pdf). [Single LaTeX source](../paper/main.tex). [Complete compact matrix](../results/extension_v2/). Scientific source `d99c1872daf035d0f9544d4f249e7e7da4368ec5`; protocol `74dc6eca17fe558ab97f0e25c5baf6556689c802fdc6799473fde5edadd2a3c7`. Raw evidence: `/workspace/operator_models_evidence/extension_v2`. See [HANDOFF](../HANDOFF.md) and the artifact manifest for the durable archive and exact next command.
