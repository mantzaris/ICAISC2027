# Run the capability prototype

All commands below run on the authorized RunPod, in
`/workspace/ICAISC2027/configurable_operator_models`, with the existing runtime.
Raw evidence belongs under `/workspace/operator_models_evidence`, outside Git.
The frozen implementation and checkpoint hashes are checked on each run.

The complete study is resumed with these commands, in order:

```bash
/workspace/operator_models_runtime/bin/python extension_v2/study.py confirmation
/workspace/operator_models_runtime/bin/python extension_v2/server.py teacher confirmation --clear-cache
/workspace/operator_models_runtime/bin/python extension_v2/server.py auditor_1 confirmation --clear-cache
/workspace/operator_models_runtime/bin/python extension_v2/server.py auditor_2 confirmation --clear-cache
/workspace/operator_models_runtime/bin/python extension_v2/analysis.py confirmation
/workspace/operator_models_runtime/bin/python extension_v2/report_figures.py
/workspace/operator_models_runtime/bin/python extension_v2/report_storyboard.py
/workspace/operator_models_runtime/bin/python extension_v2/report_prepare.py
/workspace/operator_models_runtime/bin/python extension_v2/report_build.py
/workspace/operator_models_runtime/bin/python extension_v2/report_format.py
/workspace/operator_models_runtime/bin/python extension_v2/report_verify.py
```

Completed scientific records are reused by call/episode identifiers. Do not edit
frozen scientific files or replace confirmation days. If NYC returns a transient
HTTP service error, `report_resume.py` repeats the same command and retains its
failed logs; it changes no scientific settings. Models load one at a time.
`--clear-cache` removes only public redownloadable model weights, not evidence or
fitted student checkpoints. No command provisions new resources or pushes Git.

For an external simulator, the packaged one-shot client reads an observation and
writes a decision distribution, sampled action/delay, executable cards and source
provenance as JSON. `report_verify.py` creates an example observation from the
prospectively selected trace and smoke-tests this separate-process boundary.

```bash
/workspace/operator_models_runtime/bin/python extension_v2/report_demo.py \
  --input /workspace/operator_models_evidence/extension_v2/demo/example_observation.json \
  --output /workspace/operator_models_evidence/extension_v2/demo/decision.json \
  --base P --variant project --latency 0.25 --proficiency 0.75 --policy verify_stale
```

The latency value above requests 2.5 simulated minutes of mean decision delay;
the verify-stale budget is 0.125. It does not assert a human reaction time. Use
`--base D` for the ordinary-distillation controller, `--variant override` for the
adjacent-delay comparator, or `--variant canonical` for ordering/validation only.
The environment must still apply physical feasibility guards and simulate
consequences. The JSON client is packaging around the frozen predictor, added
after freeze; its smoke test is not a new statistical confirmation experiment.

The four figures and capability report use the full frozen matrix. Presentation
scripts start with `report_` so they can format results without changing the
scientific source lock. These scripts cannot redefine the registered comparisons.
The original study is preserved separately. The final artifact manifest lists
both the required original evidence archive and the extension archive, along
with verified durable copies and source packages.

The additional application storyboard is a vector schematic with a numerical
inset from the already selected nominal trace. Its map and run paths are
illustrations, not new measured geography or trajectories. Regenerate its PDF,
editable SVG and PNG with `report_storyboard.py`, then run `report_prepare.py`,
`report_build.py` and `report_verify.py`. The four empirical figures are retained;
the manuscript has five figures including the new overview.

The current draft lives directly in `paper/`: `main.tex` is the only manuscript
text source, with `references.bib`, all five figure PDFs, `llncs.cls` and
`splncs04.bst` alongside it. `report_prepare.py` refreshes marked blocks inside
that file; no generated `.tex` fragments are used. `report_build.py` compiles
clean, isolated copies of the directory and writes `paper/main.pdf`. It also
creates flat anonymous and identified source ZIPs under the external evidence
directory's `delivery/`. The identified ZIP's `main.tex` displays the authors
by default; the repository draft and anonymous ZIP compile anonymously.

`report_format.py` checks the retained ICAISC instructions and official Springer
class/style hashes, fonts, print area, captions, figure descriptions, abstract,
author order and confirmed declarations. See `docs/paper_format.md` for TeX
dependencies and page guidance. Rebuilding layout makes no language-model calls
and does not revise the scientific lock or cached findings.
