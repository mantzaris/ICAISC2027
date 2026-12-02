# Execution handoff

- **Completed:** source/model/venue verification; two event adapters and replay;
  both proposed equations; bounded teacher/student pilot; 50 training and 25
  development NYC days; independent auditor availability/calibration; matched
  R/C/D/K/BT/P, synthetic-only and shuffled-target fitting pipelines.
- **Branch:** `main`; no push. Initial implementation commit: `01e4d14`.
  Current milestone's commit is the latest commit touching this file.
- **Protocol hash:** design/evaluation locks pending; no test request content
  or test outcomes accessed. Prospective changes are in
  `docs/implementation_decisions.md`.
- **Pilot:** 303 teacher calls, 507,844-parameter student, 100 fitting steps;
  poor simulated service outcomes retained. Auditor development detection:
  Gemma 100% (5% false alarms), Ministral 70% (0% false alarms). These are
  development measurements, not final hypothesis tests.
- **Working source:** `/workspace/ICAISC2027/configurable_operator_models`.
- **Working evidence:** `/workspace/operator_models_evidence` (ephemeral).
- **Durable archives:** `/home/resort/Documents/ICAISC2027-operator-evidence`;
  `results/manifests/artifacts.json` lists verified SHA256s. Large records,
  checkpoints and weights are outside Git. Redownloadable weights are rotated
  one role at a time in `/workspace/operator_models_cache`.
- **Failures preserved:** PEP 668 install rejection; fenced-JSON parsing;
  first auditor missed impossible assignments; second auditor HTTP 400s from
  unsupported template override; second auditor's weak semantic calibration.
- **Next:** design lock, production labels and matched fitting; finish all
  evaluation code and verification before the separate test-access lock.
- **Exact next command on Pod (use the new milestone commit):**

```bash
cd /workspace/ICAISC2027/configurable_operator_models
OMP_NUM_THREADS=4 /workspace/operator_models_runtime/bin/python -m operator_models.cli freeze --phase design --source-commit COMMIT
```

SSH: `ssh -p 40130 -i ~/.ssh/id_rsa root@213.192.2.89`. Use the verified
known-hosts file `/tmp/runpod-ssh.seUm8b/known_hosts` in this session. The supplied
Ed25519 path was absent; the existing RSA identity authenticated successfully.
