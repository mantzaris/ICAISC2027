# Execution handoff

- **State:** initial implementation verified on RunPod; data acquisition and teacher startup in progress; no pilot or test results.
- **Branch:** `main`; push remains manual.
- **Starting source commit:** `7a55d75`.
- **Protocol hash:** not frozen; no test access authorized by the executable workflow yet.
- **Implemented:** isolated package/CLI, source/model preflight, observable-only
  dispatcher schemas, two reference adapters, keyed stochastic worlds,
  R/C/neural/tree models, paired and RKD-D losses, intervention ledger, saved
  replay and analytical invariant fixtures.
- **Verification:** 14 invariant tests passed on RunPod, including temporal/split
  boundaries, test-access gate, event ordering, replay and analytical losses.
- **Outstanding before pilot:** complete train/development extraction, teacher
  startup and bounded generative pilot. The event-heap A implementation still
  needs a documented decision about the planned tensor queue before freeze.
  Later experimental stages remain unimplemented.
- **Working source on Pod:** `/workspace/ICAISC2027/configurable_operator_models`.
- **Working evidence:** `/workspace/operator_models_evidence` (ephemeral overlay).
- **Durable backup destination:** `/home/resort/Documents/ICAISC2027-operator-evidence`
  outside the local checkout. `preflight.tar.gz` is verified against its remote
  SHA256; see `results/manifests/artifacts.json`. Data/pilot backups follow after
  their stages complete.
- **Failures:** initial system-Python install rejected by PEP 668; moved to a venv.
- **Next command on Pod:**

```bash
cd /workspace/ICAISC2027/configurable_operator_models
OMP_NUM_THREADS=4 /workspace/operator_models_runtime/bin/python -m pytest -q
```

Read `docs/implementation_decisions.md` and the two original plans before
continuing. Do not infer completion from source files or invent missing results.
