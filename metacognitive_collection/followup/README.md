# Follow-up research

Two new approaches are being tested after the completed first study: paced collection with evidence retention, and a generative mixture of temporal change/fault explanations. See [research_plan.md](research_plan.md). The first study remains frozen and is not silently rerun or reinterpreted as prospective follow-up evidence.

The follow-up adds fresh synthetic worlds and a separate real-data evaluation using UCI room-occupancy recordings. [Data documentation](data/README.md) distinguishes native measurements from injected faults, describes the chronological split, and records attribution. All numerical experiments and statistics require CUDA and the existing pinned frozen Qwen3-8B model.

Code is under this directory. Run records are under `followup/runs/`, outside Git. The [local protocol](protocol.json) was frozen at 2026-11-26 01:48:59 UTC after seven CUDA checks and complete replay of 556 development episodes (35,584 decisions, 8,896 prompts). The largest development trace difference was 6.96e-6; every action matched exactly. Original policy parameters were retained. [Development history](docs/development_log.md) preserves corrections and unsuccessful checks.

The held-out schedule contains 4,236 episodes, 286,464 decisions, and 71,616 rollout generations. Evaluation started at 2026-11-26 01:50:22 UTC, after local freeze commit `85ce47a` on `main`. Successful or qualified findings will enter the paper as a distinct follow-up; all tested approaches and failures remain visible. [Figure plan](figure_plan.md) specifies five main figures and an adverse real-data case.

On the configured CUDA host, run from the study directory:

```bash
source runtime/env.sh
.venv/bin/python -m followup.finish
```

This validates the frozen hashes, executes the complete schedule, computes paired analyses on CUDA, replays decisions, and derives figure tables and figures. It never retrains the model. Native real-data success is evaluated separately from injected faults and cannot be replaced by synthetic success.
