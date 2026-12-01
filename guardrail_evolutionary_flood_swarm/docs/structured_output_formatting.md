# Local structured-output formatting revision

This prospective development correction follows the retained eight-body attempt 2; it is not a confirmatory result. That episode completed 1,800 physics steps and 91 actual requests, admitted 20 plans and executed 20 samples, six completed move commands (all at the current position, giving zero displacement), five corroboration requests, five transmissions and four waits. It completed zero of 16 tasks. There were 53 late plans and 13 truncated outputs. Twenty plan-local samples were bound; no `$sample` reference was resolved in this episode.

The retained outputs contained 16,721 formatting whitespace characters outside JSON strings (median 131/request; 95th percentile 780). These are character counts, not token or energy savings. The revision's throughput/quality effect remains to be measured.

## Effective installed API

Installed vLLM 0.11 accepts `StructuredOutputsParams.disable_any_whitespace` in the request data model, but its V1 manager passes only grammar type/specification to the backend. `XgrammarBackend.__post_init__` reads the engine-level `structured_outputs_config.disable_any_whitespace`; `compile_grammar` forwards its inverse to xgrammar's `any_whitespace`. An API-only request flag would be ineffective in this installed version.

The launcher therefore supplies the supported server argument:

```text
--structured-outputs-config {"backend":"xgrammar","disable_any_whitespace":true}
```

The backend must be explicitly `xgrammar` (or guidance in the installed configuration type); `auto` with the flag is rejected by that type. This project's shared setting selects xgrammar. The change applies consistently to runtime, reflection and mutation requests through the same server. No ineffective per-request flag or post-generation string stripping is added.

`src/gprme/installation.py` requires the expected configuration both in the immutable launch evidence and the live process's JSON argv value. Existing launches without it are not attested as the revised configuration. Historical installation records and development runs remain preserved. Only the already identity-checked project server may be restarted; this change does not touch GPU drivers or unrelated jobs.

A targeted installed-xgrammar fixture confirms that fixed JSON formatting accepts string content containing spaces, tabs and escaped newlines while rejecting extra JSON formatting whitespace. The setting does not remove string content and does not guarantee zero spaces in JSON separators. Nine installation tests cover the matching configuration and rejection of mismatched recorded/live flags; the formatting semantics test also passes.

## Expiry observation, without a policy change

Attempt 2's request end-to-end latency was 17.06 s at the median and 20.45 s at the 95th percentile; worker execution intervals were 4.57 s and 6.39 s respectively. Median proposed validity was only 10 s. These clocks explain why a syntactically valid proposal could already be late on arrival.

A minimal future development prompt could reserve roughly 25 s for the measured eight-body queue/inference delay before planned travel/actions, rounding the observed p95 upward. That is a candidate guidance change, not an implemented expiry rule, and must be reassessed after the formatting correction. It must not be extrapolated to 16/24 bodies without their measurements. The schema still carries context-time+10 to+90 numeric bounds, but they are decoder guidance, not an independently enforced admission window. Retained attempt 3 request r-62 returned expiry 105.2 at context time 97.2, below its archived minimum 107.2. A selected earlier matcher fixture rejected stale expiry; it did not prove all numerical boundaries. The executor independently checks finite expiry and actual arrival/execution time, not the request-relative interval.

`data/manifests/formatting_development_revision.json` records the exact source/evidence hashes and measurements. No new model request was executed to produce this code/source review.
