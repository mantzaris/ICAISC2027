# One-shot panel overlay and registered replicate factors

This implements the root coordinator's approved `search_panel_pairing_proposal_v2.md`. It is an internal methodological/source review within the user's continuing authorization to complete the study, not a new user-permission request. The coordinator must review and commit the exact declaration/tool bytes before making the single draw. Producing an assignment does not authorize policy execution, establish adequate search/power, or freeze a confirmatory protocol.

`configs/search_panel_pairing_v2.json` pins the unchanged48-TRAIN/12-VALIDATION bank, five policy labels,64 proposal attempts, source, Python/random implementation, output path and sampling rule. `gprme.panel_assignment` creates an overlay only; existing bank bytes, original panel values and MAPPO captures stay unchanged. No outcome is read by this module or CLI.

The CLI defaults to a check with zero entropy acquisition:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python scripts/draw_search_panels.py --declaration configs/search_panel_pairing_v2.json --stage check
```

After reviewed code and declaration are committed, the root coordinator executes exactly once:

```sh
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src .venv/bin/python scripts/draw_search_panels.py --declaration configs/search_panel_pairing_v2.json --stage draw --execute
```

The draw command refuses uncommitted declaration/module/CLI bytes. It claims the declared exclusive output directory, captures exact input/source bytes, acquires64bytes of entropy once, fsyncs an intent before computing panels, and seals deterministic output. If a crash leaves an intent, `--stage replay` reuses it with no entropy. A claimed directory without a durable intent remains unresolved and cannot redraw. `--stage verify` requires an existing assignment. These commands must never be used to select a favorable panel or repair overlaps; all shared worlds and repeated complete panels remain retained. The actual output is `work/search_panel_assignment_v2/draw0/assignment.json`. Only the root coordinator performs the actual draw after review/commit; all implementation tests use clearly tagged synthetic entropy with the OS entropy function disabled.

Each of P0–P4 selects uniformly from each of four sorted12-world regime populations with replacement across panel IDs. Assignment receipts retain bank/source hashes, master seeds, ordered indices and exact RNG states. Named SHA256 streams give method-specific parent-selection and mutation seeds, shared per-panel emitter schedules, and shared per-panel/world runtime seeds. Differently named model-stream intervals reserve1024 request/proposal seed values and cannot overlap. The original numeric policy labels3100–3104 remain cohort IDs, independent of parent RNG initialization.

`assignment_for(ref,method,policy_seed,bank_reference=None)` replays and validates the sealed actual assignment and returns panel_draw_id, panel, parent_selection_seed, mutation_seed, emitter_seed, runtime_generation_seeds and provenance hashes. `validate_search_identity(identity,panel_config,operator_contract=None)` checks these against the actual search identity, immutable-bank world seeds/regimes, per-world generation seeds and operator contract. Actual Search initialization and each proposal repeat the checks; the launcher passes parent_selection_seed to Search. Existing PILOT evidence is unaffected. Synthetic assignments cannot pass the actual Search lane.

## Strict analysis matrix contract

Actual analysis matrices require `replicate_factors` with exactly schema=`gprme.replicate_factors.v2`, conditioning=`fixed_train_and_validation_banks`, panel_assignment reference and methods mapping. Each searched method declares factor_id=`search_panel_draw`, levels mapping P0–P4 to its registered policy IDs, and complete search_identities/selection_receipts references keyed by policy ID. Each selected receipt must bind status=selected_frozen, selection_split=VALIDATION, method, policy_seed, selected_genome_sha256 and exact search_identity reference. The analyzer rechecks the actual identity's panel/stream mapping and selection lineage against matrix genomes.

MAPPO and FIXED_LLM use independent:METHOD factor IDs and seed:ID level maps. CLASSICAL uses deterministic:CLASSICAL with one configuration level. These are explicit separate factors even where numerical seed IDs coincide. No caller can silently pair them with a searched method. Validation and confirmation must preserve the same factor and selected-cohort provenance. The complete factor contract is included in the existing noncircular matrix registration hash before final protocol-hash insertion.

`crossed_effect` retains historical independent resampling by default, including its RNG draw ordering. Only an explicitly supplied complete matched_policy_seeds map jointly samples registered searched-method replicates. The aggregate analyzer derives this map from validated panel IDs for searched-method pairs; it does not infer it from numerical IDs. Scenario blocks remain jointly resampled across methods and nested environmental realizations averaged first. This corrects the dependence representation, not the percentile interval method or scientific margins. The eight-ULP arithmetic tie convention remains unchanged.

The original independent-factor Monte Carlo calibration and all its failures remain immutable. Focused tests show expected shared-factor cancellation and prevent false baseline matching; they do not establish coverage or empirical power. A separate prospective matched-factor sensitivity calibration may run only after its declaration and source are committed. The finite-five-policy coverage and empirical-power gates remain unresolved regardless of fixture passes. A conditional fixed-development-bank estimand does not support inference over newly sampled TRAIN banks or broad deployment populations.


Every replay checks that the executing panel_assignment.py SHA equals the recorded implementation SHA, even when verifying an archived artifact. Future modified main code cannot claim a historical replay. Run the captured CLI with its captured package if main changes, for example `.venv/bin/python work/search_panel_assignment_v2/draw0/source/scripts/draw_search_panels.py --declaration work/search_panel_assignment_v2/draw0/declaration.json --stage verify`; that CLI imports its own captured source directory. Read-only load_assignment and CLI verify never recreate a missing assignment seal. Only explicit replay may complete an intent-only interruption, using the exact recorded implementation and entropy.

The captured package includes an inert, byte-verified `__init__.py` anchor; the CLI asserts its imported implementation path. This prevents a separately installed regular `gprme` package from shadowing the archive. All production method definitions also require `deployment_policy_sha256` keyed by policy seed, joined to executed metrics.policy_sha256. Searched selection receipts carry `selected_policy_sha256` too. This distinguishes complete CLASSICAL settings and MAPPO checkpoints even when their runtime genome hashes coincide.
