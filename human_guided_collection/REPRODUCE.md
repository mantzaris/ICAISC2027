# Reproducing the study

**Three completed stages:** use [repair/REPRODUCE.md](repair/REPRODUCE.md) for the current selective structural-review manuscript and [followup/REPRODUCE.md](followup/REPRODUCE.md) for IPV. The instructions below preserve the original study. Each stage has a separate immutable archive; their targets and episodes are not pooled.

The scientific implementation requires CUDA. The recorded environment is Python 3.12, PyTorch 2.8.0 with CUDA 12.8, vLLM 0.11.0, and an NVIDIA RTX 6000 Ada (48 GB class). Exact package versions are in [requirements.txt](requirements.txt) and [environment.json](runtime/environment.json). CPU parsing, tokenization, file I/O and figure rendering are permitted; scientific tensors and statistical resampling use the GPU.

## Files and storage

Source, protocol, compact results and small publication figures belong in Git. Weights, environments, data, output caches and full episode records are excluded. The authorized execution location is:

```
/workspace/ICAISC2027/human_guided_collection
```

`data/raw/` retains original public source bytes; `data/processed/real_v3.pt` retains the exact chronological benchmark; `runs/` holds compressed episode records with visible inputs, generated outputs and all numerical decisions. The raw generated-likelihood prompts are under `.runtime/likelihood_generations.json`. Model weights can be downloaded again from the recorded immutable revisions.

For the authorized Pod, `bash runtime/sync_source.sh` uploads source while
excluding generated results, figures and execution checkpoints.
`bash runtime/pull_evidence.sh` downloads compact result files, publication
figures, generated tables and completion markers. Neither command transfers
model weights or full rollout files. Locally produced browser-validation
records and final paper PDFs are copied explicitly when preparing the archive.

Exact replay requires the retained data and run artifacts. Fresh public downloads may contain revisions or different archive bytes. After protocol freeze, the download script preserves the original manifest and reports a checksum discrepancy instead of silently changing the benchmark. The final artifact inventory records hashes for the retained bulk archive.

The original raw-file manifest contains the first 170 acquisition files. A
[supplemental inventory](runtime/source_inventory_supplement.json) preserves the
60 later flood-report downloads, reconciled from their pre-freeze download log
after the protocol freeze. The complete processed native bundle was already
frozen, including those reports. `python3 runtime/reconcile_sources.py` verifies
all 230 acquisition files against the retained checksums without altering the
frozen manifest. Four unscored feasibility files remain separate.

For exact reconstruction, extract `exact_reproduction.tar.gz` into a separate directory. It contains the original public-data bytes, processed calibration bundle, all saved generations/episodes, the source snapshot and a detailed per-file hash inventory. Model weights and the Python environment are excluded. Numerical replay uses recorded generations and does not need fresh language-model inference.

Before extraction, verify the archive and every member against the retained
inventories without a GPU:

```bash
python3 runtime/verify_archive.py artifacts/exact_reproduction.tar.gz \
  --manifest runtime/artifact_inventory.json
```

When creating a new evidence archive, finish the evaluation and replay queues,
copy the final paper PDFs to the study directory, and stop this study's telemetry
and workbench processes first. The inventory and tar stream must read an
unchanging snapshot, including runtime logs. Run `runtime/archive_study.py` only
then, and verify its output with the command above before transferring it. Keep
the original archive intact; a later reproduction should use a separate output
directory.

The delivered archive is 395,681,478 bytes. All 99,541 evidence files were verified
on the Pod and again after local transfer, against the archive and per-file
inventories. The archive is an immutable snapshot made before its own verification;
final transfer checks and session-completion metadata live in the compact repository
files. Neither the archive nor model weights are tracked by Git.

The original acquisition path was `runtime/fetch_data.py`, followed by `python -m study.real`. The frozen data manifest records each query. Re-downloading is useful for inspecting the acquisition method, but a changed upstream file is a new data version, not an exact replacement for the archived benchmark.

## Environment and pinned models

From this project directory on a CUDA machine with Python 3.12:

```bash
python3.12 -m venv --system-site-packages .venv
source runtime/env.sh
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python runtime/download_model.py
.venv/bin/python runtime/download_secondary.py
.venv/bin/python -m pytest -q tests
```

The primary model is Qwen3-8B revision `b968826d9c46dd6066d109eabc6255188de91218`; the independent analyst model is Phi-3.5-mini-instruct revision `2fe192450127e6a83f7441aef6e3ca586c338b77`. Both run BF16 without CPU offload or model-weight updates. The primary synthetic likelihoods are analytical. The retained raw generated table is a distinct control because its elicitation failed a consistency audit.

The runtime session file contains the user-authorized execution deadline. A later reproduction needs its own explicit execution window; the original run's deadline must remain preserved in the archived protocol. Do not silently disable the deadline check to extend the current authorized study.

The individual `analysis/replay.py` and analysis scripts can run after the original deadline because they consume saved artifacts. Fresh generative execution checks the active authorized session window. The original orchestration queues, including `runtime/replay_queue.py`, also retain their deadline checks; they are not permission for a later execution window. A later authorized regeneration can invoke each recorded `study.run` configuration under its separately documented session while preserving the archived session record.

Fresh evaluation generation needs a separate working copy with empty evaluation
run folders and generation-output caches; otherwise completed episodes and
identical requests are deliberately reused. Preserve the original calibration
inputs and development traces if using the frozen selection and publication
demonstrations. Remove copied evaluation results and queue/audit/replay/package
completion metadata in that new working copy, then rerun analysis and validation
against its new outputs. Original pass markers certify only the original records.
Preserve the original archive, record the new hardware and execution window, and
distinguish those new outputs from the original study. The model-download scripts
create new local snapshot-path files without changing the pinned model manifests.

## Frozen execution and analysis

Once development selection is complete, `runtime/freeze_protocol.py` creates `protocol.json` exactly once. It records the complete evaluation configurations, scientific source hashes, model/data resource hashes, primary analysis hashes, comparators, coefficient, cohorts and success margins. It refuses to create a new freeze after an evaluation configuration exists. This is a prospective repository freeze, not registration with an external service.

The complete held-out run list is executed with:

```bash
source runtime/env.sh
.venv/bin/python runtime/evaluation_queue.py
```

On the execution machine, `python3 runtime/status.py` reads completion markers,
current batch checkpoints, remaining authorized time and the latest device sample.
Add `--watch` for a read-only status line every 55 seconds. It does not inspect
performance outcomes, modify the protocol, or launch computation.

During replay, the status distinguishes completed-run passes from partial counts
reported by active replay logs. Partial counts are progress, not a final pass;
old preflight logs from before evaluation completion are excluded. The retained
replay checkpoint has its own evidence timestamp.

In a source checkout without bulk rollouts, the same status command reads retained
queue and analysis/replay evidence. It labels that source and its timestamp;
an intermediate rollout total excludes later batches not yet represented in the
downloaded analysis. Completion metadata does not imply that the full records have
been unpacked locally.

The runner rejects changed scientific code, resources or unregistered evaluation arguments. Each completed batch is saved atomically. A restarted run skips intact completed episodes and refuses to mix changed configurations. Logical generation requests and newly generated tokens are distinct: identical complete prompts, schemas, parameters and seeds reuse the exact same output.

Primary analysis and deterministic replay use:

```bash
.venv/bin/python analysis/evaluate.py
.venv/bin/python analysis/replay.py evaluation_main_synthetic
.venv/bin/python analysis/replay.py evaluation_main_real
.venv/bin/python analysis/mechanisms.py evaluation_main_synthetic
.venv/bin/python analysis/mechanisms.py evaluation_main_real
```

Replay reconstructs visible actor messages and action schemas, consumes recorded generations, and checks every knowledge state, resource transition and discrete collection choice. Fresh model sampling is not claimed to be bitwise reproducible. The primary analysis pairs worlds and resamples complete clusters on CUDA; see [the prospective specification](docs/analysis_plan.md).

Development versions are retained as debugging history. Early raw-forecast and unconstrained-action results must not be relabeled as final evaluation. The rationale and ordering of changes are in [prospective refinements](docs/prospective_refinements.md) and [checkpoints](progress.md).

## Workbench and manuscript

The [workbench instructions](interface/README.md) describe the local service and SSH tunnel. It uses development scenarios and writes human demonstration records outside scientific run directories. A browser check script is provided for an already-started Chromium debugging endpoint; it is not required for numerical reproduction.

`analysis/network_figures.py` renders two expanded development provenance networks
with CUDA layouts. They contain 44 synthetic and 32 native nodes, and are separate
from the compact graph representation evaluated by the agents. The retained JSON
and GEXF exports specify every node, typed link, citation attribute and position.
Case selection uses fixed development identifiers, never performance. The paper
packager verifies these exports and requires at least four main-PDF figures.

From `paper/`, `make` builds the anonymous PDF, `make named` builds the author version, and `make supplement` builds extended supporting material. The named version lists Alexander V. Mantzaris, Haley Stinebrickner and James H. Korris. `runtime/package_paper.py` requires complete registered-run coverage, matching protocol hashes, and passing source/audit/replay evidence before checking anonymous/named metadata and producing a named-source ZIP. Its compact manifest records evidence coverage, hashes and page counts. Git includes `paper/main.pdf` and `paper/ICAISC2027_named_source.zip`. The scientific renderers write table fragments under `supplement/`. After regenerating tables or figures, run `python3 -m runtime.publication_tables` from the study directory to refresh the marked tables in `paper/main.tex` and its figure copies. Then run `make -C paper all source-zip` and commit the rebuilt PDF and ZIP with their sources. See the [delivery notes](docs/submission_notes.md) for conference submission.

## Attention-focused manuscript revision

The three science archives preserve their original source/PDF snapshots.
A later editorial revision emphasizes operator attention and adds a future
visual-clutter/fatigue validation design. It changes no numerical study result
or frozen primary claim. Git tracks the PDF and named source ZIP in `paper/`.
The full packager also copies them to `artifacts/submission/`.
`runtime/paper_attention_revision.json` links the earlier editorial revision to
the immutable science archive. Rebuild the current source ZIP
for the current wording, rather than expecting its PDF hash to match the
earlier PDF inside the third-stage science archive.
