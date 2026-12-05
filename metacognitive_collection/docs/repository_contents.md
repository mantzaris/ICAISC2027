# Repository contents and reproduction

The Git repository carries the inputs needed to reproduce the work and compact reference results. Generated bulk outputs remain on the research machine and are excluded from commits. This distinction also applies to the unpublished history that will be pushed.

## What Git includes

- Scientific code, tests, fixed schedules, development records, and both frozen protocols.
- Model/dependency manifests and generated likelihood caches used as frozen inputs.
- The public occupancy CSV, its small original ZIP, data provenance, calibration, and chronological split. The ZIP remains because the protocol checks its hash.
- Compact result CSVs, claims, replay summaries, and figure manifests for comparison with a reproduction.
- The compiled manuscript and the named submission source ZIP in `paper/`. The same directory contains `main.tex`, the bibliography, the Springer class and style, and all five figure PDFs. It builds independently with `make`.

## What stays local

Model weights, environments, caches, raw episode logs, full run-record archives, Parquet tables, large selected-case JSON traces, detailed generated record audits, PNG/SVG plot exports, intermediate TeX files, bulk delivery copies, and historical source archives are ignored.

The original generated records are needed to replay the original sampled language-model outputs exactly. They are held in the separate run-record archives described in [REPRODUCIBILITY.md](../followup/REPRODUCIBILITY.md). Git alone supports fresh execution and inspection of compact reference results; it does not contain every original generation. Generating new model responses is a new reproduction, not a promise of identical sampling.

## Build the paper from a fresh clone

From `metacognitive_collection`, with LaTeX and `latexmk` installed:

```bash
python3 -m runtime.audit_repository
make -C paper
```

The first command checks frozen inputs and scientific-source hashes and rejects ignored bulk files in either the current index or any reachable commit. The second builds `paper/main.pdf`, including its bibliography and all five figures.

## Regenerate the experimental outputs

Use a separate checkout and a compatible CUDA host. The pinned configuration uses Python 3.12, an RTX PRO 4500 with approximately 32 GB VRAM, and frozen Qwen3-8B BF16. Install the recorded environment and obtain the exact model revision:

```bash
source runtime/env.sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0
.venv/bin/python -m pip install -r runtime/reproduction_requirements.txt
.venv/bin/python -m runtime.prepare_reproduction
```

Run the separate original and follow-up pipelines, preserving their fixed protocols:

```bash
.venv/bin/python -m pytest -q tests followup/tests
.venv/bin/python -m runtime.finish_suite
.venv/bin/python -m analysis.execution_summary
.venv/bin/python -m followup.finish
.venv/bin/python -m followup.real_transition_diagnostic
python3 -m followup.paper_tables
make -C paper
```

These commands generate the excluded tables, traces, logs, and figures. They require GPU execution and substantial local storage; keeping them out of Git reduces download/clone size, not the storage required to run the experiments. For analysis of the saved original runs instead of fresh generation, use the replay and analysis instructions in the reproduction guide.

After a complete run or restoration of the original local evidence, delivery packaging can create the separate archives:

```bash
python3 -m runtime.package_artifacts --with-records
python3 -m runtime.audit_delivery
```

The delivery audit needs complete generated outputs and run records; it is different from the lightweight repository audit.

## Unpublished-history cleanup

Before the first push, generated bulk files were removed from the local commits as well as the current index. A verified backup of the pre-cleanup history is kept locally at `.runtime/repository_cleanup/before-cleanup.bundle`, which is ignored and must remain outside the push.

The cleanup retains the original author/committer timestamps, commit messages, chronological ordering, scientific code, protocol contents, and input bytes. Commit IDs change because the committed file trees change. [history_rewrite_map.json](history_rewrite_map.json) maps the original research commit IDs to their cleaned equivalents. Frozen protocols and historical reports retain their original IDs and hashes; use the mapping to resolve those IDs in the cleaned history.

The remote initial commit is retained as an ancestor. Only local unpublished commits were rewritten, so a normal push of `main` remains sufficient. No remote history was rewritten and no push was performed by the cleanup.
