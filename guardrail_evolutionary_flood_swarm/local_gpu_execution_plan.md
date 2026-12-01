# Local GPU execution plan for the generative swarm study

> December 1 measured update: pinned local BF16 serving and the 1,000-request workload have run. All seven live generative episodes completed zero tasks. Current measurements, limitations and stopped-server state are in [progress.md](progress.md); the full study forecast and protocol freeze remain incomplete. The plan below remains a prospective execution contract, not a claim that all gates passed.

Updated December 1, 2026. Use the locally connected **NVIDIA RTX 5000 Ada Generation 32 GB**. This replaces the previous remote execution plan. Read [progress.md](progress.md) for implemented work and [simulation_compute_plan.md](simulation_compute_plan.md) for the scientific workload. No new experiments were run during this hardware migration.

## Verified hardware and device selection

Host-level `nvidia-smi` reported the RTX 5000 with **32,760 MiB VRAM** and driver **590.48.01**. It also reported a **Quadro T2000 with 4,096 MiB**. Select the RTX 5000 explicitly; do not use the Quadro or assume GPU index zero is the research device. NVIDIA's specification lists 32 GB for this Ada model. [NVIDIA specifications](https://www.nvidia.com/en-us/products/workstations/rtx-5000/)

Run this read-only inspection from the repository root:

```bash
bash guardrail_evolutionary_flood_swarm/scripts/inspect_local_gpu.sh
```

Discover the RTX 5000 UUID from the current device inventory and pass only that UUID through `CUDA_VISIBLE_DEVICES` for model and training processes. Within a process exposing one GPU, CUDA device zero is the selected RTX 5000. Device ordering may change after reboot. Preserve desktop activity and unrelated workloads.

The sandboxed query failed while the permitted host-level query succeeded. If the same distinction occurs in another session, use its permitted host execution path. Do not infer that the driver is broken or reinstall it from a sandbox-only failure. Hardware visibility does not establish PyTorch/vLLM compatibility or successful model execution.

## Initial 32 GB configuration

| Component | Initial pilot setting |
| --- | --- |
| Model | One pinned Qwen/Qwen3-8B instance, BF16, frozen weights; private context per logical agent. |
| Environment | Project-local virtual environment or an existing compatible local container; pin actual dependencies after validation. No system-wide installation required. |
| Serving | Loopback only, initially `127.0.0.1:8000`; confirm the port is available. |
| Context | 4,096 total prompt-plus-output tokens; runtime prompt at most 3,904 with 192 output; mutation prompt at most 3,072 with 1,024 output. |
| Generation | Non-thinking mode; initial temperature 0.7, top-p 0.8, top-k 20; freeze after pilot. |
| Concurrency | Two requests initially; try one if memory is tight, and test four only after measured headroom. Agents waiting for inference retain separate queues. |
| Memory | Initial vLLM utilization 0.70 of total selected-device memory, subject to actual free VRAM. This is a provisional server allocation, not measured usage or 70% of free memory. |
| Simulation | CPU physics initially; small GPU batches only after profiling. Do not run memory-heavy MAPPO training alongside the model server. |
| Team budgets | Preserve the registered request/token ceilings; descendants do not expand physical or inference resources. |

The model card lists approximately 8.2 billion parameters: BF16 parameter storage alone is roughly 16.4 GB decimal, before KV cache, activations, graph capture and server overhead. This supports trying BF16 on 32 GB; it does not guarantee every batch/context configuration fits. [Qwen model card](https://huggingface.co/Qwen/Qwen3-8B)

Use controls documented for the installed pinned vLLM version. On memory failure, stop only this project's failed process, reduce concurrent sequences and batched prefill, test eager execution to reduce graph-capture overhead, and keep physics on CPU. Increase the memory fraction only after verifying genuine free headroom. Do not silently shrink context, change model or quantize only one method. If quantization becomes necessary, treat it as a documented development decision, apply the same precision to compared generative methods, rerun the pilot, and freeze the setting before test access. [vLLM engine configuration](https://docs.vllm.ai/en/latest/configuration/engine_args/)

## Pilot and one-GPU scheduling

Continue the existing prototype instead of rebuilding it. First validate the installed CUDA/PyTorch environment, load pinned weights, and execute one complete real generative episode. Then run the planned 1,000-request mixed pilot, including runtime plans, mutations, failure bursts and concurrent physics. Measure peak VRAM, actual calls/tokens, queue depth, p50/p95 latency, truncation/rejection, simulator rate and full episodes at 8/16/24 bodies.

Run model serving together with its generative search/evaluation clients on the single RTX 5000; schedule MAPPO training and other memory-heavy GPU stages separately. CPU data preparation and analysis may overlap if they do not compromise the measured runtime. Record and control background load during timing tests. A software swarm can have many agents sharing one model; it does not require a separate GPU per agent.

Keep the 507,936-request subtotal and 650,000-request planning envelope until a prospective protocol revision changes the scientific matrix. The old 250–700 GPU-hour range is only a sensitivity scenario: it was not measured on this GPU. At 85% usable time, those hypothetical totals would occupy approximately 12.3–34.3 days on one GPU. Recompute feasibility from actual row-specific measurements and the remaining ICAISC deadline; do not assume the complete matrix fits six days.

Use measured GPU allocation time and elapsed time as primary compute measures. Optional historical rental-price fields remain null/not applicable for local runs. Do not substitute an invented hourly price or interpret missing energy measurements as zero electricity cost. Report measured electrical energy separately from normalized simulated platform energy, and calculate money only with a stated tariff.

## Storage, provenance, and Git

Keep the working directory at `/home/meow/Documents/repos/ICAISC2027` and all project-specific work within `guardrail_evolutionary_flood_swarm/`. Check actual free disk before downloads. Use ignored project directories such as `models/`, `cache/`, `.venv/`, `work/`, `runs/` and `checkpoints/`; configure model and package caches accordingly rather than scattering project artifacts through the machine. Measure storage growth after the pilot and back up essential evidence to a verified user-approved location.

Commit code, tests, configurations, frozen protocols, compact summaries/manifests, selected publication figures and manuscript sources. Preserve raw prompts/responses, trajectories and checkpoints outside Git with checksums and paths in tracked manifests. Ignoring files prevents Git growth but does not save local disk space; monitor both. Retain failed-run evidence. Preserve historical source hashes and run records rather than retroactively making them describe changed code.

Work directly on `main`, make focused verified commits, and do not create branches/worktrees or push. No SSH, remote model endpoint, cloud rental, or additional GPU provisioning is part of this execution plan.

## Fidelity and manuscript implications

Calibrate inference timing from this local GPU. A simulated inference-gateway failure remains a useful experimental condition; it does not require an actual cloud service. Local model serving emulates independent agent reasoning and does not validate onboard 8B deployment. Keep logical state private and physics asynchronous while requests wait.

The next session must finish the outstanding methods, probes, baseline training, independent-engine/process validation and confirmatory runs described in [progress.md](progress.md). Preserve the four rich figure/two-table submission plan, equations, algorithms and falsifiable claims. Hardware migration alone supplies no scientific result.
