# Research execution progress

## State: implementation underway; GPU access blocked; protocol remains DRAFT

Session date: November 30, 2026 (America/New_York). Initial main commit: `3c505ec`.
Initial tree: only this project directory untracked; sibling projects clean. No branches/worktrees created, no push.
All seven required plans and README inspected. No applicable AGENTS.md found in repository or ancestors.

Official https://icaisc.eu/ rechecked: December 22, 2026 submission, preferred approximately 12 pages, Springer LNAI, double blind, anonymized PDF plus non-anonymized source. No submission performed.

## Blocking access

Direct SSH with BatchMode and StrictHostKeyChecking=yes attempted both inside sandbox and with network access. Requested `/home/meow/.ssh/id_ed25519` is absent. Host `[195.26.233.15]:32147` is not trusted in existing known_hosts. No key contents read, no host check bypassed, no files copied remotely. Await correct existing identity path and independently verified host fingerprint or trusted alias. Other key filenames are not authorization to substitute unrelated credentials.

GPU model user-reported RTX 6000 Ada, hardware inspection pending. No Pod jobs launched. Project GPU use 0 hours; actual Pod rental price and whole-Pod ongoing charges unknown, not zero. Existing Pod authorized; no new resources or termination authorized.

## Gates

- Repository/deadline inspection: complete.
- Core CPU-reference implementation and untuned classical baseline: implemented; 72 automated tests pass. Live fixed-LLM transport exists but actual model execution remains blocked.
- Actual generative episode and 1,000-request mixed GPU pilot: blocked by SSH.
- Freeze, confirmatory matrix, measured service figures: NOT started.

## Current work

Root: causal reference simulator, serving adapter, classical controller, runtime tests and Pod scripts.
Independent modules: ledger/temporal-bound tests; search/crossed statistics/job ledger; manuscript methods/conceptual figure.
Raw development artifacts: project `work/` (ignored). No external evidence path yet: must inspect/verify persistent Pod storage first.

Latest milestone commit: pending initial verification. Exact tested resume commands will be added after execution.

## Verified implementation milestone

72 unit/integration tests pass on Python 3.10.13, including separate-process local-context serialization. Ledger abstraction explores 16,104 states for B=1..4, detects timeout-refund mutant; all twelve tiny graph cases match exhaustive oracle. Search/archive, crossed bootstrap, mutation transport, job ledger and pilot-accounting modules are tested with synthetic fixtures. This is not the complete scientific correctness/fidelity gate. Twelve full 180-second classical CPU-reference episodes are running under ignored work/reference_checks; no model requests or GPU jobs.

Unimplemented integration remains: executable genome scheduling/retrieval, full-state recovery probes, tuned conventional/MAPPO baselines, VMAS/Gazebo adapters, full process restart/fidelity suite, USGS event manifests and full experiment orchestration. Protocol is not frozen.
