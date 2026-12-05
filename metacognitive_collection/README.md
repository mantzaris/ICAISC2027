# Autonomous Metacognitive Collection Orchestration for Multi-Domain Intelligence: Generative Temporal Explanations

This directory contains the software, experimental evidence, and ICAISC 2027 manuscript for a generative AI system that decides which sensor to sample next under limited resources. The system monitors forecast errors and considers whether disagreement reflects a faulty sensor or a genuine change in the world. It adapts its beliefs and collection choices without retraining the language model.

**Status, 26 November 2026: the experiments are complete and the paper is ready for author draft review.** The evidence supports a bounded methodological contribution with substantial improvements under sensor corruption and clearly reported failures. Submission should follow the authors' scientific review, revisions, and approval of those claims. No conference submission or remote Git push has been performed.

## Start with the paper

| File | Purpose |
| --- | --- |
| [paper/main.pdf](paper/main.pdf) | Read this compiled paper. It is 12 pages including references. |
| [paper/ICAISC2027_submission_sources.zip](paper/ICAISC2027_submission_sources.zip) | Download the self-contained named submission sources. |
| [paper/main.tex](paper/main.tex) | Edit this manuscript source. All manuscript text, essential equations, tables, captions, and author details are here. |
| [paper/references.bib](paper/references.bib) | Edit the bibliography here. |
| [paper/submission_guide.md](paper/submission_guide.md) | Build and submission-file instructions. |

The paper contains **five figures, ten labeled equations, and two result tables**, including all primary comparisons and the tests intended to detect harmful adaptation. There is no supplemental manuscript or reference to one in `main.tex` or `main.pdf`. All five figure PDFs, the bibliography, and the required Springer class and style sit beside `main.tex` in [paper/](paper/).

The working `main.tex` uses `\anonymoustrue`, so `main.pdf` hides author details. Changing that line to `\anonymousfalse` displays the supplied authors and affiliations. Both modes have been built at 12 pages. Files under `artifacts/` are generated delivery copies and archives; ordinary reading and editing should use `paper/main.pdf` and `paper/main.tex`.

## Research scope

The research question is: **Can a frozen generative agent improve collection decisions by retaining evidence between arrivals and comparing explicit explanations of sensor faults with genuine state changes?**

The application motivation is autonomous metacognitive collection across heterogeneous information sources. In this project, *autonomous* means choosing sources automatically, *metacognitive* means monitoring forecasts and revising beliefs about state and source reliability, and *orchestration* means allocating sensing under shared energy, bandwidth, delay, and verification constraints.

The experiments use two kinds of evidence:

- **Synthetic asynchronous sensors:** controlled worlds with stable states, genuine changes, drifting sensors, and false reports. Additional tests introduce missing readings, dependent verification, multiple faulty sources, smaller budgets, and repeated fault/repair cycles.
- **Real measurements:** public UCI Room Occupancy Estimation recordings of motion, CO2, light, and sound. A chronological calibration/development/test split yields 89 held-out windows across five dates. Untouched recordings and separately injected faults are evaluated separately. See [data provenance and encoding](followup/data/README.md).

These are multi-sensor proxies for the intended multi-domain application. The real experiment replays one room's measurements using assigned sensing costs and delays. It does not validate operational intelligence collection, physical emissions savings, or adaptation to unrestricted deception.

## How the software works

The implementation combines a **frozen Qwen3-8B generative model** with an explicit numerical collection controller. The model produces state/cause proposals and counterfactual probabilities of possible sensor readings. The controller evaluates those proposals against received evidence and selects feasible requests. No classifier is trained and no language-model weights are updated during the experiments.

Each episode follows this loop:

1. Receive the readings whose delays have elapsed. Hidden truth and uncollected measurements remain available only to the evaluator.
2. Compare readings with forecasts committed before they arrived. Periodically generate updated state and cause proposals from the received history.
3. Update the numerical belief over possible states and causes. The temporal method explicitly considers hypothetical change times and one- or two-source faults.
4. Score available requests by expected information gain and resource cost. Enforce hard budgets and, where applicable, reserve resources for later verification.
5. Record the selected action, alternatives, constraints, forecast, generated output, and subsequent outcome. Saved generations allow decisions to be replayed and checked.

Two approaches extend the earlier feedback-based methods:

- **Paced collection with evidence retention (Paced):** spread spending over the episode, protect later verification opportunities, and hold the current belief while no new nonmissing evidence arrives.
- **Generative temporal explanations (Segmented):** retain those collection rules while comparing explicit temporal fault/change explanations. A bounded hypothesis family, tempered generated proposal weights, and category-balanced support define the new domain-specific update.

Comparators include fixed probing and adaptations of generative Bayesian experimental design (BED), with static, age-dependent, or forecast-error-dependent evidence weighting. Component removals test which parts help. The [BED-LLM adaptation notes](baselines/bed_llm_adaptation.md) document the changes; published benchmark scores are not reproduced. The contribution builds on established Bayesian design, changepoint inference, robust weighting, and budget-allocation ideas.

Model inference, simulation, belief updates, collection scoring, numerical replay, and statistical reductions ran on an **RTX PRO 4500 Blackwell GPU** using CUDA. CPU work handles orchestration, tokenization, file operations, plotting, and LaTeX. The recorded environment uses Python 3.12, PyTorch, and vLLM with a pinned BF16 model revision.

## Code and evidence map

| Location | Responsibility |
| --- | --- |
| [src/](src/) | Shared generative interface, asynchronous simulator, observation history, forecast-error monitoring, information scoring, resource constraints, and original experiment runner. |
| [followup/model.py](followup/model.py), [followup/data.py](followup/data.py) | Reuse the frozen model for real recordings; prepare chronological data splits, encodings, and replayable measurement windows. |
| [followup/policies.py](followup/policies.py) | Implement pacing, evidence retention, temporal hypotheses, and component-removal variants. |
| [followup/run.py](followup/run.py), [followup/finish.py](followup/finish.py) | Run the frozen schedule with checkpoints; validate scientific-source and resource hashes; coordinate analysis, replay, and figure production. |
| [analysis/](analysis/), [followup/report.py](followup/report.py) | Extract recorded outcomes and calculate paired comparisons, uncertainty intervals, and prespecified success decisions. |
| [analysis/replay.py](analysis/replay.py), [followup/replay.py](followup/replay.py) | Reconstruct decisions from saved generations and verify actions, prompts, forecasts, and resource accounting. |
| [followup/figure_data.py](followup/figure_data.py), [followup/plot_figures.py](followup/plot_figures.py), [followup/paper_tables.py](followup/paper_tables.py) | Derive figure inputs, render plots, and format the primary result tables inside `main.tex`. |
| [tests/](tests/), [followup/tests/](followup/tests/) | Scientific checks of information calculations, causal visibility, budgets, updates, recovery definitions, and statistics. |
| [runtime/](runtime/) | Environment/model records, reproduction setup, execution tools, packaging, and delivery checks. |
| [results/](results/), [followup/results/](followup/results/) | Original and follow-up results, claim audits, replay reports, and completion records. |
| [preregistration.json](preregistration.json), [followup/protocol.json](followup/protocol.json) | Separate protocols frozen before their respective evaluations. These are timestamped local records, not public registrations. |
| [followup/first_study/](followup/first_study/) | Historical manuscript and delivery record for the original study. |

`runs/` and `followup/runs/` contain the detailed local experiment records. Git retains source code, frozen protocols and inputs, compact reference results, the compiled paper, its submission source ZIP, and all manuscript inputs. Model weights, environments, caches, raw runs, Parquet outputs, large derived traces, rendered PNG/SVG files, and bulk delivery archives are local outputs excluded from Git. The small original UCI ZIP remains tracked because the frozen protocol validates its exact hash.

A fresh clone includes the readable PDF. Run `make -C paper source-zip` to rebuild the PDF and refresh the submission ZIP after edits. It can inspect the compact results and rerun the experiments with the pinned GPU environment. Replaying the original generations additionally requires the separately preserved run-record archives. See [repository contents and history cleanup](docs/repository_contents.md) and the [reproduction instructions](followup/REPRODUCIBILITY.md).

## What was accomplished

Two separately frozen evaluations were completed. Each retains its own protocol, comparisons, and results.

| Evaluation | Episodes | Decisions | Role |
| --- | ---: | ---: | --- |
| Original study | 4,032 | 277,248 | Tested feedback-based collection and exposed unresolved improvement, recovery, and specificity concerns. Also completed 432 separate same-history probes. |
| Follow-up | 4,236 | 286,464 | Tested the two new approaches, component removals, stresses, and synthetic/native/injected-real conditions. Completed 71,616 rollout generations. |

The follow-up produced the main positive findings. **Brier error measures squared probability error; lower is better.** The following are mean errors, not classification accuracy percentages.

| Endpoint | Temporal BED | Feedback BED | Paced | Segmented |
| --- | ---: | ---: | ---: | ---: |
| Early synthetic corruption | 0.1016 | 0.0913 | 0.0904 | 0.0113 |
| Late synthetic corruption | 0.1986 | 0.1918 | 0.1644 | 0.0219 |
| Untouched real recordings, equal-date mean | 0.1636 | 0.1471 | 0.1827 | 0.0290 |

Segmented lowers early and late synthetic corruption error by approximately **89% relative to temporal BED**. All four primary early/late contrasts against temporal and feedback BED have corrected 99.375% intervals below zero. Each contrast pairs 192 corrupted worlds. Exploratory stress tests also favor the method under several resource and observation problems.

Native real-recording error is approximately **82% lower relative to temporal BED**, and the corrected bootstrap comparisons favor Segmented. That evidence is limited: it comes from five dates in one room, secondary sign-flip tests do not reject, and only one of the 89 windows contains an occupancy transition. One date's mean favors temporal BED instead.

The unsuccessful results are part of the contribution:

- **Pacing alone does not establish primary improvement.** Preserving checks helps resource availability but does not ensure accurate inference.
- **Neither approach meets the complete prespecified success criterion.** Genuine-change noninferiority remains unresolved. Segmented's average change error is slightly better than the references, but uncertainty cannot exclude the declared harm margin.
- **Generated proposal weights do not demonstrate added value.** Uniform weights improve early corruption error in component tests. Those controls still use generated likelihoods, so the experiments do not establish that an LLM is necessary.
- **Mechanism and transfer claims remain bounded.** Some component removals have uncertain effects; one backbone, binary states, fixed cause families, and one real room limit generalization.

Read the [complete follow-up claim audit](followup/results/claim_audit.md) for intervals, success rules, adverse cases, and attribution limits, and the [original claim audit](results/claim_audit.md) for the earlier findings.

The evidence is auditable. All **286,464 follow-up actions and 71,616 prompt hashes** matched recorded-generation replay exactly; the largest numerical difference was **8.84e-6**, below the frozen **1e-5** tolerance. All **1,543 invalid generations** remain in the analysis. Replay verifies saved execution; fresh language-model sampling on another host has not been shown to reproduce identical outputs. See [replay results](followup/results/replay.json) and the [delivery validation](runtime/delivery_validation.json).

## Readiness for author review and submission

**Yes: this is sufficiently developed for author draft review now.** The research has a concrete methodological contribution, prior-method comparisons, completed synthetic and real-data experiments, component/stress tests, reproducible decision records, and a complete manuscript. The manuscript reports positive findings and failed criteria. A mixed outcome does not make the experimental work incomplete.

**Submission can follow author review and revision, provided the claims remain within the tested scope.** The current evidence supports a useful temporal collection mechanism, not general metacognitive reliability or proven necessity of generative AI. The authors should review the equations and baseline adaptations, the novelty framing and citations, the interpretation of corrected intervals and failed guards, and the final manuscript/authorship details before approving submission.

The most consequential remaining scientific gaps are a matched non-generative likelihood/controller comparison and broader independent real-data evaluation with more genuine transitions. These gaps limit the strength of the claims. They need further experiments if the intended claim is that generative AI itself causes the advantage or that the system is broadly reliable in operational settings. They do not prevent author review of the present bounded experimental paper.

Technical preparation is complete: both author modes build at 12 pages, all five figures and essential equations are in the main paper, and independent source-archive builds pass font, reference, anonymity, and page-count checks. The [conference instructions](https://icaisc.eu/) prefer around 12 pages without stating a hard maximum; this project enforces a conservative 12-page ceiling including references. Author approval and conference submission remain outstanding. Technical readiness is not a prediction of acceptance.

## Build or reproduce

For ordinary manuscript edits, run from this directory:

```bash
make -C paper
```

This rebuilds `paper/main.pdf` from `paper/main.tex` using the bibliography, figures, and bundled Springer files. It requires a LaTeX installation with `latexmk`, not a GPU or a new experiment run.

For the configured CUDA research environment, the follow-up entry point is:

```bash
source runtime/env.sh
.venv/bin/python -m followup.finish
```

Use the [full reproduction guide](followup/REPRODUCIBILITY.md) for pinned dependencies, model retrieval, raw-record requirements, analysis, and replay. Preserve the original protocols and results; use a separate copy for a fresh reproduction or changed experiment. Existing completed run directories are checkpoints, so the entry point skips completed episodes rather than generating an independent replicate.

After manuscript revisions, the optional delivery workflow is:

```bash
python3 -m runtime.package_artifacts
python3 -m runtime.audit_delivery
```

Packaging checks both completed studies and produces delivery copies and archives. Add `--with-records` to the packaging command when creating or replacing the full run-record archives; the delivery audit expects those archives to be available. Neither command pushes commits or submits to the conference. All project commits stay on `main`; the user handles pushing and submission.
