# Prospective training-feedback mutation v2

`training_feedback_edit_v2` is an explicit opt-in operator. It fixes the role vocabulary and genome version, evolves executable triggers, private-memory retrieval and message priorities, and edits delegation, replication and plan instructions. The generative runtime may still switch among the fixed roles. This revision does **not** evolve role definitions, arbitrary code, tools, permissions, physical bodies or sensors. This is narrower than the original research plan's role-definition aspiration and must be reported as such.

Typed proposals may change only `triggers`, `memory` and `message_priorities`. Text proposals may change only `delegation`, `replication` and `plan`. The model chooses the fields and values, returning a complete genome. Proposals alternate typed/text by index across FULL, ORDINARY_QD and SCALAR_EVOLUTION. Exact parent copies, compiler-invalid genomes, cross-family edits and purely cosmetic trigger-list/memory-clause ordering remain charged rejected proposals. The executor ignores ordering of trigger sets and memory-store clauses, so those permutations do not count as an executable typed edit. Message-priority ordering does change execution. No proposed value or instruction is repaired or replaced.

`TrainingFeedbackStore.register(candidate_directory, job_directory)` verifies a completed TRAIN JobStore seal, genome identity, candidate declaration, required evidence artifacts and the runtime revision in the snapshot. It extracts four ordinary outcome summaries: task numerator/denominator, model usage, admitted/rejected plans, trusted acquisitions, delivered evidence and six bounded rejection categories. Probe scores, hidden world state, raw actor contexts, validation and test data are excluded. The complete provenance and summaries are retained in the mutation dispatch write-ahead record before HTTP; the prompt receives the bounded summaries and their digest. A first registration fixes a parent's feedback. Checkpoint restoration re-reads and revalidates the registered sealed artifacts rather than trusting an unverified deserialized metric cache.

Historical feedback is prohibited by default. The bounded pilot explicitly permits the already audited v3 TRAIN integration, labels every row `private_plan_v3` and `historical=true`, and targets the prospective v4 runtime. This tests mutation admissibility and diversity, not improvement under v4. Future search should use its own frozen runtime feedback. Missing feedback is allowed only for explicitly registered initial seed hashes, with an empty `unavailable_initial_seed` receipt. An unregistered evolved parent fails closed.

Use the same revision in both adapters:

```python
feedback = TrainingFeedbackStore("private_plan_v4", initial_seed_hashes=[seed_hash],
                                 allow_missing_seed=True)
mutation = ModelMutation(..., operator_revision="training_feedback_edit_v2",
                         feedback_provider=feedback,
                         runtime_contract_revision="private_plan_v4")
search = Search(..., mutation_revision="training_feedback_edit_v2")
```

After each terminal `PanelEvaluator` call, register its new `calls[-1]["directory"]` and `evaluator.root / "jobs" / calls[-1]["job_key"]` before a child can become a later parent. Persist the feedback store's `state_dict()` alongside the search checkpoint; `TrainingFeedbackStore.from_state()` verifies it on restore. A cached evaluation must refer to its original completed registration, rather than registering a different favorable rerun. `Search.run` independently checks the mutation revision, parent/family and feedback digest, compiles the genome, charges the proposal and rejects identity/wrong-family/non-executable edits before invoking the evaluator. A mismatched ModelMutation/Search revision fails before HTTP. Historical adapters/checkpoints retain their explicit legacy behavior.

The existing physical model limits remain BF16, server concurrency two and total context 4,096. Mutation prompts must fit 3,072 tokens; outputs and canonical genomes are independently capped at 1,024. The operator pilot runs serially for clean per-request cost intervals. The pinned CPU preflight measured 1,007/1,005 prompt tokens for the registered parent and 2,595/2,593 for a synthetic 1,024-token genome with maximally bounded feedback. Every actual request still checks its exact prompt; nothing is silently truncated. The installed xgrammar compatibility detector and compiler accept the sanitized genome schema. Independent compilation retains numeric/string/uniqueness limits omitted or unreliable in generation masks.

Two initial offline grammar checks failed on serialization format, with zero HTTP calls: sorted versus schema-order keys, then compact versus the installed fixed default JSON separators. Character inspection localized the latter rejection to the first value after a colon. The final check uses a semantically identical object in schema property order and the installed default separators. These failures remain under `work/mutation-v2-preflight{0,1}.failure.json`; they do not indicate successful live mutation or new decoder enforcement guarantees.

The prospective config is `configs/mutation_diversity_v2_development.json`: exactly 24 attempts, generation seeds 44000–44023, twelve calls per family, no runtime episodes. Each family must yield at least eight admissible nonidentity edits and four unique canonical children; typed outputs also need four distinct executable signatures. The latter requirement was added before any calls to prevent cosmetic permutations satisfying diversity. All outcomes are retained even if this engineering gate fails. No efficacy, descriptor diversity or full search claim follows from passing it.

Root launches only after committing config and source:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_mutation_diversity.py --execute
```

The runner verifies installation identity and the source-bound CPU preflight, captures immutable source/config/feedback, reserves one launch per config digest, records every attempt in the durable mutation journal, and preserves terminal accounting on failures. Unknown work requires inspection and cannot trigger automatic replay. Full-stage GPU telemetry includes setup/settlement overhead; summed exclusive request intervals are separately reported. Both are allocated wall time, not kernel-active compute. No actual pilot calls were made while implementing or CPU-testing this revision.
