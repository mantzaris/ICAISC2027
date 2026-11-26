# Reproducible follow-up decision example

Prespecified median-effect synthetic drift world 290043, epoch 25. The displayed onset is evaluator metadata and is not supplied to the policy.

Executed rule: `released_verification`. Selected source: D.

Remaining energy/bandwidth/active allowance: [57.0, 59.0, 3.0]. Pacing credit: [6.0, 6.0]. Released/used checks: 2/1.

| Source | State information | Diagnostic information | Score | Hard feasible | Paced feasible | Why / why not |
| --- | ---: | ---: | ---: | --- | --- | --- |
| A | 0.040526 | 0.044286 | 0.080001 | True | True | Released verification takes precedence over information ranking |
| B | 0.012160 | 0.177802 | 0.173540 | True | True | Released verification takes precedence over information ranking |
| C | 0.009521 | 0.171136 | 0.155255 | True | True | Released verification takes precedence over information ranking |
| D | 0.044279 | 0.181104 | 0.144692 | True | True | released_verification |

Generated revision (a recorded model output, not proof of internal reasoning): A:190 and C:100 show conflicting readings, suggesting possible world change or unresolved issues

The full prompt, retained reports, generated response, hypothesis summary, numerical trace, and evaluator record accompany this example. Constraint overrides explain why the highest hypothetical information score need not be selected.
