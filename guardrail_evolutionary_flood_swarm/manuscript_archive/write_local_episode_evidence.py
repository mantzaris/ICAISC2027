#!/usr/bin/env python3
"""Retain the first two live development failures as measured, versioned evidence."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / 'data/manifests/local_episode_preliminary_audit.json'
data = json.loads(source.read_text())
if data.get('confirmatory') is not False:
    raise ValueError('live development evidence must remain nonconfirmatory')
run_ids = ['episode-n8-healthy-seed100-attempt0', 'episode-n8-healthy-seed100-attempt1']
by_id = {row['run_id']: row for row in data['episodes']}
rows = [by_id[run_id] for run_id in run_ids]
sha = lambda path: hashlib.sha256(path.read_bytes()).hexdigest()
for row in rows:
    if not row['complete_180s_physics'] or row['body_count'] != 8 or row['valid_tasks'] != 0:
        raise ValueError('historical initial-interface interpretation changed')
    location = Path(row['provenance']['directory'])
    if sha(location / 'manifest.json') != row['provenance']['manifest_sha256']:
        raise ValueError('historical run manifest changed')
    for name in ['metrics.json', 'telemetry.json', 'events.jsonl.gz', 'trajectories.jsonl.gz']:
        if sha(location / name) != row['provenance']['artifact_sha256'][name]:
            raise ValueError('historical measured input changed: ' + name)
    if any(value != 0 for value in row['sampled_travel_distance_m'].values()):
        raise ValueError('initial interface displacement interpretation changed')
first, second = rows
calls = sum(row['model_requests'] for row in rows)
inputs = sum(row['prompt_tokens'] for row in rows)
outputs = sum(row['completion_tokens'] for row in rows)
seconds = sum(row['telemetry']['allocated_gpu_seconds'] for row in rows)
energy = sum(row['telemetry']['counter_energy_joules'] for row in rows)
text = (f'The first two 180-second eight-body revisions share one healthy development world. '
        f'Attempt 0 issued {first["model_requests"]} requests and admitted {first["admitted_plans"]} plans; '
        f'attempt 1 issued {second["model_requests"]} and admitted {second["admitted_plans"]}. '
        'Neither recorded displacement or a valid task. Invalid arguments, unavailable references, '
        'and stale plans exposed interface and timing failures. Their calls, failed behavior, and '
        'measured costs remain in the final audited development set below; they are not independent replicates.\n')
(ROOT / 'manuscript/local_episode_checks.tex').write_text(text)
provenance = {'status': 'first_two_live_development_interface_failures', 'confirmatory': False,
              'source': str(source.relative_to(ROOT)), 'source_sha256': sha(source),
              'analysis_source_sha256_at_audit': data['analysis_source_sha256'],
              'selected_run_ids': run_ids,
              'run_provenance': [row['provenance'] for row in rows],
              'aggregations': {'requests': 'sum selected episodes.model_requests',
                               'input_tokens': 'sum selected episodes.prompt_tokens',
                               'output_tokens': 'sum selected episodes.completion_tokens',
                               'allocation_seconds': 'sum selected episodes.telemetry.allocated_gpu_seconds',
                               'board_energy_joules': 'sum selected episodes.telemetry.counter_energy_joules'}}
(ROOT / 'manuscript/local_episode_evidence_provenance.json').write_text(json.dumps(provenance, indent=2) + '\n')
