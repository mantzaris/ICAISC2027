# Prospective offline mutation exploration v4

This revision changes only offline mutation sampling: temperature1.0, top_p1.0 and top_k-1 for both typed and text families. Runtime action-generation settings remain unchanged. The delta language, mutation prompt, parent, historical TRAIN feedback, alternating family schedule, fixed role vocabulary, independent compiler and rejection gates are identical to delta-v3. The model still chooses every edit target and value; unchanged parent values remain possible and charged. No target schedule or value exclusion constructs diversity.

The new configuration declares exactly24 attempts with seeds46000–46023. Each family still needs at least8 admissible nonidentity edits and4 distinct canonical children; typed outputs additionally need4 distinct executable signatures. Neither failed prior batch is reopened. Do not tune or replace calls within this batch; a failure remains a recorded failure, not permission to fill a successful subset.

`ModelMutation.snapshot_contract()` binds the operator/runtime revisions, model/tokenizer identities, endpoint, seed, prompt/output/context caps and exact sampling. The journal manifest and dispatch metadata retain this binding. `Search` checkpoints preserve the mutation backend contract and reject a changed seed or sampling contract before another request. V4 independently checks its fixed sampling when accepting proposals. Historical revision dispatch retains its original settings.

The CPU preflight intercepted two production HTTP bodies without sending them. Compared with retained v3 requests, only seed, temperature, top_p and top_k differ; messages and schemas are identical. The delta source itself is byte-identical. Both registered-parent prompts measured1038 tokens; the synthetic1024-token genome plus bounded maximum feedback measured2626, below3072. The installed grammar accepted memory and priority alternatives under the exact retained v3 schema, including all token IDs; it did not force the observed trigger-only outputs. String-length generation masks remain omitted, with independent512-character admission unchanged.

Evidence: `analysis/preflight_mutation_exploration.py` and `data/manifests/mutation_exploration_v4_preflight.json`. This is a preflight, not live diversity evidence. After the explicit prospective commit and root GPU coordination:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_mutation_exploration.py --execute
```

The runner retains immutable source/config/feedback, exact dispatch WAL, separate actual-call and completion counts, full telemetry, all rejected proposals, and the one-launch-per-config guard. No model calls were issued during implementation or preflight.
