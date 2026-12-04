# Completed: fresh replication integrated into the self-contained paper

The publication revision is complete. Current paper:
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

## 2026-12-03: publication revision completed; benefits and method aligned

User requested that the algorithm, figures and text reflect the new approach and
document why its improvements are valuable. Completed in the separate
`manuscript/execution_evidence_v2` and `figures/execution_evidence_v2` directories.
The original v1 source, reporter, PDF, visual review and all frozen results retain
their original hashes. No new training, model calls, episodes or runtime changes.

The algorithm shows independent selector/encoding choices, scoped validation and
full-record radio execution; offline projection auditing is clearly separate.
Four revised figures include the actual preselected episode plus method pipeline,
all-world service differences, separate encoding/payload costs, and conventional
controls. Table 2 and Section 4 connect each measured gain to practical value,
while Section 5 bounds the novelty and needed future validation. Primary +16.6pp,
literal +32.5pp, output-token saving 46.7%, latency 3.57 to 2.01 s, and clean same-CPU
payload 872.41 to 689.97 B (20.9%). Formal H1 remains failed, H2 gated; the mobility
mismatch, twelve stalled move plans and strong CPU baseline remain explicit.

Final PDF SHA256 `9983b10e7c6bd58973b048e4957eebd24f5e5d13a8c3647bc76336c739642973`, 12 pages/4 figures/2 tables/1 algorithm,
all pages visually reviewed, no LaTeX issues. The portable1 source rebuild matches
PDF bytes, extracted text and all twelve page rasters. Final report2, paper2,
portable1 and independent verification are under
`work/execution_evidence_publication_v2`. Receipt:
`data/manifests/execution_evidence_publication_v2.json`. Delivered one self-contained
PDF as `ICAISC2027-execution-aware-evidence-paper-revised.pdf`. Exact verification
command is in the new manuscript README and the latest NEXT_SESSION entry.
Publication milestone: `b7806a1`. Verified revision archive:
`work/verified_backups/closed-evidence-20261203T221105519308Z.tar.gz` (SHA256 `183e0861e396ffeae401ff3e97c1764cb74a9ca6d6e8eeb651d20d2cc00963e8`),
7,485,183 bytes, 112 read-back-verified files and unchanged
source inventory. Receipt: `data/manifests/closed_evidence_backup_20261203T221105519308Z.json`; closure:
`data/manifests/execution_evidence_publication_closure_v2.json`.
Only final revision artifacts were copied; prior study archives remain unchanged.
This is a second local copy on the same filesystem. No push or submission.

## 2026-12-03 execution-aware pilot passed; held-out evaluation next

The complete frozen pilot independently audited all120 episodes/78 actual model calls. Admission100%, prune exposure100%, generous compact service floor passes for both selectors. No tuning or source changes follow these outcomes. Pilot costs:361.11 GPU collector seconds,45,811.905 board joules,154,480 input and5,659 output tokens. Full results SHA256 `501c72b0622dc472e7c5dc00efb1707a75bd669df083b1678fd1310164ddb725`; compact receipt `data/manifests/execution_evidence_pilot_v1.json`. The six-world observed compact contrast is development-only, not held-out evidence. Thirty-nine runtime/network/study regressions, ten resilience tests and five new provenance/selector tests passed; seven CPU production worker cases independently audited. The extra complete-first conventional control was frozen before held-out calls and before pilot outcome inspection; it does not replace H1/H2.

Owned API2061245/engine2061925 are ready. Continue with `scripts/prepare_execution_evidence_v1.py --out work/execution_evidence_v1/evaluation0 --stage evaluation --installation work/execution_evidence_v1/installation.json --pilot work/execution_evidence_v1/pilot0/measurements/analysis/results.json`, then the exact frozen runner. No outcome readout until every evaluation row closes. No model training. New paper/report templates exist but are not completed-result artifacts yet.

## 2026-12-03 execution-aware development gates

Five new selector/provenance tests and ten existing resilience tests passed. Seven actual conventional worker cases closed and independently audited with zero model calls (`work/execution_evidence_v1/cpu_worker0/verified.json`). A separate 224-case synthetic-latency CPU sweep is retained as `cpu_development0.json`; it is exploratory, not model evidence. At32B/s, an example four-record upload (870bytes,2fragments) arrived at23.7s versus18.0s for its three-record minimum certificate (686bytes,2fragments), with equal complete-task support. This motivates the separately registered24/26/28s deadline range. The protocol does not require pilot superiority to launch evaluation.

New scope:78-call/120-episode pilot, then464-call/640-episode evaluation over32 fresh paired worlds, two primary generations, literal/compact × original/minimum-certificate selectors. Generous-link, cap2, cap6 and384-token controls are included. Total542 new calls maximum; no training. Local disk has94GiB free, with20GiB reserve. Compact references shorten model transport only; radio still carries full authentic observations. Historical v1 results remain immutable.

## 2026-12-03: NEW authorized execution-aware evidence exploration in progress

The completed evidence/resilience v1 paper and frozen results remain unchanged. The user authorized investigating compact provenance-preserving action references and whether extra locally useful evidence can harm realized service. New work is isolated under `work/execution_evidence_v1`; no training/evolution or remote inference. Development only so far: no new model calls. Proposed comparison preserves complete-task support while removing partial records, with identical compact/literal interfaces and registered physical uplink controls. A separate protocol, pilot, held-out freeze, raw audit and results will follow. Old archives are immutable.

## 2026-12-03 FINAL: focused evidence-selection/resilience revision complete

All registered work in the chosen revision is complete: 2,328 evaluation episodes, both retained 54-call pilots, independent physical/statistical checks, four measured multipanel figures, two tables, a 13-page self-contained anonymous PDF, every-page visual review, an identical portable source rebuild, and a verified closed-evidence archive. No further experiment or training is pending in this scope. The original large evolutionary protocol remains uncompleted and was not reopened.

The final single PDF is `manuscript/evidence_resilience_v1/paper.pdf`, SHA-256 `4385e418805b84345365bdbb4a493b20bd7d96855c17a4ac4a7bb4cea156be79`, also delivered as `outputs/ICAISC2027-evidence-resilience-paper.pdf` in the originating Codex chat. The full delivery receipt is `data/manifests/evidence_resilience_paper_v1.json`. The verified study/paper milestone is commit `ece9f8c`.

H1 clears both 0.05 margins (+0.17484 vs exact fractional, +0.17692 vs greedy); H2 passes. All 144 primary joint post-fault decisions received a complete pair and 133 delivered a valid multi-source task. H3 formally passes at a low-service floor (0.04123 generative versus 0.91667 conventional; 82/96 truncated outputs), so it does not establish useful nonbinding generative service. Conventional forwarding remains better overall. These qualifications and the prior negative studies remain prominent in the paper.

Archive receipt: `data/manifests/closed_evidence_backup_20261203T190644023905Z.json`; archive `work/verified_backups/closed-evidence-20261203T190644023905Z.tar.gz`, 200,334,671 bytes, 41,788 verified files, SHA-256 `3c6614305e18a57f4aa94d59c41d58a05ba74aeca5ab0d6f2c6a235c3ee8780a`. All members and unchanged source inventory were verified. This is a second copy on the same filesystem, not off-device disaster recovery. Selected closed evidence has not been altered afterward; final delivery receipts and this checkpoint are separate.

The owned server/engine are stopped; all 1,800 physical calls and token counts reconcile, with no aborts. Zero new training. Physical run files total 345.8 MiB; episode GPU collector intervals total 2.768 hours (1.502 MJ), and the observed first-pilot-through-shutdown window totals 3.502 hours (1.644 MJ). Shared model weights/environment and reporting/backup copies have explicit exclusions.

Remaining administration before any submission: supply real author metadata for the non-anonymous sources and recheck current conference instructions. No submission or push was performed. Do not restart the closed runner, retune on these results, or silently reopen evolutionary search. Any future study requires a separately stated question and a fresh prospective design.

### Earlier checkpoints below are superseded by the completed status above

## 2026-12-03: closed resilience evaluation and reviewed paper; archive/delivery pending

The scope is evidence selection and resilience; no new training or evolutionary search. All 2,328 frozen evaluation rows closed and were independently audited, including 1,692 generative and 636 conventional episodes. Both 54-call development pilots remain charged and preserved. Frozen source is `aef1be36ce9bda4cbaeb563e6bdc2892f3f22de3`; full results SHA-256 is `274eff902a75aee06d4a809dfe96f53b60ccf69902bfa882a4919f5a54775aad`.

H1 passed: joint minus exact fractional +0.1748365, 95% world-bootstrap interval [0.1353533, 0.2122572]; minus greedy +0.1769198 [0.1349432, 0.2146726]. All 144 primary joint post-fault episodes exposed a binding objective-gap candidate pool and actually presented a complete multi-source pair; 133 delivered a valid multi-source task. H2 passed: post-fault minus healthy +0.0678311, one-sided 95% lower +0.0086406. No-sharing control passed. Broad-family differences are positive but secondary/descriptive.

H3 meets the frozen numerical rule (identical IDs, paired difference exactly zero) **at a low-service floor**: 0.0412296 generative completion versus 0.9166667 conventional. Eighty-two of 96 nonbinding responses hit the 192-token output limit and were rejected. Eight primary plans were rejected for overlength reflections; all 90 episodes remain scored. The conventional complete-set controller also exceeds its generative counterpart by 0.0375 on the primary post-fault mean. The paper does not claim LLM necessity, learned failover or field validation. No post-readout retuning, new cases or extra inference occurred.

The owned API PID 1560046 and engine PID 1560254 stopped; RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf` returned to 11 MiB, 0% utilization. Saved server counters reconcile all 1,800 calls, 3,154,521 input and 198,964 output tokens, with zero aborts. Episode collectors totaled 2.7679718 GPU hours and 1.5018347 MJ; the first-pilot-through-shutdown board window was 3.5023945 hours and 1.6436370 MJ. Closed physical run files total 362,583,491 bytes (345.8 MiB), excluding shared weights/environment, reporting and backups.

Final report: `work/evidence_resilience_v1/report2`; final build: `work/evidence_resilience_v1/paper3`. The 13-page single PDF, four vector figures, two tables, exact prompt/settings/seed scheme, hypotheses, controls, proofs and algorithm are committed under `manuscript/evidence_resilience_v1` and `figures/evidence_resilience_v1`. PDF SHA-256: `4385e418805b84345365bdbb4a493b20bd7d96855c17a4ac4a7bb4cea156be79`. Every page was visually reviewed; final typographic corrections were reinspected, with identical hashes for unchanged previously reviewed page images. The portable source ZIP rebuilt with identical extracted text and all 13 raster pages. `visual_review.json` and `data/manifests/evidence_resilience_portable_rebuild_v1.json` bind the checks.

Remaining in this turn: make and verify one closed-evidence archive, record its receipt, copy the final PDF to the chat outputs, update this checkpoint and commit delivery metadata. Do not restart any experiments or server. Original evolutionary confirmatory protocol remains uncompleted. No push or submission.

# Candidate opportunity, actual model view and service separated

A reporting check found that the frozen exposure gate is defined on the private candidate pool, before final token projection. Its numerical definition and decisions are unchanged; the manuscript now names that pool precisely. New descriptive diagnostics independently inspect the actual transmitted model context for complete distinct-sensor sets, and separately count valid multi-source deliveries. They do not replace or relax H1. The actual first pilot1 bank confirms 18/18 complete-set calls presented such pairs; no held-out outcome was inspected. The storyboard's local support annotation now uses the actual transmitted context.

Capture the final server `/metrics` before shutdown, confirm zero running/waiting requests, then use `analysis/reconcile_resilience_server_v1.py` after the captured complete-stage audit. This must reconcile both pilots plus evaluation against the owned launch's call/token counters. README and active checkpoint contain the exact shutdown sequence. Continue the existing runner and monitor sessions; do not launch a duplicate.

---

# Reproducibility and cost-scope details checked before held-out readout

The PDF now quotes the exact 101-word common manual instruction. Inspection of the frozen serving code and a closed pilot1 request verified that the registered generation base seed is `1800000000 + 10*world_seed + 2048*repeat`, while the sole API request (`r-1`) uses base + 1. The manuscript now states that offset explicitly; no runtime or seed changed. The final verifier checks every actual request's seed and decoding parameters.

The final reporter will retain its own source snapshot, separately report episode costs and the observed first-pilot-to-shutdown board window, and include sampled peak VRAM. Its costs explicitly exclude the historical experiments summarized in the introduction. Primary bibliographic metadata was rechecked and recorded in `data/manifests/evidence_resilience_bibliography_v1.json`. Full-data verification remains pending closure of the existing 2,328-row runner. No held-out outcome has been inspected and no extra model call was added.

---

# Storyboard layout and complete numerical verification prepared

The actual first pilot1 episode was used only to check figure layout (`work/evidence_resilience_v1/development_story_preview3`); it is explicitly not the publication case. The held-out storyboard still uses first primary seed 9131000, host failure, repetition 0, regardless of outcome. The final plot maps request timestamps through the saved wall-clock origin and distinguishes physical sensors, relays, gateway and verified task deliveries. Labels were visually checked and corrected using the development preview.

The independent paper verifier now checks every registered primary and secondary interval and the prescribed storyboard identity. A portable source packager is ready to require identical extracted text and all rendered pages after rebuilding. These complete-data checks have not yet been run on held-out results. Frozen runtime and analysis are unchanged; the running evaluation remains sealed. No new training or model calls were made for reporting.

---

# Reporting preparation verified during sealed evaluation

The reporting-only milestone adds four measured multipanel figures, two result/design tables, independent re-computation of world-cluster intervals and private-task completeness, final PDF/hash bindings, and a separate observed GPU-window recorder. The latter will include idle gaps from the first pilot telemetry sample through server shutdown; episode counters remain separately reported. No frozen runtime, policy, matrix or analyzer was changed, and no held-out score was inspected. The strengthened timing fixture verifies nonzero delivered service and completion after actual response availability; all 10 focused tests pass. The latest explicitly incomplete layout preview has 11 pages and no overfull boxes. Final numerical results, every-page review, portable rebuild and verified backup remain gated on complete audit.

Continue monitoring existing session 64378 (runner PID 1592832); never relaunch it. Use `manuscript/evidence_resilience_v1/README.md` for post-closure commands. Stop only owned server PID 1560046 and verify engine PID 1560254 has exited after all physical episodes settle. Retain pilot0 and pilot1 and every failed evaluation outcome.

---

# Held-out evaluation running — 2026-12-03T15:45:24.288263+00:00

Captured runner PID1592832, tool session64378, owned model server1560046. Exact identity:`work/evidence_resilience_v1/evaluation0/launch_receipt.json`; operational log:`work/evidence_resilience_v1/evaluation0/runner.log`. No held-out outcome has been inspected. Do not start a duplicate or mutate the frozen package. Monitor only completed-row counts, owned processes, disk reserve and inspection/closure markers until all2328 rows close.

Publication reporting is being prepared in `analysis/report_evidence_resilience_v1.py` and `manuscript/evidence_resilience_v1/`. The revised paper focuses on evidence selection and resilience, retains the failed first pilot, uses the predetermined actual episode, and has a self-contained11-page preview before numerical results. Current official page (saved `work/evidence_resilience_v1/conference_live.html`) confirms December22,2026 and the approximately12-page preference; cached search snippets still showed an older deadline. No submission or push.

---

# Held-out evidence/resilience evaluation frozen — 2026-12-03T15:40:58.424491+00:00

The2328-row matrix is captured at `work/evidence_resilience_v1/evaluation0`, source commit aef1be3, bundle SHA473ff06f2c0d4de5a06bdead8427bd8aef958f42b7c34bb214a482dc2a2278d4. Runtime/package and policy exactly match the passed pilot1. Registration:`data/manifests/evidence_resilience_evaluation_freeze_v1.json`. All108 development calls remain charged; no held-out call or outcome preceded freeze.

Launch once: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_evidence_resilience_v1.py --bundle work/evidence_resilience_v1/evaluation0 --execute`. Monitor `runner.log`, owned process identity, disk reserve and inspection/closure markers only. Do not inspect task scores, modify frozen artifacts, start another client, automatically retry or add seeds. After all2328 rows close, the captured independent audit creates `measurements/analysis/results.json`. Finish reporting, final PDF numerical/page verification, verified backup, main commit and outputs. No new training, push or submission.

---

# Revised pilot1 passed; held-out evaluation authorized by frozen gate — 2026-12-03T15:40:29.067553+00:00

All54 pilot1 calls closed and independently audited, result SHA8a8e79fc02f0635d1285982caf396098ef7da3ba71937ec94f12fafa6f168fd4. Mechanism18/18, admitted plans53/54(98.15%), realized complete upload17/18(94.44%): all unchanged feasibility gates pass. Pilot0 remains a failed development attempt. Both pilots total108 calls,625.539 GPU allocation seconds,93.989kJ. No training. Prospective normal approximation at assumed effect0.12, margin0.05, SDfloor0.10 and24 worlds is0.929; six pilot worlds do not establish reliable power, and sample size will not expand after readout.

Next freeze evaluation: `.venv/bin/python scripts/prepare_evidence_resilience_v1.py --out work/evidence_resilience_v1/evaluation0 --stage evaluation --installation work/evidence_resilience_v1/installation.json --pilot work/evidence_resilience_v1/pilot1/measurements/analysis/results.json`. Source/policy must exactly match the passed pilot. Matrix2328 episodes:1692 model calls and636 conventional cases. Commit the freeze before launch; monitor operational closed-row counts only until the entire stage closes. All24 primary and12 broad held-out worlds remain unread. The owned server is ready; completed pilots must not be resumed.

---

# Revised relay pilot1 prospectively frozen — 2026-12-03T15:33:45.341038+00:00

Fresh54-call pilot1, source2961e25, bundle SHA02516fe5a6fe9cd092d8b0904663211ff6b9a271a6c215575e3231bc457af920. Registration:`data/manifests/evidence_resilience_pilot1_freeze_v1.json`. Execute once: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_evidence_resilience_v1.py --bundle work/evidence_resilience_v1/pilot1 --execute`. Monitor only the runner's closed-row census until all54 close. Prior54 calls are retained and charged. No held-out data has been accessed.

---

# Pilot0 failed feasibility; inspected prompt revision ready — 2026-12-03T15:33:25.974916+00:00

All54 pilot0 episodes closed and independently audited. Mechanism18/18, plan admission47/54 and realized complete upload13/18; the last two failed the unchanged90%/80% gates. Seven rejected plans: six reflection-length violations and one truncated output. Four other complete-set plans sent one reading or moved to resample. The pilot0 results remain disclosed in `data/manifests/evidence_resilience_pilot0_results_v1.json`; physical cost54 calls,333.453 GPU seconds,50.974kJ,8,586,238 closed-run bytes. No held-out outcome exists.

Inspected revision2 clarifies the common upload prompt; raw model plans still determine actions, with no decoder/executor repair. Fresh pilot seeds9130010--9130015; all held-out seeds, margins, comparators and gates stay fixed. Both pilots are counted in the1800-call ceiling. Fifteen relevant tests plus six analysis/matrix tests pass. Revision receipt:`data/manifests/evidence_resilience_revision2_v1.json`. Next commit, freeze and execute pilot1; do not resume completed pilot0. The owned server remains ready. New paper draft renders11 pages without final results; it is not a deliverable.

---

# Evidence/resilience pilot frozen — 2026-12-03T15:21:31.718075+00:00

The54-call development matrix is captured at `work/evidence_resilience_v1/pilot0`, source commit9cee3fc, bundle SHA1ce62fb8c5d05dbd9e8c238af933e57deba9cf898ed0f65866f1bc356f1aaccc. Registration:`data/manifests/evidence_resilience_pilot_freeze_v1.json`. No stage call or outcome preceded freeze. Execute only once: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_evidence_resilience_v1.py --bundle work/evidence_resilience_v1/pilot0 --execute`. Monitor its `runner.log` and closure/inspection markers, then read the captured independent audit only after all54 rows close. No held-out launch without a passed pilot gate.

---

# Evidence/resilience implementation verified — 2026-12-03T15:21:11.013407+00:00

All589 CPU tests passed in203.918s. The54-episode CPU development sweep audited actual samples and packet paths;18/18 evidence-set views exercised binding-cap complete-set advantage. These are CPU fixtures, not model or held-out findings. Verification:`data/manifests/evidence_resilience_implementation_v1.json`. The pinned local RTX server is ready, owned API PID1560046/engine1560254; its immutable receipt is `work/evidence_resilience_v1/installation.json`. The previous global installation bytes were restored to preserve historical frozen references. No new inference call has occurred.

Next freeze: `.venv/bin/python scripts/prepare_evidence_resilience_v1.py --out work/evidence_resilience_v1/pilot0 --stage pilot --installation work/evidence_resilience_v1/installation.json`; commit its manifest before executing the captured runner. Pilot54 calls must fully close and pass the independent mechanism/admission/delivery gate before evaluation2328 episodes/1692 model calls. No further training or evolutionary search. Keep stage outcomes closed until full closure; do not launch duplicate runners.

---

# Evidence-selection/resilience revision in progress — 2026-12-03T15:17:08.909677+00:00

The user explicitly selected evidence selection and resilience; evolutionary search stays closed. Earlier papers and negative results remain intact. New protocol `configs/evidence_resilience_v1.json` and design `docs/evidence_resilience_v1.md` address inactive complete-set opportunities, objective/optimizer confounding, joint-memory-removal ambiguity, missing healthy/control comparisons, and inference-unit uncertainty. The controlled common sensing/gossip prefix is conventional; only the relay upload uses the model. No new training or model call has occurred.

Implementation: `evidence_resilience.py`, `resilience_study.py`, independent physical and statistical analyzers, prepare/runner scripts. Thirteen development/matrix/worker checks passed before two further audit-tamper checks were added. Full CPU regression is next. The CPU fixture exercises six authentic acquisitions, actual packet delivery, binding uplink/context records, primary relay failure/partition and private complete-set preservation. This is development evidence, not a held-out success.

Next: finish full regression and CPU development sweep; commit the verified source/protocol; preserve old installation bytes and start the owned local RTX server. Freeze and commit a 54-call development pilot before execution. Only a passed independent pilot feasibility audit permits a separately frozen 2,328-episode evaluation (1,692 model calls plus 636 conventional episodes). No partial-stage outcome readout, automatic retry, extra held-out seed, reopened training, push or submission. Final deliverable remains one self-contained PDF, around twelve pages, with the predetermined actual episode storyboard and all negative/positive results.

Resume from `work/active_continuation_checkpoint.json`. Server is presently stopped. Disk has about 97 GiB free; reserve20 GiB, primary+backup admission4 GiB. Earlier completed queues must not be resumed.

---

# Memory study delivered — 2026-12-03T08:54:20.887609+00:00

The declared extension is complete: 72 primary episodes independently audited, 128 synthetic selection cases, and zero new training. Final single PDF: `manuscript/memory_selfcontained_v1/paper.pdf` (15 pages; SHA 9af727d24a462592bfe1cd695449853ab182c97bea797262fe3d062678b1729e). All pages were visually inspected; the portable LaTeX rebuild matches all 15 page images and extracted text. User-facing PDF/source ZIP and hashes: `data/manifests/memory_study_delivery_v1.json`. The earlier paper remains unchanged. No supplement is needed.

Means: current 0.238095, no retrieval 0.422619, greedy 0.369048, evidence sets 0.382937. Primary difference +0.013889; paired signs 9/4/5 positive/zero/negative. No live joint-set opportunity occurred; 17/128 synthetic advantages do not establish swarm benefit. Original confirmatory margins remain untested. The combined paper exceeds the conference's approximately 12-page preference; 15 pages preserves the self-contained evidence.

All 76 physical attempts are retained and charged: 6,926 calls, 3.801417 GPU allocation hours, 2.287598 MJ board energy, and 178,299,021 bytes of closed run inventory. Backup `data/manifests/closed_evidence_backup_20261203T085151604839Z.json` verified all 2,157 files and source stability; archive 146,751,270 bytes, SHA 09acec3d1550978727aa76f868a9abe13080a52deb6b2e70eaff21b461782224. This is a same-filesystem backup only. Owned server processes are stopped; no requests or experiments are running. Do not resume either completed queue. No further experiment is needed for this declared study. No push or submission.

---

# Memory extension completed and paper verified — 2026-12-03T08:51:51.550418+00:00

All72 primary episodes passed the captured independent audit. Means current/no-retrieval/greedy/evidence-sets:0.238095/0.422619/0.369048/0.382937. Primary difference+0.013889;18 paired signs9/4/5. No live joint-completed-weight advantage opportunity occurred, so no novel joint-set swarm benefit is demonstrated. The separate128 synthetic cases include17 positive joint-vs-greedy gaps. No further inference or training is needed for this declared study.

The causality race was reproduced and fixed before the outcome-blind recovery:64 original-source+8 corrected-source primary episodes,3 superseded completions and1 failed partial attempt, all76 physical attempts retained/charged. Full574 CPU tests passed. Total6,926 calls,3.801417 GPU allocationhours,2.287598MJ measured boardenergy,178,299,021 bytes closed-run inventory. No new training. Owned server570436 and child570647 are stopped; no unresolved requests remain.

Reviewed single paper: `manuscript/memory_selfcontained_v1/paper.pdf`,15pages,SHA9af727d24a462592bfe1cd695449853ab182c97bea797262fe3d062678b1729e. All15pages visually reviewed; portable source rebuild matches all page images/text. Completion manifest:`data/manifests/memory_study_completion_v1.json`. Original paper/evidence remain unchanged. Original confirmatory margins remain untested. Remaining delivery work:verified closed-evidence backup, explicit main milestone commit and copy PDF/source archive into this chat's outputs. No experiments remain running; do not resume either queue.

---

## Inspected memory timing failure; whole-block recovery declared — 2026-12-03T08:06:14.482673+00:00

Original runner581443/session30505 exited after67 sealed episodes and one partial execution failure. All failed usage is settled (91 calls); a strict journal guard prevented a response collected54.410ms before availability from being admitted. A single-poll runtime fix passes the deterministic race reproduction and the full574-test CPU regression. No task-score readout has occurred. Timing-only audit: `data/manifests/memory_interruption_audit_v1.json`; all67 completed journals are causal. The original failure is explicitly classified in its job journal and remains preserved.

The outcome-blind amendment in `configs/memory_study_recovery_v1.json` retains the first64 primary episodes, repeats the whole interrupted four-arm block, and runs the last four original rows. All76 physical attempts will be charged, including3 superseded completions and1 failed partial attempt. Scope, worlds, seeds, arms, estimand and model remain fixed; every comparison block uses one runtime version. Request ceiling7296; GPU/disk limits unchanged. See `docs/memory_recovery_v1.md`.

Next: commit the verified fix/recovery code, capture and commit the amended bundle, execute its8 new rows, then perform the complete-only audit and final single-PDF reporting. Owned server570436 remains ready; no second client is running. Original queue must not be resumed.

## Memory extension running; reporting prepared without outcome readout — 2026-12-03T04:40:29.900887+00:00

The captured runner is live: PID 581443, start_ticks 18763884, tool session 30505, owned server API PID 570436. Launch receipt: `work/memory_evaluation_v1/run0/launch_receipt.json`; operational log: `work/memory_evaluation_v1/run0/runner.log`. At this update 4/72 rows are sealed, no inspection marker exists, and held-out outcomes remain unread. Do not start another client or alter the frozen run. Resume monitoring the existing process; an explicit sealed resume is only for inspected interruption.

Added complete-only resource/figure reporting and `manuscript/memory_selfcontained_v1/` sources. Python parsing and a full three-pass LaTeX preview build pass; the latest 13-page preview has no numerical result claims and is not a deliverable. A final integrated page count and all-page review are still required. The old single PDF and all original quantitative figures remain preserved. New static memory cases are labeled synthetic and do not substitute for live mechanism exercise.

After all 72 close, inspect the frozen independent audit, run `analysis/report_memory_study_v1.py`, build the manuscript as described in its README, review all pages, verify backups and export the single PDF. Stop only the owned model server once physical requests have fully settled. No push or submission.

## Memory extension prospectively frozen — 2026-12-03T04:28:07.488694+00:00

The 72-row matrix and 128 synthetic selection cases are frozen in `work/memory_evaluation_v1/run0`; reference: `data/manifests/memory_study_freeze_v1.json`. Implementation source commit: 83d1f5b00d3a81f3541aa415ca2e5eece52f29b9. Bundle SHA-256: 9d857f10db3d3929b2e77052d791b7036280e94ffb152cc4cc8adb6d7555e8bb. All captured sources, analysis, policy, worlds, order and fixtures are bound before any new model call or outcome inspection.

Launch: `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python scripts/run_memory_study_v1.py --bundle work/memory_evaluation_v1/run0 --execute`. Do not invoke a second client while its study lock is held. Monitor closed-row counts, process identity and disk reserve only. Outcomes stay unread until the complete-only audit gate opens.

## Memory extension implementation verified — 2026-12-03T04:27:44.925093+00:00

The full existing CPU suite passed: 569 tests in 209.327 s. Four additional independent-analysis checks then passed, covering complete-only readout, a distinct-source exhaustive oracle, explicitly synthetic selector diagnostics and tampered witness/acquisition rejection. No new physical model requests have been dispatched. Implementation and analysis are ready for prospective capture; old results and paper remain unchanged.

Next: commit this verified milestone, prepare `work/memory_evaluation_v1/run0`, commit its immutable reference and then execute the captured 72-row matrix. Only operational counts may be inspected until all rows close. The owned local Qwen server is ready (API PID 570436, start_ticks 18719128); approximately 97 GiB remains free.

# Memory extension authorized and implemented — 2026-12-03T04:22:57.410939+00:00

The user asked to execute the proposed training-free memory study. The completed original/reduced paper remains preserved and unchanged. New source: `src/gprme/evidence_memory.py`, `src/gprme/memory_study.py`; new declaration: `configs/memory_study_v1.json`; methods/novelty boundaries: `docs/memory_study_v1.md`. No new study outcome has been generated or inspected. The first-cohort FULL:3100 policy is fixed; the new matrix has 6 fresh worlds x 3 generation realizations x 4 memory arms = 72 episodes. A separate 128-case synthetic selection diagnostic cannot stand in for live mechanism exercise.

The old-trace audit found 22/231 observation-record occurrences eligible for any currently known task, zero token-trimming events and zero complete two-source prompt contexts across the four base mechanism episodes. This supports investigating filtering, but does not establish a token-limit or complete-set mechanism. The prior no-memory intervention jointly removes observations, assertions and sent history. Source/record hashes and all8base/no-retrieval episodes are in `data/manifests/memory_lead_audit_v1.json`; the saved observed contexts remain ignored under `work/memory_study_v1/`.

Thirteen selector tests and five study/worker tests pass with zero model calls. Full CPU regression is currently running, session65961, log `work/memory_study_v1/full_cpu_tests.log`; do not claim it passed until closure. The pinned local server is ready (API PID570436, RTX UUID ending22cf), launched through `scripts/local_server.py` after saving previous state to `work/memory_study_v1/pre_server_state/`. No new inference request has been dispatched. Before launching, finish regression and analysis-source checks, commit the implementation on main, prepare/capture a new immutable bundle with `scripts/prepare_memory_study_v1.py --out work/memory_evaluation_v1/run0`, and commit its freeze reference. Then execute the captured `run_memory_study_v1.py`.

Keep runtime and analysis sources frozen during execution. No model training, evolution, cloud use, push or submission. Update this note with exact experiment process/start identity and bundle hashes before waiting on the queue.

---

# Single self-contained paper completed — 2026-12-02T16:52:49.139594+00:00

The user's requested single PDF is `manuscript/compact_selfcontained_v4/paper.pdf`, 13 pages including references, SHA `56496dc4242514ea1a58a7af4a77cb0b68380e2686c43fe3af386fc567ebd89a`. It integrates all five figures and two tables, retaining six equations, two algorithms, two conditional propositions and all twelve bibliography entries. The proposal-aligned title is unchanged. The actual-episode storyboard remains Figure 1 on page 2; the former supplementary search plots are now Figure 2 on page 9. Core comparison, mechanisms and transfer/cost figures are Figures 3–5 on pages 10–12. There is no external supplement pointer. All five figure PDF/PNG bytes and numerical result macros are unchanged; the latter change only their figure reference. The sole copy-edit adds a space before the storyboard caption's seconds unit. The search caption retains the earlier supplement's search/training-adequacy limitation.

All 13 rendered pages were individually visually inspected: no clipping, overlap, unresolved reference or overfull box. Fonts are embedded and original template sizing is retained. The portable one-document LaTeX rebuild reproduces all page-image hashes and extracted text in 5.56 wall seconds. This is a presentation-only revision, with zero new model calls, training transitions or simulations. Prior study results, methods, protocols, source captures, raw evidence, earlier paper versions and the former supplement remain unchanged.

Official ICAISC 2027 instructions were rechecked December 2, 2026 at https://icaisc.eu/: initial full papers are preferably around 12 pages, with an anonymized PDF and non-anonymized sources; no explicit research-supplement policy or hard page maximum is published there. This is not a claim of guaranteed acceptance of any particular length. The single integrated paper removes any dependency on separate supplementary material. Deadline remains December 22, 2026 with no stated timezone/cutoff. Nothing was submitted.

Review and rebuild bindings: `manuscript/compact_selfcontained_v4/visual_review.json` and `data/manifests/selfcontained_portable_rebuild_v1.json`. Build and all reviewed pages: `work/compact_paper/selfcontained-v4-build1/`. Portable source/build: `work/selfcontained_delivery_v1/`. Final completion and backup references: `data/manifests/selfcontained_revision_v1.json`. Verify with:

```bash
python3 manuscript/compact_selfcontained_v4/verify.py --local
```

Omit `--local` in the source package. No experiment or training job needs restarting. All new work stays on main with explicit project-only staging; nothing is pushed or submitted. Historical notes below are retained.

---

# Recorded episode storyboard integrated and reviewed — 2026-12-02T12:06:23.414639+00:00

The user chose the actual episode storyboard. The current paper is `manuscript/compact_storyboard_v3/paper.pdf`,12pages, SHA`ea9bb89490a2683dc599aee2c1823e874d1e18121f588452e892ec811df9a4f6`. Figure1 on page2 shows the selected host-failure episode; the proposal-aligned title is unchanged. Four main figures and two tables remain. The original search/design figure is retained unchanged as Supplementary FigureS1 in `manuscript/compact_storyboard_v3/supplement.pdf` (one page, SHAf8536ce7d376653289465c4ff9e19ca290fb32ba984d62f6b8054889e01b1762). No quantitative plot, aggregate table, policy, selection rule or experiment was changed.

The case is first registered host-failure core world `test-n8-81002`, first GPR-ME cohort3100. Exact result/registry/raw-stream hashes were verified. The existing independent service and ledger reader rechecked the full episode. h2 fails at90.0s; h7/s7 acquires observation`of52f0f12eb74d200` at118.7s; a7 transmits at118.8s; message`m646` reachesg1 and completes taskt14 at120.7s. The record has3/16completed tasks,13not completed and5/28weighted points (17.857%). Two earlier tasks completed together at48.7s. Seven agents remain live; charged credits remain8, with7active/1quarantined/8free. No replication or role change occurred. Schematic positions are explicitly labeled, and only the verified delivery arrow is drawn. The caption identifies a post-hoc explanatory case and makes no restored-throughput, adaptive-mechanism or comparative-superiority claim.

Evidence: `data/manifests/episode_storyboard_v1.json`, SHAab717e7af40ac8b8278d3f5e7d9c033145614bd08256eab0add7e5b45f6fa148. Renderer: `analysis/render_episode_storyboard_v1.py`. Final PDF/PNG/SVG exports: `figures/compact_storyboard_v4/figure1_episode_storyboard.*`. The complete figure set's three other quantitative figures and both table-data objects are byte-identical to the prior publication set. Generated result text changes only the search-figure pointer to SupplementaryFig.S1. Earlier illustrative layouts and both new paper build attempts remain retained under `work/storyboard_v1/` and `work/compact_paper/`.

All12final main-page PNGs, the supplementary page and the standalone storyboard were visually inspected. Figure1 is readable at publication size; final pages have no clipping, overlapping text, unresolved reference or overfull box. Float barriers keep each result section with its figures. `manuscript/compact_storyboard_v3/visual_review.json` binds the exact PDF/source/data/figure/render hashes. Portable LaTeX rebuilds reproduce all12+1page images and extracted text; rendering from the hash-verified derived case reproduces the exact storyboard PNG (`data/manifests/storyboard_portable_rebuild_v1.json`). These checks took10.035wall seconds and made0model calls or training transitions. No new simulation was executed.

Verify from the project directory:

```bash
python3 manuscript/compact_storyboard_v3/verify.py --local
```

Omit`--local` in the light source package. Regenerate the illustration from the derived case without raw evidence or a model (use a new output directory):

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python analysis/render_episode_storyboard_v1.py \
  --evidence data/manifests/episode_storyboard_v1.json \
  --evidence-sha256 ab717e7af40ac8b8278d3f5e7d9c033145614bd08256eab0add7e5b45f6fa148 \
  --out work/storyboard_v1/NEW-RENDER
```

The derived-data mode verifies that file's hash, not a fresh raw-data audit. Omitting both evidence flags rechecks the full retained local episode before rendering. The latter requires the preserved raw paths and existing project environment. All previous paper versions, search plots and study evidence remain intact. The final storyboard revision receipt links the new closed-artifact backup and delivered files: `data/manifests/storyboard_revision_v1.json`. No GPU server restart, new training, cloud execution, push or submission occurred.

# Proposal-aligned title revision — 2026-12-02T11:37:19.238586+00:00

The user requested a title closer to the proposal wording, without small-scale wording. The new title is **Generative Evolutionary Agentic Swarms with Embedded Guardrail Enforcers for Civilian Flood Monitoring**. The exact earlier working title appears in `research_plan.md` and `paper_figures_submission_plan.md`. The revision retains the generative/evolutionary/agentic-swarm/embedded-guardrail themes and avoids claiming demonstrated self-replication or decentralized autonomous enforcement. The reduced exploratory design remains explicit in the abstract and methods.

Current revised paper: `manuscript/compact_title_v2/paper.pdf`,12pages, SHA`b99198319aa9e279b83423252f767e70bde4460d21ec80dc1bf37fb2ca87a739`. Source differs from the previous reviewed manuscript only in the title and running header. All page bodies are pixel-identical; all six even pages are completely unchanged. The new title and header were visually inspected, and all five changed running headers match the inspected header pixels. `manuscript/compact_title_v2/visual_review.json` records the checks. Previous sources/PDF/review and all results remain unchanged. No inference, training or experiment was run.

The user also asked for a high-level anecdotal swarm/resilience figure. Three feasible options were offered: actual episode storyboard (recommended), conceptual overview, or matched-controller comparison. No new figure has been inserted while that preference is unresolved. The checked case is first registered host-failure world `test-n8-81002`, first cohort3100: h2 fails at90.0s; h7/s7 samples at118.7s, transmits at118.8s, and completes t14 at gateway g1 at120.7s. This is continued service after a failure, not proof of recovery to earlier throughput or method superiority. Total completion remains5/28weighted points and3/16tasks; no replication/role-change activity should be invented. Source paths, outcomes and option constraints are recorded in `manuscript/compact_title_v2/figure_options.json`. Existing trajectories/events support a figure without further training.

Verify the revised paper with `python3 manuscript/compact_title_v2/verify.py`. The original compact-study verifier still verifies the untouched earlier paper. Both remain source-bound and retained. Final title-revision backup/delivery receipt: `data/manifests/compact_title_revision_v2.json`. Work remains on main; no push or submission.

# Completed reduced study and reviewed paper — 2026-12-02T10:03:25.950985+00:00

The user-authorized smaller exploratory study is complete: all six searches (36 attempts, 27 evaluated candidate panels, 22 distinct genomes and nine retained identity/unchanged outcomes), 32 validation episodes, and all 148 declared evaluation rows (145 executed episodes plus three prospectively unavailable Cumberland rows). Selected policies and matrices were frozen before held-out evaluation. No scope, selector, scorer or data outcome was changed after inspection. The original confirmatory protocol remains unfulfilled and its margins untested.

The final **12-page** paper is `manuscript/compact/compact_study.pdf`, SHA `9ff89e75e136d0d2a31ec09da4824302a457db83b5414c23f2a01f1c6bc4cc35`. All four publication-v3 figures and all twelve final pages have received visual review; the first six pages are byte-identical to the already inspected final-v3 renders, and pages 7–12 were inspected in final-v4. The paper has four multipanel figures, two native tables, six equations, two algorithms, two conditional propositions and twelve references. No overfull box, undefined reference or preview text remains; the sole accepted warning is the unused amsmath vector accent. `manuscript/compact/visual_review.json` binds exact inputs and render hashes. A portable LaTeX rebuild reproduces the identical extracted text and all twelve page images, with zero model calls or training (`data/manifests/compact_portable_rebuild_v1.json`). Intermediate builds/renderers/figures remain retained and ignored; only the selected final figures are committed.

Core means: GPR-ME 0.205357, ordinary QD 0.203125, scalar 0.216518, fixed LLM 0.232143, classical 0.750000 and MAPPO 0.560268. Both QD archives occupied one cell in each cohort; no useful recovery-guided illumination is established. Neither replication nor role-change removal was exercised. Available gauge coverage is 3/4 events without imputation. The manuscript explicitly reports these negative/limited findings, the stronger baselines, fixed execution order/shared-cache timing limits, finite realized-policy/world estimands and the post-closure reference-clock-only audit repair. The original six-bin descriptor axes also collapsed; that failed gate remains unchanged.

The complete compact census is 25,091 actual model calls, 49,535.44446371122 GPU allocation seconds (13.759845684 hours), 8,624,465.658 J of observed GPU-board energy across 394 metered windows, and 1,444,166,383 primary bytes in 6,861 files (1.345 GiB). The inventory excludes weights, environments/caches, earlier research, later paper files and backup copies. GPU-board energy covers observed sample spans only; host electricity and server idle outside collectors are unmeasured. Prior development (5,157 calls/10,500.072482 GPU seconds), original descriptor pilot (7,964 calls/16,599.902931 GPU seconds), and all stopped MAPPO training (1,180,800 transitions/49,778.660561 CPU seconds) remain separately charged. The compact comparison reuses the first two 360,000-transition checkpoints; no further training ran.

All owned model/experiment processes are stopped. Host namespace inspection found API877759, EngineCore878054, search1790493, evaluation1734970 and reporting1792840 absent, and no GPU compute application at the final check. The identity-checked model stop was requested at 2026-12-02T09:29:33.852352+00:00. See `data/manifests/compact_runtime_closed_v1.json`; do not infer liveness from sandbox-only /proc or restart any old queue. About97.69GiB was free before final packaging, with the20GiB reserve maintained.

Verification history remains explicit: the last full CPU regression ran532unique tests; later affected evaluation tests35, descriptor-loader tests12, clock-audit tests7, and reporting guards7 passed separately. No larger synthetic combined full-suite total is claimed. The first closed-matrix CPU analyzer failure, two prior reporting watchdog stops and their logs remain intact. Analyzer v2 independently audited the entire matrix in83.837wall/83.680CPU seconds with0new model calls; no experiment was rerun. Frozen v1 versus final v3 table numerical values agree exactly.

The all-experiment backup `data/manifests/closed_evidence_backup_20261202T093525906942Z.json` verified8,903files/1,682,864,233source bytes/674,554,131archive bytes (SHA4866b1790c4e066a7e379abed97aadf63b926e7c26f77b99323b3c509275f25f). Earlier stopped-training and original-pilot backups remain. The final closed paper/source/intermediate-render backup is linked from `data/manifests/compact_study_complete_v1.json`. Every archive member is read back and source stability checked. These are same-filesystem second copies, not off-device protection; originals were retained.

No remaining scientific job is required for this compact scope. Verify from the project directory:

```bash
PYTHONDONTWRITEBYTECODE=1 .venv/bin/python manuscript/compact/verify_reviewed_build.py --include-local-evidence
```

For a new paper build without inference/training, use the exact command in `manuscript/compact/README.md` and a new output directory, then review new PDF bytes. For a raw re-audit, use `analysis/analyze_compact_study_v2.py` with the complete immutable local evidence; never restart the original runner as a reporting shortcut. Git remains on main; project-only explicit staging, no push or submission. Author identities and any future submission are user actions. A future larger scientific study needs a new prospectively declared design; it is not an unfinished requirement of this authorized reduced study.

# Complete compact matrix independently audited — 2026-12-02T09:34:30.077645+00:00

All32validation episodes and148evaluation rows are closed:145executions and3predeclared unavailable-data rows. The first frozen CPU reader failed on classical/MAPPO reference responses with null physical timestamps. Version2 corrects only that clock distinction, keeps strict generative timestamp/causality checks, and passed7targeted tests; the complete audit then passed in83.837wall/83.680CPU seconds with0new model calls. Original sources/failure logs and all experiments remain unchanged. Result SHA`0b8383c3c903c1be7ec801a6310e4046dae2063c2103568b90556f2d3ef86545`; repair receipt `data/manifests/compact_analysis_clock_repair_v2.json`. The original frozen figure renderer completed four figures and two tables from those audited results.

Core means: GPR-ME0.205357, ordinaryQD0.203125, scalar0.216518, fixedLLM0.232143, classical0.750000, MAPPO0.560268. Both QD archives occupied one cell in each cohort. Neither replication nor role-change removal was exercised. These are negative/limited findings, not evidence of useful recovery-guided illumination or population superiority. The manuscript generator now explicitly reports the stronger baselines, occupancy limitation and unexercised removals;7publication checks passed.

The experiment supervisor exited after the CPU-audit error, and reporting run1 correctly stopped before any reporting stage. Both retained failures remain. All model work is done; the identity-checked launcher sentSIGTERM to the owned Qwen server877759. A new reporting-only capture is required for resource census, publication figures and manuscript. Final review/backup/commits remain pending.

# Selection complete; held-out evaluation active — 2026-12-02T04:53:48.477226+00:00

All32validation rows closed. All10policies (six searched, fixed LLM, classical and two fixed MAPPO checkpoints) were sealed before held-out evaluation. Exact selected-policy parameters, validation/evaluation matrices and freeze records now have byte-identical versioned copies under `data/manifests/compact_selected_inputs_v1/`; the world registry canonical hash also reconciles. These copies include no checkpoints or raw logs. No parameter, scope or selection change was made after selection. At the latest operational observation40of148evaluation rows were closed; complete analysis and final paper review remain pending. Existing evaluation PID1734970 and reporting PID1792840 continue; do not relaunch them.

# All compact searches closed; validation active — 2026-12-02T01:41:33.663677+00:00

All six compact searches completed their36declared attempts:27evaluated candidate panels and9retained other outcomes. The captured evaluation supervisor PID1734970 has frozen32validation rows (matrix SHA`c95e1eb2b91a9706d4e733b42c93c450dd794e908497616666870dbf03a709a5`) and is executing them before policy selection and the148declared evaluation rows. Reporting run1/PID1792840 remains waiting; host-level process checks confirm both identities remain alive. Sandbox `/proc` is not the host process view. No search rerun or additional training is needed. Operational marker/hash receipt: `data/manifests/compact_search_closed_operations_v1.json`. Performance values have not been inspected for this checkpoint. About99.55GiB remains free.

The repository manuscript also clarifies that energy covers observed telemetry sample spans without extrapolating boundary gaps. Final review must use a new build from the repository manuscript, because the immutable reporting capture predates this and the fixed-order/cache disclosure. All frozen experiments, analysis, source captures and prior attempts remain unchanged.

# Compact manuscript timing disclosure — 2026-12-01T20:39:43.204816+00:00

The compact experiments remain active and performance outcomes have not been inspected. The repository compact manuscript now explicitly describes fixed method order, shared prefix caching/scheduling, hardware/host timing and the limits of matched request seeds. This is a reporting clarification, not a policy, selection or analysis change. The existing reporting run1 capture stays immutable; the final paper must be rebuilt from the updated repository source in a new directory. The clearly marked no-results preview `work/compact_paper/preview-v3` builds to11pages with no overfull boxes or undefined references; only the previously known unused math-accent warning remains. It is not the final manuscript and has not received final-page review.

# Compact searches active after inspected prerequisite repair — 2026-12-01T19:03:23.359630+00:00

The first compact search P0-FULL is running (worker1790496). The resumed captured supervisor isPID1790493, tool session85113; wrapper1790492. Its frozen queue SHA remainsedde5958292789b86a4727ea3035ce1fcfde5b1be75c1c6dd0c738a3d0823442. The queue state's `pid` field preserves the original1684285 start and is historical; use `data/manifests/compact_search_resume_v1.json` for the current exact process/start/argv identity. Resume log `work/compact_study_v1/search-queue-resume-1.log`. No original policy experiment was repeated. The original edge artifact independently agrees with the complete pilot audit: all axes collapsed.

Evaluation PID1734970 remains the same waiting process and will run after all six searches close. Reporting-only **run1/PID1792840/session17863** is now waiting on the correct resumed identities; configuration SHA`602c304c03d58d0dacfa5c8c0293644caab436160e982e75ff6244b5e4cb648b`, log `work/compact_study_v1/reporting-pipeline-resume-1.log`. Run0 and its watchdog failure remain untouched. No automatic retry is enabled. Final four figures, two tables, manuscript, PDF page review, complete compact results and final reporting backup are still pending actual experiments.

The whole original pilot and failed prerequisite/reporting attempt are backed up:2,033files/233,285,721source bytes/142,875,053archive bytes, SHA`c32c5ba2f4467318a7b47faf5bd062a7dedddfec82e4f1585ce187c6904cada6`; receipt `data/manifests/closed_evidence_backup_20261201T190015832140Z.json`. Every member verified, sources stable, same filesystem only. About100.43GiB free at19:01UTC;20GiB floor remains. No training restart, cloud use, deletion, push or submission.

# Original descriptor pilot closed and independently audited — 2026-12-01T18:58:24.696279+00:00

All19proposal observations/13distinct genomes and152stages are sealed and independently audited. Actual physical costs:7,964model calls,10,709,463input/768,422output tokens,16,599.902931GPU allocation seconds,1,188.858889reported CPU seconds,2,922,820.661J GPU-board energy. All three original six-bin axes collapsed: rho quantiles all0.5; recovery and switch all0. No edges are invented. The original gate fails. The already-prospective compact fixed grid is unchanged.

The first CPU audit failed because its isolated loader omitted the captured mechanisms module. Explicit trusted import now registers MechanismSpec/MechanismState before decode; unknown types remain rejected. Twelve audit regression tests pass, including the new mechanism roundtrip. All38closed snapshot type inventories were checked. Original experiment sources/data were not modified or rerun. Retained failure and repair receipt: `data/manifests/descriptor_audit_loader_repair_v1.json`; complete audit: `data/manifests/descriptor_pilot_v1/independent_audit.json`.

The search prerequisite failure occurred before any compact mutation or candidate dispatched (`queue_state.items=[]`). Search supervisors1684284/1684285 exited; reporting run0/PID1772255 stopped on its process watchdog, with its failure retained. Evaluation PID1734970 remains waiting. A reviewed sealed resume of the unchanged compact search queue is now authorized; it will reuse the completed audit, derive the original edge artifact unchanged, and run the same six source captures. Never repeat the19-candidate pilot or create a substitute descriptor cohort. The reporting-only runner will need a new capture binding the resumed process identity; preserve run0.

# Reporting runner captured and waiting — 2026-12-01T18:49:39.325680+00:00

Reporting-only session78558/PID1772255 is active from `work/compact_reporting_v1/run0`, source commitc28d22b, configuration SHA`307a895e009c5f62560f9476e5d9fc0b1f8fa47e34215b9f0795cc2792e87b05`. Launch log `work/compact_study_v1/reporting-pipeline-launch.log`; receipt `data/manifests/compact_reporting_launch_v1.json`. It waits on the existing search/evaluation identities, verifies complete analysis, independently audits all compact telemetry/storage, renders publication figures and the compact paper, then verifies a closed-evidence backup. It stops on failure and never claims visual review or manuscript completion. Do not duplicate it. The root agent must inspect the actual final figures and every PDF page, preserve any correction lineage, and make final reviewed-paper/main commits. Existing experiments and training scope are unchanged.

# Compact reporting prepared — 2026-12-01T18:46:16.292920+00:00

The study remains in execution; no compact result is claimed. The complete-only reporting layer now includes a separate energy/storage census, publication typography, native LaTeX tables/equations/algorithms, a reduced-study manuscript, and a runner that renders all PDF pages then backs up closed evidence. It never asserts visual review automatically. Seven reporting guard tests pass; an11-page explicitly incomplete preview builds with no overfull boxes or undefined references; a harmless unused math-accent warning remains. The preview has no invented numerical outcomes or plotted data. Final results will change pagination and require review of every actual page.

The stopped training/source backup is now verified:6,601files/1,127,014,052source bytes/659,426,109archive bytes; SHA`5046f48a3f2dc52700b6936b99440b145f00362c56b140aee38cb26c09141246`, receipt`data/manifests/closed_evidence_backup_20261201T182853894025Z.json`. Same filesystem only, originals retained. About100.58GiB remained at18:42UTC.

Original descriptor pilot had18/19sealed candidates at18:42UTC. Both compact search/evaluation supervisors remain the existing single authoritative launches. No further MAPPO training. The manuscript sources under`manuscript/compact/` are separate from the earlier reviewed15-page development draft. No push or submission.

# Compact evaluation and reporting pipeline captured — 2026-12-01T18:30:55.412000+00:00

The user-authorized reduced study is running, not complete. No new MAPPO training is required. The full original confirmatory experiment remains unfulfilled and is not claimed by this exploratory scope.

- **Evaluation captured and launched:** commit7f12c59, bundle `work/compact_evaluation_v1/run0/bundle.json` SHA`fcefb9e0f1448c91dfefbddcdc1e5af0ef44298f69d28f96faa7852315dc392f`; captured runner PID1734970, parent1734945, start2026-12-01T18:24:13Z. It waits for all six compact searches, then executes all finalist validation, seals selection before test, and executes148declared evaluation rows (145episodes plus3prospectively unavailable Cumberland rows). Log `work/compact_study_v1/evaluation-pipeline-launch.log`. **Do not duplicate or automatically retry.** Launch receipt `data/manifests/compact_evaluation_launch_v1.json`.
- **Analysis frozen before outcomes:** independent service/credit/request/energy reconstruction, complete-matrix checks, six search archive reconstructions, descriptive finite-policy/world comparisons, four figures and two tables. The captured runner invokes both analysis scripts after whole-matrix closure. A further35affected tests passed (including7new evaluation/reporting cases); this supplements the earlier532-test full regression, not a newly claimed full539-test run. Missing gauge data stay missing and no policy executes those rows.
- **Still active:** original descriptor session59066 has17of19sealed candidates at18:29UTC; no whole result. Compact queue session29744/supervisor1684285 waits for it. Qwen API877759/EngineCore878054 uses the RTX UUID only. All three CPU MAPPO workers and their queue stopped cleanly; no restart.
- **Storage:** about102GiB available before the new backup;20GiB reserve. Verified source captures and stopped training are being backed up using `configs/compact_closed_backup_v1.json`, session24386, log `work/compact_study_v1/closed-backup-v1.log`; only mark verified after that job completes and its receipt is checked. Same filesystem, originals retained.
- **Next:** finish the compact manuscript source/build/provenance machinery while experiments run; do not change frozen policy/evaluation choices. After closure, inspect any audit failure without rerunning policy outcomes, verify actual figures and all PDF pages, complete costs/backups and final main commits. The current `manuscript/draft.pdf` remains the earlier incomplete15-page development paper; do not pass it off as compact results. ICAISC official site rechecked during this continuation: December22deadline, around12pagespreferred, double-blind; no submission.

# User-authorized compact-study continuation — 2026-12-01T17:54:08.020424+00:00

The latest user explicitly requests completion at smaller scale, with less disk and training. The committed compact protocol is `configs/compact_study_v1.json` (SHA64027e7e55a66ecfbf86b0b2b3ae91717b82760540fed6f784bc295b03f5b946; scope commit3e2441d). This supersedes the earlier “no rescoping” instruction for this new exploratory study only. Original protocol, margins, evidence and failed gates remain intact. No confirmatory/validation/test performance outcomes have been accessed.

- **Training stopped safely:** queue1080913 and all three owned CPU workers exited0 at completed episode boundaries: seeds3100/3101/3102 reached208/219/229episodes (1,180,800total transitions). The fixed, score-independent compact choice is first two seeds at200episodes/360,000transitions each. Third seed and excess work are retained/charged. Seeds3103/3104 never started. No further training. See `data/manifests/compact_training_stop_v1.json`.
- **Compact design:** two original paired panel draws P0/P1, six attempts each for FULL/ORDINARY_QD/fixed-lambda SCALAR (36total vs960); fixed0.5edges,2x2archive,population4,lambda0.5. Original actual panel assignment is never redrawn. Four validation worlds/up to2finalists; eight core test worlds/all10policy cohorts; fixed small mechanism/scaling/native/USGS matrices. No p-values, population superiority, powered margins or adequate-MAPPO claim. Original19-proposal pilot must close/audit under its original six-bin rule.
- **Verified implementation:** e4b21c4; all532unique CPUtests passed,200.422wall/118.019waited-childCPU seconds,339source/config/test files unchanged; zero model requests. Earlier full attempt's three historical source-binding failures are retained. Those tests now use verified historical captures and preserve current-source rejection. Added separate COMPACT job freeze, fixed-grid Search revision and executed memory/role-removal arms. Original panel draw module and original confirmatory freeze requirements unchanged.
- **Active:** original descriptor pilot session59066 remains authoritative; at this check 15/19sealed, whole batch closed=False. Compact search queue session29744, supervisorPID1684285, `work/compact_search_v1/run0/queue.json` SHAedde5958292789b86a4727ea3035ce1fcfde5b1be75c1c6dd0c738a3d0823442; statuswaiting_for_original_pilot. It waits for complete original pilot, runs closed-only audit/original edge analysis, then six immutable captured searches sequentially. Log `work/compact_study_v1/search-queue-launch.log`. Do not start another GPU client or duplicate queue. Only explicit inspected sealed resume is supported.
- **Native compact requalification:** three-engine scripted six-second lifecycle and independent audit passed under amended runtime; no model calls. `data/manifests/compact_native_capability_v1.json` validates new source bindings while old native capability remains unchanged. This is still not selected-policy fidelity.
- **Disk:** 101.250GiB free;20GiB floor retained; compact reservation8GiBprimary+8GiBbackup,50,000future requests and100,000GPU allocation-second admission budget. These are guards, not guarantees; physical stages drain and may overrun. No evidence deletion.
- **Next:** finish/test/capture compact evaluation worker and automatic validation→selection→heldout matrices; code draft currently `work/compact_evaluation_draft.py`, not an execution artifact. No actual compact search or heldout result yet. Implement independent complete-matrix audit/analysis, four figures/two tables and reduced-study manuscript; final PDF must be rebuilt/reviewed. Keep all work in this project, main, explicit verified commits; no push/cloud/submission.

# Verified implementation checkpoint — 2026-12-01T16:02:15.389451+00:00

The full study remains incomplete and protocol DRAFT. No validation policy or confirmatory outcomes have been accessed.

- **522 unique CPU tests passed** with no errors, failures, skips or duplicates;505captured files (331core plus174references) are unchanged before/after. Receipt `data/manifests/integrated_cpu_regression_v1.json`, commit7b38446. Test wall215.331s, supervisor218.212s, OS waited-child CPU136.771242s. Earlier test-runner import-path and multiprocessing-bootstrap failures are preserved in four separate bundles; only their verified process tree was stopped. Their total CPU is unknown, not zero. No production change or model call was made to resolve those harness failures. The final runner has guarded entrypoints, separate supervision and a tested import-only spawn boundary.
- **Active jobs continue:** descriptor session59066 has7/19sealed candidates at this operational snapshot, no whole-pilot result yet. Full CPU MAPPO session12968: completed episodes 3100: 157, 3101: 160, 3102: 167, each of1112;3103/3104queued. Do not duplicate or automatically retry. Source/runtime/model contracts are unchanged. The independent cost receipt covers only the firstfive sealed candidates; later/active work is not included in its totals.
- **Storage improved:** the user freed about63GiB and authorized local disk use while protecting the OS. Current available space is approximately99.52GiB. The historical95.722GiB listed-core requirement (including20GiB reserve/backups) now fits with a fewGiB headroom; diagnostics, lambda tuning and uncertainty are still excluded. Record `data/manifests/local_disk_capacity_after_user_cleanup_v1.json`. No capacity has been silently taken from OS-reserved blocks and no evidence was deleted by this work.
- **Closed-evidence backup verified:**3,138files/77,015,262sourcebytes/39,787,920archivebytes, SHA`b3d3e10446a71ada5874d105c7df8720baa94f1fa598e4e154e4fb58152ef022`; receipt `data/manifests/closed_evidence_backup_20261201T160019562032Z.json`. Includes reviewed paper/bound sources/renders, actual single panel assignment, closed matched calibration, validation registry, descriptor indices4/7, and retained failed/successful regression captures. Active candidate/cohort/MAPPO/server files are excluded. Same filesystem only.

Exact next actions remain in `NEXT_SESSION.md`: let the complete descriptor batch close, independently audit, derive edges only from all19 observations, retain any collapse, and then admit the next source-bound stage only after its resource/scientific checks. The paired interval calibration still does not qualify five-replicate confirmatory inference. Additional local disk permission does not change scientific margins, permit test tuning, or make the full experiment matrix complete.

---

# Selection, matched panels and native removal audited — 2026-12-01T15:41:28.372853+00:00

Storage update at 2026-12-01T15:58:43.275050+00:00: after the user's cleanup, approximately99.59GiB is available on the existing local drive (about63GiB more). The historical listed-core primary/backup scenario plus20GiB reserve requires95.722GiB and now fits with about3.87GiB headroom. Its additional diagnostic/lambda/uncertainty exclusions remain; this is not full-study admission. Existing jobs continue unchanged. The earlier shortfall figures below describe the earlier disk snapshot.


The study remains **incomplete**, the protocol remains DRAFT, and no validation policy or confirmatory outcomes have been accessed. This checkpoint supersedes older status paragraphs below; historical sources, failures and receipts remain intact.

- **Active jobs:** descriptor session59066, `work/descriptor_pilot_v1/20261201T141000Z`, log `work/descriptor-pilot-v1-launch.log`; full CPU MAPPO session12968, immutable bundle `work/mappo_full_bundles/20261201T120329351154Z`. Do not duplicate or restart either. Current completed MAPPO episode counts are 3100: 146, 3101: 148, 3102: 154, each of1112;3103/3104 remain queued. Qwen server API877759/EngineCore878054 remains owned on the RTX UUID only; recheck identity before signaling. Last server process match passed at15:29UTC.
- **Descriptor operational prefix:** first five candidates sealed,475 artifact hashes and five completion-marker/result joins verified;2,088 calls,4,368.792037 GPU allocation seconds,316.782695 CPU seconds. Receipt `data/manifests/descriptor_five_candidate_operations_v1.json`. Active/remaining work is excluded from these settled totals. No intermediate score, descriptor or edge decision was made; all19 proposals/152stages remain mandatory before the closed-only audit and edge analysis.
- **Native removal is now supported in the explicit v4 adapter:** three native API checks and the three-engine scripted host-lifecycle fixture passed, independently audited in commits2977ad6/a96171a. The latter reconciled180ticks,15scripted requests and credit-ledger chains, with zero model calls. Native-v4 physically removes the failed model while paused before the next outer tick; survivors receive no injected pose correction. Full selected-method fidelity, native snapshots and Gazebo force certification remain open. V2 selected-native routing/immutable absolute-reference capture is implemented (387f46e), with full deployment-policy identity later enforced (68845b3). V1 historical behavior remains preserved.
- **One actual search-panel draw is sealed and audited:** implementatione3da01a; assignment SHA`e691ad46ad99d4366b4ef2be205b4f9a6241cb840c829af302992338d547e8be`, `work/search_panel_assignment_v2/draw0/assignment.json`; independent auditc153a50. All20 choices, full RNG states,55named seeds and35disjoint model-seed ranges reconstruct. Never redraw. Five balanced panels were sampled with replacement from the unchanged48TRAINbank and shared across searched methods; the estimand conditions on the fixed development banks. Repeated worlds remain retained. This is five algorithmic replicates, not20independent training worlds. Entropy provenance establishes one explicit64-byte assignment acquisition, not the entire OS entropy history.
- **Matched-factor synthetic calibration still does not qualify the intervals:** all8prospective scenarios×200datasets completed from commita13ea7f,6.344wall/6.335CPU seconds,0model calls. Independent retained-array/type7/count reconciliation passed with maximum numerical difference3.33e-16; no extra datasets. Six scenarios have observed nominal95% coverage82.5–89%, with Wilson upper endpoints below95%; boundary-null support reached20/200. Pairing does not cure finite-five-policy undercoverage. Original independent-factor results are retained. Empirical power and interval qualification remain false; no replacement method, additional search count or margin change is selected. Exact primary task-weight ranking now preserves cost ties for finalists and headline comparators; this arithmetic fix does not alter statistical intervals.
- **Final selection implementation committed68845b3:** all six methods, every ordinary validation row, full clean policy identity, separate fresh-probe diagnostics, sealed-only resume and durable unknown-attempt accounting are enforced. Template remains blocked. Declarationa3ad017 preceded CPU construction of12blocks×2environmental realizations; registry SHA`4eaa5dc5e24e70840fab77e8e7e758417fc23ef34e4a357854d5cda19b33a13a` and independent60-module audit are retained under `data/manifests/validation_realizations_v1/`. Geometry/tasks/faults are unchanged; only keyed sensor/network randomness differs. No policy was evaluated. Actual finalists/checkpoints, cohort/stream registry, eight fresh probes and complete resource allocation are still missing.
- **Full-study storage is not admitted:** at the recorded36.650GiB free-space snapshot, a same-size sensitivity using five sealed panels plus remaining MAPPO projects39.482GiB additional primary evidence for the listed core. With the unchanged20GiB reserve this is a22.832GiB shortfall before future backups; the stated backup scenario increases the shortfall to59.072GiB. Diagnostics, validation snapshots/admin, nongenerative deployment logs and other growth are excluded. These are scenarios, not hard bounds. See `docs/core_storage_scenario_five_panels_v1.md`; the user authorized local disk use as needed without disrupting the OS. Host inspection found only one512GB physical drive and39.3GB/36.6GiB available, with no additional local data drive. The capacity deficit persists; no unrelated files or evidence may be deleted, and no reserve reduction is enacted. The earlier684h/28.5day serial core-horizon scenario also remains, not a completion promise or deadline extension.
- **Paper:** commit33c45a8 rebuilt/reviewed15pages, fourfigures/twotables,241boundhashes/47figureartifacts. PDF SHA`84e3d215595acc8aa5e50e4a1ed04ecb004c96b5f581603438a41b17656fa088`. It includes closed independent-factor calibration, accounting and native API development evidence; later paired calibration/selection are not silently represented as measured method results. Every hypothesis remains unevaluated. Fifteen pages still exceed preferred approximately twelve; no submission.
- **Verified additional backup:**414files/29,921,731sourcebytes/16,119,928archivebytes, SHA`95a6b96049d3793f38e24bbe2cb073169af2f116c030dab8b342507bde8752f7`, receipt `data/manifests/closed_evidence_backup_20261201T151105851827Z.json`. Covers closed native-v4 evidence and newly sealed descriptor candidates2/3; active candidate/cohort/MAPPO/server outputs were excluded. Same filesystem only; originals retained.

Static scalar tuning review (`docs/scalar_lambda_tuning_feasibility_review_v1.md`) found that lambda affects truncation only after36distinct eligible genomes. A proposed six-search sizing design—not adopted—would add up to369,024calls and128h of full horizons before the original five scalar searches. Grid/split/ranking and fair total development ceilings remain unresolved; no lambda was chosen.

Fixed-LLM tuning remains allocated and **unlaunched**. Its corrected durable-WAL runtime must be newly captured after the descriptor closes and is audited, with a fresh32GiB whole-batch gate and all pending backup obligations. The113,648 unallocated request contingency is not the entire remaining study budget: original507,936 planned requests already include selection and confirmatory rows. Reconcile expected and maximum allocations without double-counting before larger launches.

---

# Statistical review and first-candidate integrity — 2026-12-01

The fixed descriptor batch and full MAPPO training continue; do not duplicate either. This is an operational/implementation milestone, not study completion.

- First descriptor candidate is fully sealed: eight stages,409 new physical calls,874.155554 allocated GPU seconds,62.702658 CPU seconds and11,999,366 primary bytes. Root verified all95 sealed artifact hashes without using task scores or descriptors for decisions. Receipt `data/manifests/descriptor_first_candidate_operations_v1.json`. A same-size19-candidate storage scenario is227,987,954 bytes, not a bound; the original conservative admission guards remain unchanged. All19 proposals are still required before edge analysis.
- Closed-only whole-pilot auditor committed `3cd8e56`;11 focused tests independently passed. It refuses before the whole19-proposal result is sealed, then reconstructs all152 stages, task evidence, dynamic occupancy/live time, exact request bodies, private contexts, inherited ownership, costs/energy and type7 edges. See `docs/descriptor_pilot_audit.md`. Its implementation receipt is not experimental evidence.
- Synthetic statistical calibration committed `200d9f2`: eight predeclared bounded variance scenarios×200 datasets,60 paired blocks,2 nested realizations and5 policies per method (CLASSICAL singleton),10,000 bootstrap draws. Actual CPU8.177s/wall8.190s, zero model calls. All1,600 dataset results retained; margin translations reuse datasets and are not extra replicates. Some finite-five-policy scenarios have only88–89% observed coverage for nominal95% intervals; Monte Carlo uncertainty is explicitly reported. This does **not** estimate empirical study power and does not qualify the analysis for freeze.
- The same check found four exact-margin binary-rounding misclassifications. A separate prospective arithmetic-only fix uses8×ulp(1.0)=1.7763568394e-15 for endpoint/margin equality; scientific margins and interval values are unchanged. All12 boundary cases and28 focused statistics/calibration/aggregate tests pass. Original failed outputs/source/spec remain intact; an isolated retained-source replay helper verifies imports and hashes. No interval-method replacement or sample-size increase has been selected.
- Additional pre-search gate: matched training panels across searched methods are not yet reconciled with independent policy-seed resampling. Existing panels also overlap across indices, and panel-sampling provenance is not established by numerical seed labels. `docs/search_pairing_design_review_v1.md` specifies the missing conditioning/estimand/random-stream/resampling contract. Resolve prospectively before actual search; do not retrofit independent panel draws or use descriptor duplicates as policy replicates.
- Backup of first sealed candidate/job/source plus closed synthetic/calculation evidence verified all179 files:13,135,317 source bytes,7,700,495 archive bytes, SHA`ec914439739de6b8febf2ee3bf3d32e13b7347121707b6750dcc7c279f4b49cd`. Receipt `data/manifests/closed_evidence_backup_20261201T143635078570Z.json`. Remaining descriptor work, active MAPPO, live server logs and mutable cohort ledgers excluded; same filesystem only, originals retained.

Current additional implementation work: selected-method native runner (full frozen protocol required; physical Gazebo host removal remains unsupported), durable dispatch/unknown-cost hardening for unlaunched fixed tuning, and complete-matrix finalist/comparator selection. The12 VALIDATION blocks lack explicit nested environmental-realization definitions, so generation-seed changes cannot substitute for those missing worlds. No validation outcomes have been accessed.

---

# Descriptor pilot launched — 2026-12-01T14:15:17.350419+00:00

This checkpoint supersedes older active-job statements. The study remains **incomplete** and the protocol remains DRAFT; no confirmatory policy outcomes have been accessed.

- **Descriptor pilot is running**, session **59066**, `work/descriptor_pilot_v1/20261201T141000Z`; log `work/descriptor-pilot-v1-launch.log`. Do not duplicate it or start another GPU stage. Prospectively committed in `107c66a`, independent review passed, six preparation/launch tests passed. Root independently rechecked all 52 copied module/launcher hashes; the 51 runtime modules match the immutable 398-test capture. The original declaration SHA is `e482b8c05174b105a4dbb0f99dd9f9d47267ec955a7a8dcf6f05c5fd0fb76e38`; the captured, reserialized configuration SHA is `f5c9f486ce0e3d2d17735dc1c3c9689713597da4060757e8f64bc354dfa91023`, with exact semantic equality verified.
- All **19 eligible proposals / 13 distinct genomes** must complete the fixed 152 stages. Duplicate children retain the same per-world generation seeds and are repeated physical executions, not independent seed replicates. Worlds2500–2503 are disjoint; four ordinary180s episodes plus four30s forks per proposal. New calls use measured wall-clock; inherited pre-fork completions reuse parent physical offsets under the declared causal counterfactual assumption. No calibrated shortcut, outcome-based stopping, retry, jitter or invented edges. Only after the complete batch may the separately generated CPU declaration derive six-bin marginal edges; collapse blocks Search. See `docs/descriptor_pilot_v1.md` for exact commands.
- Live installation `fc09669d1a02cda2dcf2500a8743e523d7985efc8b76e76839c25548a1bfde84` was reverified. Fresh launch disk check at14:12:29UTC observed39,800,217,600 free bytes against35,818,481,490 required. Per-candidate admission threshold26,376,529,218 bytes includes the original20GiB floor and projected draining/concurrent training growth. GPU admission budget36,575s (10.16h), reference projection18,286.49s (5.08h), maximum14,592 new requests. These are prospective resource allowances, not hard runtime/size bounds.
- Full five-seed **MAPPO remains running**, session12968, same three CPU workers and immutable bundle. Completed episodes now 3100: 90, 3101: 90, 3102: 93, each of1112; seeds3103/3104 queued. Do not alter learning/stopping rules from intermediate scores. Host process identities were independently confirmed; sandbox `/proc` invisibility was not a job failure. Current free disk 37.05GiB.
- **Fixed-LLM tuning is allocated but unlaunched.** Commits622847a and069e00d add measured resource audit and a separate allocated config without changing any scientific candidate/row/runtime field. `configs/fixed_llm_tuning_allocated_v1.json`:144 episodes,13,824 calls,51,840GPU-second admission cap,24.03125GiB per-episode guard. Before any capture/launch, descriptor must close and be audited; settle actual storage/costs and verify a fresh32GiB whole-batch gate plus pending backup obligations. No automatic launch or partial-grid winner.
- Explicit request ledger `configs/development_request_reserve_v1.json` (commitbbe931e) reserves28,416 calls from the existing142,064 reserve:14,592 descriptor and13,824 fixed tuning, leaving113,648 unallocated. The5,157 earlier closed calls remain charged once to the original12,000 allowance. Reservations are not measured calls; the closed GPU inventory still ends at mutationv5 until new stages close.
- New conditional capacity analysis `analysis/forecast_measured_wall_lane.py` directly reconstructs original protocol factors: full core search/probes/validation/confirmatory horizons total **684h /28.5continuous days**, assuming all planned candidates eligible and all horizons complete on the serial measured-wall lane. This excludes several diagnostics and overhead; it is neither a lower bound nor a completion forecast. The older602–794GPU-hour request-service scenarios are retained. No scope/sample/margin change is authorized by this analysis; original scope remains.
- Manuscript commit9177c80 is reviewed:15pages, fourfigures/twotables,92 bound hashes and all final page renders verified. Its latest evidence ends at timing/v5; it does not contain descriptor outcomes. Additional verified paper backup:195files,9,109,372 source bytes,6,348,817 archive bytes; archive SHA`05906720f1cad584bf421c182d742974d8b31036aa950cd16455a349207a1daf`, receipt `data/manifests/closed_evidence_backup_20261201T140209003725Z.json`. Same filesystem only, originals retained.

Current work: closed-only descriptor auditor, bounded synthetic calibration of the registered statistical estimator (not empirical power), and prospective selected-method native-fidelity runner. No new held-out worlds or model experiments are authorized by those CPU implementation tasks. Continue the active jobs; inspect only operational health until the descriptor batch closes. Never restart an unknown/partial candidate automatically.

---

# Closed timing and mutation milestone — 2026-12-01T13:49:28.657529+00:00

This checkpoint supersedes older active timing/mutation statements below. The study is **not complete**; protocol DRAFT, no confirmatory outcomes accessed, all H1/H2/H3/G1/G2 unevaluated.

- Fixed-policy timing panel **closed, equivalence not demonstrated**. All 24 paired cases completed from immutable source. Completion calibrated-minus-wall mean −0.005952; approximate 90% interval [−0.053571, +0.047619] exceeds the declared ±0.02 bounds. Request-relative bias and late-fraction gates pass. This is inconclusive equivalence, not evidence of a nonzero timing effect. No automatic retest, extra cases or threshold change. Subsequent policy experiments use **measured wall-clock**, with global calibration false. Audit: `data/manifests/timing_validation_v1_independent_audit.json`; 2147 calls, 3970.190987 GPU allocation seconds, 723114.060 J.
- Target-emitter mutation v5 **closed and independently audited; both unchanged diversity gates pass**. Typed 10/12 eligible, four executable variants; text 9/12 eligible and nine distinct variants. Exactly 24 calls, 25298 input/1035 output tokens, 34.814812 GPU seconds, 6604.605 J. The seeded emitter controls target coverage; each changed typed target produced only one replacement value, and both trigger proposals were identities. All earlier v2/v3/v4 failures and five v5 identities remain charged. No runtime usefulness is inferred. Nineteen eligible original proposals represent 13 distinct genomes and must all enter the descriptor pilot in order, including duplicates. Audit receipt SHA `41a5ad6ea3fbef53b26626cb2131fa748fae2789656cb649ae4e00d77010fe06`; original/intermediate audit receipts retained under `work/` after independent review strengthened provenance checks.
- V5 immutable source: `work/mutation_target_v5/20261201T134017328440Z/source`, 51 modules, digest `63a0040c3761c93856b67c930cb7a2376de83673c02be90e96ad64f0694ca766`, captured at `6a39596`. Full CPU regression **398 tests passed**; the subsequently strengthened auditor has **four separately passing tests**. Receipts under `data/manifests/v5_immutable_cpu_regression_20261201T134017328440Z.json` and `v5_mutation_audit_cpu_followup_20261201T134017328440Z.json` explicitly retain test drift rather than claiming a new combined full-suite count.
- Verified source milestones: `3f02cb1` strict complete-matrix statistics/provenance/retry analysis; `5c86cb6` explicit lossless gzip streams with startup/fork prefixes; `9a0a24e` plus `8b33d1e` prospective mechanisms and honest deterministic diagnostics; `6a39596` ordinary-only fixed-LLM tuning runner. No intervention or confirmatory experiment has run.
- Fixed-LLM tuning is fully prepared but unlaunched: current plan plus two alternatives crossed with 8/8/4 versus 24/24/8 retrieval, 12 DEVELOPMENT_TUNING worlds and two paired generation seeds; 144 episodes, maximum 13824 calls, at least 7.2 episode hours before setup/drains. It requires explicit allocation from the existing request reserve. VALIDATION worlds remain untouched. See `docs/fixed_llm_tuning_v1.md`.
- All closed GPU stages through v5 total **5157 model calls, 10500.072481959 allocated GPU seconds, 1879916.973 J board energy**. Exact nonoverlapping collector-window inventory: `data/manifests/closed_development_costs_through_v5.json`. Host electricity and unobserved server setup/idle are excluded, not zero. All failures remain included.
- Timing/v5 backup verified all 1668 files: 344855818 source bytes, 41569280 archive bytes; archive SHA `e3fe0d16e40b0ec8aa407b3bf9b6b2be227ba9082809510aecef17b9ac5bf4b1`. Receipt `data/manifests/closed_evidence_backup_20261201T134756727278Z.json`. Same filesystem only; originals retained.
- Full MAPPO is still running, session12968, same immutable bundle and three CPU workers. Completed episodes at this checkpoint: 3100: 72, 3101: 72, 3102: 74, of 1112 per seed; seeds3103/3104 queued. No adequacy claim. Available disk 37.2 GiB; 20 GiB reserve unchanged. GPU server is active/owned on the verified RTX UUID; timing session27213 and mutation session63840 have exited successfully.
- Manuscript is being updated from the previously reviewed 15-page development draft to include both closed stages. Its old PDF/review inputs are preserved under `work/paper/historical-build-before-timing-v5`. Require the new all-page review before using the new PDF. It is not a submission package.

Next: commit a concrete disjoint measured-wall PILOT declaration bound to the final v5 audit and all 19 eligible indices; inspect readiness/source/cost/storage; execute it without optional stopping; derive six-bin edges only if all required axes are noncollapsed. Then complete search, all baselines/selection, remaining scientific gates and exact protocol freeze before confirmatory access. Original requested scope remains unchanged; no cloud, Quadro compute, branch/worktree, push or submission.

---

# Active checkpoint — 2026-12-01T13:12:42.791349+00:00

Additional closed-evidence backup at 13:16 UTC verified all 923 members: 217,576,458 source bytes, 40,614,299 archive bytes; archive SHA256 `ee98dd86d9a7534d6b2ae66c1cf3e0a142eadbb3f4ae92da38fef2b78a83fab1`. Receipt `data/manifests/closed_evidence_backup_20261201T131617080863Z.json` covers native calibration/validation, mutation v4 and reviewed page renders. Same filesystem only. The corrected eight-episode MAPPO pilot manifest was independently checksum-joined to its result, learning curve and final checkpoint; it remains implementation evidence, not baseline adequacy.

This entry supersedes older running-job and paper statements below. The study is **incomplete**, protocol DRAFT, and all confirmatory hypotheses remain unevaluated. No held-out policy outcomes have been accessed.

- Full five-seed MAPPO remains active, session **12968**, immutable bundle `work/mappo_full_bundles/20261201T120329351154Z`; three CPU-only workers, seeds 3103/3104 queued. Completed episode counts at this checkpoint: 3100: 48, 3101: 46, 3102: 47, of 1112 per seed. First three full-training checkpoints were independently restored and their first 60 episode records backed up with member-by-member verification. Receipts: `mappo_first_full_checkpoints_audit.json` and `closed_evidence_backup_20261201T124845513324Z.json` under `data/manifests/`. No adequate-baseline claim yet.
- The fixed-policy paired timing panel is active, session **27213**, `work/timing_validation_v1/20261201T122920012562Z`, with **15/24** cases closed. Do not inspect intermediate outcomes or launch another GPU client. Frozen runner invokes its declared analysis only after all 24 cases; even a pass cannot establish global timing calibration or search-wide equivalence.
- Three mutation pilots are closed and fail typed diversity. The newest sampling-only v4 has 4/12 eligible typed outputs, one executable signature; text has 11/12 eligible and 10 unique. All 24 calls cost 34.546897 GPU allocation seconds and 6361.015 J. No identity repair or repeated-outcome stopping occurred. V5 is prospective: seeded target assignment plus an ordinary-only prompt digest; full provenance remains metadata-only to prevent probe-only changes from altering mutation prompt tokens. Wait for reviewed source/preflight commit and timing completion before exactly 24 v5 calls.
- All four direct/process cases now pass independent causal reexecution using observed owner collection times. Original failed N8 replay is retained. Counterfactual branches still use causal physical/assigned availability. Audit: `data/manifests/process_fidelity_v4_audit.json`; 277 calls, 722.609435 GPU seconds, 99449.287 J. One case per mode/body count does not demonstrate real-time equivalence.
- Native v3 development validation is closed: all nine declared goal/turn/obstacle cases passed. Two full healthy worlds gave valid tasks reference 11/12, VMAS 12/14, Gazebo 12/9, each of 16. These are untuned conventional development cases, zero model calls. VMAS motor translation force is bounded separately from native contacts; Gazebo force compliance remains unmeasured. Full selected-method fidelity remains open.
- Closed GPU inventory **before the active timing panel** is 2986 physical model calls, **6495.066682511 allocated GPU seconds**, **1150198.308 J** measured board energy. Regenerate with `python3 analysis/closed_development_costs.py`. All historical failures are included; reused latency-fit responses are not double counted. CPU work, active/later GPU stages, unobserved setup/idle, and host electricity are explicitly outside this inventory.
- Two new verified same-filesystem backups exist: closed evidence `closed_evidence_backup_20261201T122552468460Z.json` and first full MAPPO checkpoints `closed_evidence_backup_20261201T124845513324Z.json`. They supplement the preserved earlier archive; no evidence was deleted. Available disk about 37.5 GiB; 20 GiB reserve remains. User storage/scope questions have no answer, so original study scope is unchanged.
- Manuscript rebuilt and all **15 pages** visually reviewed at 110 dpi, with four multi-panel figures, two tables, five equations, two algorithms and two conditional propositions. `python3 manuscript/verify_reviewed_build.py` verifies **83 source/evidence/PDF hashes** plus all page images. New Figure 4/Table 2 show closed development evidence. Theory checks were actually rerun after source drift and reproduced all prior bounded outcomes. Mechanism amendments are prospective/unexecuted. Fifteen pages exceeds preferred approximately twelve; this is not a submission package.
- Owned Qwen server remains active on the RTX UUID only. Recheck `.venv/bin/python scripts/local_server.py status` before signaling; last known API 877759 / EngineCore 878054. No cloud, Quadro compute, branch/worktree, push or submission.

Next: close fixed timing analysis and independently audit; launch only committed v5 after exclusive source capture; if its unchanged diversity gate passes, evaluate every eligible proposal in order under a declared descriptor pilot (duplicates retained), reject collapsed bin edges, then complete real search and baseline selection. Finish tested intervention machinery before experiments. Original full-matrix current-policy forecast remains 602–794 GPU hours, with substantial development and storage requirements beyond this checkpoint.

---

# Live continuation checkpoint — 2026-12-01T12:23:20.708813+00:00

The full study remains active development; protocol DRAFT, no confirmatory outcomes accessed. This dated checkpoint supersedes earlier running-job statements below. All failed attempts remain retained.

- Full MAPPO training **IS RUNNING**, session12968, three one-thread CPU workers; seeds3100–3102 active,3103/3104 queued. Immutable bundle `work/mappo_full_bundles/20261201T120329351154Z`, source48bb1686b38fa20871401670194e920511aa28024312e0ff595d7cc39f844c9e, bundleSHA d173e63b3623aa6b80c6ae9c0666eaf41a7c46d746fd78820fdd49f1652a9901. Five×1112episodes=10,008,000 joint transitions required. Queue and seed logs are under `queue/`. Current progress/PIDs are recorded in `work/active_continuation_checkpoint.json`; no retry or learning-score stopping. Checkpoints every10updates/final/controlledstop;20GiB reserve. Measured pilot forecast45–52h with3workers is provisional; primary9.034GiB/fullbackup18.067GiB. Adequacy requires completed runs, curves and final selection validation.
- Common48 conventional tuning finished all288 CPU episodes. Selected distance_priority, priority_power1, assignment_spread10; mean weighted completion0.8474702381.3007.771 CPU seconds,2381.269wall seconds; setup CPU103.138s/wall102.241s retained separately. Independent raw sensor/evidence/denominator audit passed. Final selection worlds2200..2211 remain untouched.
- V4 qualification is closed/audited (a7968de): seed1004/16tasks,6/28weighted,92calls;seed20011/16tasks,3/28weighted,88calls. Both1800ticks,zero structural/late/infrastructure errors. Minimum service feasibility only; no superiority claim.
- Controlled503 case is closed/audited (79b1b0a):96attempts=32physicalmodelrequests+64injected503;0tasks,1800ticks,zero structural violations. All admission budgets exhausted beforeoutageend; no post-outage request and no recovery demonstration.180.822711GPU seconds,11854.876J. Raw infrastructure failures remain.
- All four process/direct live cases completed (277physicalcalls): N4direct48calls,4tasks,C=.285714;N4process47calls,2tasks,C=.142857;N8direct92calls,4tasks,C=.142857;N8process90calls,5tasks,C=.25. Independent aggregate audit is underway. N4recorded replay passed. OriginalN8physical-availability replay failed atcontext r35 because owner actually polledr29one ticklater. A separately declared observed-time bank preserves alloriginal92responses/physicaltimes and reproduces direct/process terminal behavior. Observational identity and causal counterfactual availability are now explicitly distinct; do not relabel the old physical-time probe integration as exact live replay.
- Closed latency supplement issued160realrequests,333389input/12354output,234.883801**telemetry allocation**seconds,46021.110J. Its inner request-stage summary234.904393s has a different wall boundary and must not replace telemetry cost. Kernel804e548314acc25ca917f917bbf0778ad162cf36507b2379d8597a9b2456ec8a uses all340responses includingtwoqualificationruns; bucketcounts57/203/40/40. Independent exact-body/token/WAL/context/energy audit passes. Eighty highprompt contexts are synthetic service padding;129distinct supplementalcontexts. Fit is **unvalidated**. The12newdevelopmentworld timing panel is prospectively specified in `configs/timing_validation_v1.json`, notyetlaunched atthischeckpoint; it cannot validate search-wide effect margins evenif its fixed-policy screen passes.
- Mutationv2 closed failure: typed5/12eligible,1execution signature;text7/12eligible,5unique;24calls,161.158532GPU seconds,33269.587J. Delta v3 also closed: typed4/12eligible,1unique (FAIL);text9/12eligible,7unique(PASS);24calls,24926input/980output,33.232382GPU seconds,6248.037J. Typed outputs allselectedtriggers andcopiedparentoraddedonlynew_assertion. No identities repaired or silentlyreplaced. Next separatelydeclared exploration revision will change only offline mutationsampling temperature/top_p/top_k, notruntime or values.
- Native numerical/actuator calibration has progressed under unchanged primitive tolerances, but full high-level native transfer and bounded-motor fidelity remain pending. See separate finitecalibration manifests. Keep old failures and all traces; no pose injection.
- Knownphysicalmodelcall census before nextmutation/timingstage:2962. This includes allpriorfailures and counts real503forwards once; CPUbaselines/replays contribute0. Exact GPUwindows/energy remain source-manifest scoped; setup/idleunsampled work isnotzero. No cloud, Quadro, branch/worktree, push orsubmission.
- Owned local server is active, last verified API877759/EngineCore878054. Recheck `scripts/local_server.py status` before signaling. RTX UUIDGPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf only, Qwen3-8B BF16 revisionb968826d9c46dd6066d109eabc6255188de91218,2workers,4096context,.70memory. Older shutdown manifests are historical.

Remaining: close typeddiversity and descriptor/bin/lambda gates; implement andexecute actualsearch; complete MAPPO/comparatorselection; validate timing/native fidelity; freeze exact confirmatory/analysis matrices beforeoutcomes; execute requiredhypotheses/interventions/scaling/theory/transfer; update fourfigures/twotables/manuscript andvisuallyreviewrebuiltPDF. Original fullmatrix currentpolicy scenarios remain602–794GPUh (notlowerbounds orqualifiedall-rowforecast), excludingremainingdevelopment. No automaticrescoping. Newverifiedbackup is stillrequired; previous07:48archive predatescurrentevidence. About39GiBfree andGitobjects≈9MiB atlastcheck.

---

 Active continuation: complete the study (2026-12-01)

The user explicitly resumed the project with **“complete the study.”** Work is ongoing; this is a live checkpoint, not a claim of completion. No confirmatory performance bank has been inspected and no protocol has been marked frozen. Preserve the detailed earlier handoff below as dated historical evidence.

## New verified milestones

- `1e89d8c`, `143e773`: six conventional configurations, all72 development episodes executed from immutable source; independent raw sensor/task audit passed. Selected distance/priority policy with visible-neighbor allocation spread10 has mean weighted completion0.848214 on12 development worlds. Total456.881 CPU seconds/309.362 wall seconds, zero model requests. Selection validation with final shared projection remains required.
- `3782cac`, `57ee5a1`: genuine parameter-sharing MAPPO/private actors/central training critic and measured trainer implemented. First14,400-joint-transition pilot (8episodes,9,172actor decisions,4updates) retained with checkpoints,459.368CPU seconds/544.676wall seconds. Independent review found interval reward timing and post-death team-credit errors; both corrected with timestamped rewards and tests. This first pilot is affected engineering evidence, not baseline adequacy. A corrected pilot is running. One intermediate source-capture attempt failed before training; its source and traceback remain, CPU startup time unmeasured. New fail-closed source capture prevents this race.
- `e86e29a`: full versioned Engine snapshot/restore, immutable inference dispatch/completion journal, independent branch ledgers, pending-request availability, probe-only task scoring, shared exact token projection, private-reference/expiry admission, optional untrusted cited reflection, and four-world/four-fork evaluator. Full suite212 tests passed before subsequent reviewed additions. Exact four-world/four-fork CPU fixture and checksum-verified reuse passed. Live one-candidate integration is predeclared but not yet executed at this checkpoint.
- `110a6e4`: official USGS raw acquisition and causal previous-only replay adapter. Two development events and12 usable reserved independent event/HUC8 blocks; unavailable original Nashville2010 retained and coverage-only Midland2020 amendment documented. Confirmatory loader requires exact frozen data hash. Dataset lock SHA256 `89616acd7780becd50fa6030efbc1eec578244a0777ceba39d44a87d35a5caa5`. No heldout policy outcomes loaded.
- Native VMAS1.5.2 and Gazebo8.15/DART acquired locally without system installation, cloud, or GPU computation. Native primitive validation retained failures (VMAS pair penetration; Gazebo turn/curve errors). All9 prospective VMAS contact-calibration settings failed the unchanged joint tolerance; no passing parameter was invented. Two actual USGS development conventional episodes completed15/16 and12/16.
- Full native development episodes on seeds4200/4201 initially gave reference15/16,12/16; VMAS15/16,12/16; Gazebo0/16,0/16. A shared exact-zero-speed turn condition prevented Gazebo rotation at tiny native residual velocities. Prospectively shared stopped-speed tolerance0.001m/s fixes that portability defect without modifying native poses/velocities. Same six episodes rerun: reference15/16,12/16; VMAS15/16,12/16; Gazebo8/16,9/16. Native discrepancy remains, not a passed fidelity gate. Raw audits and manifests are being finalized.

## Closed private-plan v3 qualification

The fixed two-episode batch is complete from `work/private_plan_v3/frozen_source` (source copied aftere86e29a). Both remain zero-service failures. Seed100:83actual requests,99,425input/11,330output tokens,199.951871allocatedGPU seconds,37,884.245J board energy. Seed2001:81requests,96,620input/11,285output,197.714406GPU seconds,38,228.148J. Both1800physics steps, zero late-arriving plans, zero structural violations, all issued requests drained. Max prompts1697/1667tokens; no context pressure. Generated semantic errors remain. Optional prior private reflections appeared in later contexts; no reflected text became trusted evidence.

The independent audit found10 numeric expiry escapes across all raw outputs, rejected at admission where collected before the horizon. The initial offline rejection was a property-order mismatch caused by replaying a sorted record mapping. Corrected replay of exact request_body bytes ACCEPTS the same illegal values. Exhaustive0..300 CPU checks localize holes to the installed grammar/tokenizer acceptance for both numeric and numeric-string enums; switching quotes alone does not fix it. This correction is retained in the audit. The closed batch is not to be tuned or rerun.

`c2a4ab8` predeclared and executed exactly10 schema-isolation requests: two fixed offending bodies under five serial/concurrent/name/API variants. All10 reproduced invalid expiry;12,670input/1,282output tokens,35.983allocatedGPU seconds,6,523.787J. No engine actions executed. Installed serving internals are under CPU-only investigation; no workaround has been demonstrated. Large performance searches remain gated by actual service feasibility. A separately labeled one-candidate integration remains allowed by the predeclaration.

## Active jobs and source ownership at this checkpoint

- Local server ready, API PID877759, selected RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf`, BF16/context4096/concurrency2/memory.70. Quadro untouched. Log `work/local_gpu_setup/server-20261201T100823800879Z.log`; launch log `resume-study-launch.log`. Do not interpret historical local_shutdown.json as current state. Stop only this verified owned server when finished.
- Corrected MAPPO pilot session8872, log `work/mappo-v2-pilot-attempt1-launch.log`, immutable run `work/mappo/20261201T102543933823Z-seed3100-71b9b22ff590`. First episode completed1800ticks/1301decisions/0.714286completion; eight-episode pilot still in progress. CPU-only,1thread. Do not restart/overwrite it.
- Earlier failed corrected-pilot source bundle `work/mappo/20261201T102141368322Z-seed3100-2bfd5131666b`; launchlog `work/mappo-v2-pilot-launch.log`; tracked `mappo_v2_startup_failure.json`. No training transition/model call; unknown unsampled startup CPU time is not zero.
- Full current regression session30774, log `work/integration-ready-suite.log`. Check completion before live panel.
- Schema isolation session52945 finished; raw `work/private_plan_v3/schema-isolation-attempt0`. GPU now free for next explicitly declared stage.
- Agent dynamics owns common drive extraction/tolerance and process backend; paper_verification owns native adapters/data and fidelity audits; genome_runtime owns serving/gateway/mutation WAL and qualification/schema audits. Root owns evaluator/trainer/source capture/compressed evidence. All writes remain in project; explicit commits on main, no push/worktree/submission.

## Immediate remaining work

1. Reconcile current tests; commit reviewed source/data milestones explicitly. Patch evaluator setup/telemetry cleanup (implemented, tests running), bind production ModelMutation to mandatory fresh journal_dir and close it, then execute declared one mutation→four ordinary180s worlds→four30s forks. Never invent pilot archive edges from one candidate.
2. Diagnose live structured-output masking without weakening independent admission; prospectively fix service behavior. Do not treat optional reflection, valid JSON or admitted movement as task completion. Execute controlled503 burst using new owned loopback gateway only after declaration; distinguish proxy attempts, actual model forwards, and unknown-cost attempts.
3. Finish native/process adapters and paired evidence. Gazebo snapshot/host-failure support remains explicitly unsupported; never silently substitute reference state. Validate beyond primitive tests and keep observed discrepancies.
4. Corrected MAPPO pilot and full five2M-transition runs, tuned fixed-LLM and selected classical validation, disjoint descriptor/bin/lambda pilots, actual evolutionary search and finalist validation remain uncompleted. No baseline adequacy claim yet.
5. Complete row-specific compute/storage forecasts and calibrated timing; freeze exact source/environment/data/banks/comparators/analysis/matrix only after all measured gates. Required confirmatory/mechanism/scale/theory/fidelity matrices and registered margins remain unevaluated. Existing14-page manuscript is historical development draft; new evidence must be incorporated and all pages re-reviewed.

All raw failures are retained. Lossless independently framed gzip evidence and fail-closed source capture have been implemented/tested for future long runs; neither has deleted or reinterpreted old evidence. Monitor free disk and Git size. Current outputs are not a finished study.

---

# Research execution progress

## Current state — December 1, 2026

**Implementation and local-pilot milestone completed; research incomplete and protocol still DRAFT.** Work remains on `main`; no branch/worktree, push, cloud inference, or submission occurred. All project work is inside `guardrail_evolutionary_flood_swarm/`.

The pinned local Qwen3-8B BF16 server executed **1,697 actual requests**: 687 across seven generative episodes, plus a 10-request smoke and the required 1,000-request mixed workload. All seven generative episodes completed 1,800 physics steps but **zero of 16 tasks**. Generated primitives did execute; this is a failed development policy, not a scripted-controller substitution or a failed registered hypothesis. The conventional feasibility check completed 14/16, 14/16 and 15/16 tasks on the same three development worlds with the same pilot genome. It is untuned and does not establish a fair comparative effect.

The full current project-environment suite passes **170 tests**. Seven focused analysis tests, final raw-evidence/provenance audits, historical re-audit, installed-decoder acceptance checks and server-counter reconciliation also pass. No confirmatory bank was accessed; H1/H2/H3/G1/G2 remain unevaluated.

**No model server or experiment is running.** API PID 566875 was identity-checked and stopped; verification at 2026-12-01 07:38:22 UTC found no compute processes and RTX memory back at 11 MiB. The Quadro desktop allocation was preserved. See `data/manifests/local_shutdown.json`. The final manuscript is **14 pages**, with four multi-panel development figures, two native tables, five equations, two algorithms and two conditional propositions. Every page was visually reviewed at 110 dpi; all fonts are embedded and no overfull/underfull boxes or undefined references remain. `manuscript/verify_reviewed_build.py` verifies 61 source/evidence/PDF hashes and all 14 page-image hashes. PDF SHA-256: `449de6e4ab4662d88a7974ada8fb87297cc363d459a3a8f8a189a548869155ec`. Fourteen pages exceeds the conference’s preferred approximately twelve; this remains a submission-length gate, not an invented hard-limit violation.

## Measured local evidence

The 1,000-request workload used 800 runtime, 100 reflection and 100 mutation requests, two concurrent HTTP requests, and independent concurrent CPU physics. It completed in **1,963.738 s (32.729 min)**. All requests overlapped advancing physics; measured physics rate was 9.9988 steps/s. There were no HTTP failures, **38 reflection-validator rejections including one truncation**, and no runtime/mutation compiler rejections. Compilation is not actor admission or semantic correctness. Overall request latency was mean 3.914 s, median 3.617 s and type-7 p95 6.838 s. Sampled peak device memory was **24,455,020,544 bytes (22.775 GiB)**; board-counter energy was **386,880.424 J**.

This is one serving workload that cycles 91 private contexts from the preceding eight-body episode. Prompt reuse/prefix caching can make it optimistic for novel search or probe prompts. Runtime outputs in this mixed workload were not executed. Reflection checks cover structure, length and reference membership, not factual entailment or a completed runtime reflection mechanism. The broader feasibility gate remains incomplete because of reflection truncation, unexecuted inference-failure bursts and missing row-specific workload profiles.

| Run | Actual requests | Admitted plans | Valid tasks | Measured GPU s | Board kJ |
|---|---:|---:|---:|---:|---:|
| E8-0: initial interface | 96 | 0 | 0/16 | 180.100 | 19.303 |
| E8-1: stricter grammar | 42 | 6 | 0/16 | 225.728 | 18.448 |
| E8-2: faster masking/sample handle | 91 | 20 | 0/16 | 196.180 | 37.026 |
| E8-3: compact JSON server | 96 | 22 | 0/16 | 180.278 | 34.266 |
| E8-4: predeclared prompt diagnostic | 96 | 38 | 0/16 | 180.173 | 34.284 |
| E16-0: mixed faults | 126 | 17 | 0/16 | 204.430 | 40.249 |
| E24-0: mixed faults | 140 | 15 | 0/16 | 213.882 | 42.282 |

These episodes use per-body budgets; fixed-total scaling remains unrun. E8 rows are successive development revisions on healthy seed 100, not independent replicates. E16 uses mixed seed 101; E24 uses mixed seed 102, so these rows do not estimate a scaling effect. The first three E8 attempts had zero sampled travel. Later aggregate sampled travel was 3.99 m (E8-3), 3.65 m (E8-4), zero (E16-0), and 0.48 m (E24-0); trajectory chords are lower bounds on actual paths. A completed move command can target the current position. Rejection events during execution are not a mutually exclusive partition of issued requests.

Across **all nine measured stages**, including failed policies and terminal drains: **3,364.435133593 GPU allocation seconds (56.0739 min)**, **616,054.063 J (616.054 kJ)** selected-board counter energy, **1,552,143 prompt tokens** and **183,396 output tokens**. Both ready server launches' counters independently reconcile these totals and all 15 length-truncated responses. Allocation seconds are collector wall intervals, not GPU-active kernel time. Unsampled setup/idle intervals and whole-system electricity are excluded; modeled robot/token energy remains uncalibrated. No rental price was invented. The 650,000-request envelope remains a planning value; neither it nor the old 250–700-hour sensitivity range is a measured RTX forecast.

Principal evidence: `data/manifests/local_pilot_analysis.json` and its four panel/table CSVs; full audited join at `work/local_pilot/final_analysis.json`; `local_mixed_pilot_audit.json`; `server_counter_reconciliation.json`; `classical_feasibility{,_audit}.json`; `final_prompt_diagnostic_audit.json`. Input hashes, source versions and raw paths are recorded there.

## Final prompt diagnostic and stop rule

Commit `2d050b2` predeclared exactly one additional eight-body episode in `configs/prompt_timing_task_context_development.json`, before its start. Only two runtime prompt passages changed: task-local references/waiting when taskless/moving before sampling, and longer expiry guidance based on measured eight-body delay. Model, precision, context, concurrency, output cap, genome, world, executor, deadlines and evidence freshness were unchanged. The separate mutation-accounting fix is unused by runtime episodes.

Late plans changed from **74/96 to 58/96**. Unknown-task request primitives changed from **56/94 (59.57%) to 47/78 (60.26%)**; that rate did not improve. Both episodes completed zero tasks. The revised run had 36 sample bindings and seven causal `$sample` resolutions. All hosts exhausted 12 calls, with final submissions between 150.8 and 165.5 s. These are descriptive results from one development world and a two-instruction package, not a causal ablation or confidence interval.

The +30-second prompt instruction was ignored by 74 revised proposals. It is guidance, not a new admission rule. The unchanged schema carries +10..+90 numeric metadata, but an earlier output escaped that minimum; numeric schema compilation does not prove enforcement. Runtime independently checks finite expiry and actual-time validity, not this relative range. The revised run had no output outside the unchanged schema range. Installed grammar checks accept wait-only and move→sample→transmit(`$sample`) plans and reject an invalid sample argument, with zero model calls. The decoder did not force request primitives or four-step plans.

The fixed stop rule is complete: **no more tuning/reruns within this diagnostic**. See `docs/prompt_diagnostic_outcome.md`. The revised dense tokenizer fixture uses 3,782 prompt tokens (3,974 with output cap), leaving 122 tokens of tested headroom; this is not a guarantee for every future evolved genome/context.

## Implemented and still incomplete

Implemented and tested: executable typed genome-v2 scheduling/retrieval/message priorities; private request snapshots; shared obstacle routing and bounded ordinary braking/coasting; explicit collision-stop exceptions; fixed physical sensor identities; bounded software credits; plan-local trusted sample handles; fsynced evidence/submission/dispatch streams; precise failure classification; independent final accounting; pinned process/file/model provenance; and sampled GPU telemetry. `ModelMutation` now appends complete terminal usage/allocation/failure records rather than mutating a previously frozen record. Its dispatch WAL and full search orchestration remain open.

The larger temporal implementation check covers 24 contact graphs, 207,061 directed contacts and 96 source/task comparisons, all matching an independent oracle. The historical 16,104-state credit abstraction and 12 tiny temporal fixtures remain unchanged. Neither establishes deployed distributed safety, an independent physics validation, or registered controller completion versus bound results.

Before any large or confirmatory run:

1. Resolve the actual generative policy's semantic/reference and latency failures on disjoint development data; account for request budgets and finite freshness. Reconcile reflection output budgets and demonstrate the planned inference-failure burst. An unexecuted gateway draft is retained at `work/gateway_503_draft/`; it is not validation.
2. Implement and test complete engine snapshots/restoration/forks with pending inference, network queues, credits, randomness, private memory and **probe-only** denominators. Integrate actual LLM mutation, four ordinary episodes and four recovery continuations with archive search. See `docs/gprme_integration_handoff.md` for concrete functions, gaps and invariant tests.
3. Finish runtime reflection/commitments and resource/energy accounting; tune a strong conventional and fixed-LLM baseline and implement/train MAPPO on disjoint banks. The feasible current conventional controller is not the final tuned comparator.
4. Acquire/hash event-based USGS data and splits; implement independent VMAS/Gazebo and separate-process validation. Collision projections and multi-body deadlocks remain reference-model limitations.
5. Measure search/probe/mutation/training/fidelity workload rows, assess feasibility/power, and freeze source/environment/data hashes, comparator selection, bins, lambda, matrix, costs and analysis **before test access**.
6. Execute and analyze the registered matrix and interventions. Planned confirmatory service/mechanism/comparative cost/fidelity evidence is absent. The four current figures document design and development checks, not those missing effects.

## Environment and retained failures

Only RTX UUID `GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf` was exposed to CUDA. Hardware: RTX 5000 Ada, 32,760 MiB, driver 590.48.01. Quadro UUID `GPU-3f5529e2-cb0a-d0ae-42ef-900bb3b35e04` was not used. No driver reinstall or reboot occurred.

Pinned model/tokenizer revision: `Qwen/Qwen3-8B`, `b968826d9c46dd6066d109eabc6255188de91218`. All 16,397,461,266 model bytes were upstream-verified and rehashed before launches. Environment: project `.venv`, Python 3.10.13, vLLM 0.11.0, PyTorch 2.8.0+cu128, Transformers 4.57.1. Complete lock: `configs/local_gpu_requirements.lock`. Serving stayed BF16, two requests, 4,096 total context, 0.70 memory utilization and CPU physics. See `configs/serving_local_development.json` and immutable installation history.

Retained setup failures: checksum-rejected truncated dependency download; vLLM UUID handling failure; excessive Unix-socket path. The project-only two-file UUID backport is reproducible and hash-checked; relative `VLLM_RPC_BASE_PATH=cache/tmp` fixes the socket path. Failed startup logs remain under `work/local_gpu_setup`. No failed source/episode was overwritten. A measured generic-string grammar-mask bottleneck was removed while independent compiler bounds remained; optional JSON whitespace was disabled through effective **engine-level** xgrammar configuration. These development changes remain separate source versions.

## Storage, jobs and Git

Raw live runs: `work/local_pilot/episode-n8-healthy-seed100-attempt{0,1,2,3,4}`, `episode-n16-mixed-seed101-attempt0`, `episode-n24-mixed-seed102-attempt0`, `mixed-10-attempt0`, and `mixed-1000-attempt0`. Matched classical feasibility lives under the source-keyed `work/classical_feasibility/` directory named by its manifest. Every run retains its exact source/genome/installation evidence; original failed attempts remain present.

Completed tool session IDs: model launch 3474; mixed smoke 66978; mixed1,000 74920; E8-2 81007; E8-3 58459; E16-0 29525; E24-0 37001; E8-4 59146; classical feasibility 95589. Final server PID 566875 and earlier server PID 489648 are stopped historical identifiers: never signal a PID without its recorded start-time/argv check. The terminal source snapshots and run IDs, not transient tool sessions, are the durable resume identities.

All **679 files / 73,149,072 source bytes** in the selected live/setup/diagnostic/classical/historical evidence sets have a verified second copy: `work/verified_backups/local-evidence-20261201T074848749821Z.tar.gz` (7,102,576 bytes). Archive SHA-256: `acfd8542a89dcc8cc82ce9b5d6aeb05dda85298c8a7996c9e48a2a0b29961215`. Every member was read back and checked. See `data/manifests/local_evidence_backup.json` for the detailed inventory hash. This is a **same-filesystem** backup, not off-device disaster protection; weights/environment/caches are excluded. No originals were deleted. Approximately 39 GiB of disk remained after execution; model weights and environment remain ignored.

The original 74-test/12-episode evidence retains its source hashes and manifests. Re-auditing with today's generator correctly failed its source guard; the repaired auditor now loads the exact hash-matched nine-file historical package from retained Git, without changing current runtime or the original audit. All twelve re-audits pass in `reference_evidence_reaudit.json`; snapshots are under `work/historical_source/`.

Verified continuation milestones include `a529144`, `6e35364`, `b418736`, `2badb01`, `c8db11b`, `b3d4a01`, `2d050b2`, and `b30adf6`; final evidence/manuscript commits are recorded by the project Git log below. The source-snapshot fixture failure following `6e35364` was corrected by `b418736` before later model episodes. Use `git log --oneline -- guardrail_evolutionary_flood_swarm` for final commit identities. No history rewrite or push. Source-code whitespace checks pass; standard generated CSV CRLF and SVG path whitespace were preserved byte-for-byte so their audited hashes remain valid.

## Exact offline verification and regeneration

Run from `/home/meow/Documents/repos/ICAISC2027`:

```bash
project_dir=guardrail_evolutionary_flood_swarm
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$project_dir/src" CUDA_VISIBLE_DEVICES=""
"$project_dir/.venv/bin/python" -m unittest discover -s "$project_dir/tests" -q
"$project_dir/.venv/bin/python" "$project_dir/scripts/validate_project.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/check_reference_evidence.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/audit_classical_feasibility.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/audit_prompt_diagnostic.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/check_retained_plan_grammar.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/reconcile_server_counters.py"
python3 "$project_dir/manuscript/verify_reviewed_build.py"
```

The complete exact nine-run analysis command is retained as `resume_command` in `data/manifests/local_pilot_analysis.json`. It writes full analysis to `work/local_pilot/final_analysis.json` and compact panel/table data to `data/manifests/local_pilot_analysis*`. Then regenerate figures and the draft:

```bash
"$project_dir/.venv/bin/python" "$project_dir/analysis/plot_development_theory.py"
"$project_dir/.venv/bin/python" "$project_dir/analysis/plot_development_results.py"
bash "$project_dir/manuscript/build.sh"
```

A rebuild can change PDF metadata/hash. Render and visually inspect every page, then refresh the build audit; do not reuse a previous visual-review claim for new bytes. The current generation fixtures and old raw source are development evidence, not a frozen protocol.

For future **separately predeclared** live work, first inspect the current GPU and recorded server state:

```bash
bash "$project_dir/scripts/inspect_local_gpu.sh"
"$project_dir/.venv/bin/python" "$project_dir/scripts/local_server.py" status
"$project_dir/.venv/bin/python" "$project_dir/scripts/local_server.py" start
```

The launcher discovers/isolates the RTX UUID, checks memory, rehashes model files, tests BF16, and refuses an occupied port or existing matching server. `scripts/run_local_stage.sh` supports `smoke`, `mixed`, `n8`, `n16`, `n24` with an explicit new attempt label; existing outputs are refused. Its smoke/mixed workload intentionally replays attempt2 contexts. Do not rerun the completed one-shot prompt diagnostic as an undeclared tuning loop. Stop only through the identity-checked launcher when finished.

## Manuscript and conference

Four figures now cover conceptual design, bounded verification, serving performance, and generated-policy execution; two tables cover planned method matching and measured development attempts. Native equations/algorithms and all prospective margins remain. These do not substitute for the missing registered comparison. The manuscript is an incomplete research draft, not a submission package.

Official ICAISC 2027 instructions were rechecked December 1: deadline **December 22, 2026**, approximately twelve pages preferred (no verified hard cap), double-blind anonymized PDF plus non-anonymized sources, Springer LNAI and LaTeX camera-ready. Deadline timezone/cutoff was not stated. See `docs/conference_requirements.md`. Author details, final length/anonymity, completed scientific evidence and submission packaging remain later gates. No submission occurred.


## 2026-12-03: execution-aware evidence exploration completed and reviewed

Separate frozen extension authorized by the user: minimum completed-task certificates, request-scoped aliases, and predeclared complete-first conventional forwarding. No evolutionary search or new training. All 640 main episodes (464 actual calls), 120 pilot episodes (78 calls), and 64 priority controls closed and independently audited; 542 calls and 1,073,541 input / 39,588 output tokens reconcile exactly to the owned server, with zero aborts. All 54 relevant implementation tests and seven production CPU checks passed earlier.

Primary compact service: 0.4693212 complete versus 0.6355906 certificate; paired gain 0.1662694, 95% world interval [0.0056975, 0.3231531], one-sided lower 0.0324157. The prespecified lower>0.05 H1 is NOT met; H2 is not reached hierarchically. Compact token saving is 46.68798%, lower95 43.83794%; numerical service noninferiority component also clears its margin, descriptive only. All 464 held-out responses admitted, zero truncated; useful cap-six gate passes. Exact complete-task support is preserved in all 64 paired primary compact decisions; 15 paired direct uploads show late larger messages versus timely certificates. Conventional priority service 0.7337407 exactly matches conventional pruning in every world, but full conventional bundles already achieve 0.7816573. Priority sends 982.40625 versus 872.40625 bytes. No general pruning or generative superiority claim.

Material post-readout limitation: inherited generic prompt says travel at 0.5 m/s, while all bodies are static and private host context omits speed. Relay-specific prompt requests immediate upload without travel, but the conflict remains. Certificates produce 11/64 move-sample-transmit plans versus 1/64 complete sets; all stall without upload. The 128 context/capability checks and 12 cases are bound in data/manifests/execution_evidence_fidelity_v1.json. Outcomes and failed hypothesis remain unchanged; any capability-correct replication must be a new prospective study on fresh worlds. Current extension is a completed, qualified exploration, not a demonstrated robust solution or an unqualified submission-ready superiority paper.

Final paper: manuscript/execution_evidence_v1/paper.pdf, 12 pages, four measured multipanel figures, two tables, one algorithm; title aligned to proposal. SHA256 6fdfa976d1be71bc6d96906c374c75f93f4ad8d01d0a6022bd08d4b5f53d0290. All pages in work/execution_evidence_v1/paper2 visually inspected; zero LaTeX overflows/unresolved references. Portable0 rebuild is byte-identical with all page rasters matching. Single PDF delivered as ICAISC2027-execution-aware-evidence-paper.pdf in the originating chat outputs; old paper retained unchanged. Report2 is final. Independent verifier checks 13 paired bootstrap contrasts, all resource sums, paper bindings and fidelity-case references.

Owned API2061245 and engine2061925 stopped and verified; RTX returned to 11 MiB / 0% use. Episode GPU collector intervals 2543.0869 s (0.7064 h), measured board energy 326524.817 J; observed first-pilot-through-shutdown window 3526.1130 s (0.9795 h), 375672.801 J. Startup before first sample and host electricity excluded. Main/pilot measurement files 114.3116 MiB; weights/environment and reports/backups excluded. Priority CPU 131.7384 s, wall158.4590 s. Historical global server/installation/requirements references restored from preserved copies; new stopped-server state retained independently. No GPU job remains.

Evidence: work/execution_evidence_v1/evaluation0/measurements/analysis/results.json SHA619a45b18b67b1b58ce628bc4421b3204335c96ac8d0ec1489f395ed7c6a9764; data/manifests/execution_evidence_results_v1.json and execution_evidence_paper_v1.json. Exact verification command is in the manuscript README and NEXT_SESSION.md. Verified backup receipt follows in the final closure entry. No push or submission.


### Final execution-evidence closure and verified backup

Reviewed publication milestone: `df67e66`. Archive `work/verified_backups/closed-evidence-20261203T214305913419Z.tar.gz`, SHA256 `1ef99b84f01ade209652f6798c190932baf7187da0e20fece7b2960725112c94`, contains 14,257 read-back-verified files (151,577,061 source bytes) in 73,367,038 archive bytes. The source inventory remained unchanged throughout verification. This is a second copy on the same filesystem, not off-device recovery. Receipt: `data/manifests/closed_evidence_backup_20261203T214305913419Z.json`; final closure: `execution_evidence_closure_v1.json`. All selected evidence is now closed and remains unchanged. About 92 GiB disk free; repository objects about 30.8 MiB. No active study job, model server, new training, remote inference, push or submission. The failed primary margin and mobility-contract limitation remain explicit; any stronger claim needs a separately designed fresh-world replication.
