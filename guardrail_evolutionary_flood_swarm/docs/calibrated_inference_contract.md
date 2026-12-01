# Explicit virtual inference clock, revision 1

This adapter changes the **modeled availability** of actual model output. It does not synthesize policies, discard failed responses, reduce actual token accounting, or claim real-time deployment. The ordinary wall-clock mode and non-generative reference phase order remain unchanged. No GPU/model call is made by kernel fitting or unit tests.

The prospective algorithm and fit scope are pinned in `configs/calibrated_inference_v1.json`. The two v4 qualification worlds (seeds 100 and 2001) are development fit sources, never validation worlds. The pinned serving installation, model/tokenizer revisions, exact prompt/compiler bytes, two workers, sampler, 4096 context and 192 output cap must agree. The fitting tool verifies terminal manifests and raw stream checksums. It retains all compatible completed HTTP responses, including rejected or truncated proposals. Transport failures are enumerated, not fabricated as service samples. Every bucket needs 20 observations; missing coverage raises before HTTP dispatch. This rule was fixed before fitting; there is no fallback to a neighboring bucket.

```
PYTHONPATH=src .venv/bin/python scripts/fit_latency_kernel.py \
  --run work/private_plan_v4/qualification-seed100-attempt0 \
  --run work/private_plan_v4/qualification-seed2001-attempt0 \
  --out work/private_plan_v4/latency_kernel_v1.json
```

Paths above are illustrative inputs to be verified against actual terminal manifests. The tool requires both fixed fit worlds and writes an immutable kernel. Its compact canonical SHA-256, source manifest/raw checksums, installation identity, record references and fitter/spec source hashes travel with the kernel. No measured kernel is shipped by the implementation itself.

Service means worker `end_wall - dispatch_wall`, including its tokenizer/schema preparation and HTTP/server response processing. Observed worker queue `dispatch_wall - start_wall` remains separately auditable. The virtual two-server scheduler uses service alone, so it does not add measured queue delay a second time. At submission it counts the **known private prompt** and chooses an empirical service sample using kernel hash, scheduler seed, request ID and prompt bucket. It never sees future completion text, output token count, task success, evaluator truth, or fault schedule. Candidate genome affects the actual prompt and its known length; the kernel does not pretend prompt size captures all schema complexity or caching effects.

A server releases at its raw sampled completion time. Admission is separately rounded upward to a simulation tick, with 1e-10 tolerance only for floating-point boundary arithmetic. Physics continues every tick while the request is pending. At the due tick, the engine waits computationally if the real future has not completed. This waiting contributes actual allocation time and a lifecycle record; it never moves the registered logical availability. An error is classified once at the same logical boundary. Pending responses after horizon are collected and metered by terminal drain without executing.

`zero_latency_diagnostic` assigns availability at submission time. Its additional post-submission phase admits only. The new plan executes at the next ordinary actuator phase, preserving one primitive per actor per tick and common actuator/sensor budgets. This remaining actuation granularity is not called inference delay.

## Integration

```python
from gprme.timing import EmpiricalLatencyKernel, CalibratedBackend
from gprme.inference_journal import CompletionJournal, JournaledBackend
from gprme.engine import Engine

kernel = EmpiricalLatencyKernel.read(kernel_path, expected_kernel_sha256)
transport = VLLMBackend(...)  # real pinned backend, two workers
virtual = CalibratedBackend(transport, mode='calibrated', kernel=kernel,
                            seed=world.seed, prompt_token_counter=transport.context_token_counter,
                            dt=world.dt, verified_installation=fresh_verify_installation_receipt)
journal = CompletionJournal(fresh_inference_journal_path)
backend = JournaledBackend(virtual, journal, branch_id)
engine = Engine(world, backend, timing_mode='calibrated',
                context_token_counter=transport.context_token_counter)
```

For a real transport, the adapter requires the fresh receipt from `verify_installation`. It rechecks the installation file bytes against that receipt and requires every measured kernel source to have the identical installation SHA. The SHA is also bound into the backend snapshot contract. A server/installation change therefore requires explicit compatible evidence; it cannot silently reuse a kernel. The original process verifier remains responsible for live PID/model attestation.

The wrapper order matters: the outer journal calls `prepare_submission` before persisting an immutable dispatch and before the actual query. The dispatch pins kernel, due time, sampled service, queue delay, selected server and its release state. Completion seals retain original raw completion wall stamps while preserving assigned virtual availability. A snapshot separately preserves the complete scheduler state, prepared/submitted IDs and prior timing records. An inherited pending request reads the same seal, costs no additional HTTP query, and consumes its usage once in each counterfactual resource state. Each branch owns its fresh backend; no branch closes another's transport. Unknown unsealed work after crash remains blocked; there is no retry-by-reconstruction.

A fit alone leaves `latency_calibrated=False`. Metrics identify the timing mode, kernel hash, measured-fit status, actual wall allocation and tokens. Twelve separately fixed disjoint worlds require paired wall/calibrated validation before claiming calibrated fidelity. No acceptance threshold is chosen retrospectively in this implementation. Prefix caching, candidate-specific schema complexity, service correlations, physical contention and extrapolation beyond observed prompt sizes remain explicit model limitations. The present fit supports direct VLLM only; a spawned-process/IPC transport needs its own contract and evidence.

The tests use named synthetic CPU future fixtures and temporary synthetic manifests. Their samples, wall stamps and token values are test inputs, never GPU measurements or paper result rows. A synthetic kernel is refused by an actual non-fixture transport.
