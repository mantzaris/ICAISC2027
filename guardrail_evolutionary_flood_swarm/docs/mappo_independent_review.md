# Independent MAPPO review before correction

Reviewed commit `3782cac` and the exact file hashes retained in `data/manifests/mappo_independent_review.json`. Archived source copies remain in ignored `work/mappo_independent_review/`. This review preceded the corrective changes and is not a baseline-adequacy assessment.

Two consequential issues require correction before using the implementation as a comparison baseline:

1. `finish_trajectory` in `src/gprme/mappo.py` subtracts cumulative completion rewards across irregular actor decision intervals, while discounting the bootstrap and GAE factors by elapsed seconds. For the declared per-second discount factor, the interval reward must instead be the sum of each increment weighted by `gamma ** (reward_time - decision_time)`. A reward arriving one second versus fifty seconds after a decision currently contributes equally when both fall within that interval. Preserve the timestamped completion increments and add an explicit timing-location regression.
2. The same function and the collector in `scripts/train_mappo.py` end reward accumulation when an actor retires or dies. That excludes its actions' subsequent effects on team completion and changes the declared team objective. A final actor decision can still receive discounted team increments through the episode horizon, without inventing post-death actions or a continuing actor bootstrap. This matters especially for resource-releasing retirement.

The actor information boundary appears correctly separated: deployment consumes only the common private actor context and public map; pooled current contexts and evaluator completion reward exist only in the training collector. Action enumeration uses received records. Runtime records distinguish joint physics transitions, actor decisions, CPU process time, and wall time.

Keep the original 14,400-transition pilot and its checkpoints as implementation evidence affected by the two issues. Fresh source-version tests and training are required after correction. Feature-hash collisions, the finite action dictionary, temporal credit assignment, and learning convergence still limit any adequacy claim. No held-out results were reviewed.

## Corrective source review

The subsequent implementation addresses both findings: each reward increment is discounted at its recorded arrival time inside the actor interval, the collector reconciles its reward/context boundary, and the last decision retains subsequent team rewards through the true episode end with zero terminal bootstrap. The actor/critic information separation remains intact. `mappo_corrective_review.json` records exact reviewed source hashes and the regression cases inspected; this follow-up is static review, not a fresh test-execution or convergence claim. Input hardening for nonfinite externally supplied terminal and row values remains optional; the actual collector produces finite simulation timestamps and completion rewards.
