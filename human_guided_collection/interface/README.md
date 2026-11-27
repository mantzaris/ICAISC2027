# Human collection workbench

Run on a CUDA machine with the study environment. The workbench uses the primary analytical synthetic likelihoods and does not require model weights:

```bash
source runtime/env.sh
.venv/bin/python interface/server.py --port 8777
```

For the authorized RunPod, forward the loopback service locally:

```bash
ssh -N -L 8777:127.0.0.1:8777 -p 40636 root@195.26.233.54
```

Open http://127.0.0.1:8777. Advance to step 3 to receive a contextual report. Select a report node or its linked list entry, select an exact passage, and preview a scoped annotation. The option table shows score changes before committing. Collect a feasible source or wait; the same CUDA controller validates the choice and writes its trace under `.runtime/interface_session.json`.

The network includes observed co-occurrence, two-step associations, report citations, proposed source effects, and collection links. GEXF export preserves the node types, typed edges, report citation, document hash, support, expiry, collection scores and feasibility for Gephi inspection. Link types have different meanings; spatial proximity is not a probability or causal claim.

The node's support value records the latest proposal, while collected evidence can change its internal learned weight. Repeating the same active hypothesis preserves that learned weight. The current target forecast and option scores reflect the numerical state; the complete trace retains the internal weight for replay.

Expired reports remain visible for inspection, but cannot support a new active
human annotation. The bounded prototype exposes the two most recent available
reports, matching the experimental review context.

The data selector also offers all 64 native development scenarios from 2023. Choose a catchment/date and start a new scenario to inspect original NWS report excerpts alongside USGS and weather-derived observations. Native annotations concern future downstream high or low flow; each source may be collected once. The numerical controller uses calibration-period trajectories, and the interface never reveals the future target outcome. These scenarios require the prepared public-data cache.

The interface uses development scenarios only. Human demo actions are excluded from agent-substitution experiments. The agent receives serialized graph relationships; the experiment does not validate visual comprehension or human usability. No cloud hosting or publishing is required.


## Prospective IPV follow-up

Use `.venv/bin/python interface/server.py --followup --port 8779` to operate the
revised development controller. Forward that loopback port over SSH. This mode
uses the selected IPV coefficient, refreshed resource windows, source-mechanism
diagnostics, and the 63 eligible follow-up native development cases from 2023.
It never opens the fresh evaluation scenarios.

Select an exact passage up to 300 characters, a scoped predicate, moderate (0.65)
or strong (0.80) support, and the cited onset for synthetic mechanism claims.
The normal-operation predicate has no onset. Native predicates refer to rain or
river rise in the next eight hours. Your attestation replaces the automated
semantic gate in this demonstration and is recorded explicitly as human input.
Abstention makes no new annotation; existing claims still expire. Expired reports
are removed from this mode's selectable context.

Collection windows occur at even steps. Capacity resets at steps 4 and 8, allowing
annotations from later reports to affect subsequent choices. Previewing an
annotation changes only disposable state until a collection or wait commits it.
The trace is saved separately under `.runtime/followup_interface_session.json`.
This functional demonstration is not a participant experiment.
