# Execution handoff

- **Completed:** implementation, source/model/venue verification, bounded pilot,
  both protocol locks, matched fitting, fixed experiments, analysis, 21 compact
  tables, four empirical figures, independent claim/figure reviews, and anonymous
  plus identified manuscript packages. All substantive computation ran on RunPod.
- **Branch:** `main`; no push or conference upload.
- **Scientific source commit:** `8a4050f7a5355bcbfcd7cce723b995b7604a5d35`.
- **Protocol hash:**
  `a311858b92032a6240ab91bd8e51b47a7870cc5d7090162a0e81f3bdabce838f`.
  Development selected K as Bstar. Scientific code/checkpoints remain locked.
- **Inventory:** 11,819 observed NYC requests across 95 disjoint days; 9,600
  training and 3,200 development draws; 380 held-out probe pairs; 640 reference
  and 12,800 compact episodes, all with exact replay. Decisions/outcomes are simulated.
- **Results:** H1/Hprev/Hmix/H2 not established; H3 supported on this Pod,
  111.6× speedup [108.0, 115.8], including structured interventions.
- **Failures/limits:** 227/800 invalid explanations; 187 eligible traces;
  ledger coverage 16.6%/12.3%; final corruption detection 99%/65% for
  Gemma/Ministral. Nested error percentiles can exclude plug-in estimates;
  prospective power was not evaluated. Claim auditors disagree and vision
  revision requests remain retained. See `docs/automated_review.md`.
- **Checks:** 25 pretest tests passed; all episode/ledger replay, compact-table
  consistency, package hashes, vector fonts and author-boundary checks pass.
  Review PDF: 13 pages (venue preference: around 12). All three supplied authors
  are in the identified default-entry source ZIP and identified PDF.
- **Pod source:** `/workspace/ICAISC2027/configurable_operator_models`.
- **Working evidence:** `/workspace/operator_models_evidence` (ephemeral).
- **Durable root:** `/home/resort/Documents/ICAISC2027-operator-evidence`.
  Four milestone archives already have verified external SHA256 copies;
  `results/manifests/artifacts.json` records them. Final snapshot transfer is pending.
- **Storage:** 23.95 GB public model cache removed; fitted checkpoints and all
  irreplaceable evidence retained. Public weights are redownloadable by pinned
  revisions. No managed inference server remains active; the Pod is left running.
- **Exact next command on the Pod:**

```bash
cd /workspace/ICAISC2027/configurable_operator_models
/workspace/operator_models_runtime/bin/python scripts/archive.py study-complete-v1
```

Verify the final archive at the durable destination, then commit its manifest
and this handoff on `main`. SSH: `root@213.192.2.89`, port `40130`,
`~/.ssh/id_rsa`; verified session host file: `/tmp/runpod-ssh.seUm8b/known_hosts`.
