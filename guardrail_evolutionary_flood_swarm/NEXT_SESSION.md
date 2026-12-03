# Active: execution-aware evidence study, December 3, 2026

User authorized new exploration after completion of evidence/resilience v1. New modules `execution_evidence.py` and `execution_serving.py` are under development. No new model calls or frozen evaluation yet. Next: tests and CPU development, prospective protocol and real pilot, immutable held-out evaluation, audit/results. Work root `work/execution_evidence_v1`. Preserve the entire prior study below; do not resume its runner.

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
