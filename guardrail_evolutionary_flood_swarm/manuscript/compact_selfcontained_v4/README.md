# Self-contained paper

This revision integrates the recorded episode storyboard and all four quantitative multipanel figures into one manuscript, with two tables, six equations, two algorithms and two conditional propositions. All five figure images and all numerical results are unchanged. Search-figure references now resolve inside this paper. The proposal-aligned title is retained. Earlier papers and the former separate supplement remain preserved as historical artifacts.

The official ICAISC 2027 instructions, rechecked December 2, 2026, prefer papers around 12 pages and do not explicitly state whether a separate research supplement is accepted. This version does not depend on one. See `docs/conference_requirements.md`.

From the project directory, build with the existing `manuscript/compact/build.py` using a new output directory under `work/`, `--source-dir manuscript/compact_selfcontained_v4`, `--results data/manifests/compact_study_results_v1.json`, `--resources work/compact_reporting_v1/run2/resource_census.json`, and `--figures figures/compact_selfcontained_v5`. The copied result generator changes only the expected figure count and the internal search-figure reference. It retains every data-validation gate. No new model call, training transition or simulation is required.

The delivery includes one relative-path LaTeX wrapper for the entire paper. The review receipt binds all source, data, figure, PDF and rendered-page hashes; the verifier checks those bindings, not a new raw-data audit. Full raw evidence remains retained locally.
