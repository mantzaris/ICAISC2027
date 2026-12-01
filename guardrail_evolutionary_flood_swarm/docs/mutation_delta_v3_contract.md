# Prospective single-edit mutation v3

The closed v2 full-genome pilot failed its diversity gate. `training_feedback_delta_v3` therefore requests one declared edit instead of a complete copied genome. This is a new prospective operator revision. Its utility and diversity remain unmeasured until the separately declared 24 calls run.

A typed response chooses one complete trigger-list replacement, one complete message-priority permutation, or one complete named memory clause (`store`, `order`, `limit`). A text response chooses one of delegation, replication or plan and supplies its complete replacement instruction, at most 512 characters. The model chooses both target and value. There is no target schedule, forced edit value, exclusion of unchanged values, repair, rounding, clamp or fallback. Only the same disclosed alternating typed/text family schedule is fixed. Unchanged/cosmetic values remain possible and consume charged rejected proposals.

`mutation_delta.apply_delta` copies the selected parent and applies exactly that declared replacement. It rejects extra/duplicate keys, unknown fields/stores, cross-family edits and malformed values, then independently compiles the complete child under existing genome and tokenizer limits. Roles, version, tools, permissions, sensors and every undeclared genome field remain fixed. Runtime agents still choose their actions and may switch among the fixed role labels. This operator does not evolve role definitions or code.

The exact model response remains the raw delta. The mutation record also stores the compiled child and digest. `Search.run` independently applies the raw delta to its own selected parent, checks the recorded child against that result and uses the common charged identity/family/executable-signature gate before evaluation. The typed signature ignores cosmetic trigger/memory ordering but preserves message-priority order. V2 raw full-genome decoding and historical checkpoints remain version-dispatched.

The same sealed four ordinary TRAIN summaries from the v3 integration are explicitly labelled historical and supplied to both families. There are no probe or held-out outcomes in the prompt. All searched methods use the same revision, family schedule and feedback contract. This pilot is operator feasibility only; it does not establish v4 policy improvement.

`configs/mutation_delta_v3_development.json` declares exactly 24 attempts with seeds 45000–45023. The gate is unchanged from v2: at least eight admissible nonidentity outputs and four unique canonical children in each family, plus four distinct executable typed signatures. Duplication and failures remain charged. BF16, the server's concurrency-two limit and total context 4096 remain fixed; the pilot issues requests serially, with prompt/output caps3072/1024. No runtime episodes are part of this pilot.

CPU-only validation intercepted two exact production request bodies, without HTTP/model calls. The pinned tokenizer measured 1038 prompt tokens for each registered-parent family and 2626 for a synthetic1024-token genome plus bounded maximum feedback. The installed decoder accepted valid edits and matched independent admission across99 tested memory integer/store combinations. The generation schema intentionally omits expensive string-length/uniqueness masks: a513-character text value is generation-admissible and independently rejected. Compiler limits remain authoritative. Synthetic interception is not evidence of model diversity.

The preflight is `analysis/preflight_mutation_delta.py`; source-bound results are in `data/manifests/mutation_delta_v3_preflight.json`. Targeted tests cover parent immutability, exact field application, identities, cosmetic edits, unknown/duplicate keys, numeric coercion/overflow, full-genome token overflow and actual Search decoding across all three searched methods. No model calls were made during implementation or CPU preflight.

After root commits the prospective source/config and coordinates the GPU, the explicit launcher is:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_mutation_delta.py --execute
```

It uses the same immutable capture, one-launch-per-config guard, exact dispatch WAL, model/installation attestation, serial telemetry and unknown-work stop rule as v2. Passing this gate would permit a separately registered descriptor pilot; it would not create empirical archive edges or establish useful search.
