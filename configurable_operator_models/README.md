# Configurable operator decision models

This is an empirical study of configurable **synthetic** municipal dispatchers.
NYC 311 contributes observed arrival fields; urgency, decisions, service times,
and outcomes are simulated. Read [HANDOFF.md](HANDOFF.md) for the execution state,
the [research plan](research_plan.md), [computational plan](computational_plan.md),
and [prospective decisions](docs/implementation_decisions.md) for the methodology.
An implemented command does not imply a successful result.

The subsequent [capability extension](extension_v2/PROTOCOL.md) follows the
proposal's broader scope: configurable synthetic participants for exercises,
repeatable scenario ensembles, interfaces, trace delivery and uncertainty.
Its [source/selection lock](results/extension_v2/confirmation_lock.json) precedes
fresh October extraction and confirmation outcomes. The original study below
remains preserved. See the [capability report](docs/capability_extension.md),
[current manuscript](paper/main.pdf), and
[prototype commands and JSON client](extension_v2/report_usage.md).
The paper is titled **From Generative Models to Dispatch Exercises: Configurable
Operators with Auditable Decision Traces**. Its [application storyboard](figures/extension_v2/application_storyboard.pdf)
shows scenario setup, operator configuration, matched runs and trace inspection;
an [editable SVG](figures/extension_v2/application_storyboard.svg) is included.
The extension allows at most 9,000 additional model calls within the original
global ceiling; its implemented cumulative cap is 52,749 attempts.

The first frozen experiment is complete: 11,819 observed arrivals across 95 days,
380 held-out probe pairs, 640 direct-reference episodes and 12,800 compact
episodes. All episodes passed exact replay. H1, Hprev, Hmix and H2 were not
established; H3 measured 111.6× complete-episode speedup on this Pod. These are
synthetic-model results. The [numerical summary](results/summary.json) preserves
every registered decision. The original manuscript is preserved in the first-study
source and evidence archives; the current paper also reports its null results,
finite-reference interval limitation and failed coverage/calibration gates.

The current paper is self-contained in `paper/`: [main.tex](paper/main.tex) is
the sole LaTeX text source, [references.bib](paper/references.bib) is its local
bibliography, and all five figure PDFs and the official class/style files sit
beside them. The selected title is compiled in the current 13-page `main.pdf`.
Author details are inline
in a conditional block in `main.tex`; the delivery builder creates an identified
source package that compiles with all three authors by default. Alexander V.
Mantzaris is first and corresponding author. See [format verification](docs/paper_format.md).

Paper editing, all five figure renderings, LaTeX compilation and submission
packaging run **locally**. The user clarified this presentation boundary on
December 2; completed research stays on RunPod. To rebuild locally:

```bash
cd ~/Documents/repos/ICAISC2027/configurable_operator_models
.runtime/paper/bin/python extension_v2/report_local.py
```

For an initial workstation setup, create the small presentation environment:

```bash
python3.10 -m venv .runtime/paper
.runtime/paper/bin/python -m pip install -r extension_v2/report_requirements.txt
```

The full command renders the four empirical figures from committed numerical
plot inputs and CSV/JSON summaries, redraws the overview from its previously
selected case, and builds/checks the anonymous and identified packages. It
loads no models and runs no simulations or scientific tests. For text edits
alone, add `--paper-only`. The verified full workflow uses the retained publisher
snapshot from the durable evidence archive; its logs and packages go to
`~/Documents/ICAISC2027-operator-evidence/local_presentation/` by default.
`OPERATOR_PRESENTATION_ROOT` can select another directory outside the checkout.
The [local verification](results/extension_v2/local_presentation_verification.json)
is separate from the historical RunPod scientific verification and generative
reviews. The new image bytes have not received new generative reviews.

The `paper/` directory also compiles independently with `latexmk -pdf main.tex`
and the TeX packages documented in [paper_format.md](docs/paper_format.md).
Every manuscript, bibliography, template and figure dependency is tracked in
Git; source ZIPs, auxiliary files, caches and bulk evidence remain outside Git.
`main.tex` remains the sole LaTeX text source. Existing marked numerical blocks
can be refreshed by the archived RunPod reporting workflow; ordinary editing
and local compilation do not regenerate scientific results.

Data acquisition, simulations, model inference, training, experimental tests
and scientific analysis remain in the authorized RunPod workflow. Its scientific
environment is `/workspace/operator_models_runtime`; the separate inference
environment is `/workspace/operator_inference_runtime`. Their exact installed
versions are in the two original requirement lock files. Source lives at
`/workspace/ICAISC2027/configurable_operator_models` on the Pod. Frozen sources
and protocols are unchanged by the local presentation workflow.

`OPERATOR_EVIDENCE` must be outside the checkout (default
`/workspace/operator_models_evidence`). Dataset extracts, raw generations,
trajectories and fitted checkpoints are excluded from Git. Completed shards
validate inputs and output hashes before resuming. The transactional call ledger
counts failed attempts and enforces 55,000 total calls, including at most 600
pilot calls. Final scientific source and selected checkpoint hashes are bound
in `results/manifests/protocol_freeze.json` before test access. Do not edit them
in place or retune against test outcomes.

The following is the historical first-study sequence. To reproduce its old
reporting stages, restore the recorded first-study source snapshot into a
separate directory; its generators target the old paper layout. Use the commands
above for the current paper.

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
python scripts/run_stage.py auditor_1 judge-stack --clear-cache
python scripts/run_stage.py auditor_2 judge-stack --clear-cache
python -m operator_models.cli analyze
python scripts/render_print_figures.py
python scripts/report_failures.py
python scripts/prepare_paper.py
python scripts/verify_report.py
python scripts/build_paper.py
python scripts/run_stage.py auditor_2 presentation
python scripts/run_stage.py auditor_1 presentation --clear-cache
python scripts/verify_delivery.py
python scripts/resource_report.py
```

Each server wrapper binds localhost, waits for the requested model role, and
stops only its own process group. Cache clearing removes only redownloadable
weights, after verifying no service owns the port. It never removes evidence.
Cached reference generations are replayed, not resampled selectively. Repeated
scientific commands validate immutable records; fresh runtime benchmarks require
fresh registered blocks, and cannot use cached generations as fast inference.

Compact first-study numerical tables live in `results/tables/`; its four empirical figures in
`figures/`. The separate artificial reporting
dry run exercises the pipeline without test data and deletes all fixture outputs.
It does not supply any empirical values. The archived `scripts/build_paper.py`
compiles the historical source package on RunPod. Its former multiple-source
layout is retained in the archives and Git history.

The 21 compact CSV tables reproduce the four figures. Restoring the evidence
archive also permits numerical analysis from saved predictions and reference
draws without loading any model weights. Use the locked runtime on RunPod;
fresh language-model sampling is not an exact reproduction of archived outputs.
For a first-study reporting rebuild in that restored directory, run `analyze`, `render_print_figures.py`,
`report_failures.py`, `prepare_paper.py`, `verify_report.py`, and `build_paper.py`
in that order. Re-audit changed claim/image hashes before delivery; existing
matching calls are cached. The final delivery check itself makes no model calls.
LaTeX requires the packages and versions recorded in `results/manifests/delivery.json`,
including the full `cm-super` vector-font package.

`analysis.json` binds the registered tables; `resources.json` accounts for all
attempts including later presentation reviews. `presentation_auditor_*.json`
preserve independent claim and original visual reviews, while
`figure_review_with_context.json` supplies the separate review with actual
captions and executable geometry. Neither review overrides failed scientific
gates. `docs/execution_notes.md` records all presentation-only refinements.

The Pod overlay is ephemeral. `scripts/archive.py NAME` creates an immutable
hashed snapshot outside the checkout, including a consistent SQLite backup.
Transfer and verify it at the durable destination in
`results/manifests/artifacts.json`. Do not terminate the Pod before essential
artifacts have verified external copies. All commits stay on `main`; pushing
is manual.
