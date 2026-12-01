"""Measured pilot accounting. Missing measurements remain missing, never zero."""
from __future__ import annotations

from collections import Counter
import math
from statistics import fmean
from .search import quantile


KINDS = {'runtime', 'reflection', 'mutation'}


def distribution(values):
    if not values:
        return {'n': 0, 'mean': None, 'p50': None, 'p95': None, 'max': None}
    if any(not isinstance(v, (int, float)) or not math.isfinite(v) or v < 0 for v in values):
        raise ValueError('finite nonnegative measurements required')
    return {'n': len(values), 'mean': fmean(values), 'p50': quantile(values, .5),
            'p95': quantile(values, .95), 'max': max(values)}


def project_workload(workload_rows, row_measurements):
    """Recompute each row using that row's measured request profile.

    A measurement supplies measured_requests, measured_gpu_seconds and, when
    the draft has a mean_calls factor, measured_mean_calls. Its source artifact
    hash must identify real pilot evidence. No global throughput is substituted
    for unmeasured mutation, probe, scaling or other profiles.
    """
    projections = []
    for row in workload_rows:
        result = {'id': row['id'], 'planning_requests': row['estimated_requests']}
        measurement = row_measurements.get(row['id'])
        if measurement is None:
            result.update(status='not_measured', projected_requests=None, projected_gpu_hours=None)
            projections.append(result)
            continue
        n, seconds = measurement['measured_requests'], measurement['measured_gpu_seconds']
        if not isinstance(n, int) or n <= 0 or not math.isfinite(seconds) or seconds <= 0:
            raise ValueError('positive actual row measurement required')
        digest = measurement.get('evidence_sha256')
        if not isinstance(digest, str) or len(digest) != 64:
            raise ValueError('row measurement evidence checksum required')
        factors = dict(row['factors'])
        if 'mean_calls' in factors:
            calls = measurement.get('measured_mean_calls')
            if calls is None or not math.isfinite(calls) or calls < 0:
                raise ValueError('row requires measured episode/probe call average')
            factors['mean_calls'] = calls
        requests = math.prod(factors.values())
        result.update(status='projected_from_measurements', projected_requests=requests,
                      projected_gpu_hours=requests * seconds / n / 3600,
                      measured_requests=n, measured_gpu_seconds=seconds,
                      evidence_sha256=digest, factors=factors)
        projections.append(result)
    complete = all(row['status'] == 'projected_from_measurements' for row in projections) and bool(projections)
    return {'rows': projections, 'complete': complete,
            'projected_llm_gpu_hours': sum(row['projected_gpu_hours'] for row in projections) if complete else None,
            'projected_requests': sum(row['projected_requests'] for row in projections) if complete else None,
            'scope': 'LLM workload only; non-generative training, retries, reserve and storage require separate accounting'}


def summarize_pilot(records, episodes, telemetry, *, workload_rows=(), quoted_usd_per_hour=None):
    """Summarize measured records; incomplete data cannot pass the pilot gate.

    Request clocks and physics telemetry must share one monotonic-clock origin.
    Actual server completions are distinct from request failures and truncated
    or semantically rejected model outputs. All attempted requests are retained.
    """
    reasons = []
    if quoted_usd_per_hour is not None and (not math.isfinite(quoted_usd_per_hour) or quoted_usd_per_hour < 0):
        raise ValueError('optional compute price must be nonnegative, or not applicable (None)')
    ids = [r['request_id'] for r in records]
    if len(ids) != len(set(ids)):
        raise ValueError('duplicate request record would double-count cost')
    if any(r.get('kind') not in KINDS for r in records):
        raise ValueError('unknown pilot request kind')
    completed = [r for r in records if r.get('status') == 'completed']
    actual = [r for r in completed if r.get('origin') == 'vllm']
    mixture = Counter(r['kind'] for r in actual)
    if len(actual) < 1000:
        reasons.append('fewer than 1000 completed actual-model requests')
    if set(mixture) != KINDS:
        reasons.append('runtime/reflection/mutation mixture incomplete')
    if len(actual) != len(completed):
        reasons.append('fixture or unverifiable completion present')
    start, end = telemetry.get('wall_start'), telemetry.get('wall_end')
    measured_wall = None
    if start is None or end is None or not math.isfinite(start) or not math.isfinite(end) or end <= start:
        reasons.append('missing valid pilot wall-clock interval')
    else:
        measured_wall = end - start
    physics = telemetry.get('physics_samples', [])
    times = [s['wall_seconds'] for s in physics]
    steps = [s['sim_steps'] for s in physics]
    if any(not math.isfinite(v) for v in times + steps) or times != sorted(set(times)) or steps != sorted(steps):
        raise ValueError('physics samples must have increasing wall times and nondecreasing cumulative steps')
    overlap = 0
    latencies, queues, inputs, outputs = [], [], [], []
    for record in actual:
        a, b = record.get('start_wall'), record.get('end_wall')
        if a is None or b is None or not math.isfinite(a) or not math.isfinite(b) or b < a:
            reasons.append('missing valid request timing')
            continue
        if measured_wall is not None and (a < start or b > end):
            reasons.append('request outside measured pilot interval')
        latencies.append(b - a)
        within = [s['sim_steps'] for s in physics if a <= s['wall_seconds'] <= b]
        overlap += len(within) > 1 and within[-1] > within[0]
        for field, values in [('queue_depth', queues), ('prompt_tokens', inputs), ('completion_tokens', outputs)]:
            value = record.get(field)
            if value is None:
                reasons.append('missing request metric: ' + field)
            else:
                values.append(value)
        cap = 1024 if record['kind'] == 'mutation' else 192
        prompt_cap = 3072 if record['kind'] == 'mutation' else 3904
        if record.get('completion_tokens', 0) > cap or record.get('prompt_tokens', 0) > prompt_cap:
            reasons.append('observed output/context cap violation requires development resolution')
        if any(field not in record for field in ('malformed', 'rejected', 'truncated')):
            reasons.append('missing syntax/admission/truncation audit')
    if overlap == 0:
        reasons.append('no measured physics advancement during pending inference')
    complete_episodes = [e for e in episodes if e.get('complete') is True and e.get('real_model') is True]
    sizes = {e['body_count'] for e in complete_episodes}
    if not {8, 16, 24} <= sizes:
        reasons.append('representative actual-model episodes at 8/16/24 bodies incomplete')
    if not any(e.get('failure_burst') is True for e in complete_episodes):
        reasons.append('simultaneous inference failure-burst episode missing')
    episode_summaries = {}
    for size in sorted(sizes):
        selected = [e for e in complete_episodes if e['body_count'] == size]
        summary = {'episodes': len(selected)}
        for field in ('requests', 'wall_seconds', 'sim_steps', 'raw_bytes'):
            if any(e.get(field) is None for e in selected):
                reasons.append('missing episode metric: ' + field)
                summary[field] = distribution([])
            else:
                summary[field] = distribution([e[field] for e in selected])
        episode_summaries[str(size)] = summary
    peak_vram = telemetry.get('peak_vram_bytes')
    if peak_vram is None or not math.isfinite(peak_vram) or peak_vram <= 0 or not telemetry.get('gpu_name'):
        reasons.append('actual GPU identity/peak VRAM missing')
    if telemetry.get('simulator_steps') is None:
        reasons.append('measured simulator throughput missing')
    elif not math.isfinite(telemetry['simulator_steps']) or telemetry['simulator_steps'] < 0:
        raise ValueError('invalid measured simulator step count')
    if any(r.get('truncated') is True for r in actual):
        reasons.append('truncation observed; grammar/output-cap resolution required')
    if not telemetry.get('installation_manifest_sha256'):
        reasons.append('model/tokenizer/server installation manifest missing')
    projection = project_workload(workload_rows, telemetry.get('row_measurements', {}))
    if not projection['complete']:
        reasons.append('row-specific model/simulator workload measurements incomplete')
    gpu_seconds = telemetry.get('allocated_gpu_seconds')
    if gpu_seconds is None:
        reasons.append('actual allocated GPU usage missing')
    elif not math.isfinite(gpu_seconds) or gpu_seconds < 0:
        raise ValueError('invalid GPU usage')
    reasons = list(dict.fromkeys(reasons))
    return {'status': 'complete' if not reasons else 'incomplete', 'incomplete_reasons': reasons,
            'feasibility_conclusion': 'not_established' if reasons else 'pilot_measured_forecast_requires_remaining_non_llm_work',
            'requests_attempted': len(records), 'requests_completed_actual_model': len(actual),
            'request_mixture': dict(mixture), 'failed_requests': len(records) - len(completed),
            'malformed_outputs': sum(bool(r.get('malformed')) for r in actual),
            'rejected_plans': sum(bool(r.get('rejected')) for r in actual),
            'truncated_outputs': sum(bool(r.get('truncated')) for r in actual),
            'latency_seconds': distribution(latencies), 'queue_depth': distribution(queues),
            'input_tokens': distribution(inputs), 'output_tokens': distribution(outputs),
            'wall_seconds': measured_wall,
            'completed_requests_per_second': len(actual) / measured_wall if measured_wall else None,
            'input_tokens_per_second': sum(inputs) / measured_wall if measured_wall and len(inputs) == len(actual) else None,
            'output_tokens_per_second': sum(outputs) / measured_wall if measured_wall and len(outputs) == len(actual) else None,
            'requests_with_measured_concurrent_physics': overlap,
            'gpu_name': telemetry.get('gpu_name'), 'peak_vram_bytes': peak_vram,
            'simulator_steps_per_second': telemetry['simulator_steps'] / measured_wall if telemetry.get('simulator_steps') is not None and measured_wall else None,
            'episodes': episode_summaries, 'allocated_gpu_seconds': gpu_seconds,
            # Legacy schema key retained for old manifests; local runs pass None.
            'selected_pod_usd_per_hour': quoted_usd_per_hour,
            'allocated_gpu_usd': gpu_seconds / 3600 * quoted_usd_per_hour if gpu_seconds is not None and quoted_usd_per_hour is not None else None,
            'workload_projection': projection}


def allocate_batch_cost(attempts, batch_gpu_seconds, quoted_usd_per_hour=None):
    """Allocate measured batch GPU duration to all attempts by declared work weights.

    Includes policy and infrastructure failures. Weights must be measured and
    supplied by the runner (e.g. request token work); the allocation rule is
    descriptive accounting, not measured per-request GPU kernel utilization.
    """
    if not attempts or batch_gpu_seconds < 0 or not math.isfinite(batch_gpu_seconds):
        raise ValueError('nonempty attempts and finite batch usage required')
    if quoted_usd_per_hour is not None and (not math.isfinite(quoted_usd_per_hour) or quoted_usd_per_hour < 0):
        raise ValueError('invalid optional compute price')
    if len({a['attempt_id'] for a in attempts}) != len(attempts):
        raise ValueError('duplicate cost attempt')
    weights = [a['allocation_weight'] for a in attempts]
    if any(not math.isfinite(w) or w < 0 for w in weights) or sum(weights) <= 0:
        raise ValueError('nonnegative measured weights with positive total required')
    total = sum(weights)
    rows = []
    for attempt in attempts:
        if attempt.get('status') not in ('completed', 'policy_failure', 'infrastructure_failure'):
            raise ValueError('all attempts must retain their terminal status')
        seconds = batch_gpu_seconds * attempt['allocation_weight'] / total
        rows.append(dict(attempt, allocated_gpu_seconds=seconds,
                         allocated_usd=seconds / 3600 * quoted_usd_per_hour if quoted_usd_per_hour is not None else None))
    return {'batch_gpu_seconds': batch_gpu_seconds,
            'batch_usd': batch_gpu_seconds / 3600 * quoted_usd_per_hour if quoted_usd_per_hour is not None else None,
            'rule': 'proportional to supplied measured work weights across all attempted episodes, including failures',
            'attempts': rows}
