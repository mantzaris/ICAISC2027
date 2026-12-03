# Active: frozen execution-aware evidence evaluation

The user authorized compact provenance-preserving action interfaces and investigation of locally useful evidence becoming operationally harmful. The new study is separate from the completed v1 paper below. Work is on main, no training, no remote inference, no push/submission.

The78-call/120-episode pilot passed all feasibility gates and independently audited, SHA256 `501c72b0622dc472e7c5dc00efb1707a75bd669df083b1678fd1310164ddb725`. Source implementation commit `1b0587b`; pilot/control milestone `1cda9ea`. All54 relevant tests and seven zero-model production worker cases passed. The224-case CPU development sweep is exploratory only.

The640-episode held-out evaluation (464 model calls) is RUNNING in tool session23330 from `work/execution_evidence_v1/evaluation0`, bundle SHA256 `5fa75a9ceb01e7234788fd5b453bdab5b5317deef4b994f7230f78c6cb79bf9e`. Read only `run.log` closure counts until `measurements/study_complete.json` and independent `analysis/results.json` exist. Do not tune or add held-out repetitions. Frozen source matches pilot. Owned API2061245 and engine2061925 run on RTX UUID GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf. Current checkpoint: `work/active_continuation_checkpoint.json`. Historical global installation manifest was restored; new installation is `work/execution_evidence_v1/installation.json`.

After completion: save loopback server metrics and reconcile exactly542 pilot+evaluation calls/tokens; stop only owned server through identity-checked `local_server.py stop`; verify both PIDs inactive and record board-energy window with `record_resilience_server_window.py` using the new bundle. Then run `scripts/run_execution_priority_control.py --bundle work/execution_evidence_v1/evaluation0 --out work/execution_evidence_v1/priority0` (64 zero-model cases, predeclared before held-out calls), and independently audit via `analysis/analyze_execution_priority_control.py`.

Reporting code is prepared but no partial outcomes have been read: `analysis/build_execution_evidence_report.py`, `analysis/describe_execution_evidence.py`, `manuscript/execution_evidence_v1/main.tex` and `build.py`. Generate report after complete audit/priority control, build one self-contained PDF, render/review every page, fix layout, verify a portable rebuild, preserve raw evidence in a verified backup, update receipts and commit the completed milestone. Deliver only the new PDF from this chat's outputs directory, preserving the old PDF. Explicitly distinguish known communication/latency tradeoffs (especially VIL2C) from the narrower exact-witness/actual-generation/physical-byte mechanism. Do not claim general swarm or field superiority.

# Completed targeted study — no active experiment

## 2026-12-03 FINAL: focused evidence-selection/resilience revision complete

All registered work in the chosen revision is complete: 2,328 evaluation episodes, both retained 54-call pilots, independent physical/statistical checks, four measured multipanel figures, two tables, a 13-page self-contained anonymous PDF, every-page visual review, an identical portable source rebuild, and a verified closed-evidence archive. No further experiment or training is pending in this scope. The original large evolutionary protocol remains uncompleted and was not reopened.

The final single PDF is `manuscript/evidence_resilience_v1/paper.pdf`, SHA-256 `4385e418805b84345365bdbb4a493b20bd7d96855c17a4ac4a7bb4cea156be79`, also delivered as `outputs/ICAISC2027-evidence-resilience-paper.pdf` in the originating Codex chat. The full delivery receipt is `data/manifests/evidence_resilience_paper_v1.json`. The verified study/paper milestone is commit `ece9f8c`.

H1 clears both 0.05 margins (+0.17484 vs exact fractional, +0.17692 vs greedy); H2 passes. All 144 primary joint post-fault decisions received a complete pair and 133 delivered a valid multi-source task. H3 formally passes at a low-service floor (0.04123 generative versus 0.91667 conventional; 82/96 truncated outputs), so it does not establish useful nonbinding generative service. Conventional forwarding remains better overall. These qualifications and the prior negative studies remain prominent in the paper.

Archive receipt: `data/manifests/closed_evidence_backup_20261203T190644023905Z.json`; archive `work/verified_backups/closed-evidence-20261203T190644023905Z.tar.gz`, 200,334,671 bytes, 41,788 verified files, SHA-256 `3c6614305e18a57f4aa94d59c41d58a05ba74aeca5ab0d6f2c6a235c3ee8780a`. All members and unchanged source inventory were verified. This is a second copy on the same filesystem, not off-device disaster recovery. Selected closed evidence has not been altered afterward; final delivery receipts and this checkpoint are separate.

The owned server/engine are stopped; all 1,800 physical calls and token counts reconcile, with no aborts. Zero new training. Physical run files total 345.8 MiB; episode GPU collector intervals total 2.768 hours (1.502 MJ), and the observed first-pilot-through-shutdown window totals 3.502 hours (1.644 MJ). Shared model weights/environment and reporting/backup copies have explicit exclusions.

Remaining administration before any submission: supply real author metadata for the non-anonymous sources and recheck current conference instructions. No submission or push was performed. Do not restart the closed runner, retune on these results, or silently reopen evolutionary search. Any future study requires a separately stated question and a fresh prospective design.

## Verification command

From `guardrail_evolutionary_flood_swarm/`:

```sh
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/evidence_resilience_v1/verify.py \
  --report work/evidence_resilience_v1/report2/report.json \
  --review manuscript/evidence_resilience_v1/visual_review.json --local
```

Final report: `work/evidence_resilience_v1/report2`; reviewed rendered build: `work/evidence_resilience_v1/paper3`; portable sources/rebuild: `work/evidence_resilience_v1/portable0`. The frozen evaluation/source are retained under `work/evidence_resilience_v1/evaluation0`. Do not resume tool sessions 64378 or 69374; both exited successfully. Owned API PID 1560046 and engine PID 1560254 were stopped and verified inactive.
