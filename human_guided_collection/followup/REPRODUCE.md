# Reproducing the prospective follow-up

This is a separate stage motivated by the completed first experiment. Its exact
protocol is [protocol.json](protocol.json), committed as `086d73e` before the fresh
evaluation. [freeze_commit.json](freeze_commit.json) records the file checksum and
commit. Do not overwrite the original `artifacts/exact_reproduction.tar.gz` or
describe the changed target and acquisition schedule as a direct before/after test.

The final follow-up archive is `artifacts/followup_exact_reproduction.tar.gz`, with
a compact inventory in `followup/artifact_inventory.json`. It contains the pinned
raw sources, calibration/evaluation caches, every follow-up development/evaluation
trace, saved generations, source, compact results and the revised paper package.
Model weights and environments are excluded. Original first-stage rollouts stay
in their separate immutable archive. The two archives together preserve both
experiments; neither belongs in Git.

The delivered follow-up archive is 492,120,967 bytes and has SHA-256
`813fef90bdf2ce0ef3aec4a21f144ea86f61c924fb233fd15a34916f9c63f010`.
All 136,363 evidence files passed full member verification both locally and on
the Pod. Its inventory is an additional archive member. The immutable snapshot
contains the completed scientific checks and paper package; final transfer,
session-completion and delivery-summary records were written afterward and are
tracked alongside it. The original archive still has checksum
`930b177c4649be61edda082948722cf0a0326a69f09dd7dcccc70aee9e75c2ef`.

Verify the compressed archive and every member without extraction or a GPU:

```bash
python3 runtime/verify_archive.py artifacts/followup_exact_reproduction.tar.gz \
  --manifest followup/artifact_inventory.json
```

Extract into a separate working directory. Use the Python 3.12/CUDA environment
and pinned packages described in the parent [reproduction guide](../REPRODUCE.md).
The numerical work requires CUDA. Reading JSON, checking checksums, and rendering
PDFs use ordinary host tools; no CPU numerical fallback is provided.

The original authorized execution deadline remains in the archived session and
protocol. Later execution requires a separately authorized window in the new
working copy's `runtime/session.json`, preserving the original archived session.
The follow-up run, replay and audit scripts enforce that session deadline. Do not
change it to extend the current study or modify the frozen scientific source.

## Replay and integrity

The five registered evaluation runs are:

```text
followup_eval_synthetic
followup_eval_real
followup_eval_phi_synthetic
followup_eval_phi_real
followup_eval_semantic_control
```

Exact numerical replay uses saved model outputs and does not require fresh LLM
inference. From the project directory on a CUDA machine:

```bash
source runtime/env.sh
.venv/bin/python -m followup.raw_reconstruction
.venv/bin/python -m followup.replay \
  followup_eval_synthetic followup_eval_real \
  followup_eval_phi_synthetic followup_eval_phi_real \
  followup_eval_semantic_control
.venv/bin/python -m followup.analyze \
  followup_eval_synthetic followup_eval_real \
  followup_eval_phi_synthetic followup_eval_phi_real \
  followup_eval_semantic_control --final
```

Raw reconstruction temporarily removes the saved native evaluation cache from its
expected path, rebuilds from frozen original-byte sources, compares every tensor
and metadata field, and restores the exact original cache and inventory. Replay
checks world origins, actor/checker inputs, parsed claims, all numerical states,
feasibility, collection actions, same-path inference identity and summary coverage.
The original protocol transitively pins the shared statistical implementation.

The additional audit re-executes every distinct recorded entailment pair using
the pinned classifier. It requires that model's weights:

```bash
.venv/bin/python -m followup.download_nli
.venv/bin/python -m followup.audit
```

The download helper preserves the pinned manifest and recreates only the machine's
local snapshot-path file. The classifier uses CUDA float32; its audit permits at
most `1e-4` probability difference from batching and requires identical acceptance
decisions. This verifies execution, not that the classifier's semantic judgment
is correct. Synthetic semantic labels evaluate faithful report interpretation;
native annotations have no expert-labeled truth set.

## Fresh generation and development

In a new authorized working copy, obtain Qwen/Phi through the parent project's
pinned download helpers and DeBERTa through the helper above. Preserve the frozen
source, selection, raw data and protocol. To generate new outputs, use empty
evaluation-run directories and generation caches; otherwise exact saved requests
and completed episodes are deliberately reused. Remove copied evaluation pass
markers and regenerate all analyses/checks against the new records. Preserve the
original artifacts and label the new hardware, window and outputs separately.

`python -m followup.queue` executes only the exact registered configurations.
The pre-freeze development history, complete grids, selected coefficients,
semantic diagnostics and failed contracts are retained. Do not run selection or
freeze again in the completed evaluation directory. Do not select coefficients
or prompts using the held-out outputs.

## Figures, human workbench and manuscript

`python -m followup.plots` renders the complete contrast/arm results from existing
CUDA summaries. `python -m followup.network_figures` renders the two 36-node
development provenance networks and JSON/GEXF exports. The first lexicographic
selected-IPV development case is used in each domain, with useful reports for
synthetic data; this selection never uses outcome or loss.

`python -m followup.workbench_figure` produces the fixed scripted annotation
preview. The live human mode is launched with
`.venv/bin/python interface/server.py --followup --port 8779`, bound to loopback.
See the [workbench guide](../interface/README.md) for SSH forwarding and controls.
Human demonstration records stay outside evaluation folders.

The browser integration check is run as `python3 -m followup.interface_check`
from the project directory, with the loopback service forwarded to local port
18779 and a dedicated Chromium debugging endpoint on port 9229. Use module
invocation: directly running a file inside `followup/` can shadow Python's standard
`queue` module with the execution-queue script. The check needs `requests` and
`websocket-client`, and is a scripted development test, not a participant study.

From `paper/`, `make all named supplement` builds the anonymous/named manuscript
and supplement. From the project root, `python3 -m runtime.package_paper` requires complete first-stage
and follow-up evidence, matching frozen hashes, passing replay/raw reconstruction/
entailment/interface checks, more than twenty nodes in each network, at least
four main figures, and correct anonymous/named author metadata. The named source
ZIP builds the named version by default. Nothing is submitted or pushed.

Stop the study's owned UI/telemetry/queue processes and synchronize the final
paper package before running `python -m followup.archive`. The archiver refuses
to overwrite a prior follow-up archive or snapshot an active owned writer.
Verify every member on the Pod and after local transfer. Completion/transfer
metadata written after archiving remains in the compact repository alongside the
immutable snapshot. Keep bulk data and model weights out of Git.

`bash runtime/pull_evidence.sh` copies compact follow-up results, completion
metadata, figure exports and generated manuscript tables from the authorized Pod.
It does not copy model weights, raw observations, rollouts or bulk archives.
`runtime/sync_source.sh` excludes generated queue/postprocessing state so a later
source transfer cannot replace the Pod's newer progress with a local checkpoint.
