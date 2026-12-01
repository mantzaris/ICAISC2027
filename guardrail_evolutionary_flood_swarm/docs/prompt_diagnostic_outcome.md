# Final predeclared prompt diagnostic

The single additional eight-body development episode is complete. No further prompt or policy tuning follows this outcome. Both the reference attempt 3 and revised attempt 4 used healthy world seed 100, 180 seconds/1,800 physics steps, the same pilot genome, pinned BF16 Qwen3-8B installation, concurrency two, 4,096 total context tokens and 192 output tokens. This selected development case is not an independent replication, causal ablation or confirmatory comparison.

| Predeclared primary diagnostic | Attempt 3 | Attempt 4 |
| --- | ---: | ---: |
| Late plans / settled runtime responses | 74/96 (77.08%) | 58/96 (60.42%) |
| Request primitives naming task IDs absent from the request-time private task list | 56/94 (59.57%) | 47/78 (60.26%) |

Late-plan fraction decreased by 16.67 percentage points; unknown-task-reference fraction did not improve. Both episodes completed **zero of 16 tasks**, with weighted completion 0/28. The smaller absolute count of invented references does not establish improvement because the number of generated request primitives also decreased.

The revised run had 49 empty-task contexts; 40 still produced a request primitive and none chose a wait-only plan. Its median proposed validity was 13 seconds, despite the new prompt's 30-second guidance. Seventy-four proposals fell below that guidance. **None violated the unchanged schema's context-time+10 to+90 bounds.** These are distinct findings: the prior actual numerical-schema counterexample remains attempt 3/r-62, with context 97.2, schema minimum 107.2 and generated expiry 105.2. Revised attempt 4/r-1 chose expiry 18.1 at context 0.1: within the schema, below the prompt guidance.

End-to-end latency medians were 14.74 and 14.89 seconds; type-7 p95 values were 15.65 and 16.33 seconds. All eight hosts used their 12-request allowance. Final submissions occurred at 147.0–162.0 seconds in the reference and 150.8–165.5 seconds in the revision; the predeclared concern about earlier budget depletion from shorter wait plans was not observed.

The revision executed 28 move completions, 36 samples, 28 transmissions, 16 requests and nine waits. Move-command counts are not physical coverage: only h2 changed recorded position, with 0.95 m net displacement and a 3.65 m sum of one-second trajectory chords. The latter is a lower bound on path length, not exact tick-integrated travel. The reference's only moving body was h5, with 3.99 m net displacement and chord sum. The revision created 36 trusted plan-local sample bindings and resolved seven references to earlier samples from the same actor/plan generation. These mechanisms executed, but did not yield a completed task.

A separate **zero-inference** check used installed xgrammar 0.1.25, the pinned tokenizer and exact ordered schemas from retained HTTP bodies. It accepted a 33-token wait-only plan for the empty-task r-1 context and a 73-token move → sample → transmit(`$sample`) plan for the known-task r-19 context. Both passed the independent plan compiler; an extra argument to sample was rejected. The decoder therefore permitted these alternatives. This check does not establish model intent or successful physical task service.

The independent audit verified every retained artifact/source checksum, archived/streamed record equality, request bodies and private-context hashes, request lifecycle and usage settlement, the unchanged installation/genome/physical engine, exactly the two predeclared prompt replacements, and unchanged schema behavior. The configuration was present in the episode source commit 108.17 seconds before episode start, and source hashes match the pinned-tokenizer preflight (3,782 dense-fixture prompt tokens, 122 spare). Exactly one revised-prompt episode was found. Both episodes had zero outstanding requests at the horizon and complete terminal settlement.

Evidence and reproduction:

- `data/manifests/final_prompt_diagnostic_audit.json` contains the compact verified comparison, source/config provenance and grammar diagnostic.
- `analysis/audit_prompt_diagnostic.py --out <new-json> --detail-out <new-json>` recomputes the audit from retained raw episodes; use `PYTHONPATH=src` from this project.
- `analysis/check_retained_plan_grammar.py --out <new-json>` reproduces the synthetic grammar check with the pinned project `.venv`; it performs no model request.
- Detailed per-request joins remain in `work/timing_prompt_revision/final_diagnostic_details.json`; earlier failures and the predeclaration remain unchanged.
