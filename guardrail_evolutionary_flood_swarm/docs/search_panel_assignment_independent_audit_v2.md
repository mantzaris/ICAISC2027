# Independent audit of the retained panel assignment

The sealed assignment at `work/search_panel_assignment_v2/draw0/assignment.json` (SHA256 `e691ad46ad99d4366b4ef2be205b4f9a6241cb840c829af302992338d547e8be`) passes the independent artifact audit in `data/manifests/search_panel_assignment_v2_independent_audit.json`. No new entropy was requested, no panel was drawn, no world or policy was executed, and no performance outcomes were read.

`analysis/audit_search_panel_assignment_v2.py` implements integer-seeded MT19937 and the upper-bit rejection sampler separately from the producer. It neither imports `random` nor imports or calls the production panel builder. Its arithmetic follows the published [CPython 3.10.13 random implementation](https://github.com/python/cpython/blob/v3.10.13/Modules/_randommodule.c). All 20 ordered choices, both complete RNG states, all 55 named seeds and all 35 disjoint model-seed ranges reproduce exactly. The 20 choices consume 25 deterministic 32-bit PRNG words: five rejected four-bit values in 12–15 are the ordinary unbiased choice sampler, not alternative assignments or outcome-based exclusions.

The five complete panels are distinct, containing 16 unique worlds. `train-2301` and `train-2310` each appear twice; `train-2335` appears three times. These overlaps are retained under the declared sampling with replacement. Each regime population contains 12 worlds. Model ranges contain 1,024 integers each; the minimum number of unused integers between adjacent ranges is 281,403. Parent-selection and emitter-family seeds also satisfy their declared uniqueness checks.

All nine retained files (89,346 bytes), the original bank and declaration, the captured producer and CLI, the inert package anchor, and the captured Python `random.py` pass byte checks. The declaration, bank and two producer source files exactly match Git commit `387f46eb0564f815f4c467110d38d786b2d37162`. The preserved launch receipt reports one explicit 64-byte acquisition. Static inspection verifies the exclusive claim, source capture, acquisition, fsynced intent and assignment order. The declared draw parent contains only `draw0`; the audit never recreates a missing seal.

This establishes retained-artifact consistency. The `os.urandom` label and retained source cannot prove OS entropy quality or history, or exclude deleted/unlogged attempts. “One draw” means one explicit 64-byte assignment acquisition: the captured standard-library module also initializes an unrelated global RNG on import, and interpreter startup can use OS entropy. Neither global state determines this explicitly seeded panel sequence. Python version and `random.py` are historically pinned; current interpreter and C-extension hashes are recorded only as audit-time observations because their historical binaries were not captured. This audit makes no policy-quality, empirical independence, finite-five-replicate coverage, power, or confirmatory-readiness claim.

Reproduce without drawing:

```sh
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python analysis/audit_search_panel_assignment_v2.py
OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m unittest discover -s tests -p 'test_panel_assignment_independent_audit.py' -v
```

Eleven tests passed in 0.078 seconds; the retained log is `work/search-panel-independent-audit-tests.log`. Tests corrupt in-memory choices, states, seed families, ranges, entropy length and bank records, check explicit integer MT behavior across multiple state twists, and verify all actual retained artifacts read-only. The initial test-only guard incorrectly matched a source-inspection string mentioning `os.urandom`; it was corrected to inspect executable AST call nodes. No producer or sealed artifact was changed.
