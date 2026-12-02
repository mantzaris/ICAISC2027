# Implementation decisions before test access

This is the prospective decision record, retained as written before test access.
Started 2026-12-01 from source commit `7a55d75`. The working tree was clean on
`main`; this project contained only its two plans, bibliography and ignore file.
No test data, test reference outputs or test metrics have been accessed.

## Mathematical lineage

Equation (1) is an application-specific finite-difference Sobolev-style loss.
For a control displacement `h`, let `g=f(p)` and
`D_h g(x)=[g(x+h)-g(x)]/h`. Its extra term is exactly
`lambda * h^2 * ||D_h g_student - D_h g_teacher||_W^2`.
For unequal displacements it is a displacement-weighted derivative penalty.
This algebra does **not** establish a new objective class. Czarnecki et al.
(2017), section 4.2, already distill policies with derivative supervision;
their implementation uses derivatives of log-policy projections. Here the
targets are sampled finite differences of action probabilities and delay CDFs.
No white-box derivative of the generative teacher is available.

The targeted pretest search also found Zhou, Dong and Kao (2026),
*An Informational Curse of Horizon in Goal-Conditioned Policy Learning*,
arXiv:2610.09247v1. Its Sobolev bootstrapping transfers policy input Jacobians
to address loss of conditioning sensitivity. This reinforces the inherited
sensitivity-distillation lineage. Its goal-conditioned continuous-control
setting differs from the proposed finite, sampled action/delay contrasts;
we make no claim of inventing response-preserving distillation in general.

The RKD-D comparator retains positive-distance mean normalization and Huber
loss from [the authors' implementation](https://github.com/lenscloth/RKD).
It uses registered configuration pairs and the weighted response coordinates,
instead of all cross-example pairs or learned embeddings. The angle term is
omitted explicitly. Teacher and student distances have separate normalizers;
an all-zero positive-distance set uses denominator one. Tests distinguish a
sign-reversed response from a preserved distance.

`BT` is a fitted probabilistic classification tree with weighted sample
frequencies. It is motivated by compact LLM supervision, and does not implement
the online rule retirement or robotics system of Ceder et al. (2026).
`D` retains preassigned controls and prefix-only dynamic workload from
Tennenholtz et al. (2026); it is not their dialogue-benchmark implementation.

Equation (2) is an evidence-occlusion measurement on the implemented student,
with probability and minute coordinates reported separately. It does not
recover a person's reasoning. Eligible interventions initially cover reported
urgency, preserve timestamps and IDs, and never change physical feasibility.

## Shared representations and simulator details

Actions have persistent IDs and a canonical ordering independent of the
randomized display order. The response vector has eight padded action slots
and three delay CDF values; `W` assigns `0.5/8` and `0.5/3` respectively.
No per-menu renormalization changes the loss across cases.

The initial correctness engine uses an event heap. Adapter A rounds event
times upward to half minutes and has no travel. Adapter B retains continuous
times and adds keyed region travel. The planned tensor-batched A engine still
requires implementation/conformance checks before protocol freeze. There are
no performance results yet. Tie priority is completion, action execution,
arrival, delivered report, then scheduled decision. Pending decisions suppress
queries. Shared feasibility repairs remain visible in the event log.

The initial neural architecture has a shared candidate encoder, four-record
GRU, pooled candidate context and joint action/delay head. The conventional
model has linear multinomial action and delay heads. Teacher/student input
equivalence, split registry, fitting budgets and the pilot remain to be checked.

The first RunPod test run passed 10/11 checks. The architecture-size check
found 478,852 parameters, below the planned 0.5M lower endpoint; widening the
last hidden layer from 512 to 576 brings it into range before any labels.
No scientific result motivated the change. The SSH session did not expose
`RUNPOD_POD_ID`; the execution guard now also accepts an explicitly registered
Pod hostname stored outside Git, verified against the running host.

## Official data vocabulary and extraction rule

Training-period aggregate queries confirmed `Sewer` with the clog/flood,
street-flooding and blocked-culvert descriptors; `Damaged Tree` with fallen
branch/entire-tree descriptors; and `Wood Pile Remaining` / `Remove Debris`.
The exact mapping is in `configs/data.yaml`. Exclude sewer backup, odors,
damaged infrastructure, unstable standing trees and unrelated categories.
Descriptor fields are source labels only; free-form comments are not fetched.

Select calendar days by a fixed SHA256 ranking within the original temporal
splits. Use one full local day per selected day, mapped to 100 simulated
arrival minutes; retain the remaining horizon for ongoing service. At most
500 rows/day across 95 days ensures at most 47,500 downloaded rows. Days with
more than 500 matching records use 24 hourly strata capped at 20 records;
retain the resulting temporal-selection limitation and population counts.
Hash-based thinning selects at most 64 simulator requests without changing
their order. The minimum eligibility count is four; do not replace a failed
day based on model outcomes. This rule is prospective and may be amended
only before test access. No test-day request content has been downloaded.

Weather enrichment is omitted from this bounded implementation. It is
optional in the plans and not needed for the primary mixed-data comparison.

## Submission/source verification

The official ICAISC page was rechecked: December 22, 2026 submission deadline,
double-blind review, approximately 12 pages preferred, anonymized PDF and
nonanonymized sources. RunPod source snapshots and hashes are in the preflight
archive. The technician-routing publisher returned 403 to RunPod; the
official page was accessible through the browsing tool and verifies the
title/authors and civilian motivation. Retain the failed fetch in the manifest.

## Completed pilot and pretest refinements

The initial implementation milestone is `01e4d14`. Its teacher pilot used 303
calls, including 256 independent probe samples and two closed-loop episodes;
the probe samples had no invalid records or retries. Batched probe sampling
measured 11.49 samples/second. The 507,844-parameter student's 100 pilot fitting
steps took 1.18 seconds. These are pilot feasibility measurements, not H1/H3
results. Deadline misses were 0.95 and 1.0 in the two pilot episodes and remain
in the archive. Do not present those outcomes as municipal observations.

The complete training/development extract has 5,227/4,605 rows across 50/25
days. One/four days respectively hit the daily cap and used hourly sampling;
all selected days met the minimum count. No test data was retrieved.

Pretest code review found that a conventional linear action score formed by
concatenating global controls with candidates would cancel the global term
inside a softmax. `C` now includes explicit candidate/control products so it
can express configurable action preferences. The neural comparator remains
the same across `D/K/P/P_syn/shuffle`. The negative-control shuffle preserves
source and compatible action-type/crew/task schemas and records singleton
groups that cannot be shuffled.

The simulator now caches keyed visibility/noise draws instead of resampling
the same keyed values repeatedly. Urgency is reported to three decimal places
for common teacher/student precision. Information regimes can omit requests
and independently hide reported urgency; all latent parents remain in outcome
accounting. Training histories cross the 24 numeric profile combinations with
the registered information/policy contexts. These implementation refinements
precede production labels and test access.

Use the shared bounded event core for both adapters on the Pod CPU, with A's
half-minute event rounding and B's continuous regional travel. The pilot
demonstrated a small CPU workload; a separate tensor simulation engine would
add a second correctness surface without being needed for the call inventory.
This prospectively replaces the proposed tensor-batched queue implementation.
GPU batching remains in teacher inference and student fitting/prediction. The
portability claim is limited to these two tested adapters, not an independent
industrial simulator or a full-city digital twin.

The first Gemma development audit returned fenced JSON in all 40 cases. A
single-complete-JSON-fence parser was registered before production; arbitrary
surrounding prose is rejected. Replaying existing raw outputs required no new
generations and yielded 80% corruption detection and zero false alarms: the
judge missed all four impossible-assignment examples. Both the original
format failures and parsed semantic failure are preserved. A second rubric
explicitly requires literal task membership in crew skills. Development and
final challenge packets now have distinct seeded numeric facts and identities,
not merely different presentation order. Final calibration thresholds remain
85% detection and 10% false alarms. No final challenge result has been read.

Protocol locking has two stages. The **design lock** fixes data, prompts,
profile/arrival generation, fitting methods, selection rules and statistics
before production labeling. Analysis/evaluation implementation can be completed
without test access. The **evaluation lock** records all scientific code,
selected checkpoints and development-selected `Bstar` before any test query.
This resolves the plan's ordering dependency between a prospective protocol
and a comparator that can only be selected after development fitting.

The source/data/pilot archive `implementation-pilot-v1.tar.gz` is retained
outside both checkouts with verified SHA256
`c158e5c848b649d4ab87f8961e25de061c4081d231319c181a835454a7666466`.
Model caches use a shared content-addressed blob directory in this Hub runtime;
deleting a model's small metadata directory does not reclaim its weights.
Between stopped model roles, clear only the dedicated redownloadable cache.
The raw evidence and fitted-checkpoint directories are separate and retained.

The revised Gemma development calibration detected 20/20 corruptions with one
false alarm among 20 clean cases. Ministral's native tokenizer rejected the
first 40 requests because the generic client supplied a thinking-mode template
override. Those HTTP 400 records remain in the call budget and archive. The
client now omits that unsupported override for this non-thinking instruct
model. Its next 40 development cases were valid but detected only 14/20
corruptions, with no clean false alarms. No model substitution or additional
rubric tuning follows this result. Independent final calibration decides the
registered semantic-audit gate; a failed gate makes H2 descriptive/inconclusive.

Before production, the common feature contract was checked again. Canonical
action slots retain physical identity, while visible randomized display rank
is supplied to all fitted methods because the teacher also sees it. Report age
is scaled without clipping, preserving the same age information as the teacher.
The secondary policy contrast explicitly sets standard versus verify_stale;
it cannot accidentally compare verify_stale with itself. These are pretest
implementation corrections, not changes made in response to test outcomes.

## Final evaluation implementation, before test extraction

Production labels contain 1,200 training pairs (9,600 scheduled reference draws)
and 200 development pairs (3,200 draws). All six-trial searches and three-seed
neural fits completed under the fixed design. Development selected `K` as
`Bstar`; P did not have the smallest development response error. No expansion
of tuning, altered coefficient grid, teacher revision or model substitution
follows that result.

Each adapter's 50 test worlds supplies 120 primary numeric pairs (30 per axis)
and 30 secondary pairs (15 information, 15 policy). All 50 worlds contribute
to the primary set. Closed-loop profiles follow the plan's compound scenarios:
nominal; distraction 1; proficiency 0 with latency 1; and information loss .3
with priority 1. Nominal other controls are .5 and information loss .1. All
methods use the same 640 episode IDs, including both reference replicates;
neural methods retain all three seeds. Every episode is replayed from saved
decisions, and all selected trace probabilities/interventions are recomputed.

H3 uses five matched batch-one timing blocks. Each has one prescheduled nominal
episode from synthetic A, synthetic B, and historical A (the first five worlds
or days in their fixed registries, reference replicate zero). Model-seed times
are averaged within blocks. The primary statistic is the mean log speedup;
bootstrap blocks, not individual calls. Online episode time includes observation
construction, sampling, feasibility handling and all P ledger interventions.
Replay and archival I/O are excluded from that online timer and separately
included in a four-way batch pipeline measurement over the remaining episodes,
partitioned into five fixed hash blocks. An interrupted/cached block cannot
silently become a fresh throughput measurement. A separate development-world
episode supplies warm-up; its reference calls are charged to the global budget.

H2 bootstraps worlds/days within the three fixed strata and weights their
eligible-case means by the original eligible-case counts. Judge invalidity or
abstention also fails effective coverage. A numerical contradiction cannot be
cleared by a favorable semantic judge. Report renderer coverage separately,
numerically unsupported claims per produced claim, semantic failed cases, and
judge disagreement. The registered 80% gate concerns ledger coverage for each
judge; record-only abstention remains in its failure denominator. If fewer
than 100 records are eligible, no confirmatory trace-benefit claim is made.

An isolated reporting dry run uses explicitly artificial arrays, timestamps,
audit verdicts and timings under a different seed. It exercises analysis, all
four plot functions, claim generation and clean LaTeX compilation, and verifies
that identical models cannot pass H1 and fewer than 100 eligible cases cannot
pass H2. Its temporary outputs are deleted and never become study evidence.
Only the execution/check manifest and diagnostic build log are retained.

The manuscript template uses the existing repository's Springer class and
bibliography style, with attribution/provenance retained in the source package.
This is template reuse only; no sibling study results or text are imported.
The review manuscript is anonymous; author and affiliation details remain a
submission-preparation item for the user's nonanonymous source version.

The artificial clean build yielded 13 pages and revealed the print-scale
conversion: 6.1-inch figures are reduced to the 4.8-inch LNCS text width.
A presentation-only wrapper enforces at least 10.2 points in the source figure
(approximately eight points in print) and displays both already-computed H2
effect intervals. This typography decision precedes empirical analysis. It
does not alter the frozen scientific modules, data, filters, estimators or
tests; its own source hash is added to the figure manifest. Resource accounting
likewise aggregates all attempts and storage without changing scientific effects.

## Storage and environment

The supplied Pod has an RTX PRO 4500 Blackwell with 32,623 MiB reported memory,
31.125 CPU cores by cgroup quota, and approximately 62 GB cgroup RAM. Its
`/workspace` resolves to the container overlay, not a persistent network volume.
Working evidence goes in `/workspace/operator_models_evidence`; the external
backup destination is `/home/resort/Documents/ICAISC2027-operator-evidence` on
the workstation. Only source and compact results belong in the checkout.
No new paid resource was provisioned.

The system-Python install was rejected by PEP 668. Dependencies are being
installed in `/workspace/operator_models_runtime`, a dedicated virtual
environment. Exact successful dependency versions will be recorded before
protocol freeze. Setup attempts and failures are retained in off-Git logs.

## Source reuse

Inspected `human_guided_collection/study/common.py` and
`metacognitive_collection/analysis/replay.py` at `7a55d75`. Canonical hashes,
atomic records and replay comparisons follow those local practices. The
dispatcher implementation is new; no sibling study data, outcomes, hypotheses
or fitted models are reused. Exact inspected-file hashes are recorded in the
baseline manifest when the first implementation milestone is committed.
