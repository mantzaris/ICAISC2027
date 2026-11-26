# A reproducible “why and why not” decision

This is the actual feedback-BED decision at epoch 39 in world 230034, selected by the prospective nearest-median-effect rule among fast-source-A drift cases. It was not selected for favorable performance: this world's feedback-minus-temporal-BED endpoint difference is +0.00258. The full [trace](../figures/data/representative_trace.json) contains both methods' records.

## Information available at the decision

The agent has 20 energy units, 26 bandwidth units, and one active check remaining, with horizon 64 and no pending observations. Its latest D report arrived at epoch 5; the latest B, C, and A reports arrived at epochs 33, 31, and 39. The candidate acquisition ticks are A:390, B:390, C:300, and D:390. C:300 was already requested at epoch 30 and received at epoch 31, so requesting it again is forbidden.

The generated belief is reused from epoch 36, with numerical updates each epoch. The retained revision is: “A and D show conflicting trends; possible world change or fault in A.” That prose is recorded model output, not a validated causal diagnosis. The numeric source residuals are approximately A=0.2224, B=0, C=0, D=0.0273, with common error zero. At beta=6, A's source attenuation factor is about 0.428, before the separate age discount.

## Options and executed rule

| Source | World information | Conditional diagnostic information | Joint information | Cost denominator | Score | Outcome |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| A | 0.305225 | 0.004451 | 0.309676 | 1.128461 | 0.274423 | Selected: highest feasible score. |
| B | 0.249930 | 0.006017 | 0.255947 | 1.216923 | 0.210323 | Feasible alternative, lower score. |
| C | 0.462588 | 0.007499 | 0.470088 | 1.393846 | 0.337259 | Infeasible: duplicate acquisition C:300. |
| D | 0.433062 | 0.010253 | 0.443315 | 2.533846 | 0.174957 | Feasible alternative; greater information is outweighed by its resource/delay denominator. |

Information is in nats. Scores divide joint information by the recorded denominator, with hard feasibility applied before selection. A, B, and D are retained as nondominated feasible alternatives in the trace. The forecast committed for the selected A report is P(Y=1)=0.406926; later outcomes cannot influence that commitment.

The evaluator knows that A is the drifting source; the agent does not receive that label or the event boundary. This distinction matters: the record explains precisely why the implemented rule chooses A while exposing its failure to avoid the affected source. Replay confirms the numbers, information boundary, and action. It does not certify optimality, model calibration, or truth of the revision.
