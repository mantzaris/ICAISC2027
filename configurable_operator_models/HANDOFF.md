# Execution handoff

- **Completed:** source/model/venue verification; both adapters and equations;
  bounded pilot; 50 training and 25 development NYC days; 9,600 training and
  3,200 development reference samples; matched tuning and final fitted models.
- **Branch:** `main`; no push. Design source commit: `5b57b25`.
  Evaluation source commit: `8a4050f7a5355bcbfcd7cce723b995b7604a5d35`.
- **Final protocol hash:**
  `a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
  Selected checkpoint hashes and all scientific source are locked. All 380
  held-out probes, 640 reference episodes and 12,800 compact episodes completed.
- **Selection:** development chose `K` as Bstar. P was not the best development
  method. No test-driven changes or additional tuning are authorized.
- **Checks:** 25 tests pass on RunPod. An isolated artificial-fixture integration
  check passed analysis, four figure functions, claim generation and clean
  LaTeX compilation; those temporary outputs were deleted, not reported as data.
- **Working source:** `/workspace/ICAISC2027/configurable_operator_models`.
- **Working evidence:** `/workspace/operator_models_evidence` (ephemeral).
- **Durable archive root:** `/home/resort/Documents/ICAISC2027-operator-evidence`.
  See `results/manifests/artifacts.json` for verified copies and SHA256s.
  The complete episode archive `heldout-episodes-v1.tar.gz` is verified there.
- **Known failures:** PEP 668 environment setup; fenced JSON; first Gemma
  calibration missed impossible assignments; Ministral's initial template
  override returned HTTP 400; corrected Ministral calibration detected only
  70% of development corruptions. Final independent gates remain mandatory.
- **Trace sample:** 187/400 eligible (S A: 68, S B: 64, historical A: 55).
  Ledger recomputation error is zero; maximum saved-prediction error is
  `1.0904084035701089e-07`. All completed episodes passed exact event replay.
- **Current process:** archives the complete episodes, then runs rendering,
  both independent auditors and alternative-family sampling, analysis, figures,
  manuscript generation, numeric consistency checks and clean compilation.
  Logs are `rendering_stage.log`, `auditor_1_stage.log`, `auditor_2_stage.log`,
  `analysis_stage.log`, `figure_stage.log`, and `paper_stage.log` under evidence.
  Rendering and alternative-family sampling are complete; auditor 1 is active.
  Rendering retained 227 invalid outputs among 800 attempts; preliminary
  explanation coverage is low. These records are not regenerated selectively.
- **Exact next scientific command on Pod after that chain completes:**

```bash
cd /workspace/ICAISC2027/configurable_operator_models
OMP_NUM_THREADS=4 /workspace/operator_models_runtime/bin/python scripts/run_stage.py auditor_2 presentation
```

Then run `scripts/run_stage.py auditor_1 presentation --clear-cache`, finish
the figure/claim review, archive all essential evidence and verify its backup.
The visual/API development check passed. No new resources or push.
User-supplied author metadata is in `paper/authors.tex`; the review entry point
remains anonymous and `paper/identified.tex` supplies the identified version.
SSH uses `root@213.192.2.89`, port `40130`, `~/.ssh/id_rsa`, and the verified
known-hosts file `/tmp/runpod-ssh.seUm8b/known_hosts` in this session.
