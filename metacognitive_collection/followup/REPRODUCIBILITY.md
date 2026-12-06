# Reproducing the follow-up

Run from the `metacognitive_collection` directory. The original study and the follow-up are separate experiments with separate protocols. The follow-up's scientific implementation, analysis, model resources, and data are locked by [protocol.json](protocol.json), frozen before evaluation in commit `85ce47a`. Do not regenerate that file to make a modified implementation appear compliant.

The repository includes frozen inputs, source code, compact reference results, and the complete paper directory with the compiled PDF, all five figures, and the submission source ZIP. Generated Parquet files, selected-case traces, detailed record audits, plot PNG/SVG exports, and bulk delivery archives remain local and are ignored. A fresh clone can build `paper/main.pdf` immediately with LaTeX; regenerating all analyses requires either fresh GPU runs or the original saved run records. See [repository contents](../docs/repository_contents.md) for the full setup and commands. Original commit IDs in frozen records resolve through the [history cleanup map](../docs/history_rewrite_map.json); scientific file hashes remain unchanged.

## Environment and data

The execution host uses Python 3.12.3, CUDA, torch 2.8.0+cu128, vLLM 0.11.0, and the frozen BF16 Qwen3-8B revision in `runtime/model_manifest.json`. The complete installed package versions are recorded in `runtime/requirements.lock.txt`; `runtime/reproduction_requirements.txt` contains the installation pins. A compatible NVIDIA GPU is required for model inference, simulation, updates, replay, and statistics. CPU work handles orchestration, tokenization, serialization, plotting, and TeX. The recorded host is an RTX PRO 4500 Blackwell with 32 GB VRAM.

Use `source runtime/env.sh` to keep caches and temporary files inside the study. On a fresh compatible environment, `python -m runtime.prepare_reproduction` obtains the pinned public model revision without replacing the original model manifest. It writes the local model path under `.runtime/`. This step downloads model weights and requires enough disk space; weights are not redistributed in the compact artifact.

The unchanged UCI archive/CSV, license attribution, chronological split, first-date calibration counts, and frozen real-data elicitation are included under `followup/data/`. Both the synthetic and real likelihood caches preserve model prompts and responses. The selected synthetic cache is `runtime/likelihoods/numeric_59609edbee5b9be9.json`. Other original caches document unsuccessful development interfaces; they are not substituted for the selected cache.

## Recorded-generation verification

Extract `ICAISC2027_followup_run_records.tar.gz` alongside the compact reproducibility archive, so its records land under `metacognitive_collection/followup/runs/`. The original study's records are a separate archive. Then, on the compatible CUDA host:

```bash
source runtime/env.sh
.venv/bin/python -m followup.replay
```

Replay reconstructs the complete potential-outcome world or real-record window, received reports, resources, generated-response parsing, numerical update, and action choice. It checks all action choices and generated-prompt hashes exactly. Numerical arrays use the pre-evaluation absolute tolerance of `1e-5`; FP32 CUDA reductions need not be bit-identical. After checking the recomputed report forecasts, replay uses their original committed decimal values in future histories so harmless numerical rounding does not change prompt bytes. Replay consumes saved generations; it does not generate replacement LLM responses or promise identical new samples on different software.

## Analysis and figures

```bash
.venv/bin/python -m followup.report --schedule followup/configs/evaluation.json --output followup/results/evaluation --evaluation
.venv/bin/python -m followup.figure_data
.venv/bin/python -m followup.plot_figures
.venv/bin/python -m followup.real_transition_diagnostic
python3 -m followup.paper_tables
```

The first three commands reproduce the frozen primary analyses and figure data. `real_transition_diagnostic` is a separately labeled descriptive audit, outside the confirmatory families; it cannot change primary claims. TeX formatting updates the three marked primary-comparison blocks directly inside `paper/main.tex`, with no new statistical calculations. The original `analysis.paper_tables` command writes four historical audit tables under `.runtime/first_study_tables`; these are not submission sources. All complete original comparison CSVs remain preserved. The result audit maps each compressed record to a SHA-256 digest, and figure manifests map every rendered figure to its archived inputs and plotting code.

## Fresh generation

On a fresh copy without evaluation run directories, the complete frozen pipeline is:

```bash
source runtime/env.sh
.venv/bin/python -m followup.finish
```

The schedule contains 4,236 episodes, 286,464 decisions, and 71,616 rollout generations. It uses a batch size of 64 and fixed per-world/per-epoch decoding seeds. Completed run directories are checkpoints, so this command skips their completed episodes. Use a separate copy for a new experiment; preserve the supplied results and distinguish new generations from the recorded evidence. Changes to scientific code, schedule, resources, or batch size fail the protocol checks.

The main-only manuscript can be rebuilt with `make -C paper`. `python3 -m runtime.package_artifacts --with-records` checks both studies, rebuilds the named source proof, checks PDF anonymity, and packages the two record archives. Its submission ZIP contains only `main.tex`, `references.bib`, the five referenced figures, and required publisher/build assets. Then `python3 -m runtime.audit_delivery` independently rebuilds named and anonymous versions from that ZIP, checks the essential equations and primary tables, rejects supplement references, and compares every record-archive file with its local original. Its `runtime/delivery_validation.json` report is outside the compact archive because it hashes the completed archives; this avoids a recursive or stale delivery record. The original first-study delivery report is preserved under `followup/first_study/`. Large archives, environments, and model caches are intentionally outside Git. No command here pushes commits or submits the paper.
