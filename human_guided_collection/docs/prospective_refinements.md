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
