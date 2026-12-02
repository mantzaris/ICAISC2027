# Execution handoff

- **Completed:** source/model/venue verification; both adapters and equations;
  bounded pilot; 50 training and 25 development NYC days; 9,600 training and
  3,200 development reference samples; matched tuning and final fitted models.
- **Branch:** `main`; no push. Design source commit: `5b57b25`.
  Evaluation source commit: `8a4050f7a5355bcbfcd7cce723b995b7604a5d35`.
- **Final protocol hash:**
  `a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
  Selected checkpoint hashes and all scientific source are locked. Held-out
  data extraction, reference probes/episodes, then compact episodes are running.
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
- **Current process:** `heldout_reference.log`, followed automatically by
  `heldout_compact.log`, both under the working evidence directory.
- **Exact next scientific command on Pod after those complete:**

```bash
cd /workspace/ICAISC2027/configurable_operator_models
OMP_NUM_THREADS=4 /workspace/operator_models_runtime/bin/python scripts/run_stage.py teacher render
```

Then run the two independent audits, alternative-reference sensitivity,
registered analysis, figures, claim/vision checks, and clean manuscript build.
The visual/API development check passed. No new resources or push.
User-supplied author metadata is in `paper/authors.tex`; the review entry point
remains anonymous and `paper/identified.tex` supplies the identified version.
SSH uses `root@213.192.2.89`, port `40130`, `~/.ssh/id_rsa`, and the verified
known-hosts file `/tmp/runpod-ssh.seUm8b/known_hosts` in this session.
