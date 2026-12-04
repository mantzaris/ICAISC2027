# Current manuscript

[Open the paper](manuscript/main.pdf) or [edit the source](manuscript/main.tex). The bibliography and four figure PDFs are in the same directory. Build instructions are in the [project README](README.md).

## Reviewed replication baseline

The following record describes the reviewed version at commit `7196abc`. Its [PDF](manuscript_archive/execution_evidence_v3/paper.pdf) and [visual review](manuscript_archive/execution_evidence_v3/visual_review.json) are in the archive. Paths in the historical commands refer to that commit.

Reviewed paper at that commit:
`manuscript/execution_evidence_v3/paper.pdf`, 12 pages, four multi-panel figures,
two tables and one algorithm. Delivered as
`ICAISC2027-execution-aware-evidence-paper-with-replication.pdf` in the chat outputs.
PDF SHA256: `04d5bbf3110fd174ec0f35a6029608afc7c42355b7cefcb77c5fd5960a682ca4`.

The abstract, algorithm, methods, tables, figures, results and conclusion now
reflect the shared factual capability interface and fresh 32-world replication.
Fresh H1 passes: service 49.3% -> 72.9%, +23.6 points [11.8, 36.0], one-sided
lower 13.6 > 5. Fresh H2 is reached but fails: token-saving lower 46.1% > 20%,
service lower -7.4 < -5 points. Encoding latency is 3.504 -> 1.865 seconds.
The original H1 failure / gated H2 remain separate; no cross-study pooling.
The original fixed storyboard is retained and explicitly labeled. Historical
ordering/capacity controls are distinguished from fresh CPU baselines.

The old immobility diagnosis is corrected: all twelve old failed move plans
moved; the new interface exposes actual speed, acceleration, turning, clearance,
arrival and sensing limits. Physics and generated actions were not repaired.
All fresh plans transmitted directly, so improved navigation and a causal
old/new prompt effect remain unproven. Conventional certificate service remains
79.0% versus 72.9% generative, and no general generative superiority is claimed.

Every final page was visually reviewed. Independent verification recomputed
both studies, all plot coordinates and 114 numeric macros, reconstructed all
18 fresh mechanism pairs, and checked 52 preserved prior artifacts. Zero LaTeX
issues. Portable rebuild matches PDF bytes, extracted text and all 12 page
rasters exactly. No new runs, calls, training or runtime changes for this revision.

Final report: `work/execution_evidence_publication_v3/report1`; reviewed build:
`paper2`; portable rebuild: `portable0`; visual review:
`manuscript/execution_evidence_v3/visual_review.json`. Receipt:
`data/manifests/execution_evidence_publication_v3.json`. Verification command:

```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python manuscript/execution_evidence_v3/verify.py --report work/execution_evidence_publication_v3/report1/report.json --review manuscript/execution_evidence_v3/visual_review.json
```

All prior publications and closed experiment archives remain unchanged.
No active experiment or model server. No push or submission.
Publication milestone: `669d424`. Verified final revision archive:
`work/verified_backups/closed-evidence-20261204T022509873938Z.tar.gz`
(SHA256 `d38aa37d61c65b36a3f221deff9ea2598ed0989ed5d019011f7fb80ad75500fe`),
7,793,283 archive bytes, 115 read-back-verified files / 8,889,352 source bytes.
Receipt: `data/manifests/closed_evidence_backup_20261204T022509873938Z.json`; closure:
`data/manifests/execution_evidence_publication_closure_v3.json`.
Only final publication artifacts were copied; prior study archives remain intact.
This is a second local copy on the same filesystem. Archived inputs are closed.

Earlier completion records below are historical and superseded where noted.

# Completed: fresh mobility-interface replication; no active experiment

The requested lightweight evaluation is complete: 32 fresh worlds, 352 main
plus 18 pilot episodes, 234 actual local model calls, and zero training.
H1 is supported: full service 49.27% versus certificate 72.88%, gain 23.61
percentage points, 95% world-bootstrap interval [11.82, 36.04], one-sided
lower bound 13.60 > the unchanged five-point margin. Two primary generations
were averaged within each world; all 32 worlds and all outcomes are retained.
H2 was reached but NOT supported: token saving 47.75% (lower bound 46.13%)
passes its 20% threshold, but the generous service lower bound -7.43 points
fails the required -5-point margin. Mean response 3.504 -> 1.865 seconds.
Conventional service is 71.24% full / 79.03% certificate; no general generative
superiority is claimed. Same-forwarder bytes fall 20.96%.

The previous immobility diagnosis was incorrect: Body.speed was initial
velocity, and all 12 old failed move plans actually moved. They ended close to
other live bodies without completing approach/sample/upload. The new common
interface truthfully exposes motion, clearance, arrival and sensing limits.
Physics, action semantics, selector, decoder and model settings are unchanged.
All fresh model plans chose immediate transmission; primary move plans and
no-upload episodes are 0/64 in each arm. This demonstrates H1 under corrected
capability information, not a navigation improvement or an isolated causal
old/new prompt effect. Exact complete-task support is identical in 64/64 pairs;
18 paired direct uploads show late full evidence versus timely certificates.

All stages closed before result readout. The pilot's request guard incorrectly
charged CPU rows after its tenth model call; a documented outcome-blind
amendment completed only four unstarted CPU rows, preserving all sealed rows
and requiring no extra model calls. Main rules were fixed before its freeze.
55 targeted/regression tests and 16 production CPU checks passed. Independent
arithmetic recomputed five contrasts and all formal decisions. All 224 main
responses were admitted, with zero truncations. Server counters exactly match
234 calls and 510,765 / 13,247 input/output tokens.

Episode GPU collector time is 0.2650 hours / 0.1129 MJ; observed first-pilot
through-shutdown window is 26.10 minutes / 0.1382 MJ, excluding pre-sample
startup and host electricity. Pilot/main measurements occupy 55.49 MiB.
Owned API 2599824 and engine 2600050 are stopped. Historical installation,
requirements and server-state files were restored; appended launch history
and immutable fresh installation snapshots remain retained.

No paper text, figures or PDF changed: 37 protected research artifacts and
three restored global files match their original hashes. The revised PDF
still has SHA256 9983b10e7c6bd58973b048e4957eebd24f5e5d13a8c3647bc76336c739642973.
It therefore still contains the now-corrected historical immobility diagnosis;
any later paper update must explicitly correct it and keep the two studies
separate. Do not reinterpret the historical failed H1 or gated H2.

Results and correction: data/manifests/mobility_replication_results_v1.json,
mobility_diagnosis_correction_v1.json and mobility_navigation_diagnostic_v1.json.
Closed evidence: work/mobility_replication_v1; final standalone note:
work/mobility_replication_v1/report1/evaluation-note.txt, copied to the chat
outputs as ICAISC2027-mobility-replication-results.txt. No manuscript revision,
push or submission. Do not restart or extend these closed trials.

Read-only independent verification:
```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 .venv/bin/python -c "import runpy; from pathlib import Path; m=runpy.run_path('analysis/verify_mobility_replication_v1.py'); print(m['verify'](Path('work/mobility_replication_v1/evaluation0').resolve()))"
```

Result milestone: `e438696`. Verified final study backup:
`work/verified_backups/closed-evidence-20261203T231024080957Z.tar.gz`
(SHA256 `3be6c6810801546ee0ef3d7ae0b608c30f472cc3fb56adaffda9dab2f7fdeb58`),
27,641,660 archive bytes; 6,644 files / 63,663,884 source bytes.
Every member and unchanged selected source inventory verified. Receipt:
`data/manifests/closed_evidence_backup_20261203T231024080957Z.json`; final closure:
`data/manifests/mobility_replication_completion_v1.json`. This is a second local
copy on the same filesystem. Archived inputs remain closed. No push/submission.

Earlier checkpoints below are historical and superseded by this completion.

# Active: mobility-correct evaluation frozen and launching

The2-world pilot completed18episodes/10modelcalls and independently passed all
feasibility gates (100% admission/exposure; useful generous service). Its original
runner incorrectly counted a prospective CPU row as a model request after call10;
an outcome-blind, separately bound amendment resumed only4unstarted CPU rows.
All14sealed rows and all10calls were preserved, with no model retry. The
amendment and original frozen bundle remain immutable.

The fresh evaluation is now frozen:32worlds/352episodes/224calls, two primary
generations per world. No main outcomes inspected and no tuning after pilot.
Bundle:work/mobility_replication_v1/evaluation0. Receipt:
data/manifests/mobility_replication_freeze_v1.json. Runner command:
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 .venv/bin/python scripts/run_mobility_replication_v1.py --bundle work/mobility_replication_v1/evaluation0 --execute
Owned API2599824 is ready on the RTX5000Ada. Runner output goes to
work/mobility_replication_v1/evaluation0/runner.log. Await full closure/audit before
reading performance. No training, paper-text changes or figure changes.

# Active: fresh lightweight mobility-interface replication

User authorized correcting mobility information and evaluating fresh worlds,
with no training or manuscript text/figure changes. The earlier diagnosis was
incorrect: zero speed was initial velocity, not an immobility constraint. All
12 cited failed move plans actually moved (about0.48-6.99m), without uploads.
The immutable correction record is mobility_diagnosis_correction_v1.json.

Isolated new modules expose actual motion/sensing limits and make the shared
prompt account for acceleration, turns, clearance, arrival and deadline timing.
Physics, action semantics, selector and alias rules are unchanged. Four new tests
plus51 related regressions passed;16 conventional CPU production checks audited.
No model calls yet at this checkpoint. Pilot2worlds/10calls/18episodes precedes
32fresh evaluation worlds/224calls/352episodes. H1/H2 thresholds and hierarchy
unchanged; two primary generations averaged per world. Cap2/cap6, priority and
primary-literal comparisons are omitted prospectively to save inference.

Work root: work/mobility_replication_v1. New protocol:
configs/mobility_replication_v1.json. Preparation and runner:
scripts/prepare_mobility_replication_v1.py and scripts/run_mobility_replication_v1.py.
The local RTX5000Ada server is starting in session53657; server_launch.log is
retained under the work root. Do not inspect held-out outcomes until every row
closes. Old papers/figures are hash-protected and must remain unchanged. No push.

# Completed publication revision: method, figures and practical value aligned

Current paper: `manuscript/execution_evidence_v2/paper.pdf`, 12 pages, four figures,
two tables and one algorithm; SHA256 `9983b10e7c6bd58973b048e4957eebd24f5e5d13a8c3647bc76336c739642973`.
Delivered as `ICAISC2027-execution-aware-evidence-paper-revised.pdf` in the originating
chat outputs. Report: `work/execution_evidence_publication_v2/report2`; reviewed
build: `paper2`; portable rebuild: `portable1` (PDF, text and every page raster
identical). Every final page visually reviewed; zero LaTeX issues.

This is a publication revision only. It separates the two interventions in the
algorithm, makes the actual failure-and-upload example explain the method, adds
conventional controls to the figures, and documents each gain and its value in
Table 2 and Section 4. The clean same-forwarder payload reduction is 20.9%; the
43.6% mean-latency reduction and 46.7% mean paired token reduction use explicitly
different summaries. The failed H1, gated H2 and mobility mismatch remain explicit.
No new experiments, calls, training, runtime fixes or hypothesis changes occurred.
All prior publications and frozen evidence remain unchanged. No active study job.

Verify with the command in `manuscript/execution_evidence_v2/README.md`.
Receipt: `data/manifests/execution_evidence_publication_v2.json`.
Do not retune closed worlds or silently reinterpret H1 as passed. A capability-correct
fresh-world replication remains future research, not completed work in this revision.

Publication milestone: `b7806a1`. Verified revision archive:
`work/verified_backups/closed-evidence-20261203T221105519308Z.tar.gz` (SHA256 `183e0861e396ffeae401ff3e97c1764cb74a9ca6d6e8eeb651d20d2cc00963e8`),
7,485,183 bytes, 112 read-back-verified files and unchanged
source inventory. Receipt: `data/manifests/closed_evidence_backup_20261203T221105519308Z.json`; closure:
`data/manifests/execution_evidence_publication_closure_v2.json`.
Only final revision artifacts were copied; prior study archives remain unchanged.
This is a second local copy on the same filesystem. No push or submission.

Earlier completion records follow unchanged.

# Completed: execution-aware evidence exploration; no active experiment

The requested exploration is closed: 824 scored episodes, 542 actual local model calls, no training or remote inference. All runs and independent audits completed. The owned server is stopped. Do not restart the closed runner or retune its held-out worlds.

Final single PDF: `manuscript/execution_evidence_v1/paper.pdf` (12 pages, four figures, two tables, one algorithm), SHA256 `6fdfa976d1be71bc6d96906c374c75f93f4ad8d01d0a6022bd08d4b5f53d0290`. Delivered to the originating chat outputs as `ICAISC2027-execution-aware-evidence-paper.pdf`. Final report `work/execution_evidence_v1/report2`; reviewed build `paper2`; portable source rebuild `portable0` is byte-identical. All twelve pages visually inspected; zero LaTeX issues. The old PDF below remains unchanged.

Compact service increased from 46.9% to 63.6%, a 16.6-point estimate, with 95% world interval [0.6, 32.3] and one-sided lower bound 3.2. H1's five-point margin was NOT met; H2 was not reached under the hierarchy. The descriptive token reduction was 46.7%; its component margins would clear. All 464 main responses were admitted, with zero truncations, and useful cap-six controls passed. Fifteen paired direct uploads verified late full messages versus timely certificates with identical complete-task support. Conventional priority service of 73.4% equals pruning in every world; ordinary conventional forwarding already reached 78.2%.

Material scientific limitation: the inherited generic prompt advertises travel at 0.5 m/s while scenarios are static and the private context omits speed. The relay-specific instruction requests immediate upload without travel, but 11/64 certificate versus 1/64 complete primary plans move/sample and stall. `data/manifests/execution_evidence_fidelity_v1.json` binds all 128 checked contexts and 12 cases. This is disclosed in the abstract, results and limitations. Any stronger method claim requires a NEW prospective capability-correct replication on fresh worlds; do not reinterpret H1 as passed or pool new trials into it. The exploration is complete; robust superiority is not established.

```sh
PYTHONDONTWRITEBYTECODE=1 CUDA_VISIBLE_DEVICES='' OPENBLAS_NUM_THREADS=1 .venv/bin/python manuscript/execution_evidence_v1/verify.py \
 --report work/execution_evidence_v1/report2/report.json \
 --priority work/execution_evidence_v1/priority0/analysis/results.json \
 --review manuscript/execution_evidence_v1/visual_review.json
```

Final references: `data/manifests/execution_evidence_paper_v1.json` and `execution_evidence_closure_v1.json`. There were 1,073,541 input and 39,588 output tokens, 0.7064 episode-GPU hours / 0.3265 MJ, and 0.9795 observed-server hours / 0.3757 MJ. Main/pilot measurements occupy 114.3 MiB. Owned API 2061245 and engine 2061925 are stopped; historical global references were restored. Source/main bundle commit `1cda9ea`, implementation `1b0587b`, preparation `888e01d`, reviewed publication `df67e66`. No push or submission.

Verified backup: `work/verified_backups/closed-evidence-20261203T214305913419Z.tar.gz`, SHA256 `1ef99b84f01ade209652f6798c190932baf7187da0e20fece7b2960725112c94`, 73,367,038 archive bytes, 14,257 files / 151,577,061 source bytes. Every member and unchanged source inventory verified. Receipt: `data/manifests/closed_evidence_backup_20261203T214305913419Z.json`. This is a second local copy, not off-device recovery. Archived inputs remain closed; continuity and closure receipts are recorded separately.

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
