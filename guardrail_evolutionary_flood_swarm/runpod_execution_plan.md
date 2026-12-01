# RunPod execution plan for the generative swarm study

> Execution update (November 30, 2026): the user authorized the existing **RTX 6000 Ada** Pod only. Historical L40S choices, alternative GPU recommendations, quoted prices and multi-worker calculations below are superseded planning history, not current hardware or provisioning instructions. Hardware, persistent storage, installed software and the actual rate remain unverified until SSH access is restored. Do not create additional paid resources or terminate the Pod. See `progress.md` for current execution status.

Prepared November 30, 2026. This is a proposed experiment configuration, not a deployed Pod or a spending commitment. The [methodological plan](methodological_plan.md) and [simulation and compute plan](simulation_compute_plan.md) now define the detailed scientific protocol and complete workload. Start with [NEXT_SESSION.md](NEXT_SESSION.md).

## Recommended machine

Use the **existing user-reported RTX 6000 Ada Pod** for the core experiment; verify GPU identity and VRAM before setup. Select a Pod with approximately 16 vCPUs and at least 64 GB host RAM where available, plus a 100 GB network volume. An **A100 80 GB** is an alternative for additional memory headroom. GPU availability and the selected rate must be checked when launching.

One model serves many independent logical agents; a 16-agent swarm does not need 16 GPUs. Start with one GPU and profile it. For the full evaluation schedule, calculate worker count from the updated detailed matrix and measured throughput. Each can host the model and a small simulator batch while running separate seeds or scenario blocks. Separating inference from physics is another option if contention justifies it. Model parallelism is unnecessary for the proposed 8B backbone. A 24 GB GPU would require smaller batches, tighter context limits, or quantization, so it is a compromise configuration rather than the default.

## Model serving and simulation

| Component | Initial setting to validate in the pilot |
| --- | --- |
| Model | Pinned revision of Qwen/Qwen3-8B, BF16, frozen weights. |
| Server | Pinned vLLM release inside a pinned container image; schema-constrained outputs. |
| Context | 4,096 total prompt plus output tokens; runtime prompt maximum 3,904 with 192 output tokens, mutation prompt maximum 3,072 with 1,024 output tokens. Target average input about 1,500. |
| Generation | Non-thinking mode, output cap 192 tokens for runtime actions; register separate larger caps for offline genome mutation and count their cost. |
| Sampling | Begin with temperature 0.7, top-p 0.8, top-k 20; freeze after development. |
| Concurrency | At most eight active requests initially, with per-agent queues and fair scheduling. |
| GPU allocation | Begin near 0.65–0.70 vLLM memory utilization; reserve the remainder for VMAS and runtime overhead, then measure actual peak use. |
| Physics | Small VMAS batches initially; increase only after measuring inference contention and VRAM. |
| Runtime budget | Initial cap of 12 requests per physical host per episode: 96 at the primary eight-host size. Team cap is shared by all descendants and includes reflection, repairs, and denied proposals; freeze input/output token caps after pilot. |

The model card lists approximately 8.2 billion parameters, so BF16 weights alone are about 16.4 GB before cache and runtime overhead. The short context cap is a study choice. The official card documents non-thinking mode and its sampling recommendations. [Qwen3-8B](https://huggingface.co/Qwen/Qwen3-8B)

Use the current pinned server's documented controls rather than copying untested flags from a different release. [vLLM engine configuration](https://docs.vllm.ai/en/latest/configuration/engine_args/), [structured outputs](https://docs.vllm.ai/en/latest/features/structured_outputs/)

No shared prompt, retrieval store, or model-server callback may expose another agent's unreceived information. Software replication duplicates permitted context and creates independent state; it does not duplicate model weights on the GPU. Charge its modeled memory, startup, communication, and inference use.

## Current workload and cost plan

Use the [detailed simulation and compute protocol](simulation_compute_plan.md) and [planning manifest](protocol_draft.json) for the current matrix. The previous rough budget is superseded by explicit selection, mechanism, scaling-reference, theory, and fidelity runs. It estimates **507,936 raw model requests before reserve**, with a **650,000-request planning envelope** and **250–700 total GPU-hours**. All values remain subject to the measured pilot.

At the example L40S rate of $1.09/hour displayed when planning, that is approximately **$273–$763 before storage and other charges**. Record the selected live quote and spending limit before execution. One GPU fits the model; in a six-day run window at 85% scheduling utilization the planning range would require three to six independent workers. Do not interpret a capacity recommendation as a deadline guarantee. [RunPod pricing](https://www.runpod.io/pricing)

## Required pilot

Before large runs, execute 1,000 mixed requests using actual agent prompts, generated-plan schemas, reflections, mutation requests, and concurrent physics. Measure peak VRAM, completed requests per second, input/output token throughput, queue depth, p50/p95 latency, malformed outputs, action rejection, and simulator steps per wall-clock second.

Also run representative complete episodes at 8, 16, and 24 physical platforms. Establish actual requests per episode, contention, latency distributions, and whether the output cap truncates valid plans. Adjust the grammar or cap rather than silently treating truncation as success. Measure at least one realistic failure burst in which many agents request generation simultaneously.

Use these measurements to freeze the inference-latency model, search effort, token ceilings, sample size, and spending envelope. Protect the planned confirmatory evaluation when cutting development work. For measured wall-clock tests, keep the environment moving while requests are pending and report late actions.

## Persistence and reproducibility

Store source commit, container digest, model/tokenizer revisions, protocol genomes, prompts, completions, ledger events, sensor records, messages, trajectories, RNG keys, and analysis outputs on persistent storage. Preserve raw model responses separately from parsed actions. Compression and compact structured logs should keep the 100 GB allocation practical; measure the first full run's storage footprint.

RunPod network volumes persist independently of a Pod. Container disk is temporary, while ordinary volume-disk data disappear on Pod termination. Export essential artifacts as well as retaining the volume. [RunPod storage](https://docs.runpod.io/pods/storage/types)

Use ordinary separate processes with serialized messages inside the Pod for the process-in-the-loop harness. Do not assume nested Docker or Docker Compose is available. RunPod's documentation lists those limitations and restricts exposed connections to TCP and HTTP; design external access accordingly. Local simulator transport must be configured and verified separately. [RunPod Pod documentation](https://docs.runpod.io/pods/overview)

Pin seeds, but do not promise identical fresh generations across hardware and batching configurations. Preserve request/completion logs for deterministic action replay; rerun generation separately to measure stochastic variation. [vLLM reproducibility](https://docs.vllm.ai/en/latest/usage/reproducibility/)

Shared GPU inference emulates multiple local reasoning units. It does not validate on-board 8B inference, real radio performance, or disconnected physical deployment. The paper must distinguish simulated latency, measured cloud latency, and measured process behavior.
