#!/usr/bin/env python3
"""Generate measured serving facts without promoting a workload to study feasibility."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'data/manifests/local_mixed_pilot_audit.json'
data = json.loads(source.read_text())
if data.get('confirmatory') is not False:
    raise ValueError('mixed serving evidence must remain development-only')
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
if sha(Path(data['full_analysis_path'])) != data['full_analysis_sha256']:
    raise ValueError('independent pilot audit input changed')
rows = [row for row in data['mixed_runs'] if row['run_id'] == data['primary_mixed_run_id']]
if len(rows) != 1:
    raise ValueError('primary serving run must be unique')
row = rows[0]
location = Path(row['provenance']['directory'])
if sha(location / 'manifest.json') != row['provenance']['manifest_sha256']:
    raise ValueError('primary serving run manifest changed')
for name, expected in row['provenance']['artifact_sha256'].items():
    if sha(location / name) != expected:
        raise ValueError('primary serving artifact changed: ' + name)
kinds = row['requests']
if {kind: item['completed'] for kind, item in kinds.items()} != {'runtime': 800, 'reflection': 100, 'mutation': 100}:
    raise ValueError('serving mixture changed; revise prose')
if row['completed_actual_requests'] != 1000 or row['requests_with_measured_concurrent_physics'] != 1000:
    raise ValueError('serving count/physics-overlap interpretation changed')
if row['actual_attempts'] != 1000 or any(item['failed'] for item in kinds.values()) or any(kinds[kind]['reported_rejected'] for kind in ['runtime', 'mutation']):
    raise ValueError('transport/runtime/mutation outcome changed; revise prose')
tokens_in = sum(item['known_prompt_tokens_all_attempts'] for item in kinds.values())
tokens_out = sum(item['known_completion_tokens_all_attempts'] for item in kinds.values())
telemetry = row['telemetry']
latencies = ', '.join(f'{kinds[kind]["end_to_end_seconds"]["p95"]:.2f}' for kind in ['runtime', 'reflection', 'mutation'])
text = (f'The completed mixed serving workload contains 800 runtime-plan, 100 reflection, and 100 genome-mutation '
        f'requests. All 1,000 received actual responses while measured physics advanced. The run consumed '
        f'{tokens_in:,} prompt and {tokens_out:,} output tokens over {telemetry["allocated_gpu_seconds"]:.3f} '
        f'observed allocation seconds, with {telemetry["counter_energy_joules"]/1000:.3f} kJ of selected-board '
        f'counter energy. Sampled device-wide peak memory was {telemetry["peak_vram_bytes"]/1024**3:.3f} GiB. '
        f'Request end-to-end p95 latencies were {latencies} seconds for runtime, reflection, and mutation '
        'respectively; server-internal queue latency was not separately measured.\n\n'
        f'Transport completed without errors. The independent reflection validator rejected '
        f'{kinds["reflection"]["reported_rejected"]} outputs, including '
        f'{kinds["reflection"]["truncated"]} truncated response; runtime and mutation validation reported '
        'no rejection in this workload. Validation covers structural, length, and reference rules, '
        'not only JSON syntax, and is not actor-plan admission or useful task execution. '
        f'The driver reused {row["context_pool_size"]} earlier-episode contexts; prefix-cache reuse may make '
        'this workload optimistic for novel search/probe prompts. Thus the 1,000-request count is complete, '
        'but reflection truncation, burst coverage, and missing row-specific profiles leave the broader '
        'feasibility gate open. No full-study GPU-hour forecast follows.\n')
(ROOT / 'manuscript/mixed_pilot_checks.tex').write_text(text)
provenance = {'status': 'completed_1000_request_workload_broader_pilot_gate_incomplete', 'confirmatory': False,
              'source': str(source.relative_to(ROOT)), 'source_sha256': sha(source),
              'primary_run_id': row['run_id'], 'runtime_source_manifest_sha256': row['runtime_source_manifest_sha256'],
              'analysis_source_sha256_at_audit': data['analysis_source_sha256'],
              'provenance': row['provenance'],
              'aggregations': {'input_tokens': 'sum requests.*.known_prompt_tokens_all_attempts',
                               'output_tokens': 'sum requests.*.known_completion_tokens_all_attempts',
                               'p95_latency_order': ['runtime', 'reflection', 'mutation'],
                               'memory_units': 'peak_vram_bytes / 2**30'}}
(ROOT / 'manuscript/mixed_pilot_evidence_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')
