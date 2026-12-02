# Implementation decisions before test access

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
