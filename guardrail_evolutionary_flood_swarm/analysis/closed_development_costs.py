#!/usr/bin/env python3
"""Aggregate the explicit closed development inventory, without recounting fit data.

This is a cut-off inventory, not a meter of total server lifetime or host energy.
Later live runs must be added only after their closed audit is available.
"""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
inputs = {}
rows = []

def load(name):
    path = ROOT / 'data/manifests' / name
    inputs[str(path.relative_to(ROOT))] = hashlib.sha256(path.read_bytes()).hexdigest()
    return json.loads(path.read_text())

def add(name, source, calls, seconds, joules, detail):
    assert calls >= 0 and seconds >= 0 and joules >= 0
    rows.append(dict(stage=name, source=source, physical_model_calls=calls,
                     allocated_gpu_seconds=seconds, board_energy_joules=joules,
                     scope=detail))

name = 'local_pilot_analysis.json'; d = load(name)
cost = d['observed_cost_all_included_attempts']
add('historical_serving_and_seven_failed_episodes', name,
    sum(r['requests'] for r in d['practical_table']), cost['allocated_gpu_seconds'],
    cost['device_energy_joules'], 'Nine disjoint historical intervals; includes mixed 10/1000 workloads and all seven failed generative episodes.')
for revision in ('v3', 'v4'):
    name = f'private_plan_{revision}_qualification_audit.json'; d = load(name)
    metrics = [e['metrics'] for e in d['episodes']]
    add(f'{revision}_qualification', name, sum(m['model_requests'] for m in metrics),
        sum(m['gpu_seconds'] for m in metrics), sum(m['gpu_energy_joules'] for m in metrics),
        'Two complete qualification episodes. The v4 responses later reused for latency fitting are counted only here.')
name = 'schema_isolation_development.json'; d = load(name)
add('schema_isolation', name, d['model_http_attempts'], d['allocated_gpu_seconds'], d['gpu_energy_joules'], 'Ten diagnostic model calls, including all contract-invalid outputs; no task execution.')
name = 'panel_integration_independent_audit.json'; d = load(name)
add('mutation_rollout_probe_integration', name, d['total_model_requests_including_mutation'], d['total_allocated_gpu_seconds'], d['total_gpu_energy_joules'], 'One identity mutation plus four ordinary and four probe runs. Inherited pending responses are not recounted.')
name = 'gateway_503_v4_audit.json'; d = load(name)
assert d['physical_model_requests'] + d['injected_503'] == d['http_attempts']
add('controlled_gateway_outage', name, d['physical_model_requests'], d['gpu_seconds'], d['board_energy_joules'], '96 HTTP attempts: 32 physical model forwards and 64 injected 503 responses. Injected failures remain in the measured allocation and energy.')
name = 'process_fidelity_v4_audit.json'; d = load(name)['total_live_costs']
add('four_live_process_cases', name, d['requests'], d['gpu_seconds'], d['gpu_energy_joules'], 'Four fresh direct/process cases; recorded replays and independent audits make no model calls.')
for name in ('mutation_v2_independent_audit.json', 'mutation_delta_v3_independent_audit.json', 'mutation_exploration_v4_independent_audit.json'):
    d = load(name)
    add(name.removesuffix('_independent_audit.json'), name, d['model_requests'], d['allocated_gpu_seconds'], d['gpu_energy_joules'], 'All 24 outputs charged, including identities, invalid proposals and cosmetic edits. Typed diversity gate failed.')
name = 'latency_kernel_v1_audit.json'; d = load(name)
supplements = [s for s in d['sources'] if '/latency_supplement_v1/' in s['directory']]
assert len(supplements) == 1
s = supplements[0]
add('latency_service_supplement', name, s['physical_calls'], s['allocated_gpu_seconds'], s['gpu_energy_joules'], '160 additional service calls only. The other 180 fit responses belong to v4 qualification above. Allocation uses collector window, not the inner request-stage stopwatch.')
assert len({r['stage'] for r in rows}) == len(rows) == 11
result = dict(schema=1, status='closed_inventory_through_sampling_mutation_v4',
              confirmatory=False, physical_calls_by_this_analysis=0, stages=rows,
              totals={k:sum(r[k] for r in rows) for k in ('physical_model_calls','allocated_gpu_seconds','board_energy_joules')},
              excluded=['Active 24-case timing panel and all later GPU stages.', 'CPU-only conventional tuning, MAPPO training, native checks, replays, audits and rendering: no model calls; host CPU costs are reported separately.', 'Unobserved server setup/idle and any work outside these explicit intervals: unknown, not zero.'],
              interpretation='Sum of disjoint stage allocation windows on the selected RTX GPU, not active kernel time. Device-wide measured board energy excludes host electricity. This inventory is not a task-performance or method comparison.',
              input_sha256=inputs,
              analysis_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
assert result['totals']['physical_model_calls'] == 2986
out = ROOT / 'data/manifests/closed_development_costs_through_v4.json'
out.write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result['totals'], indent=2))
