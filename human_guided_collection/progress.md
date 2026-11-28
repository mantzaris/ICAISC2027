# Study execution checkpoints

Execution authorized November 26, 2026. All commits stay on main; the user handles pushing.

The execution clock began at **2026-11-26 18:13:07 UTC**. The absolute 28-hour deadline is **2026-11-27 22:13:07 UTC**. Research claims will follow measured outcomes, including failed hypotheses. Long jobs must check this deadline, save partial checkpoints, and exit before it.

## Checkpoint 0

- Reviewed the research plan and existing autonomous study.
- Confirmed main branch and no tracked modifications.
- Confirmed direct SSH access to the authorized RunPod.
- Pod: NVIDIA RTX 6000 Ada, 49,140 MiB reported VRAM, Python 3.12.3.
- Local disk has about 2.4 GB free. Store raw data, weights, environments, and full runs on the Pod; copy only compact evidence and manuscript assets locally.
- Next: install a bounded CUDA environment, verify native report/measurement availability, and record any prospective protocol refinements before held-out evaluation.

## Execution budget

| Elapsed target | Milestone |
| --- | --- |
| 0–2 hours | Data and CUDA feasibility; source provenance |
| 2–6 hours | Numerical method, generative operator, interface, scientific checks |
| 6–8 hours | Disjoint development, scope freeze, runtime estimate |
| 8–20 hours | Paired evaluations and required ablations |
| 20–26 hours | Analysis, replay, manuscript, figure and source validation |
| 26–28 hours | Final archive manifests, compact commits, delivery |

These are upper scheduling targets, not a requirement to wait. Reduce exploratory runs before weakening the core comparisons.

## Checkpoint 1

- Downloaded the pinned Qwen3-8B revision on the Pod and completed a CUDA structured-generation probe.
- Retrieved all 170 planned public source files, with original-byte hashes. Verified the six USGS station identities from source metadata.
- Implemented CUDA information/verification scoring, typed knowledge factors, resource feasibility, Pareto filtering, and adaptive event graphs.
- Eight initial scientific checks pass on the Pod, including analytic information gain, counterfactual disagreement, missing-annotation reduction, visibility, budgets, partition distance, and graph edge semantics.
- Built chronological real-data calibration and coverage manifests without inspecting held-out performance.
- Started a small synthetic development smoke run. Its purpose is to expose implementation and prompt failures before a frozen evaluation.
- Prospective scope refinements are recorded in docs/prospective_refinements.md.

## Checkpoint 2

- Completed the 60-episode decoder smoke run, then a 768-episode graph development run. Both are development evidence only.
- Full replay of the graph run matched 9,216 actions, 9,216 knowledge states, and 2,400 actor prompts. Maximum numerical error: zero; resource violations: zero.
- Development traces exposed systematic over-abstention: the agent treated an uncertain causal hypothesis as requiring prior sensor confirmation. Revised the shared domain briefing for every report-aware arm. Do not select final settings from the earlier prompt version.
- Added a deterministic lexical comparator, an evaluator-only correct-mechanism oracle, analytical-likelihood ablation, and bounded budget/source-availability/onset/report-delay stress configurations.
- Downloaded 230 public source files and the pinned independent Phi-3.5-mini model. Empty flood-product archives represent months without matching products; 1,099 flood statements were found overall.
- Implemented the local human workbench with typed network/list navigation, citation-based annotation preview, feasibility-checked collection choice, a decision ledger, and GEXF export. Its records remain separate from scientific runs.
- All bulk data, weights, environments and full rollouts remain on the Pod. Local project size remains under one megabyte at this checkpoint.
- Next: complete corrected development and native-data runs, validate the workbench, choose settings prospectively, and freeze the evaluation protocol.

## Checkpoint 3

- Browser checks pass for desktop/mobile rendering, causal report arrival, annotation preview and commitment through the CUDA controller, linked navigation, GEXF validity, citation rejection, and episode completion.
- Fixed empty/stale graph handling and prevented missingness from mediating two-step associations. The stopped v4 run is debugging history only; v5 restarts corrected development.
- Added exact generation-output reuse, keyed by complete inputs and seed, plus explicit context-limit failures. Nineteen scientific/infrastructure/statistical checks pass on the Pod in an isolated source snapshot, without changing the active development process.
- Wrote the prospective cluster-bootstrap analysis and coefficient/comparator selection rule before held-out scoring. The zero coefficient remains eligible.
- Added the user-specified named authors: Alexander V. Mantzaris and Haley Stinebrickner at the shared UCF department, and James H. Korris at Creative Technologies Inc. The first-submission PDF remains anonymous by default.
- Corrected synthetic development is complete; native-data development is running. Next: execute the coefficient grid and independent-model feasibility check, then freeze the protocol.

## Checkpoint 4

- Completed native development on 64 episodes per arm. This is development evidence, not held-out performance.
- An independent check of the raw generated sensor table found mean absolute error 0.33113 against the declared hypothetical model. Primary synthetic inference now uses exact CUDA sensor arithmetic; generative report reasoning remains central. Raw generated probabilities and their provenance are retained as a control.
- Crossed fault identity with onset and constrained generated action/report/predicate choices to the actual visible state. This strengthens the direct-agent comparator and avoids confounding identity with timing.
- Restarted final development as v7. Twenty-one checks pass, including output-cache identity, action-schema masking, and cluster inference. The workbench also passes its browser checks with the primary analytical backbone.
- Prepared a prospective registry of 27 evaluation runs: primary cohorts, component ablations, raw-forecast control, correct-mechanism diagnostic, stress cases, independent model and nested decoding repeats. It will be frozen only after v7 development selection is complete.
- Native coverage remains 261 held-out episodes (87 Cedar, 97 Iowa, 77 Skunk). Their performance has not been inspected.

## Checkpoint 5 — prospective freeze

- Final development and all eight coefficient/domain runs completed. The independent Phi model probe also completed; its citation failures remain in the records rather than being repaired or excluded.
- Full v7 replay matched all 10,368 actions and knowledge states, plus 2,784 actor views. Maximum numerical error and resource violations were both zero. An independent record audit also passed chronology, citation, budget and scoring checks.
- The workbench now supports all 64 native 2023 development cases. Browser checks pass for original-report annotation, domain-specific hypotheses, once-per-source collection, and mobile layout, as well as the synthetic interaction checks.
- Froze `protocol.json` at **2026-11-26 20:30:23 UTC**, before any held-out run. Development selected **lambda = 1.0**, **Automatic** for the synthetic primary comparator, and **Agentic** for the native primary comparator. The practical margins remain 0.02 for H1 and 0.01 for H2.
- All 27 evaluation configurations, primary analysis/source/resource hashes, cohorts and success rules are immutable. The registered weight-one sensitivity now coincides with the selected coefficient and is a redundant consistency control, not an additional independent experiment.
- Next: commit the freeze on main, execute the complete registry, replay every evaluation record, and report the measured claims regardless of outcome.

## Checkpoint 6 — held-out execution

- The prospective freeze is committed on main as `c31bdb1`. Held-out execution began at **2026-11-26 20:31:47 UTC**, after that commit. The registry contains **26,427 episode-method rollouts**, including 8,640 main synthetic and 2,349 main native rollouts.
- The first 64 saved held-out episodes passed a preflight replay: 768 actions/knowledge states and 200 actor inputs matched exactly, with zero numerical error or resource violations. This is a partial implementation check, not full evaluation completion.
- Primary scientific code, tests, analysis and resource hashes remain frozen. Subsequent work concerns manuscript rendering, interface presentation, archive preparation, and additional descriptive/audit tooling.
- The entire evaluation registry runs before final descriptive controls and independent record audits. Full replay will use four independent run processes after language-model generation ends; each run preserves its original arithmetic and recorded generations.
- The manuscript's network figure is a fixed, explicitly labeled development demonstration with operator requests A, B and C. It was not selected from held-out outcomes.
- Extended the independent record audit to distinguish logical token demand, uncached requests, exact-output reuse and bounded-context failures. The complete 864-rollout development audit passes with this accounting. Full held-out auditing remains scheduled after all registered runs.
- Confirmed both manuscript modes: the anonymous layout excludes author identities; the named layout includes Alexander V. Mantzaris and Haley Stinebrickner at UCF, and James H. Korris at Creative Technologies Inc. Final PDFs will be built with measured results.
- At 22:03 UTC, 6,912 of 8,640 main synthetic rollouts were saved. All frozen scientific and primary-analysis hashes remain unchanged.
- Added a structural audit for delayed group-level reliability updates applied after a predicate replacement. The complete development audit passes and finds zero such replacements; held-out counts remain pending. The mechanism and its versioning limitation are documented without changing the frozen method.
- The human workbench now rejects attempts to reactivate expired reports. Browser validation passes with the additional expiry case, original native-report interactions and GEXF provenance checks. This presentation validation uses development scenarios only.

## Checkpoint 7 — main synthetic cohort complete

- All **8,640 main synthetic rollouts** completed at **2026-11-26 22:25:43 UTC**. The queue confirmed completion and started the 2,349-rollout native cohort at 22:25:45 UTC.
- Primary interpretation waits for both complete main cohorts. The frozen registry, coefficient, comparator selection, practical margins and primary analysis remain unchanged.
- Source synchronization now excludes generated results and execution markers; the separate evidence download command copies only compact outputs. Bulk data, model weights, caches and episode records stay outside Git.
- The strengthened independent audit passes all 8,640 main synthetic rollouts and 103,680 decisions. Every saved world matches the registered generator, and budget/Brier recalculation errors are zero. Full numerical replay remains scheduled after generation.
- At 22:42 UTC, raw-source reconciliation verified all 230 acquisition files. The frozen raw manifest retains its original 170 entries; 60 additional flood-report archives were recovered from their pre-freeze download log into a supplemental inventory. The already-frozen processed benchmark includes these reports and is unchanged.

## Checkpoint 8 — complete primary cohorts and measured claim decisions

- All **2,349 main native rollouts** completed at **2026-11-26 23:11:42 UTC**. The frozen primary analysis ran at 23:11:46, after both main cohorts were complete; the registered controls then started automatically.
- Useful-synthetic Full minus Automatic is **+0.01121**, with 95% cluster-bootstrap interval **[-0.00581, +0.02871]**. The specified 0.02 improvement margin is ruled out.
- Native Full minus Agentic is **-0.05434**, with interval **[-0.08302, -0.02856]**. This component supports the 0.02 margin, including the registered 28-day dependence sensitivity. Full Brier is 0.01853 versus Agentic's 0.07286, across 261 episodes and 52 fortnight clusters.
- H1 requires both domains, so the combined claim is not supported. The new equation's misleading-report 0.01 improvement target is also ruled out: difference **+0.0000106**, interval **[-0.009154, +0.009178]**.
- Protection passes the irrelevant/misleading margins but remains inconclusive for genuine changes; its conjunction is not established. Automatic native loss is 0.02220, and the native zero-term arm matches Full's loss. The successful selected-comparator result is not treated as proof of general superiority or a benefit from the new equation.
- The primary manuscript draft, generated numerical tables and figures now exist. Its anonymous layout is twelve pages with no overflowing text. Final control/mechanism results, full replay, supplement completion and evidence packaging remain pending; no submission package has been declared complete.
- Frozen acquisition summaries retain their original pre-evaluation flags, including `test_outcomes_inspected: false`. Those flags describe the acquisition checkpoint; this checkpoint and the dated primary-analysis artifact record the later inspection. Frozen inputs and analysis have not been changed.

## Checkpoint 9 — primary record audit and mechanism limits

- The complete native record audit passes **2,349 rollouts and 28,188 decisions**, including original-world/configuration matching, packet chronology, exact citations, budgets and Brier recalculation. Maximum budget and scoring errors are zero. Complete numerical replay remains pending.
- The planned same-history diagnostic finds **539 of 11,520 synthetic decisions** changed by the verification term and **zero of 3,132 native decisions** changed. Actual Full/zero-term paths differ in 367 of 960 synthetic episodes and zero of 261 native episodes.
- A **post-hoc**, explicitly labeled path/timing diagnostic finds that every native method issues its two requests at epochs 0 and 1. Full matches all other numerical controllers' native paths; Agentic differs in 77 of 261. Predictive differences among numerical native arms therefore concern belief revision on the same acquisitions, not better collection scheduling. This limitation is now prominent in the abstract, results and discussion.
- The template semantic audit counts 2,472 accepted positive-support Full proposals from a generic protocol that asserts no mechanism, compared with 1,338 for Automatic. Counts include repeated reviews. Exact citation validates provenance but does not validate the inferred mechanism.
- The supplement now records coverage, development selection, primary intervals, trace diagnostics and interpretation failures. Generated tables are prepared for every registered component, stress, model and decoding control, with their actual within-run comparators stated explicitly.
- Main and anonymous supplement layouts compile without overflowing text or unresolved references. The current main draft is thirteen pages after adding the substantive path limitation. Final controls, full replay, resource totals and packaging remain pending. The frozen scientific implementation and primary analysis are unchanged.

## Checkpoint 10 — completed component controls

- The two main cohorts and ten component runs comprise **14,694 completed rollouts** at the dated 00:08 UTC analysis checkpoint. `results/component_checkpoint.json` preserves this explicitly incomplete readout; the remaining registered controls continue unchanged.
- Relative to matched main Full episodes, holding reliability constant increases Brier loss by **0.01509** in synthetic cases and **0.00540** in native cases. Their descriptive, unadjusted cluster intervals exclude zero. This supports adaptation within the implemented system, not a calibration or Bayesian-optimality guarantee.
- Removing expiry reduces synthetic loss by **0.00496**, chiefly through useful reports (**0.01591** improvement). The misleading-report interval includes zero. Fixed-window, grouping and cap controls have zero or negligible mean effects in these cohorts.
- The component synthetic reference is the nested cohort's **0.160681**, not the larger main cohort's 0.165686. All cross-run comparisons pair the same registered episodes.
- Native positive-case losses are **0.08944** for Full and **0.39130** for Agentic across 48 cases; negative-case losses are **0.00255** and **0.00110** across 213 cases. These descriptive strata retain all outcomes and do not replace the primary population.
- Clarified that the public knowledge view exposes proposal confidence while numerical traces retain the adapted internal weight. Retrospective archive chronology and benchmark-specific practical margins are also stated explicitly. The scientific implementation remains frozen.
- Rendered the complete primary decision curves and confidence summaries from existing CUDA diagnostics. Useful synthetic loss rises after contextual expiry; native predictions largely settle after early packet returns. Native Full is less often confidently wrong than Agentic but has a later mean epoch of sustained correct confidence. These are retrospective summaries, not operational stopping rules or human response times.

## Checkpoint 11 — forecasting and mechanism controls

- **16 of 27 registered runs** completed by the 00:50 UTC analysis checkpoint, covering **17,835 rollouts**. The tight-budget stress test then continued automatically. `results/forecast_checkpoint.json` preserves the four newly analyzed controls with an explicit incomplete-study scope.
- Raw generated likelihoods raise matched Full loss by **0.09426**, with descriptive interval **[0.05204, 0.13760]**. Within that control, Full scores 0.25495, Automatic 0.28903 and Autonomous 0.21937. Full's relative advantage over Automatic does not repair the poor underlying forecasting model or the failed primary claim.
- Removing the verification term from Automatic gives an all-condition synthetic difference of **+0.00101**, with interval **[-0.00398, +0.00536]**, and zero native loss difference. It does not establish a consistent benefit from the term.
- The correct-mechanism diagnostic scores **0.12234** in each synthetic report condition. It supplies mechanism knowledge without the target outcome, in a dedicated provenance group with confidence .95 and expiry at epoch 10. Its prescribed content and intervention policy make it a diagnostic rather than an extraction-only comparison or mathematical upper bound.
- The source/PDF packagers now refuse incomplete or mismatched evaluation evidence. A preflight refusal was verified while the registry was still incomplete. All statistical settings and scientific code remain frozen; final audit and full replay are still pending.

## Checkpoint 12 — requested complex networks and four main figures

- Added the user's requirement for **at least two network diagrams with more than twenty nodes each**, and **at least four figures in the main paper**. The computational registry is unchanged.
- The synthetic development network contains **44 nodes and 108 typed links**; the native network contains **32 nodes and 51 links**. Their CUDA layouts connect reports, provider groups, proposals, active claims, returned packets, decision history, candidate scores and resource costs. Infeasible candidates are visibly marked.
- Examples use fixed lexicographic development identifiers, never a target or favorable loss. These expanded publication views are distinct from the compact graph serialization evaluated by agents. They show only observations already returned by epoch 9. The synthetic example retains its original development coefficient .5; the native example uses 1.0.
- JSON and GEXF node/edge counts agree. Exports retain citation, provenance, feasibility and relation attributes for inspection. The final packager verifies their hashes/counts and requires four main-PDF figure captions.
- The main paper now contains the two network figures, the complete primary-interval figure and decision-time curves. The nine-arm and numerical claim tables remain in the supplement. The original interactive preview remains as a separately labeled supplemental demonstration.
- Initial layout validation gives **four main figures**, fourteen anonymous pages and fifteen named pages, without overflowing text. Final results, pagination and packaging remain pending while the stress and alternate-agent experiments continue.

## Checkpoint 13 — complete synthetic stress tests

- At **01:21 UTC**, **19 registered runs and 20,139 rollouts** are complete. `results/stress_checkpoint.json` preserves the three synthetic stress readouts. The native report-delay control is running; alternate-model and decoding repeats remain scheduled.
- Within tight-budget, denied-source and unmodeled-onset tasks, useful-report Full minus Automatic is **+0.02162**, **-0.00094** and **-0.02093**, respectively. All three descriptive cluster intervals include zero. A favorable point estimate under onset shift is not treated as a successful primary-margin claim.
- Misleading-report Full minus zero term is **-0.00008**, **+0.00452** and **-0.00545**, with intervals spanning zero in every setting. These controls do not establish a consistent verification-term benefit.
- Under tight budgets, all-condition Full is worse than Autonomous by **0.02686**, with unadjusted interval **[0.00981, 0.04598]**. Every arm exhausts bandwidth in that stress setting. Comparisons remain within each altered task rather than substituting a main-run baseline.
- Clarified the registered fixed-window implementation: it selects the largest available candidate during startup, bypassing adaptive ranking. No scientific source changed. The discussion was condensed while retaining the limits on human performance, semantics and native scheduling; both current main layouts are fourteen pages with all four figures.

## Checkpoint 14 — native report-delay control

- At **01:36 UTC**, **20 registered runs and 21,183 rollouts** are complete. The independent Phi-model synthetic run has started. `results/delay_checkpoint.json` preserves the completed native report-delay readout with its incomplete-study scope.
- With one additional hour of report receipt delay, Full scores **0.03136** versus Automatic's **0.03185**. Their within-task difference is **-0.00048**, with descriptive interval **[-0.00550, +0.00430]**. Full and zero term again have identical losses.
- Full improves on the report-free controller within this delayed task, but no advantage over Automatic is established. This registry contains Automatic, not Agentic, so it is not a repeat of the native primary comparison.
- Remaining model-family and decoding controls continue without changing the frozen protocol. Full audit/replay and final packaging remain pending. The latest tracked project footprint is approximately **1.4 MB**, with no bulk records or weights committed.

## Checkpoint 15 — independent-model synthetic behavior

- The Phi synthetic run completes the first **21 registered runs**, totaling **21,567 rollouts**. Both main manuscript versions still compile to fourteen pages with four figures; the current supplement has sixteen pages. No overflow or unresolved references were found.
- Phi Full, Automatic and zero term each score **0.14030** in every synthetic report condition. Full rejects **168 of 384** interventions; Automatic rejects **71 of 384**. All failures remain in evaluation.
- Post-hoc trace inspection finds that all **216** accepted Full proposals and **313** accepted Automatic proposals have confidence **0.5**, giving zero initial log-odds. Knowledge is recorded at all **1,152** Full decisions, yet the verification contribution is zero throughout. Identical losses here are not evidence that influential knowledge integration generalizes to the second model.
- Extended the descriptive trace renderer to retain accepted-confidence counts. The final postprocessing pipeline also applies the same check to the completed Phi native cohort; no scientific code, experimental setting, outcome or primary analysis is changed. Decoding repeats and native-model runs remain in progress.

## Checkpoint 16 — both synthetic decoding repeats complete

- At **01:57 UTC**, **23 registered runs and 22,335 rollouts** are complete. `results/synthetic_decode_checkpoint.json` preserves both Qwen decoding repeats. The Phi native run is now active.
- Useful-report Full minus Automatic is **+0.00777**, with descriptive interval **[-0.00034, +0.01835]**, for offset 100003. For offset 200003 it is **+0.03037**, with interval **[+0.00172, +0.07868]**. Neither recovers the proposed improvement.
- Misleading-report Full minus zero term is **+0.00070** and **+0.00351**; both intervals include zero. The repeats show no consistent verification-term benefit. They reuse the same **32 worlds** per condition and do not increase the independent sample size.
- The README now links both complex network PDFs and their GEXF exports directly. The manuscript describes the native outcome strata as prediction error rather than an unmeasured classification-sensitivity statistic. All frozen scientific settings remain unchanged.

## Checkpoint 17 — independent-model native failure retained

- At the **02:27 UTC** analysis checkpoint, **24 registered runs and 23,379 rollouts** are complete. `results/phi_native_checkpoint.json` preserves the Phi native control; the first native Qwen decoding repeat is running.
- Phi Full scores **0.069812** versus Agentic's **0.068828**. Their within-run difference is **+0.000984**, with descriptive interval **[-0.000697, +0.002589]**. Full and zero term match. The native improvement is not reproduced under this frozen model/output setup.
- Full has **702 invalid interventions out of 1,044 reviews**: 190 truncated outputs, 190 parsing failures, 239 inexact citations and 83 uncited annotations. It accepts only one proposal, citing **a comma** with low-flow confidence .222. Knowledge is present at three decisions, and the verification term changes no collection choice. Agentic has 547 invalid interventions and Automatic 589.
- A deterministic, filename-ordered example terminates normally but emits `0,05` as a numeric confidence value. The trace diagnostic preserves that output and its source-record hash. Requested schema guidance is not presented as a guarantee of valid text; no specific library/backend cause is claimed. The model comparison cannot isolate intrinsic reasoning ability from these integration failures.
- Documented a further method limitation exposed by the synthetic Phi run: when a factor starts neutral, full and removed-model forecasts coincide, so newly committed forecast comparisons cannot increase its support. Same-predicate re-citation preserves the weight; an older non-neutral pending forecast or an explicit reset is a distinct case. This is a post-hoc mathematical interpretation of the frozen rule, not a changed method.
- The main paper now reports the Phi failure directly. The previously checked layout had fourteen main pages, four main figures and seventeen supplement pages; final pagination is rechecked after all remaining controls. No frozen scientific file or primary-analysis setting changed.

## Checkpoint 18 — first native Qwen decoding repeat

- At **02:57 UTC**, **25 registered runs and 24,423 rollouts** are complete. `results/native_decode_checkpoint.json` preserves offset 100003 on the native cohort. The final native decoding repeat is active; the weight-one consistency run follows it.
- Full scores **0.019637** versus Agentic's **0.072861**. The paired difference is **-0.053224**, with descriptive interval **[-0.081174, -0.028076]**. Full and zero term match. The primary native pattern is retained under this decoding offset, without establishing general transfer beyond the tested setup.
- Full minus Automatic is **-0.001601**, with an unadjusted interval **[-0.002822, -0.000485]**. These sensitivity results do not replace the primary multiplicity-adjusted comparisons. All repeats reuse the same **261 native cases**.
- Full has **184 invalid interventions out of 1,044 reviews**, versus Agentic's 191. All failures remain included. The manuscript now builds to **fifteen main pages**, with all four required figures, and seventeen supplement pages; there are no overflowing text boxes or unresolved references in that checkpoint build.
- The local status command now distinguishes actual local rollout files from retained compact evidence, with an evidence timestamp. Reproduction instructions require fresh validation for any future regenerated outputs; the original pass markers only certify the archived study.

## Checkpoint 19 — compact main-paper layout

- Condensed repeated exposition while retaining all primary claim decisions, the acquisition equation, comparison-arm interpretation, citation failures and independent-model limitations. Both anonymous and named main versions now compile to **thirteen pages** with **four figures**, without overflowing text or unresolved references.
- Visually inspected both network pages in the compiled anonymous manuscript. The **44-node/108-link synthetic** and **32-node/51-link native** diagrams remain legible, with their development-only scope and typed exports explicit.
- The final native decoding repeat and registered weight-one consistency check are still pending. No scientific implementation, registered sample, inference setting or primary-analysis definition changed. Full replay and final packaging remain required before completion.

## Checkpoint 20 — all registered evaluation and record audit complete

- All **27 registered runs** completed at **03:28:19 UTC on 27 November 2026**, totaling **26,427 rollouts**. The independent audit passed across **317,124 decisions**, **166,336 requests** and all **26,427 saved world origins**. Full numerical replay began at 03:29 UTC and remains a separate completion gate.
- The recomputed primary analysis is **identical to the first analysis apart from its timestamp**. Frozen scientific source, primary analysis and analysis-plan hashes match. There were no outcome-driven changes to samples, settings or claim definitions.
- The second native Qwen decoding repeat gives Full **0.019566** versus Agentic **0.072861**: difference **-0.053296**, descriptive interval **[-0.081218, -0.028278]**. Full--Automatic is **-0.001059**, interval **[-0.004040, +0.001584]**. Full and zero term match. All repeats reuse the original native cases.
- The selected-weight consistency run gives **zero paired terminal-loss differences** for both Automatic and Full on its nested cohort. Every model request reuses an identical saved output; this is a consistency check, not a new efficacy experiment.
- Evaluation-workflow telemetry records **6.94 hours**, **78.50%** time-weighted GPU utilization, **43,320 MiB** peak device memory, and **1.73665 kWh** integrated device energy. This excludes development and subsequent full replay and does not estimate per-arm speedup or wall-plug energy.
- Populated all registered-control and model-failure tables directly from the completed analysis. Corrected a LaTeX line-break escape in the table renderer; numerical cells and scientific analyses are unchanged. Final manuscript checks and exact-artifact packaging remain pending.

## Checkpoint 21 — native main replay and half the registry verified

- At the **03:48 UTC** replay checkpoint, **14 of 27 runs** have passed complete numerical replay, covering **7,275 rollouts**. Additional active-run counts are reported separately and are not treated as final passes.
- The native main replay passed all **2,349 rollouts**, **28,188 decisions/actions/knowledge states**, and **7,569 actor-input comparisons**, with maximum numerical error **0.0**, no resource violations and no failures. Every retained completed-run result matches the frozen protocol and current verifier hashes and the independent audit's episode count.
- The anonymous main manuscript builds to **thirteen pages**, the named version to **fourteen**, and the supplement to **twenty**, without overflowing boxes or unresolved references. All four main figures remain present. Sensitivity, stress and generation-accounting tables were visually checked in the compiled supplement.
- The tracked project totals approximately **2.2 MB**. No model weights, environments, bulk datasets or rollout files are tracked. Full replay, final manuscript integrity wording and archive validation remain pending.

## Checkpoint 22 — complete numerical validation and final manuscript

- Full replay finished at **04:16:05 UTC on 27 November 2026**. All **27 runs and 26,427 rollouts** pass: **317,124 actions**, **317,124 knowledge states** and **91,893 actor inputs** match, with maximum numerical error **0.0**, no resource violations and no failures.
- All **15 postprocessing tasks** completed. The independent record audit covers the same episodes/decisions and verifies every world origin; all **230 acquisition files** match their source checksums. Recomputed primary results remain identical to their first analysis apart from the timestamp. The frozen scientific and primary-analysis hashes still match.
- `results/study_summary.md` is generated from the complete evidence. The paper retains the failed joint improvement claim, failed equation margin, inconclusive genuine-change protection, native common-path limitation and independent-model failures. No human-performance result is asserted.
- The final anonymous main draft has **13 pages and four figures**, the named draft **14 pages**, and the supplement **20 pages**. The networks retain **44/108** and **32/51** nodes/links. Builds have no overflowing boxes or unresolved references. Package generation and archive verification are the remaining delivery steps; no submission or push has occurred.

## Checkpoint 23 — review package verified

- Created the anonymous main PDF, named PDF, anonymous supplement and named source ZIP under ignored `artifacts/submission/`. `runtime/paper_package.json` records their checksums, author metadata, page counts, four main figures and both network counts against the completed evidence.
- A fresh extraction of the named source ZIP builds the named main paper and anonymous supplement successfully. Extracted-build PDF text matches both packaged reference PDFs exactly; no overflowing boxes or unresolved references occur. `results/package_source_validation.json` records this check.
- The requested author information is present in the named version, including **James H. Korris, Creative Technologies Inc., james.korris@cretecinc.com**. Author-identifying strings are absent from the anonymous review files, apart from normal scholarly citations.
- Stopped this study's workbench and telemetry processes after checking their process identity and working directory. The Pod remains running. Logs are now stable for exact-evidence archiving. Archive creation, transfer and full member verification remain the final delivery steps.

## Checkpoint 24 — verified archive and completed delivery

- Created the immutable evidence archive at **04:22:51 UTC**: **395,681,478 bytes**, containing **99,541 evidence files** plus its detailed inventory. Model weights, environments, compiled caches and SSH credentials are excluded. The archive and review PDFs/ZIP remain ignored by Git.
- Full remote verification passed at **04:23:35 UTC**. Downloaded the archive to the local ignored `artifacts/` directory and independently verified every member at **04:25:36 UTC**. Both checks agree on archive SHA-256 **930b177c4649be61edda082948722cf0a0326a69f09dd7dcccc70aee9e75c2ef** and the frozen protocol. Approximately **1.8 GB** of local disk space remains after transfer.
- Delivery includes the **13-page anonymous paper with four figures**, **14-page named paper**, **20-page anonymous supplement**, independently build-checked named source ZIP, research plan, workbench, compact analyses and full evidence archive. The two complex networks contain **44 and 32 nodes** with **108 and 51 typed links**.
- All 27 runs, 26,427 rollouts and 317,124 decisions are audited and replayed. The scientific conclusions remain bounded: native improvement against the selected direct agent, unsupported joint/synthetic and equation targets, and no claimed human-performance validation.
- Study-owned workbench and telemetry processes are stopped, with no remaining GPU compute process observed. The Pod is left running. Source and compact evidence remain on **main**; no push, submission, publication or external message was performed. Total completion is about **10.2 hours**, within the **28-hour** limit; `runtime/session.json` retains the exact timestamps.

## Checkpoint 25 — selective structural review completed

- Implemented the separately frozen structural-review objective, CUDA joint-law compiler and downstream review-gain equation; previous protocols remain unchanged. Initial freeze 632a104; documented seed-boundary correction 17e5396 before numerical scoring. The correction left every development selection value unchanged.
- Four evaluation runs completed 220,984 rollouts and 883,936 decision records. All numerical replay errors are zero; 38,432 public editor inputs and all 354 native snapshots from 36 raw files pass reconstruction.
- Four of five primary requirements pass: 57.3% synthetic and 100% semi-native review savings with prespecified noninferiority versus reviewing both reports. The changed-synthetic .005 benefit is ruled out, so the joint primary claim fails.
- Overall synthetic loss improves from .10650 to .09773 against the strong sensor mixture in a corrected secondary test (Holm p=.0014). Fixed polarity is competitive, native selective review equals never-review, and the .55-truth stress degrades synthetic performance.
- Both generative models correctly interpret all four notice templates, but the shared verifier rejects every copied-source declaration. This shared failure explains identical downstream model results. Exact-text control improves synthetic means without resolving the failed joint target.
- Ten CUDA checks and fifteen browser checks pass. Two publication networks each contain 40 nodes/58 typed links; the main manuscript has four figures. All three-stage evidence guards pass; PDF layout and archive packaging are in progress.
- Original deadline remains November 27, 2026, 22:13:07 UTC. All source changes stay on main; no push or submission.

## Checkpoint 26 — third-stage delivery verified

- Revised main paper: 13 anonymous/named LNCS pages, four figures, two 40-node/58-link networks. Supplement: 41 pages preserving all three studies. Builds have no overfull content or unresolved references.
- Independent extraction and compilation of the 67-member named-source ZIP reproduces both named-paper and supplement text. Author/anonymity checks pass.
- The third archive is 72,877,637 bytes and retains 1,372,657,590 uncompressed evidence bytes. All 804 evidence files pass full per-member checks locally and remotely; archive SHA-256 matches. The original two archive hashes are unchanged.
- All owned study/GPU processes have stopped; the Pod itself is retained. Original execution window was not reset. Completion is within 28 hours and is recorded in repair/session.json.
- Compact sources, figures and evidence are committed on main. Full traces, data, models, compiled manuscript PDFs and archives remain ignored. Nothing was pushed or submitted.

## Checkpoint 27 — operator-attention framing

- Following the user request, revised the title, abstract, introduction, discussion and conclusion around limited operator attention and avoidable review demands. Cognitive fatigue is a motivating hypothesis, not an observed outcome.
- Added verified primary literature on visual clutter, subjective workload, fatigue and notification self-checking. The proposed visual-selection/participant evaluation separates display exposure, workload and fatigue, and retains critical-cue detection and decision quality.
- Defined spurious material carefully: low predicted review value is not proof of falsehood or irrelevance; conflicting evidence must remain inspectable. A focused display is proposed future work, not a new evaluated interface.
- No scientific source, frozen comparison, held-out result or completed archive changed. The joint primary claim remains unsupported. Current manuscript packaging is being validated separately from the archived earlier paper.

## Checkpoint 28 — attention revision verified

- The revised anonymous/named main PDFs remain 13 pages with four figures and both 40-node networks. The supplement is 43 pages, including the explicitly untested visual/workload/fatigue validation design.
- All three frozen registry guards pass; scientific results are unchanged. Both manuscript versions and the supplement compile without overfull content or undefined references. Independent source-ZIP extraction/build reproduces named-paper and supplement text.
- Current package hashes match locally and on the Pod. The third-stage science archive remains byte-identical and retains its earlier paper snapshot. The editorial revision record links the current bundle to that archive.
- No new model inference, participant study or visual-clutter experiment was run. All changes stay on main, no push/submission, and the original 28-hour deadline is retained.

## Checkpoint 29 — additional attention diagnostics locked

- A new user request after completion authorized a bounded exploratory analysis of saved traces. The original 2026-11-27T22:13:07Z study deadline remains closed and unchanged; no fresh generations, policy runs or participants are added.
- Fixed nine metrics, three matched comparators and two domains as one 54-test exploratory family. Four hand-derived CUDA checks pass, including direct posterior enumeration for the report-deletion diagnostic.
- Committed the definitions, code and analysis lock on main as 15cbed3 before calculating the additional metrics. Known original results prevent treating this lock as a prospective experiment.

## Checkpoint 30 — GPU extraction and full exploratory inference complete

- Analyzed 172,944 saved matched-policy rollouts across Qwen, Phi, exact-text and deception-stress runs. All input hashes, states and acquired reports match; terminal/intermediate posterior error is zero. Original mean Brier error is at most 2.78e-17. All nine diagnostics match across 57,648 Qwen/Phi pairs.
- Computation took 30.6 seconds on the RTX 6000 Ada, with 635.1 MiB peak allocated memory. All 54 contrasts and native 28-day sensitivity are retained.
- Synthetic scheduled text falls 57.3% versus always-review and 17.5% versus fixed polarity; operations fall 13.5% against both. Against fixed polarity, rejected outputs and adverse terminal contributions increase. Against entropy review, mode changes increase 29.7%.
- The raw forecasts contain algebraic zero movements represented by approximately 1e-16 roundoff. A documented reporting-only 1e-12 precision rule suppresses meaningless ratios and interpretations; all original tests remain in the 54-test family and raw results remain unchanged.
- Human fatigue, workload, reading time and visual clutter are still unmeasured. The original fifth primary target still fails. Manuscript integration and package checks are underway.

## Checkpoint 31 — attention diagnostics delivered and verified

- The anonymous/named main papers have 14 pages and four figures, retaining both 40-node/58-link networks. The 51-page supplement includes all 54 exploratory contrasts, both full metric plots, controls, conditional rates and the report-deletion equation.
- Source-ZIP extraction and independent LaTeX rebuilding reproduce named-paper and supplement text. No overfull content or undefined references remains. Main-text percentages match the detailed results, and the unfavorable duplicate-source comparison is explicit.
- The separate 4,562,187-byte diagnostic archive contains 92 verified files plus its inventory. Local and Pod verification agree on SHA-256 d9ce51a3e20f5cb2c1510ffb5c3d7469a666b03f5fa4c30b7fd23bcd7b713c0b. The base third-stage archive is unchanged. This verification checkpoint is recorded outside the immutable archive.
- All scientific computations finished; no new generations or policy rollouts were required. The added analysis preserves the original study window, protocols, results and failed joint target. Compact sources/results are committed on main; per-episode records and bundles remain ignored. Nothing was pushed or submitted.

## Checkpoint 32 — conditional fatigue-load model specified

- A further user request authorized a figure/table linking the computational demands to fatigue. Added a separate uncalibrated effort-accumulation model, motivated by Matthews et al. (2023), with explicit reading, mode-change and rejection costs. The previous no-composite diagnostic analysis remains intact.
- Locked four scenarios and the full 12,915-setting grid before computing outputs. Committed model definitions, code and five passing hand-derived CUDA checks on main as cc43362. No human parameters were fitted and no original study deadline was reset.

## Checkpoint 33 — conditional model computed and visualized

- CUDA computation completed in 3.26 seconds. All input hashes match; original Brier means agree within 2.78e-17, Phi scenario means match exactly, and the common-retention identity agrees within 2.23e-16.
- Synthetic unit-linear load falls 27.96% against always-review and 9.82% against fixed-one. All tested cost settings favor always-review's replacement, but the fixed-one advantage is conditional: a convex penalty gives an inconclusive 2.32% higher load, and expensive rejection handling gives 13.18% higher load.
- The linear break-even rejection cost is 3.99 operation-equivalents, interval [3.27,4.79]. It is a calibration condition, not an estimated human cost. Main and sensitivity figures show favorable and unfavorable cases; all 24 corrected comparisons are retained.
- The original primary result, policies and four completed evidence archives remain unchanged. Paper integration and final artifact validation are underway.

## Checkpoint 34 — manuscript title and conditional-model evidence checked

2026-11-28T01:10:51.656797+00:00

The main title is now **Cognitive Fatigue Modeling for Human-Guided Multi-Domain Intelligence Orchestration** (8 whitespace-delimited words; 10 with hyphenated components split). The official ICAISC site and linked Springer author instructions state no numerical title-word cap in their public text. The anonymous and named main PDFs both build to 14 pages, with five figures and the two unchanged 40-node networks; the supplement has 55 pages. The title page and new two-panel figure were inspected at publication size. Both attention-analysis and fatigue-model integrity checks pass. All 24 conditional comparisons, the convex-effort uncertainty and high-rejection reversal remain visible. Scientific results and primary failures are unchanged. Final source-package reproduction and a separate fifth evidence archive follow this source checkpoint.

## Checkpoint 35 — conditional model and renamed paper delivered

2026-11-28T01:13:28.441496+00:00

- The source checkpoint is 3fbadcd. Independent source-ZIP extraction/build reproduces the named paper and anonymous supplement; anonymous and named main versions each have 14 pages and five figures, and the supplement has 55 pages.
- The separate 5,629,805-byte fatigue-model archive contains 107 evidence files plus its inventory. Local and Pod checks agree on SHA-256 965b34b0242e02d1f4ae460f74991fa44e3b95ce3e661521dd2050696af3185e. A fresh standalone extraction also passes the model guard with all four inputs and 24 contrasts.
- All four previous archives are byte-identical on both machines; the four current manuscript/source bundle files also match. This completion checkpoint is outside the immutable fifth archive.
- The new eight-word title includes orchestration, multi-domain intelligence and cognitive fatigue; public ICAISC/Springer instructions provided no numerical title-word cap to verify. The title explicitly identifies modeling rather than measured human fatigue reduction.
- All scientific work is complete. No fresh generations, policy rollouts or participants were added, and the original study deadline was not reset. Compact results and figures stay on main; tensors, input records, PDFs and archives remain ignored. Nothing was pushed or submitted; the Pod service remains running.

## Checkpoint 36 — manual-push size and source completeness audited

- Audited all 92 unpushed commits at 720220d against the confirmed GitHub main tip a5d5329. Their uncompressed file contents total 8,947,183 bytes; the locally packed incremental transfer is 1,638,890 bytes before this small audit update. The largest historical unpushed file is 418,706 bytes, and no reachable repository file exceeds 931,630 bytes.
- Built both projects from a fresh tracked-files-only Git archive. Anonymous/named/supplement human-guided PDFs and the autonomous-project main PDF reproduce the local text exactly. All scientific code, LaTeX sources/templates, 26 publication PDFs and six GEXF exports are tracked.
- Added shared log/cache/model/archive ignore rules and a specific exception for the 133,380-byte fatigue README preview. Large local evidence archives, logs, weights and trajectories remain excluded. No history rewrite, source deletion or remote push was required. See docs/git_push_audit.md.
