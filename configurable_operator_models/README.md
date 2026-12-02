# Configurable civilian operator models

This is an empirical study of configurable **synthetic** municipal dispatchers.
NYC 311 contributes observed arrival fields; urgency, decisions, service times,
and outcomes are simulated. Read [HANDOFF.md](HANDOFF.md) for the execution state,
the [research plan](research_plan.md), [computational plan](computational_plan.md),
and [prospective decisions](docs/implementation_decisions.md) for the methodology.
An implemented command does not imply a successful result.

All scientific commands run on the authorized RunPod. Local work is source
editing, Git, transfer, and integrity verification. The scientific environment
is `/workspace/operator_models_runtime`; the separate inference environment is
`/workspace/operator_inference_runtime`. Their exact installed versions are in
the two requirement lock files. Source lives at
`/workspace/ICAISC2027/configurable_operator_models` on the Pod.

`OPERATOR_EVIDENCE` must be outside the checkout (default
`/workspace/operator_models_evidence`). Dataset extracts, raw generations,
trajectories and fitted checkpoints are excluded from Git. Completed shards
validate inputs and output hashes before resuming. The transactional call ledger
counts failed attempts and enforces 55,000 total calls, including at most 600
pilot calls. Final scientific source and selected checkpoint hashes are bound
in `results/manifests/protocol_freeze.json` before test access. Do not edit them
in place or retune against test outcomes.

The executed sequence is:

For an existing locked run, resume the unfinished stage from the handoff.
Do not rerun source/model preflight and replace its pinned metadata; a new
retrieval belongs to a separately registered protocol.

```bash
cd /workspace/ICAISC2027/configurable_operator_models
source /workspace/operator_models_runtime/bin/activate
export OMP_NUM_THREADS=4 OPENBLAS_NUM_THREADS=4 MKL_NUM_THREADS=4
python scripts/verify.py
python -m operator_models.cli preflight
python -m operator_models.cli data --split train
python -m operator_models.cli data --split development
python -m operator_models.cli prepare
# Pilot/model calibration and two explicit protocol locks are recorded in manifests.
python scripts/run_stage.py teacher labels --clear-cache
python -m operator_models.cli train --resume
# Only after final evaluation lock:
python scripts/run_stage.py teacher reference --clear-cache
python -m operator_models.cli compact
python scripts/run_stage.py teacher render
python scripts/run_stage.py auditor_1 sensitivity --clear-cache
python scripts/run_stage.py auditor_1 audit
python scripts/run_stage.py auditor_2 audit --clear-cache
python -m operator_models.cli analyze
python scripts/render_print_figures.py
python -m operator_models.manuscript
python scripts/run_stage.py auditor_2 presentation
python scripts/run_stage.py auditor_1 presentation --clear-cache
python scripts/build_paper.py
```

Each server wrapper binds localhost, waits for the requested model role, and
stops only its own process group. Cache clearing removes only redownloadable
weights, after verifying no service owns the port. It never removes evidence.
Cached reference generations are replayed, not resampled selectively. Repeated
scientific commands validate immutable records; fresh runtime benchmarks require
fresh registered blocks, and cannot use cached generations as fast inference.

Compact numerical tables live in `results/tables/`; four empirical figures in
`figures/`; manuscript sources in `paper/`. The separate artificial reporting
dry run exercises the pipeline without test data and deletes all fixture outputs.
It does not supply any empirical values. `scripts/build_paper.py` compiles an
isolated source package on RunPod. `paper/authors.tex` contains the user-supplied
author metadata; `main.tex` builds anonymously and `identified.tex` builds the
separate identified version. The anonymous source archive excludes author files.

The Pod overlay is ephemeral. `scripts/archive.py NAME` creates an immutable
hashed snapshot outside the checkout, including a consistent SQLite backup.
Transfer and verify it at the durable destination in
`results/manifests/artifacts.json`. Do not terminate the Pod before essential
artifacts have verified external copies. All commits stay on `main`; pushing
is manual.
