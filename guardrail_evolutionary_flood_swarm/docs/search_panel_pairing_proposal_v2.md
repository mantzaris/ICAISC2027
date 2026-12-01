# Proposed panel-draw and search-pairing revision

Status: **draft for root review; no panel draws, new random seeds, source implementation or search execution authorized by this note**. The unresolved gate in `search_pairing_design_review_v1.md` remains closed until this proposal and its implementation are approved.

Keep the same 48 TRAIN worlds, five searches per searched method, 64 proposal attempts per search, 12 VALIDATION blocks, two declared nested validation realizations, and scientific margins. Preserve the original explicit panel table and its file bytes as historical evidence. Do not overwrite or retrofit MAPPO's already captured training-bank contract.

## Conditional algorithmic estimand

Treat the exact 48-world TRAIN bank and the exact 12-block VALIDATION design as fixed inputs to the learning/selection procedure. A searched-method replicate comprises a fresh balanced panel draw from that fixed bank, its own method-specific search/mutation randomness, and the declared common random numbers below. The per-method target averages the resulting selected policy's evaluation over this algorithmic replicate distribution and the separately registered evaluation-world distribution, conditional on those fixed development banks, resource rule, model/runtime revision and selection procedure.

This does not average over newly generated TRAIN banks, other training distributions or arbitrary real deployments. Shared validation data are fixed conditioning information; only unseen evaluation blocks supply the test-world sampling factor. This interpretation is compatible with drawing fixed training panels from a bank, but it must be approved explicitly rather than assumed to repair the current wording. With only five draws, variance and interval adequacy remain unresolved.

## One-shot auditable draw

After a source-bound declaration is committed and approved, create one new exclusive draw directory. Obtain 64 bytes of OS entropy once; durably record the first 32 bytes as panel master and the second 32 as stream master in an immutable intent BEFORE computing or displaying any panel. Failure/restart reuses that recorded intent; never obtain a replacement master for the same declaration. The recorded values make the full draw reproducible; no panel is accepted or rejected on policy outcomes, diversity, overlap or apparent difficulty.

Use Python `random.Random(int.from_bytes(panel_master, 'big'))`, pin the exact Python version and random.py source, and call choice on sorted IDs in this exact order: panel P0 through P4, each in healthy, partition, host, mixed order. Each regime contains 12 original TRAIN worlds. Choose one uniformly per regime, independently with replacement across panel IDs. Thus every panel has four distinct worlds by regime; overlaps or even identical complete panels across IDs are permitted and retained. The independent-draw claim refers to the declared sampling mechanism conditional on the fixed bank, not to disjoint physical worlds or five newly generated environment banks.

Store source/declaration/bank hashes, both masters, full before/after RNG states, ordered eligible populations, all 20 indices/world IDs, per-panel hashes and the unchanged world-record references. An independent CPU auditor must reproduce every choice before any search. There is exactly one draw batch; no repeated panel generation or best-of-several selection.

## Explicit stream mapping

Retain policy cohort labels 3100–3104, mapping in order to panel IDs P0–P4. These labels are identifiers, not an implicit shared RNG seed. Derive actual 31-bit-safe seed bases from the separate stream master and canonical named labels: first 4 SHA256 bytes interpreted big-endian, masked with 0x3fffffff. The hash input is UTF-8 canonical JSON (sorted keys, compact separators, no nonfinite values) with fields revision="search_pairing_v2", stream_master_hex, kind, panel_id, method, world_id; unused method/world fields are null. Label values are exactly those listed below. Reserve [base,base+1023] for each actual model stream (covering all registered request/proposal indices); differently labelled intended-independent model streams must have disjoint ranges. Parent/emitter seeds must be distinct within their intended-independent RNG families. Any base/range collision fails the pre-execution audit; any collision blocks the declaration before execution, without redrawing panels or silently choosing another master. These are deterministic PRNG stream assignments, not a claim that the server's numerical execution is perfectly reproducible.

| Stream | Required labels | Shared across searched methods? |
|---|---|---|
| Parent selection | kind,parent; panel ID; method | No |
| Model mutation base | kind,mutation; panel ID; method | No; request seed remains base+proposal index |
| Balanced target-emitter schedule | kind,emitter; panel ID | Yes, same assigned target at a given proposal index |
| Runtime generation base | kind,runtime; panel ID; world ID | Yes, base+request index; constant across candidate/incumbent evaluations on that panel world |

The initial genome, typed/text proposal-index schedule, fixed executor, exogenous world keys and probe specifications remain common as already declared. Shared emitter/runtime numbers are deliberate common random numbers. Different method contexts or parent choices still yield different requests and policies; equal numerical request seeds do not imply paired semantic mutations. Parent and mutation streams are explicitly method-specific. Distinct panel IDs have distinct named streams even when they select the same world. Existing branch inheritance and measured-wall timing remain unchanged; pre-fork work is not physically reissued.

MAPPO retains its own five recorded training/optimizer seeds on all 48 TRAIN worlds; FIXED_LLM retains five generation replicates of its fixed selected policy; CLASSICAL remains one deterministic configuration. None receives invented panel-draw matching merely because an integer seed label coincides. The current 19-proposal descriptor pilot is unchanged and supplies no replicate-independence evidence.

## Required implementation and analysis changes, before execution

1. Add a one-shot panel draw/reproduction tool and a separate assignment artifact referencing the unchanged bank. The assignment overlays only searched-method panel lookup. Existing bank bytes, baseline training contracts and historical panel records remain unchanged.
2. Bind panel ID, assignment/provenance hashes and all stream bases in Search orchestration, evaluator and mutation identities. Parent-selection RNG initialization must use its declared seed rather than implicitly equating it to policy_seed; snapshots/resume verify it. Existing ModelMutation and emitter/runtime arguments already accept separate seeds, but the coordinator must validate the complete mapping.
3. Register the searched-method trio as one matched replicate group. For FULL–ORDINARY_QD, FULL–SCALAR_EVOLUTION and ORDINARY_QD–SCALAR_EVOLUTION comparisons, sample panel-draw IDs jointly across methods and preserve each method's associated policy. For a searched method versus MAPPO/FIXED_LLM, independently sample their own replicate factors; CLASSICAL remains a singleton. Test-world blocks remain jointly resampled and nested realizations averaged first.
4. The analysis matrix must pin those replicate-factor mappings and actual search receipts; matching must never be inferred from seed equality. Bind the resampling contract in the existing noncircular analysis/matrix registration before protocol hash insertion. Preserve the old independent-seed estimator/source for historical results; reject a new pairing declaration that the analyzer cannot implement.
5. Test one-shot crash/replay behavior, exact draw reproduction, allowed overlaps, immutable-bank identity, missing or duplicate matched IDs, deliberately mismatched panel/stream receipts, and known shared-panel effects. Verify unmatched baseline factors stay independent. Run a separately predeclared synthetic dependence calibration of any revised estimator; do not reinterpret the original independent-factor calibration as coverage evidence for the new design.

Repeated worlds across independently drawn panels do not create a dependence problem *conditional on the fixed bank* by themselves: sampling with replacement permits equal values. They do prevent treating the 20 panel slots as 20 independent environment blocks. The statistical searched-method sample size remains five matched algorithmic replicates. A population claim over random TRAIN banks would require another sampling level and is not supplied by this design.

This proposal repairs a randomization/pairing definition; it does not repair finite-five-policy percentile coverage, prove search adequacy at 64 attempts, establish empirical power, or authorize a confirmatory freeze. The resource, timing, descriptor-collapse, policy-selection and independent-native gates remain separate. No interval-method change or increase in sample size is silently selected here.
