# Observed USGS replay and split lock

The data bank contains two development events and twelve usable reserved external events, with distinct event groups, HUC8 basins, and disjoint date intervals. Each event contributes one gauge stream. Nested stochastic realizations remain within the event; they are never counted as additional independent floods. External results remain descriptive and do not assume perfect hydrologic independence.

`configs/usgs_event_selection.json` records the original selection before retrieval. `configs/usgs_event_selection_v2.json` prospectively adds the May2020 Midland/Tittabawassee event after the Nashville May2010 query returned no observations. The original coverage manifest and unavailable Nashville row are preserved. This amendment used coverage only, before any controller outcomes were inspected. The added event is documented by the [USGS May20 field alert](https://water.usgs.gov/alerts/2020/item_2020-05-20_13%3A18%3A02.html) and [USGS event account](https://www.usgs.gov/centers/eros/dam-breaks-michigan?qt-science_support_page_related_con=0).

Official modernized [USGS continuous observations and station metadata](https://api.waterdata.usgs.gov/docs/ogcapi/migration/) supply discharge00060 and gage height00065. Raw response bytes, request URLs, UTC retrieval times, original units, approval/qualifier flags, observation IDs, timestamps, last-modified timestamps, and SHA256 digests are retained under ignored `work/usgs/`. Small coverage/provenance manifests are tracked. Colorado2013 has discharge only and Harvey2017 stage only; those limitations remain explicit. No held-out value summaries, plots, or controller outcomes were inspected during acquisition.

`gprme.replay.load_replay` defaults to development access. Loading a reserved event requires a protocol JSON with `status: FROZEN` and `usgs_data_manifest_sha256` equal to the exact current `data/manifests/usgs_data_manifest.json` hash. The adapter checks selection and normalized-record hashes. A frozen protocol must explicitly refer to this bank; an ordinary development run cannot load it by accident.

Replay uses the latest observation at or before the mapped source clock. An explicit missing record supersedes earlier values, and observations older than1800 source seconds are unavailable. There is no future interpolation or backfilling. `ReplayWorld` exposes `measurement_available` and measurement provenance; missing observations are not synthesized. Its snapshot types are explicitly registered. The fixed transform is `0.5 + atan(value / scale) / pi`, with scale10feet or10000cubic-feet/second. Those constants are not fitted on test records. Source-time acceleration over the180-second episode is recorded, and the uniform spatial embedding is synthetic.

Historical USGS data may have been revised after the event. We assume availability at recorded observation time because actual publication/telemetry arrival timestamps are unavailable. This supplies observed temporal variation, not validated flood hydrodynamics, real rover sensor independence, communications, or delivery latency. Physical sensor identities in the simulator remain synthetic identities; one real gauge does not become multiple independent real sources.

From the project directory:

```bash
python3 scripts/fetch_usgs_replay.py --selection configs/usgs_event_selection_v2.json
PYTHONPATH=src .venv/bin/python -m unittest discover -s tests -p test_replay.py -v
PYTHONPATH=src .venv/bin/python scripts/run_usgs_development.py
```

The acquisition script verifies and reuses retained URL/hash-matching responses. Development execution writes a new source-keyed directory and refuses to overwrite it. `usgs_data_audit.json` verifies the actual basin/event split and raw/normalized hashes without evaluating reserved events.

## Executed development integration

The two predetermined development streams were replayed through the actual common engine and unchanged classical actor, using an immutable e86e29a core plus the verified replay adapter. Florence produced 15/16 valid tasks and 71 observations with USGS provenance; Ida produced 12/16 and 42. Neither episode encountered unavailable samples. The batch took 19.125 seconds, used no model calls or GPU, and had no source drift. Exact source and event-stream hashes are retained in `data/manifests/usgs_development_replay.json`.

These two successful data-path exercises do not remove missingness bias from the reserved bank, establish independent sensing, or compare controller performance. No reserved event was loaded. Initial pre-import source-copy failures are retained in `work/usgs/`; they executed no episodes and contributed no outcomes.
