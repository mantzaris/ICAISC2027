#!/usr/bin/env python3
"""Independently audit actual local development runs and prepare figure inputs.

No confirmatory hypothesis or row-specific workload forecast is inferred here.
Input manifests and all listed artifacts must verify before outputs are written.
"""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import json
import math
from pathlib import Path
import statistics

from gprme.schema import compile_genome, compile_plan, canonical
from gprme.telemetry import summarize_samples

PROJECT = Path(__file__).resolve().parents[1]
KINDS = ('runtime', 'reflection', 'mutation')


class AuditError(ValueError):
    pass


def sha256(path):
    result = hashlib.sha256()
    with Path(path).open('rb') as stream:
        for block in iter(lambda: stream.read(1024*1024), b''):
            result.update(block)
    return result.hexdigest()


def read_json(path):
    with Path(path).open() as stream:
        return json.load(stream)


def read_records(path):
    records = []
    with Path(path).open() as stream:
        for line_number, line in enumerate(stream, 1):
            try:
                value = json.loads(line)
            except json.JSONDecodeError as error:
                raise AuditError(f'invalid/truncated record {path}:{line_number}') from error
            if not isinstance(value, dict):
                raise AuditError(f'non-object record {path}:{line_number}')
            records.append(value)
    return records


def verify_directory(directory):
    directory = Path(directory).resolve()
    manifest_path = directory/'manifest.json'
    manifest = read_json(manifest_path)
    if manifest.get('status') in (None, 'running') or manifest.get('confirmatory') is not False:
        raise AuditError('only terminal explicitly nonconfirmatory runs can be analyzed')
    artifacts = manifest.get('artifact_sha256', {})
    if not artifacts:
        raise AuditError('artifact checksums are absent')
    for name, expected in artifacts.items():
        path = directory/name
        if path.resolve().parent != directory:
            raise AuditError('artifact path is not a direct child of its run directory')
        if not path.is_file() or sha256(path) != expected:
            raise AuditError(f'artifact checksum mismatch: {path}')
    if manifest.get('installation_sha256'):
        if sha256(directory/'installation.json') != manifest['installation_sha256']:
            raise AuditError('pinned installation checksum mismatch')
    return manifest, {'directory': str(directory), 'manifest_sha256': sha256(manifest_path),
                      'artifact_sha256': artifacts, 'source_sha256': manifest.get('source_sha256', manifest.get('source_file_sha256')),
                      'status': manifest['status']}


def describe(values):
    values = sorted(values)
    if not values:
        return {'n': 0, 'mean': None, 'p50': None, 'p95': None, 'max': None, 'sum': None}
    if any(not isinstance(x, (int, float)) or not math.isfinite(x) or x < 0 for x in values):
        raise AuditError('nonfinite or negative measured value')
    def quantile(q):
        index = q*(len(values)-1)
        low = math.floor(index)
        return values[low]+(values[min(low+1, len(values)-1)]-values[low])*(index-low)
    return {'n': len(values), 'mean': statistics.fmean(values), 'p50': quantile(.5),
            'p95': quantile(.95), 'max': values[-1], 'sum': sum(values)}


def _unique(records, label):
    result = {}
    for record in records:
        rid = record['request_id']
        if rid in result:
            raise AuditError(f'duplicate {label} request ID: {rid}')
        result[rid] = record
    return result


def _reflection(raw, context):
    value = json.loads(raw)
    if not isinstance(value, dict) or set(value) != {'summary', 'evidence_ids', 'task_ids'}:
        raise ValueError('invalid reflection fields')
    if not isinstance(value['summary'], str) or len(value['summary']) > 320:
        raise ValueError('invalid reflection summary')
    for key, field in [('evidence_ids', 'observations'), ('task_ids', 'tasks')]:
        known = {item['id'] for item in context[field]}
        if not isinstance(value[key], list) or len(value[key]) > 8 or any(not isinstance(x, str) or x not in known for x in value[key]):
            raise ValueError('invalid reflection reference')


def audit_requests(records, lifecycle, *, runtime_terminal=None, run_id='', scope='mixed'):
    """Use raw HTTP response usage as an independent request/token source."""
    by_id = _unique(records, 'terminal')
    terminals = _unique(runtime_terminal or [], 'runtime terminal')
    submitted = _unique([r for r in lifecycle if r['event'] == 'submitted'], 'submitted')
    dispatch = _unique([r for r in lifecycle if r['event'] == 'dispatch_intent'], 'dispatch')
    if set(by_id) != set(submitted):
        raise AuditError('submitted and terminal request IDs differ')
    if not set(dispatch) <= set(by_id) or not set(terminals) <= set(by_id):
        raise AuditError('orphan dispatch or runtime terminal request')
    rows, generated = [], Counter()
    for rid, record in by_id.items():
        if record.get('origin') != 'vllm':
            raise AuditError('fixture/unverified origin cannot become actual pilot evidence')
        kind = record.get('kind', 'runtime')
        if kind not in KINDS:
            raise AuditError('unknown request kind')
        if runtime_terminal is not None and kind == 'runtime' and rid not in terminals:
            raise AuditError('runtime mixed request lacks its raw terminal record')
        terminal = terminals.get(rid, record)
        start, end = record['start_wall'], record['end_wall']
        if not math.isfinite(start) or not math.isfinite(end) or end < start:
            raise AuditError('invalid request clock interval')
        dispatched = dispatch.get(rid, {}).get('monotonic')
        worker = terminal.get('dispatch_wall')
        if dispatched is not None and not start <= dispatched <= end:
            raise AuditError('HTTP dispatch outside request interval')
        if worker is not None and not start <= worker <= end:
            raise AuditError('worker dispatch outside request interval')
        row = {'run_id': run_id, 'scope': scope, 'request_id': rid, 'kind': kind,
               'status': record['status'], 'server_request': bool(record.get('server_request')),
               'start_wall': start, 'end_wall': end, 'end_to_end_seconds': end-start,
               'worker_queue_seconds': worker-start if worker is not None else None,
               'pre_http_seconds': dispatched-start if dispatched is not None else None,
               'http_elapsed_seconds': end-dispatched if dispatched is not None else None,
               'prompt_tokens': None, 'completion_tokens': None, 'usage_known': False, 'truncated': None,
               'validator_rejected': None, 'independent_validation_rejected': None, 'reported_rejected': record.get('rejected'),
               'output_cap_violated': None, 'prompt_cap_violated': None,
               'outstanding_requests': record.get('queue_depth')}
        if record['status'] == 'completed':
            if not row['server_request'] or dispatched is None:
                raise AuditError('completed response lacks actual HTTP dispatch accounting')
            envelope = terminal.get('response')
            if not isinstance(envelope, dict):
                raise AuditError('completed request lacks raw HTTP response')
            usage, choice = envelope['usage'], envelope['choices'][0]
            for field in ('prompt_tokens', 'completion_tokens'):
                value = usage[field]
                if type(value) is not int or value < 0 or value != record.get(field) or value != terminal.get(field):
                    raise AuditError('raw response/terminal token count mismatch')
                row[field] = value
            raw = choice['message']['content']
            if 'raw' in record and record['raw'] != raw:
                raise AuditError('copied response text differs from raw HTTP envelope')
            truncated = choice['finish_reason'] != 'stop'
            if bool(record.get('truncated')) != truncated or bool(terminal.get('truncated')) != truncated:
                raise AuditError('recorded truncation disagrees with server finish reason')
            invalid = False
            try:
                if kind == 'runtime':
                    plan = compile_plan(raw)
                    generated.update(step['op'] for step in plan['steps'])
                elif kind == 'mutation':
                    compile_genome(raw)  # Structural check; canonical-token cap remains runner audit.
                else:
                    _reflection(raw, submitted[rid]['context'])
            except (ValueError, TypeError, KeyError):
                invalid = True
            if invalid and not record.get('malformed'):
                raise AuditError('independent grammar/reference failure absent from recorded audit')
            if kind != 'mutation' and invalid != bool(record.get('malformed')):
                raise AuditError('recorded grammar/reference audit disagrees with independent parser')
            output_cap = 1024 if kind == 'mutation' else 192
            row.update(usage_known=True, truncated=truncated, validator_rejected=bool(record.get('malformed')), independent_validation_rejected=invalid,
                       output_cap_violated=row['completion_tokens'] > output_cap,
                       prompt_cap_violated=row['prompt_tokens'] > 4096-output_cap)
        elif isinstance(terminal.get('response'), dict):
            # A client/parser failure after a server response still consumed the
            # server-reported tokens. Unknown timeout usage remains unknown.
            usage = terminal['response'].get('usage', {})
            if all(type(usage.get(k)) is int and usage[k] >= 0 for k in ('prompt_tokens', 'completion_tokens')):
                row.update(prompt_tokens=usage['prompt_tokens'], completion_tokens=usage['completion_tokens'], usage_known=True)
                for field in ('prompt_tokens', 'completion_tokens'):
                    if field in record and record[field] != usage[field]:
                        raise AuditError('failed request copied usage disagrees with server response')
        rows.append(row)
    return rows, dict(generated)


def summarize_requests(rows):
    result = {}
    for kind in KINDS:
        selected = [r for r in rows if r['kind'] == kind]
        completed = [r for r in selected if r['status'] == 'completed']
        result[kind] = {'attempts': len(selected), 'completed': len(completed),
                        'server_requests': sum(r['server_request'] for r in selected),
                        'failed': len(selected)-len(completed),
                        'server_requests_with_unknown_usage': sum(r['server_request'] and not r['usage_known'] for r in selected),
                        'known_prompt_tokens_all_attempts': sum(r['prompt_tokens'] or 0 for r in selected),
                        'known_completion_tokens_all_attempts': sum(r['completion_tokens'] or 0 for r in selected),
                        'truncated': sum(bool(r['truncated']) for r in completed),
                        'validator_rejected': sum(bool(r['validator_rejected']) for r in completed),
                        'independent_validation_rejected': sum(bool(r['independent_validation_rejected']) for r in completed),
                        'reported_rejected': sum(bool(r['reported_rejected']) for r in completed),
                        'output_cap_violations': sum(bool(r['output_cap_violated']) for r in completed),
                        'prompt_cap_violations': sum(bool(r['prompt_cap_violated']) for r in completed)}
        for field in ('end_to_end_seconds', 'worker_queue_seconds', 'pre_http_seconds',
                      'http_elapsed_seconds', 'prompt_tokens', 'completion_tokens', 'outstanding_requests'):
            result[kind][field] = describe([r[field] for r in completed if r[field] is not None])
    return result


def audit_events(events, metrics):
    attempted = [e for e in events if e['kind'] == 'request_attempted']
    if len({e['request_id'] for e in attempted}) != len(attempted):
        raise AuditError('duplicate attempted request event')
    if len(attempted) != metrics['decision_requests']:
        raise AuditError('event/metric request count mismatch')
    admitted, with_execution, active = {}, set(), {}
    primitives, rejection_reasons, event_counts = Counter(), Counter(), Counter()
    for event in events:
        kind = event['kind']; event_counts[kind] += 1
        if kind == 'plan_admitted':
            rid = event['request_id']
            if rid in admitted:
                raise AuditError('plan admitted more than once')
            admitted[rid] = event['plan']
            active[event['agent']] = rid
        elif kind == 'plan_rejected':
            active.pop(event['agent'], None)
            rejection_reasons[event['reason']] += 1
        elif kind == 'primitive_executed':
            if event['agent'] not in active:
                raise AuditError('primitive execution lacks prior admitted plan')
            with_execution.add(active[event['agent']]); primitives[event['op']] += 1
    if not set(admitted) <= {e['request_id'] for e in attempted}:
        raise AuditError('admitted plan lacks request event')
    if event_counts['plan_rejected'] != metrics['plan_rejections']:
        raise AuditError('event/metric plan rejection count mismatch')
    if len({e['task'] for e in events if e['kind'] == 'valid_task'}) != event_counts['valid_task']:
        raise AuditError('duplicate completed-task event')
    if event_counts['valid_task'] != metrics['valid_tasks']:
        raise AuditError('event/metric completed task count mismatch')
    return {'issued_requests': len(attempted), 'admitted_plans': len(admitted),
            'plans_with_completed_primitive': len(with_execution),
            'completed_primitive_counts': dict(primitives),
            'admitted_primitive_counts': dict(Counter(step['op'] for plan in admitted.values() for step in plan['steps'])),
            'rejection_reasons': dict(rejection_reasons), 'event_counts': dict(event_counts)}


def audit_telemetry(samples, reported):
    result = summarize_samples(samples, reported['wall_start'], reported['wall_end'])
    if result['measurement_origins'] != ['nvml']:
        raise AuditError('actual NVML measurements required for development figure')
    for key in ('peak_vram_bytes', 'allocated_gpu_seconds', 'gpu_energy_joules', 'energy_method', 'gpu_uuid'):
        if result[key] != reported.get(key):
            raise AuditError('raw/reported telemetry mismatch: '+key)
    result['power_estimate_interval_count'] = len(result.pop('power_estimate_intervals'))
    return result


def _require_artifacts(manifest, names):
    for name in names:
        if name not in manifest['artifact_sha256']:
            raise AuditError('required artifact not covered by checksum: '+name)


def analyze_episode(directory):
    directory = Path(directory).resolve()
    manifest, provenance = verify_directory(directory)
    names = ['metrics.json', 'events.stream.jsonl', 'model_raw.stream.jsonl',
             'model_lifecycle.stream.jsonl', 'telemetry.stream.jsonl', 'telemetry.json',
             'trajectories.stream.jsonl', 'completions.stream.jsonl']
    _require_artifacts(manifest, names)
    if not manifest.get('model_revision_verified') or manifest['arguments']['backend'] != 'vllm':
        raise AuditError('episode lacks verified model provenance')
    metrics = read_json(directory/'metrics.json')
    if metrics.get('evidence_class') != 'live_development':
        raise AuditError('episode is not actual generative development evidence')
    raw = read_records(directory/'model_raw.stream.jsonl')
    lifecycle = read_records(directory/'model_lifecycle.stream.jsonl')
    rows, generated = audit_requests(raw, lifecycle, run_id=directory.name, scope='episode')
    if sum(r['server_request'] for r in rows) != metrics['model_requests']:
        raise AuditError('actual model request count disagrees with metrics')
    for key in ('prompt_tokens', 'completion_tokens'):
        if sum(r[key] or 0 for r in rows) != metrics[key]:
            raise AuditError('raw response/episode metric token mismatch: '+key)
    behavior = audit_events(read_records(directory/'events.stream.jsonl'), metrics)
    completions = _unique(read_records(directory/'completions.stream.jsonl'), 'engine completion')
    raw_completed = {r['request_id'] for r in rows if r['status'] == 'completed'}
    if set(completions) != raw_completed:
        raise AuditError('raw HTTP completions and engine metered-completion IDs differ')
    truncated_ids = {r['request_id'] for r in rows if r['truncated']}
    terminal_ids = {rid for rid, c in completions.items() if c.get('executed') is False and c.get('terminal_or_inactive_agent')}
    behavior.update(request_level_truncated_outputs=len(truncated_ids),
                    in_simulation_truncation_rejections=behavior['rejection_reasons'].get('truncated/nonstop model output', 0),
                    terminal_collection_truncated_outputs=len(truncated_ids & terminal_ids),
                    terminal_collection_truncated_request_ids=sorted(truncated_ids & terminal_ids),
                    terminal_collection_unexecuted_requests=len(terminal_ids))
    samples = read_records(directory/'telemetry.stream.jsonl')
    telemetry = audit_telemetry(samples, read_json(directory/'telemetry.json'))
    trajectories = read_records(directory/'trajectories.stream.jsonl')
    distances = defaultdict(float)
    for left, right in zip(trajectories, trajectories[1:]):
        for host in left['bodies'].keys() & right['bodies'].keys():
            distances[host] += math.dist(left['bodies'][host][:2], right['bodies'][host][:2])
    source_digest = hashlib.sha256(json.dumps(manifest['source_file_sha256'], sort_keys=True).encode()).hexdigest()
    result = {'run_id': directory.name, 'body_count': metrics['bodies'],
              'source_version': source_digest[:10], 'runtime_source_manifest_sha256': source_digest,
              'source_commit': manifest.get('source_commit'), 'genome_sha256': manifest.get('genome_sha256'),
              'behavior_outcome': 'no_primitive_completed' if not behavior['plans_with_completed_primitive'] else 'generated_primitives_completed', 'regime': manifest['arguments']['regime'],
              'world_seed': metrics['world_seed'], 'status': metrics['status'],
              'complete_180s_physics': metrics['physics_steps'] == 1800,
              'physics_steps': metrics['physics_steps'], 'model_requests': metrics['model_requests'],
              'prompt_tokens': metrics['prompt_tokens'], 'completion_tokens': metrics['completion_tokens'],
              'valid_tasks': metrics['valid_tasks'], 'issued_tasks': metrics['issued_tasks'],
              'weighted_completion': metrics['completion'], 'late_plans': metrics['late_plans'],
              'structural_violations': metrics['structural_violations'],
              'policy_errors': metrics.get('policy_errors', []), 'infrastructure_errors': metrics['infrastructure_errors'],
              'generated_primitive_counts': generated, **behavior,
              'sampled_travel_distance_m': dict(distances),
              'motion_measurement': 'polyline length between recorded trajectory snapshots; lower bound on full integrated path length',
              'wall_seconds': metrics['wall_seconds'], 'telemetry': telemetry,
              'requests': summarize_requests(rows), 'provenance': provenance,
              'raw_directory_bytes': sum(p.stat().st_size for p in directory.iterdir() if p.is_file())}
    return result, rows


def analyze_mixed(directory):
    directory = Path(directory).resolve()
    manifest, provenance = verify_directory(directory)
    names = ['requests.jsonl', 'lifecycle.jsonl', 'runtime_terminal.jsonl',
             'telemetry.jsonl', 'telemetry_summary.json', 'summary.json']
    _require_artifacts(manifest, names)
    source_episode = Path(manifest['source_episode'])
    if not source_episode.is_absolute():
        source_episode = PROJECT.parent/source_episode
    if sha256(source_episode/'manifest.json') != manifest['source_episode_manifest_sha256']:
        raise AuditError('source episode manifest checksum mismatch')
    provenance['source_episode_manifest_sha256'] = manifest['source_episode_manifest_sha256']
    source_manifest = read_json(source_episode/'manifest.json')
    source_raw_path = source_episode/'model_raw.stream.jsonl'
    if sha256(source_raw_path) != source_manifest['artifact_sha256'][source_raw_path.name]:
        raise AuditError('source context-pool raw checksum mismatch')
    contexts = [r['context'] for r in read_records(source_raw_path) if r.get('status') == 'completed']
    records = read_records(directory/'requests.jsonl'); lifecycle = read_records(directory/'lifecycle.jsonl')
    submitted = _unique([r for r in lifecycle if r['event'] == 'submitted'], 'submitted')
    pool_counts = Counter()
    for record in records:
        index = record['context_index']
        if type(index) is not int or not 0 <= index < len(contexts):
            raise AuditError('invalid source context-pool index')
        if canonical(submitted[record['request_id']]['context']) != canonical(contexts[index]):
            raise AuditError('mixed request context differs from recorded source pool')
        pool_counts[index] += 1
    rows, generated = audit_requests(records, lifecycle, runtime_terminal=read_records(directory/'runtime_terminal.jsonl'),
        run_id=directory.name)
    samples = read_records(directory/'telemetry.jsonl')
    telemetry = audit_telemetry(samples, read_json(directory/'telemetry_summary.json'))
    summaries = summarize_requests(rows)
    reported = read_json(directory/'summary.json')
    completed = sum(v['completed'] for v in summaries.values())
    if len(rows) != reported['requests_attempted'] or completed != reported['requests_completed_actual_model']:
        raise AuditError('raw/mixed summary request mismatch')
    for field, reported_field in [('prompt_tokens', 'input_tokens'), ('completion_tokens', 'output_tokens')]:
        values = [r[field] for r in rows if r['status'] == 'completed' and r[field] is not None]
        if len(values) != reported[reported_field]['n'] or (values and not math.isclose(statistics.fmean(values), reported[reported_field]['mean'], rel_tol=1e-12)):
            raise AuditError('raw/mixed summary token mismatch')
    if len(rows) != manifest['count'] and manifest['status'] == 'completed_workload':
        raise AuditError('completed workload count differs from declared count')
    physics = [(s['wall_seconds'], s['sim_steps']) for s in samples if 'sim_steps' in s]
    advancing = sum(b[1] > a[1] for a, b in zip(physics, physics[1:]))
    overlap = 0
    for row in rows:
        if row['status'] == 'completed':
            steps = [step for when, step in physics if row['start_wall'] <= when <= row['end_wall']]
            overlap += len(steps) > 1 and steps[-1] > steps[0]
    if overlap != reported['requests_with_measured_concurrent_physics']:
        raise AuditError('raw/mixed summary concurrent-physics overlap mismatch')
    source_digest = hashlib.sha256(json.dumps(manifest['source_sha256'], sort_keys=True).encode()).hexdigest()
    result = {'run_id': directory.name, 'status': manifest['status'], 'requested_attempts': manifest['count'],
              'source_version': source_digest[:10], 'runtime_source_manifest_sha256': source_digest,
              'serving_configuration': manifest['config'],
              'actual_attempts': len(rows), 'completed_actual_requests': completed,
              'requests': summaries, 'generated_primitive_counts': generated,
              'validation_scope': 'mixed workload validator outcomes only; no engine admission or behavior execution',
              'validation_definitions': {'runtime': 'compile_plan structure, arguments and primitive constraints',
                    'reflection': 'field set, summary length and evidence/task reference membership',
                    'mutation': 'compile_genome structure and runner canonical-token cap'},
              'context_pool_size': len(contexts), 'context_pool_use_counts': dict(sorted(pool_counts.items())),
              'context_reuse_limit': 'deterministic cycling through prior episode contexts; possible prefix-cache reuse is optimistic for novel search/probe prompts',
              'mutation_reaudit_limit': 'structural genome reparse plus server output cap; runner owns canonical-tokenizer genome cap audit',
              'telemetry': telemetry, 'physics_advancing_intervals': advancing,
              'requests_with_measured_concurrent_physics': overlap,
              'reported_remaining_pilot_gates': reported['incomplete_reasons'],
              'provenance': provenance,
              'raw_directory_bytes': sum(p.stat().st_size for p in directory.iterdir() if p.is_file())}
    return result, rows, samples


def compact_telemetry(samples, run_id, bins=240):
    if not samples:
        return []
    start, end = samples[0]['wall_seconds'], samples[-1]['wall_seconds']
    groups = defaultdict(list)
    for row in samples:
        index = min(bins-1, int((row['wall_seconds']-start)/max(end-start, 1e-9)*bins))
        groups[index].append(row)
    output = []
    for group in groups.values():
        powers = [s['power_mw']/1000 for s in group if s.get('power_mw') is not None]
        memories = [s['memory_used_bytes']/2**30 for s in group if s.get('memory_used_bytes') is not None]
        output.append({'run_id': run_id, 'elapsed_seconds': statistics.fmean(s['wall_seconds']-start for s in group),
                       'memory_mean_gib': statistics.fmean(memories) if memories else None,
                       'memory_peak_gib': max(memories) if memories else None,
                       'power_mean_w': statistics.fmean(powers) if powers else None,
                       'samples_in_bin': len(group)})
    return output


def write_csv(path, rows, fields=None):
    if not rows and fields is None:
        raise AuditError('refusing to create a placeholder panel')
    with path.open('w', newline='') as stream:
        writer = csv.DictWriter(stream, fieldnames=fields or list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mixed', type=Path, action='append', required=True)
    parser.add_argument('--episode', type=Path, action='append', required=True)
    parser.add_argument('--primary-mixed', type=Path, help='serving figure input; required when several mixed attempts are retained')
    parser.add_argument('--output', type=Path, default=PROJECT/'work/local_pilot/final_analysis.json')
    parser.add_argument('--panel-prefix', type=Path, help='optional stable prefix for tracked compact panel CSVs')
    parser.add_argument('--compact-output', type=Path, help='optional tracked summary with full-analysis checksum and practical table')
    args = parser.parse_args()
    mixed, episodes, rows, trace = [], [], [], []
    if len(args.mixed) > 1 and args.primary_mixed is None:
        parser.error('--primary-mixed is required to keep distinct mixed revisions separate in the serving figure')
    primary = (args.primary_mixed or args.mixed[0]).resolve()
    if primary not in {p.resolve() for p in args.mixed}:
        parser.error('--primary-mixed must be one of the supplied --mixed directories')
    all_paths = args.mixed+args.episode
    if len({p.resolve() for p in all_paths}) != len(all_paths):
        raise AuditError('duplicate input directories')
    for path in args.mixed:
        result, requests, samples = analyze_mixed(path)
        mixed.append(result); rows.extend(requests)
        trace.extend(compact_telemetry(samples, result['run_id']))
    for path in args.episode:
        result, requests = analyze_episode(path)
        episodes.append(result); rows.extend(requests)
    labels = Counter()
    for episode in episodes:
        body = episode['body_count']; episode['display_id'] = f'E{body}-{labels[body]}'
        labels[body] += 1
    labels = Counter()
    for run in mixed:
        count = run['requested_attempts']; run['display_id'] = f'M{count}-{labels[count]}'
        labels[count] += 1
    table = []
    for episode in episodes:
        table.append({'display_id': episode['display_id'], 'run_id': episode['run_id'],
                      'source_version': episode['source_version'], 'requests': episode['model_requests'],
                      'admitted_plans': episode['admitted_plans'], 'valid_tasks': episode['valid_tasks'],
                      'issued_tasks': episode['issued_tasks'],
                      'request_end_to_end_p95_seconds': episode['requests']['runtime']['end_to_end_seconds']['p95'],
                      'observed_allocation_seconds': episode['telemetry']['allocated_gpu_seconds'],
                      'board_counter_kj': episode['telemetry']['counter_energy_joules']/1000 if episode['telemetry']['counter_energy_joules'] is not None else None})
    for run in mixed:
        latency = describe([r['end_to_end_seconds'] for r in rows if r['run_id'] == run['run_id'] and r['scope'] == 'mixed' and r['status'] == 'completed'])
        table.append({'display_id': run['display_id'], 'run_id': run['run_id'], 'source_version': run['source_version'],
                      'requests': sum(v['server_requests'] for v in run['requests'].values()),
                      'admitted_plans': None, 'valid_tasks': None, 'issued_tasks': None,
                      'request_end_to_end_p95_seconds': latency['p95'],
                      'observed_allocation_seconds': run['telemetry']['allocated_gpu_seconds'],
                      'board_counter_kj': run['telemetry']['counter_energy_joules']/1000 if run['telemetry']['counter_energy_joules'] is not None else None})
    episode_rows = [{key: e[key] for key in ('run_id', 'body_count', 'regime', 'status', 'issued_requests',
                    'model_requests', 'admitted_plans', 'plans_with_completed_primitive', 'valid_tasks',
                    'issued_tasks', 'weighted_completion', 'prompt_tokens', 'completion_tokens',
                    'physics_steps', 'complete_180s_physics', 'source_version', 'behavior_outcome', 'display_id')} for e in episodes]
    output = args.output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    prefix = args.panel_prefix.resolve() if args.panel_prefix else output.with_suffix('')
    prefix.parent.mkdir(parents=True, exist_ok=True)
    panels = {'requests': Path(str(prefix)+'_requests.csv'),
              'telemetry': Path(str(prefix)+'_telemetry.csv'), 'episodes': Path(str(prefix)+'_episodes.csv'),
              'table': Path(str(prefix)+'_table.csv')}
    write_csv(panels['requests'], rows); write_csv(panels['telemetry'], trace); write_csv(panels['episodes'], episode_rows); write_csv(panels['table'], table)
    sources = [Path(__file__), PROJECT/'analysis/plot_local_pilot.py',
               PROJECT/'analysis/plot_development_theory.py', PROJECT/'analysis/plot_development_results.py',
               PROJECT/'src/gprme/schema.py', PROJECT/'src/gprme/telemetry.py']
    measured = [r['telemetry'] for r in mixed+episodes]
    spans = sorted((r['wall_start'], r['wall_end']) for r in measured)
    if any(right[0] < left[1] for left, right in zip(spans, spans[1:])):
        raise AuditError('overlapping allocation intervals require explicit cost reconciliation')
    result = {'status': 'audited_actual_local_development_evidence', 'confirmatory': False,
              'mixed_runs': mixed, 'episodes': episodes, 'practical_table': table,
              'primary_mixed_run_id': next(r['run_id'] for r in mixed if Path(r['provenance']['directory']) == primary),
              'primary_mixed_selection': 'operator declared source before figure creation; other attempts retained separately in costs and table',
              'observed_cost_all_included_attempts': {
                  'allocated_gpu_seconds': sum(r['allocated_gpu_seconds'] for r in measured),
                  'allocation_scope': 'sum of disjoint measured run intervals, including failed behavior; excludes unsampled server idle/setup time',
                  'device_energy_joules': sum(r['gpu_energy_joules'] for r in measured) if all(r['gpu_energy_joules'] is not None for r in measured) else None,
                  'energy_methods': sorted({r['energy_method'] for r in measured}),
                  'raw_directory_bytes': sum(r['raw_directory_bytes'] for r in mixed+episodes)},
              'figure_title': 'Local Qwen3-8B pilot — DEVELOPMENT ONLY',
              'input_manifest_checksums_verified': True,
              'latency_definitions': {'worker_queue_seconds': 'worker start minus client submission, available only for runtime transport',
                 'pre_http_seconds': 'HTTP dispatch intent minus submission; includes worker queue and prompt preparation',
                 'http_elapsed_seconds': 'terminal record time minus HTTP dispatch intent; includes server queue, inference and transport',
                 'end_to_end_seconds': 'terminal record time minus submission; no server-internal queue measurement'},
              'panel_data': {key: {'path': str(path), 'sha256': sha256(path)} for key, path in panels.items()},
              'source_sha256': {str(p.relative_to(PROJECT)): sha256(p) for p in sources},
              'limits': ['Development serving/behavior evidence only; no searched GPR-ME or comparator performance estimate',
                         'No confirmatory tests or registered performance margins evaluated',
                         'Mixed validator rejection includes structure, length and reference failures; it is not a JSON-syntax-only metric',
                         'Mixed request validation is not engine admission; successful generation need not execute',
                         'Mixed serving reuses a finite prior-episode context pool, allowing possible prefix-cache optimism for novel workloads',
                         'Represented episodes are single development observations, not independent policy-seed estimates',
                         'Sampled GPU memory can miss shorter peaks; board energy includes unrelated device workloads',
                         'Server-internal queue latency is unmeasured',
                         'No global forecast: search/probe/training/fidelity workload rows remain unmeasured'],
              'resume_command': 'PYTHONPATH=guardrail_evolutionary_flood_swarm/src guardrail_evolutionary_flood_swarm/.venv/bin/python guardrail_evolutionary_flood_swarm/analysis/analyze_local_pilot.py '+
                  ' '.join('--mixed '+str(p.resolve()) for p in args.mixed)+' '+
                  ' '.join('--episode '+str(p.resolve()) for p in args.episode)+' --primary-mixed '+str(primary)+
                  ' --output '+str(output)+((' --panel-prefix '+str(prefix)) if args.panel_prefix else '')+
                  ((' --compact-output '+str(args.compact_output.resolve())) if args.compact_output else '')}
    output.write_text(json.dumps(result, indent=2, sort_keys=True, allow_nan=False)+'\n')
    if args.compact_output:
        compact = {'status': 'audited_actual_local_development_summary', 'confirmatory': False,
                   'full_analysis_path': str(output), 'full_analysis_sha256': sha256(output),
                   'practical_table': table, 'primary_mixed_run_id': result['primary_mixed_run_id'],
                   'input_runs': [{
                       'display_id': run['display_id'], 'run_id': run['run_id'],
                       'source_version': run['source_version'],
                       'runtime_source_manifest_sha256': run['runtime_source_manifest_sha256'],
                       'directory': run['provenance']['directory'],
                       'manifest_sha256': run['provenance']['manifest_sha256'],
                       'genome_sha256': run.get('genome_sha256')} for run in episodes+mixed],
                   'observed_cost_all_included_attempts': result['observed_cost_all_included_attempts'],
                   'panel_data': result['panel_data'], 'source_sha256': result['source_sha256'],
                   'limits': result['limits'], 'resume_command': result['resume_command']}
        args.compact_output.parent.mkdir(parents=True, exist_ok=True)
        args.compact_output.write_text(json.dumps(compact, indent=2, sort_keys=True, allow_nan=False)+'\n')
    print(json.dumps({'analysis': str(output), 'mixed_requests': sum(r['actual_attempts'] for r in mixed),
                      'episodes': len(episodes), 'all_input_checksums_verified': True}))


if __name__ == '__main__':
    main()
