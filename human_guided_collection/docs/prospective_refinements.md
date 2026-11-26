# Prospective implementation refinements

Changes here precede held-out evaluation. The original research plan remains as planning history.

## Data access

The initial June 2023 feasibility probe returned native USGS discharge observations, NWS area forecast discussions, and ASOS weather observations. The NOAA Global Hourly URL returned HTML rather than the requested CSV. Use the IEM archive of ASOS observations for the weather component. Preserve returned data bytes and document provenance; no fabricated weather values or reports replace missing data.

The candidate catchments are Cedar River, Iowa River, and Skunk River, using upstream/downstream pairs. Site identity and usable coverage must be checked from returned USGS metadata before inclusion. Collection prices and delays remain simulated.

## Runtime

The user's execution limit replaces the multi-week planning schedule. The absolute deadline is recorded in runtime/session.json. Development and frozen evaluation will remain separate. No held-out results have yet been generated.

## Implemented numerical scope

The synthetic model uses 18 explicit state/cause/onset hypotheses, with source-specific cadence and delay. The model generates observation likelihoods for declared hypothetical conditions; no actual hidden episode state is given to it.

The native real model uses calibration-period daily trajectories as a finite latent mixture. This preserves empirical source dependence instead of assuming that upstream flow and its trend are independent sensors. Its likelihoods are numerical, while report interpretation and experimental analyst actions are generative. Each real source can be acquired once, at a chosen time; a five-unit energy envelope prevents collecting all four sources.

Twelve quarter-hour decision opportunities run from 12:00 through 14:45 UTC in real episodes. The scored downstream observation is at 17:45 UTC, three hours after the last decision. Only calibration-period data establish thresholds and trajectory hypotheses. Observations are aligned to the latest measurement at or before each clock, with an explicit maximum age; no interpolation uses future measurements.

The real source features are upstream discharge, its three-hour change, hourly ASOS precipitation, and downstream discharge. These are environmental proxies and include derived features, not four independent intelligence modalities. Full reports are archived, with a common deterministic 6000-character text view and five-minute receipt lag for all methods.

Real development dates are sampled every fourteen days in 2023; evaluation dates every seven days in 2024–2025. Inclusion uses timestamp/coverage rules, not method success or outcome class. Fortnights shared across all sites are analysis clusters. These are calendar blocks rather than identified storms; a 28-day-block sensitivity analysis will assess residual temporal dependence.

The inherited adaptive-window method uses candidate event windows of 4, 8, and 12 because the bounded episodes contain twelve decision times. Its numerical affinity-propagation, entropy, partition-distance, co-occurrence, and layout operations execute on CUDA. The agent receives the graph's structured nodes and relationships, so this experiment does not measure visual perception.

In the main intervention arms, the agent edits knowledge and the numerical controller selects from the updated frontier. Direct selection is tested separately in the autonomous agentic comparator and exposed in the human interface. This isolates annotation effects from unrestricted agent action overrides.

## Development runtime correction

The initial multi-episode generation smoke run was interrupted after several minutes without a completed rollout batch. Its generated hypothetical sensor-likelihood table was already complete. The structured decoder's string-length constraints are being isolated as a possible bottleneck: subsequent development uses string fields with citation length enforced by the deterministic validator, together with generation progress records and a ten-minute per-batch timeout. The interrupted run is not evaluation evidence and remains in the remote development logs.

The revised smoke run completed 60 episodes and 720 decisions. Every action, knowledge state, and all 192 actor messages matched replay exactly; the maximum numerical difference was zero. Its final 30-episode batch took about 23 seconds. This is a runtime/scientific-integrity checkpoint, not confirmatory performance evidence.

## Native report relevance

Add contemporaneous NWS flood statements alongside area forecast discussions, using catchment-name filtering independent of outcome labels. General weather discussions can lack direct hydrological context; flood statements provide a native source of river-specific domain knowledge. The source inventory grows from 170 to 230 files. Preserve both development data versions.

Initial reports are selected from issue times already available at episode entry. Later arrivals fill remaining report slots and cannot evict initially visible reports. This prevents future issuance patterns from changing an actor's initial information.

For multi-river flood products, select sections whose WHERE field names the catchment, then take the common first 6000-character view. Fall back to the unabridged product prefix if the field is absent. Matching uses the full archived text, not outcome labels. The processed native-data version is `real_v3.pt`.

## Shared hypothesis semantics and controls

The 768-episode development run showed that the agent frequently abstained because a plausible mechanism in a report was not yet confirmed by measurements. Clarify in the shared briefing that an annotation is an uncertain hypothesis to investigate, rather than a verified observation. Apply this clarification to all report-aware generative arms, including automatic integration and direct agentic selection. No-op retractions are now counted as no change, not accepted knowledge contributions. Preserve previous development results and rerun development with the revised briefing.

Add the planned non-generative lexical annotation baseline and analytical sensor-likelihood ablation. The evaluator-only oracle receives the correct synthetic mechanism at the same epoch as the contextual report, but no target state; it is excluded from the primary comparator selection. Its artificial oracle report cannot enter another method's world. The main automatic integration arm retains the same new acquisition equation as the full method, as planned; its ordinary-information-gain variant is a separate ablation.

Implement a local human workbench using the same numerical controller. Human preview and choice records are demonstration data, not participant evidence. Its source and annotation operations do not change the frozen scientific protocol.

The stress inventory is reduced to transparent, reproducible perturbations: half resource budgets, denial of the independent source, an onset at epoch 6 outside the model's 4/8 catalog, and a one-hour delay of native reports. These augment the core genuine-change and misleading-report conditions. Real report delay is explicitly a semi-synthetic perturbation, separate from native real replay.

H2 uses all assigned misleading-report episodes (intention to treat); selecting only episodes where the agent accepted a harmful annotation would introduce post-treatment selection. Report the accepted-annotation subgroup descriptively if useful. The practical margins in the original plan remain unchanged.

## Stale and missing graph states

Browser integration testing exposed a valid empty graph when every reading in the chosen window was stale. Return an empty event graph while retaining source/report/action nodes. A code audit also found that missing-value nodes were hidden after the matrix square, allowing missingness to mediate two-step links. Mask missing nodes before the matrix square. Missingness remains a clustering token, but it cannot supply an evidential connection. Stop the partial v4 development run and restart corrected development as v5; retain the partial run as debugging history only. These corrections precede all held-out scoring.

## Generation reuse and input limits

Before the frozen study, implement output caching keyed by the model revision, complete rendered prompt, schema, generation parameters and seed. Identical visible histories now reuse exactly the same proposal, including duplicates within a batch. Keep logical token allowances separate from tokens actually generated. This matters especially when development selects zero verification weight: identical arms must not acquire an apparent effect from resampling an identical actor input. A changed seed or prompt gets a distinct cache key.

Inputs exceeding the registered 8192-token context including the output allowance produce an explicitly recorded context-limit failure and no knowledge intervention. The controller falls back to its numerical option. Do not silently truncate a privileged arm or drop failed episodes. Length-truncated outputs and invalid citations are likewise counted and retained.

## Hypothetical forecast consistency gate

An outcome-independent audit compared the generated 864 conditional probabilities with the declared sensor model. The mean absolute error was 0.33113, maximum 0.88, and 384 probabilities differed by more than 0.1. Many non-nominal hypotheses were assigned low-reading probabilities irrespective of the declared final state and onset. This is not acceptable as the primary numerical backbone: any apparent knowledge benefit could merely compensate for faulty probability elicitation.

Use the analytical conditional sensor model on CUDA for the primary synthetic study, while retaining the frozen generative agent for report interpretation and sequential intervention. Keep the raw generated probability table, its prompts, and its measured error; evaluate it as an explicitly labeled sensitivity/control. Native likelihoods were already numerical. The revised main design still uses generative AI for the component requiring report semantics, while known sensor arithmetic is exact.

Restart full synthetic development as `development_analytical_v6`, and run the complete coefficient grid with the analytical backbone before selection. Earlier synthetic development cannot select final settings. The native development cohort and its numerical model are unchanged. The human workbench uses this same primary synthetic backbone. No held-out performance has been inspected during this correction.

Also cross single-fault identity with onset in four repeating cells (A/4, A/8, B/4, B/8). The initial generator tied A to early and B to late faults, which would confound source identity with timing. The final development and evaluation generators use the crossed design; no held-out results motivated this correction.

## Feasible action grammar

Native development revealed frequent attempts by the direct agent to select already acquired or otherwise unavailable sources. Strengthen the comparator by restricting its structured choice enumeration to wait plus the currently feasible source IDs. Every arm's report-ID and predicate enumeration is likewise restricted to its actually available reports and domain ontology. Confidence and citation validity remain independently checked; invalid prose is not silently repaired. Record the schema hash with each generated output.

Expose pending requests, explicit feasible IDs, and the previous decision/intervention outcome equally to every actor. These are the system's own visible state, not simulator truth. The direct agent can now act through the same hard option constraints exposed to a human. Restart the partial analytical v6 development run as v7, and use v7 grid results for selection. Earlier raw-numerical and unconstrained-action runs remain development diagnostics only.
