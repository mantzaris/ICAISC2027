# MAPPO performance verification and prepared full-training plan

The two-episode performance verification is complete. Full five-seed training has **not started**, and these engineering results do not establish baseline adequacy. The earlier 14,400-transition pilot, all raw streams, failures and checkpoints remain retained.

## Verified behavior and measured work

The fixed-state profile in `data/manifests/mappo_profile_v3.json` evaluated 32 critic calls at the same actual development state. The original budgeted critic took 1.320 s and 256 token-counter calls; uncached pre-budget views took 0.390 s; the declared same-tick cache took 0.0134 s. Cached and uncached pre-budget outputs were identical at that phase. This microprofile is not a whole-training speedup estimate.

The prospective critic amendment uses current private retrieval views before token projection for centralized training only. Its pool is captured at the first actual actor decision in each physics tick and reused only in that tick; current team reward is recomputed for every decision. The actor still receives the common exact-budget projection. Actor feature hashing, context encoding and action enumeration are source-byte-identical to the previous implementation, as recorded in `mappo_actor_representation_v3.json`. The strengthened baseline genome retrieves up to 24 observations, 24 tasks and 8 assertions before that shared budget is applied. Its common stopped-speed tolerance is 0.001 m/s.

The immutable run `work/mappo/20261201T110202253444Z-seed3100-e64e9ce6aeaf` completed 3,600 joint transitions, 2,641 decisions and one PPO update. Episode 2300 was stopped after its complete 1,800-step boundary; another process restored its 1,279-row pending rollout, optimizer and CPU RNGs, then completed episode 2301 and the update. Measured collection plus update cost was 144.291 CPU seconds and 168.901 wall seconds. Peak observed single-process RSS was 967,778,304 bytes. Both episodes used zero model requests and no GPU work. Training priority-weighted completion was 3/28 and 9/28; these two development outcomes are not held-out performance.

Every sampled decision is joined to its physical request ID through a training-backend wrapper, without adding privileged actor fields. A response collected only during terminal/inactive drain is retained in raw/cost accounting but excluded before GAE and advantage normalization. Ordinary invalid actions, enforcement rejections and normal last-tick admissions remain real training outcomes. Independently inspecting both pilot episodes found **zero affected terminal-only rows**. Timestamped reward increments are discounted at their actual times inside each irregular action interval. A retired actor's final action retains later team reward through episode end; there is no terminal value bootstrap.

## Lossless evidence and resource forecast

Future raw event, request, network, trajectory and training-decision records use independently fsynced GPRZ1 dictionary frames. Each frame carries compressed/raw lengths and CRC32; the file header binds the exact immutable dictionary SHA256. Recovery is bounded, verifies each complete frame and returns an explicit `requires_inspection` state for a partial tail. A damaged length prefix can resemble a truncated tail; recovery does not claim to distinguish every such corruption. The sink becomes unusable after an uncertain write/fsync failure. Learning curves retain gzip members, and credit-ledger journals retain their original durable format. No older evidence was deleted or rewritten.

Dictionaries were trained on development episode 0 and validated losslessly on episode 1. Training-decision receipts use the first and second halves of an existing episode-0 receipt sample because a second receipt sample was not available. The exact codec used for the measurements is retained in `work/mappo_dictionary_storage_v1/measured_implementation.py`; subsequent reviewed changes close failed initialization and poison uncertain writes, without changing frame encoding. Dictionary identity, benchmark-source identity and current-source identity are separately recorded.

The reconciled forecast in `data/manifests/mappo_performance_audit_forecast.json` contains 64 checks and these projections for all five complete runs:

| Storage category | Projected bytes |
|---|---:|
| Raw event/request/network/trajectory frames | 5,730,307,248 |
| Training-decision receipts | 1,711,989,131 |
| Credit-ledger journals | 1,940,292,660 |
| Completed-update checkpoints | 291,129,160 |
| Episode/curve/checkpoint metadata, source, dictionary copies and fixed allowance | 26,016,139 |
| Total primary evidence | 9,699,734,338 (9.034 GiB) |
| Primary plus a full byte-copy backup allowance | 19,399,468,676 (18.067 GiB) |

There are 56 scheduled/final checkpoints per seed, 280 overall. A measured controlled-stop checkpoint with a pending rollout used 4,929,100 bytes; such checkpoints are additional and vary with rollout size. There are no automatic pending-rollout checkpoints after each episode. Existing pilot checkpoints remain retained.

The estimate is 112.57 aggregate CPU hours or 130.19 aggregate wall hours at the observed rates. With three whole-seed workers, five similarly sized seeds require two waves, giving about **45.0–52.1 hours** before additional contention. This is not measured parallel throughput. The observed per-worker RSS would sum to about 2.9 GB for three workers, but is not a hard memory bound. Only two initial episodes and one update inform these estimates; evolving policies, regimes, checkpoint overhead and host contention can change them. The byte-copy allowance is not a claim that an off-device backup exists.

## Frozen training and recovery contract

`configs/mappo_full_v5.json` registers seeds 3100–3104, the common 48-world training bank 2300–2347, and 1,112 complete 1,800-step episodes per seed. This yields 2,001,600 actual joint transitions per seed (10,008,000 total), an explicit 1,600-step overshoot of the minimum 2,000,000. Healthy/partition/host/mixed roles and the common bank file are hash-pinned. There is no learning-score stop or automatic retry.

Root must independently review and commit the files, coordinate a source barrier with other agents, and only then prepare **one** common immutable bundle. Every queued seed executes the same archived source, runner, config, genome, bank, model/token-counter metadata and dictionaries; later workers do not recapture main. The launcher verifies the reviewed bundle hash and captured launcher bytes. Execution is CPU-only, at most three workers, one Torch intra-op and inter-op thread each. The captured launcher discovers the repository project ancestor correctly even from its nested bundle directory.

The disk guard runs before each episode and at PPO-update boundaries. It requires 20 GiB free reserve plus 3 × (64 MiB episode + 64 MiB checkpoint) headroom, hence 20.375 GiB before continuing. On a resource or explicit stop, a worker finishes the declared episode/update phase and saves a checkpoint. Signals affect only the queue's owned child processes. Queue exceptions retain owned PIDs, request controlled stops, wait for those children and update their terminal status. A hard kill can still leave uncertain work, which remains explicitly unmetered until inspection. This is a periodic guard, not an operating-system disk quota.

Checkpoints are atomically published with a checksum receipt after file and directory fsync. They preserve model, Adam optimizer, pending rollout, progress and Python/NumPy/Torch CPU RNG state. Resume validates the exact archived runner, source, config, genome, bank/dictionaries, counter contract, runtime versions and latest committed complete-episode checkpoint. No mid-episode or older-checkpoint resume is permitted. Attempts after the last checkpoint remain retained and counted if recomputed; a hard-killed unmetered interval is never assigned zero cost. Setup attempts are journaled before parsing/capture/manifest publication. A queue itself cannot be relaunched over its existing evidence directory; explicit worker recovery is separate.

After review, root can prepare (no training):

```bash
.venv/bin/python scripts/launch_mappo_full.py --prepare --config configs/mappo_full_v5.json
```

After inspecting the returned bundle and SHA256, root can explicitly launch the captured launcher:

```bash
.venv/bin/python work/mappo_full_bundles/REVIEWED_STAMP/launch_mappo_full.py \
  --launch --bundle work/mappo_full_bundles/REVIEWED_STAMP \
  --bundle-sha256 REVIEWED_SHA256
```

For a controlled queue stop, send `SIGUSR1` only to its known launcher PID. To recover a reviewed worker at its latest committed boundary, use that run's archived runner and exact archived config, specifying its registered seed:

```bash
.venv/bin/python work/mappo/REVIEWED_RUN/train_mappo.py --execute \
  --config work/mappo/REVIEWED_RUN/config.json --seed REGISTERED_SEED --threads 1 \
  --resume work/mappo/REVIEWED_RUN/segments/REVIEWED_SEGMENT/checkpoint-STEPS.pt.gz
```

These commands are documentation, not evidence of execution. Baseline adequacy still requires completion of all five budgets, development learning-curve inspection and common validation evaluation.

## Verification

`work/mappo_full_ready_tests.log` records **20 passing focused tests in 6.336 s**: 11 MAPPO tests, 5 queue tests and 4 dictionary tests. Queue tests execute the captured launcher with real tiny CPU fixture child processes, exercise exact bundle validation, the three-worker limit, owned-PID stopping, exception settlement and pre-manifest failure retention. They are not training runs. Checkpoint tests verify model/optimizer/pending-rollout/RNG restoration and reject stale or mid-episode state. `data/manifests/mappo_full_ready_audit.json` pins final files, test evidence and the forecast. Production capture and full training remain pending root review.
