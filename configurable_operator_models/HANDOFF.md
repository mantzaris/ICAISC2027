# Execution handoff

- **Completed:** source/model/venue verification; both adapters and equations;
  bounded pilot; 50 training and 25 development NYC days; 9,600 training and
  3,200 development reference samples; matched tuning and final fitted models.
- **Branch:** `main`; no push. Design source commit: `5b57b25`. Current evaluation
  implementation commit is the latest commit touching this file.
- **Protocol:** design hash in `results/manifests/protocol_design.json`;
  final test-access lock pending. No test data or outcomes accessed yet.
- **Selection:** development chose `K` as Bstar. P was not the best development
  method. No test-driven changes or additional tuning are authorized.
- **Checks:** 25 tests pass on RunPod. An isolated artificial-fixture integration
  check passed analysis, four figure functions, claim generation and clean
  LaTeX compilation; those temporary outputs were deleted, not reported as data.
- **Working source:** `/workspace/ICAISC2027/configurable_operator_models`.
- **Working evidence:** `/workspace/operator_models_evidence` (ephemeral).
- **Durable archive root:** `/home/resort/Documents/ICAISC2027-operator-evidence`.
  See `results/manifests/artifacts.json` for verified copies and SHA256s.
- **Known failures:** PEP 668 environment setup; fenced JSON; first Gemma
  calibration missed impossible assignments; Ministral's initial template
  override returned HTTP 400; corrected Ministral calibration detected only
  70% of development corruptions. Final independent gates remain mandatory.
- **Next:** finish vision/API preflight, commit evaluation implementation, bind
  selected checkpoint hashes and all scientific source, then acquire test data.
- **Exact next scientific command on Pod (use the new milestone commit):**

```bash
cd /workspace/ICAISC2027/configurable_operator_models
OMP_NUM_THREADS=4 /workspace/operator_models_runtime/bin/python -m operator_models.cli freeze --phase evaluation --source-commit COMMIT
```

After that lock: `python scripts/run_stage.py teacher reference --clear-cache`
using `/workspace/operator_models_runtime/bin/python`. No new resources or push.
SSH uses `root@213.192.2.89`, port `40130`, `~/.ssh/id_rsa`, and the verified
known-hosts file `/tmp/runpod-ssh.seUm8b/known_hosts` in this session.
