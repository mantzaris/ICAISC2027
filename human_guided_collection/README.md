# Cognitive Fatigue Modeling for Human-Guided Multi-Domain Intelligence Orchestration

The current ICAISC 2027 manuscript focuses on **allocating limited operator
attention through selective report review**. Cognitive fatigue and visual
distraction motivate the work. Measured outcomes include charged reviews and
an exploratory set of scheduled-text and trace diagnostics. Lower visual
clutter, workload and experienced fatigue have not been demonstrated. A separate
conditional computational model now quantifies fatigue-related load under
explicit, uncalibrated effort assumptions.
The [attention-focused revision and future validation plan](docs/attention_focus.md)
distinguishes these outcomes without changing the completed primary claim. Cited annotations change candidate measurement
dependencies; a new downstream review-gain equation accounts for later sensing.
A linked network/list workbench lets an operator inspect, preview and commit
those edits, override acquisition, and export a reproducible decision trace.

**The third GPU study is complete and audited.** It uses 8,192 synthetic episodes
and 1,416 semi-synthetic episodes built from real USGS measurements, with Qwen and
Phi as report interpreters. All four registered runs cover 220,984 rollouts.
Replay reproduces all 883,936 decisions with zero numerical discrepancy.

The results support a limited efficiency contribution:

- Synthetic review calls fall by **57.3%** versus reviewing both reports, while
  meeting the declared .005 Brier noninferiority margin.
- Semi-native review calls fall to zero with the same noninferiority finding.
  Predictions exactly match never-review, so this is avoided review cost,
  not native predictive improvement.
- Overall synthetic Brier improves from **.10650 to .09773** against a strong
  sensor mixture in a corrected secondary comparison (Holm p=.0014).
- The required .005 improvement on changed synthetic structures is ruled out.
  **Four of five primary targets pass; the joint claim fails.**
- A shared verifier rejects all copied-source declarations despite correct
  model interpretations. A low-truth stress harms prediction. General deception
  robustness and improved human performance are not established.

The [study report](repair/README.md), [prospective plan](repair/analysis_plan.md),
[derivation](repair/derivation.md), [complete results](repair/results/final.json)
and [checkpoints](progress.md) retain the evidence and limitations.
The initial freeze was committed as 632a104. A documented seed-boundary
correction, committed as 17e5396 before numerical scoring, changed neither
development selection nor native snapshots.

An [additional exploratory analysis](attention_metrics/README.md), requested
after the original study window closed, examines nine attention-demand
diagnostics in 172,944 saved rollouts. Against fixed polarity, selective review
supplies **17.5% fewer report words** and executes **13.5% fewer operations**.
Against always-review, text exposure falls **57.3%**, rejected interpretations
**59.9%**, and misleading-notice exposures **55.8%**. These are simulated
schedule quantities, not human fatigue reductions. Fixed polarity has fewer
rejected interpretations and adverse report contributions; entropy review has
fewer mode changes. All 54 corrected comparisons and unfavorable results are
retained. The analysis uses the GPU and leaves the original studies unchanged.

The [conditional fatigue-load analysis](fatigue_model/README.md) combines
observable operations, text exposure, mode changes and rejected interpretations.
Under illustrative unit linear costs, synthetic modeled load is **28.0% lower
than always-review** and **9.8% lower than fixed-one review**. All 12,915 tested
settings favor selective review over always-review in mean modeled load, but
the fixed-one comparison reverses under expensive rejection handling and is
inconclusive with squared effort. These are assumptions to test, not fitted
human fatigue reductions. The [main figure](figures/fatigue_model.pdf),
[sensitivity figure](figures/fatigue_sensitivity.pdf) and complete 24-comparison
table retain those limits. The expected accumulation curves are transformations
of proxy means, not independent psychological evidence.

The anonymous main paper has **14 LNCS pages and five figures**, including
two networks with **40 nodes and 58 typed links each**. The named version also
has 14 pages; the supplement has 55. The workbench passes fifteen scripted
browser checks. These establish functionality, not human usability or a
graph-over-list benefit. [Launch and reproduction guide](repair/REPRODUCE.md).

Read the [anonymous paper](paper/main.pdf), edit the [single LaTeX source](paper/main.tex), or download the [named source ZIP](paper/ICAISC2027_named_source.zip). The [paper directory](paper/) also contains every figure and the bibliography. To build the author version or the anonymous supplement, run `make named` or `make supplement` in that directory.

The named authors are Alexander V. Mantzaris and Haley Stinebrickner at UCF,
and James H. Korris at Creative Technologies Inc. The submission PDF remains
anonymous. The [package manifest](runtime/paper_package.json) records page counts,
author checks, five figures, network counts and evidence coverage.

The two earlier completed studies remain intact. The
[first stage](results/study_summary.md) has 26,427 rollouts and a failed joint
claim despite a positive native comparison against the preselected agent.
The [IPV follow-up](followup/results/study_summary.md) has 28,945 rollouts,
failed equation margins and inconclusive agent-review margins. Its secondary
Phi synthetic gating benefit remains separately reported. Different targets
and acquisition schedules are not pooled or treated as a before/after trial.

Each stage has its own ignored reproduction archive. The original and IPV
archives remain unchanged, at 395.7 MB and 492.1 MB respectively.
The [third archive](artifacts/repair_exact_reproduction.tar.gz) is **72.9 MB**.
All 804 evidence files passed checks on both machines against the
[manifest](repair/artifact_inventory.json); its archive SHA-256 is identical
on both copies. It retains raw bytes, editor outputs, full trajectories and
the paper snapshot before the attention-focused editorial revision. The
current PDF/source bundle and its revision record are separate from that immutable
science archive. [Local verification](repair/results/archive_verification_local.json). Weights and environments are excluded. See the
[parent reproduction guide](REPRODUCE.md) and [third-stage guide](repair/REPRODUCE.md).

The added diagnostics have a separate small ignored evidence archive, linked
to the unchanged third-stage archive by checksum. See the
[diagnostic reproduction guide](attention_metrics/REPRODUCE.md); per-episode
records, model weights and paper bundles are excluded from Git.
The later conditional model has its own [reproduction guide](fatigue_model/REPRODUCE.md)
and small ignored archive; it preserves all four earlier archives.

The method builds on [Mantzaris et al. (2019)](https://link.springer.com/article/10.1186/s40537-019-0187-2):
event-label networks gain typed provenance, executable edits and action traces.
The short snapshot study does not test an adaptive-window advantage.
All scientific inference, planning and resampling use CUDA; generative models
interpret reports. Parsing, orchestration and rendering use CPU. No CPU/GPU
speedup or measured per-policy energy saving is claimed.

DARPA topic DPA27BZ02-DV002 motivates resource-constrained orchestration.
During-collection human intervention deliberately extends its mission-entry/exit
interaction boundary. Public environmental data and controlled notices do not
constitute an operational intelligence evaluation. The [initial research
plan](research_plan.md) remains as planning history.

All three stages and delivery completed within the original 28-hour limit;
[session metadata](repair/session.json) records the elapsed time. All owned study
jobs have stopped; **the Pod itself remains running**.
The original execution deadline is November 27, 2026, 22:13:07 UTC.
All commits stay on main; **nothing is pushed or submitted**. The user handles
pushing and submission. [Delivery notes](docs/submission_notes.md).
