# Autonomous Metacognitive Collection Orchestration for Multi-Domain Intelligence: Generative Temporal Explanations

An ICAISC 2027 research project on whether a frozen generative agent can use forecast errors and temporal fault/change explanations to adapt evidence weighting and source selection under asynchronous faults and genuine environmental change. Autonomy refers to automated source selection, metacognition to monitoring and revising state/source-reliability beliefs, and orchestration to allocation across heterogeneous sources under shared budgets. Multi-domain intelligence is the intended application; the evidence comes from synthetic and real multi-sensor proxies, with no operational multi-domain validation.

**Follow-up evaluation complete:** [two new approaches](followup/research_plan.md) add paced evidence retention and temporal change/fault explanations, tested on both fresh synthetic worlds and [real occupancy measurements](followup/data/README.md). The separate frozen evaluation contains 4,236 episodes, 286,464 decisions, and 71,616 generations. [Follow-up findings](followup/results/claim_audit.md) distinguish the strong corruption improvements, limited real-data evidence, and unmet genuine-change guards. Every follow-up decision and rollout prompt passed [recorded-generation replay](followup/results/replay.json). The [delivery report](runtime/delivery_validation.json) records archive and PDF checks. Original code and results remain preserved.

**Preserved first study:** 4,032 GPU-run evaluation episodes, 277,248 decisions, 432 separate same-history probes, five main figures, two supplementary figures, and complete recorded-generation replay. The [claim audit](results/claim_audit.md) distinguishes supported findings from unresolved hypotheses. The feedback update has 15.2% lower mean corruption error than temporal BED, but its adjusted interval includes zero and its specificity guards fail. The study does not establish robust superiority over that comparator.

The [anonymous paper](paper/main.pdf) is a complete main-only submission introducing generative temporal explanations. Both anonymous and named versions are **12 pages including references**, matching the conference's preferred length; packaging enforces this conservative ceiling. Edit [main.tex](paper/main.tex) directly: it contains the essential equations, all five main figures and their captions, complete primary comparison/guard tables, limitations, and author block. [references.bib](paper/references.bib) is the single bibliography. There is no supplemental manuscript or reference to one in the paper or submission source ZIP. [The original study package](followup/first_study/) remains a historical research record. Inspect the [follow-up decision example](followup/results/decision_example.md) and [submission guide](paper/submission_guide.md). The source package contains author details; the review PDF is anonymous. Nothing has been submitted or pushed.

## Study map

| Artifact | Purpose |
| --- | --- |
| [research_description.md](research_description.md), [execution_plan.md](execution_plan.md) | Original question, application fit, literature, and execution plan; retained as planning history. |
| [preregistration.md](preregistration.md), `preregistration.json` | Final prospective local protocol, exact seeds/configurations, implementation hash, and statistical comparisons. |
| [docs/method_revision.md](docs/method_revision.md) | Reserve-and-reopening controller, retained even if it fails. |
| [docs/feedback_update.md](docs/feedback_update.md) | Final source/common-error evidence update and its relation to prior methods. |
| [docs/development_log.md](docs/development_log.md) | Failed interfaces, development changes, and their timing. |
| [baselines/bed_llm_adaptation.md](baselines/bed_llm_adaptation.md) | Pinned BED-LLM code and explicit domain adaptations. |
| `src/`, `tests/` | CUDA simulator, frozen-model interface, memory, acquisition, feedback, and scientific checks. |
| `configs/`, `development/`, `runtime/` | Frozen schedule, all tuning results, dependency/model locks, and GPU runtime measurements. |
| `results/`, `figures/data/` | Compact audit tables, paired intervals, mechanisms, and plotting data after completed runs. |
| `followup/figures/`, `paper/` | Five main figures, including the sole native-transition example, and the complete Springer-format main manuscript. Earlier figures remain research records. |
| `artifacts/` | Anonymous main PDF, named proof/main-only source archive, compact reproducibility archive, separate full record archives for both studies, and SHA-256 checksums. |
| `runs/`, `followup/runs/` | Full compressed agent/evaluator records and source snapshots; intentionally outside Git. |
| [followup/REPRODUCIBILITY.md](followup/REPRODUCIBILITY.md) | Frozen follow-up data, model, execution, analysis, replay, and packaging instructions. |

The original primary study compares thirteen methods on 42 worlds per regime. Separate component ablations and eleven stress conditions bring the declared total to 4,032 episodes and 277,248 decision epochs. The four regimes are stable, genuine state change, source drift, and false reports. All sensing budgets are hard constraints. That first study is a synthetic binary proxy. The follow-up adds actual room-sensor recordings with a chronological calibration/development/test split; it remains a monitoring proxy, with no operational intelligence deployment claim.

## Reproduce

Use [the follow-up instructions](followup/REPRODUCIBILITY.md) for the new two-approach evaluation. The commands below reproduce the preserved first study. Complete both analyses before packaging the updated paper.

Use a clean study copy on a CUDA-capable host with sufficient memory for the pinned Qwen3-8B BF16 configuration. The original hardware is one RTX PRO 4500 Blackwell with approximately 32 GB VRAM. All caches and the environment remain under this directory.

```bash
source runtime/env.sh
python3.12 -m venv .venv
.venv/bin/python -m pip install --index-url https://download.pytorch.org/whl/cu128 torch==2.8.0 torchvision==0.23.0 torchaudio==2.8.0
.venv/bin/python -m pip install -r runtime/reproduction_requirements.txt
.venv/bin/python -m runtime.prepare_reproduction
.venv/bin/python -m pytest -q tests
.venv/bin/python -u -m runtime.finish_suite
.venv/bin/python -m analysis.execution_summary
.venv/bin/python -m followup.finish
.venv/bin/python -m followup.real_transition_diagnostic
python3 -m followup.paper_tables
make -C paper
python3 -m runtime.package_artifacts --with-records
python3 -m runtime.audit_delivery
```

The original host used Ubuntu 24.04 and Python 3.12.3. `runtime/provision.sh` and `runtime/download_model.py` preserve the original development setup procedure; do not rerun them for a frozen reproduction, because they resolve the then-current model and record a new environment. `runtime/prepare_reproduction.py` instead downloads the exact committed model revision and leaves its metadata unchanged. `runtime/requirements.lock.txt` records the complete observed environment, including unrelated packages inherited from the Pod image; the smaller reproduction requirements list direct study dependencies. A compatible CUDA driver and a local LaTeX installation are also required.

The preparation script records the actual reproduction host in `runtime/reproduction_host.json`, which is included in later artifact archives. The frozen model manifest remains the original reference metadata. Keep a fresh reproduction separate from the preserved original runs, especially when changing hardware.

Do not regenerate the protocol to reproduce a published run: use its committed JSON and configurations. The suite refuses changed scientific source, schedule, or batch size. Existing completed episodes are skipped; incomplete attempts are preserved and rerun under their declared seeds. Never mix results from different source snapshots.

The pipeline runs rollouts, same-history probes, extraction, numerical replay, CUDA bootstrap statistics, secondary tables, trace selection, figures, and LaTeX tables sequentially. GPU telemetry covers rollout tasks; it excludes model startup, postprocessing, and the separate probes. It is sampled gross board energy, not an estimate of total project electricity. Keep other GPU workloads off the device during the rollout phase.

For analysis of preserved records without regenerating responses:

```bash
source runtime/env.sh
.venv/bin/python -m analysis.extract --catalog configs/result_catalog.json
.venv/bin/python -m analysis.replay
.venv/bin/python -m analysis.report
.venv/bin/python -m analysis.landmarks
.venv/bin/python -m analysis.select_traces
.venv/bin/python -m analysis.plot_figures
.venv/bin/python -m analysis.paper_tables
.venv/bin/python -m analysis.execution_summary
make -C paper
```

Extraction requires exact complete world/method coverage. It records SHA-256 checksums for every input record. Numerical replay uses the saved generated responses, reconstructs the world and all received data, verifies prompts and actions, and checks resource feasibility. It does not claim bit-identical language resampling across inference engines or batching arrangements. Plotting alone can run on a CPU from the committed figure tables; numerical inference, simulation, scoring, metrics, and bootstrap reductions require CUDA.

## Interpretation and provenance

The follow-up temporal-explanation system reduces early/late synthetic corruption error by approximately 88.9%/89.0% against temporal BED and native real-recording error by 82.3% in equal-date means. However, neither new approach meets the complete joint success criterion: genuine-change noninferiority is unresolved. Native bootstrap contrasts favor temporal explanations, but secondary five-date sign-flip tests do not reject. Component experiments do not establish a benefit from generated proposal weights. Only one of the 89 native windows contains an occupancy transition, and the method is worse on one of five date means. These distinctions are explicit in the [follow-up claim audit](followup/results/claim_audit.md).

The LLM supplies candidate explanations, state forecasts, revisions linked to received evidence, and counterfactual response probabilities. Numeric controllers make the executed action and its alternatives reproducible. Neither an eloquent revision nor an internally consistent score is evidence of a correct world model. The feedback-tempered method uses the same raw prompt and candidate procedure as BED recent; its distinction is the update's use of committed errors.

The main endpoint, five confirmatory comparisons, ten specificity guards, secondary outcomes, and trace-selection rule are fixed in the local protocol. The repeated-cycle experiment retains memory and depletes resources; it is not an isolated learning-rate test. Stress conditions have only twelve corrupted worlds each. Generalized Bayes, adaptive forgetting, diagnostic information, and likelihood tempering are established ideas; novelty claims must refer to the tested combination and application evidence.

All work remains on `main`, with no remote push. Bulk weights, credentials, runtime caches, raw runs, and large archives are excluded from Git; the full run-record archive is preserved locally. The pinned upstream BED-LLM files retain their MIT license. Named sources use Alexander V. Mantzaris as corresponding author and James H. Korris as coauthor, with the supplied affiliations and emails. Final author approval and conference submission remain with the researchers.
