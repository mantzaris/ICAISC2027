#!/usr/bin/env python3
"""Recompute actual task evidence for the three untuned feasibility episodes."""
import argparse
from collections import defaultdict
import hashlib
import json
import math
from pathlib import Path

from gprme.world import development_world
from gprme.schema import canonical

PROJECT = Path(__file__).resolve().parents[1]


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def records(path):
    with Path(path).open() as stream:
        return [json.loads(line) for line in stream]


def audit(path):
    report = json.loads(Path(path).read_text())
    if report.get('confirmatory') is not False:
        raise ValueError('development-only report required')
    rows = []
    for row in report['rows']:
        raw = Path(row['path']); manifest_path = raw/'manifest.json'
        if checksum(manifest_path) != row['manifest_sha256'] or checksum(raw/'metrics.json') != row['metrics_sha256']:
            raise AssertionError('manifest/metric checksum mismatch')
        manifest = json.loads(manifest_path.read_text()); metrics = json.loads((raw/'metrics.json').read_text())
        if manifest['status'] != 'completed' or metrics['evidence_class'] != 'non_generative_development':
            raise AssertionError('complete non-generative development episode required')
        for name, expected in manifest['artifact_sha256'].items():
            artifact = raw/name
            if artifact.resolve().parent != raw.resolve() or checksum(artifact) != expected:
                raise AssertionError('raw artifact checksum mismatch')
        genome = json.loads((raw/'genome.json').read_text())
        if (genome != report['genome'] or checksum(raw/'genome.json') != manifest['genome_sha256']
                or hashlib.sha256(canonical(genome).encode()).hexdigest() != report['compiled_genome_sha256']):
            raise AssertionError('retained executor protocol differs from declared pilot genome')
        if manifest['source_file_sha256'] != report['source_files']:
            raise AssertionError('batch/source hashes disagree')
        for name in ('world.py', 'schema.py'):
            if checksum(PROJECT/'src/gprme'/name) != manifest['source_file_sha256'][name]:
                raise AssertionError('use the exact recorded world/schema source to regenerate task definitions')
        events = records(raw/'events.stream.jsonl')
        observations = {}
        for event in events:
            if event['kind'] == 'observation':
                if event['id'] in observations:
                    raise AssertionError('duplicate acquisition identity')
                if event['sensor'] != 's'+event['host'][1:]:
                    raise AssertionError('physical sensor identity mismatch')
                observations[event['id']] = event
        world = development_world(row['seed'], row['bodies'], row['regime'])
        tasks = {t.id: t for t in world.tasks}
        successes = [e for e in events if e['kind'] == 'valid_task']
        if len(successes) != len({e['task'] for e in successes}):
            raise AssertionError('duplicate completed task')
        proof = []
        for event in successes:
            task = tasks[event['task']]; when = event['time']
            assert task.release <= when <= task.deadline+1e-9
            assert event['gateway'] == task.gateway
            evidence = [observations[oid] for oid in event['observations']]
            assert len({o['sensor'] for o in evidence}) >= task.sources
            for observation in evidence:
                assert observation['modality'] == task.modality
                assert task.release <= observation['acquired'] <= when
                assert when-observation['acquired'] <= task.max_age+1e-9
                assert math.dist((observation['x'], observation['y']), (task.x, task.y)) <= 2
                # Independently evaluate the declared synthetic truth formula.
                truth = .4+.15*math.sin(observation['x']/9+observation['acquired']/60)+.1*math.cos(observation['y']/8-observation['acquired']/45)
                assert abs(observation['value']-truth) <= .06
            proof.append({'task_id': task.id, 'delivered_time': when, 'deadline': task.deadline,
                          'required_sources': task.sources, 'evidence_ids': event['observations']})
        numerator = sum(tasks[e['task']].weight for e in successes)
        denominator = sum(t.weight for t in world.tasks)
        assert numerator == metrics['weighted_numerator'] and denominator == metrics['weighted_denominator']
        assert len(successes) == metrics['valid_tasks']
        assert abs(numerator/denominator-metrics['completion']) < 1e-12
        assert metrics['model_requests'] == metrics['prompt_tokens'] == metrics['completion_tokens'] == 0
        assert metrics['physics_steps'] == 1800
        distances = defaultdict(float)
        trace = records(raw/'trajectories.stream.jsonl')
        for left, right in zip(trace, trace[1:]):
            for host in left['bodies'].keys() & right['bodies'].keys():
                distances[host] += math.dist(left['bodies'][host][:2], right['bodies'][host][:2])
        rows.append({'bodies': row['bodies'], 'regime': row['regime'], 'seed': row['seed'],
                     'path': str(raw), 'manifest_sha256': row['manifest_sha256'],
                     'valid_tasks': len(successes), 'issued_tasks': len(tasks),
                     'weighted_numerator': numerator, 'weighted_denominator': denominator,
                     'completion': numerator/denominator,
                     'sampled_travel_distance_m': dict(distances),
                     'wall_seconds': metrics['wall_seconds'], 'task_evidence': proof})
    return {'status': 'passed_development_feasibility_evidence_audit', 'confirmatory': False,
            'input_report_sha256': checksum(path), 'audit_source_sha256': checksum(__file__),
            'runtime_source_sha256': report['source_sha256'], 'rows': rows,
            'compiled_genome_sha256': report['compiled_genome_sha256'],
            'matched_protocol_constraints': report['matched_protocol_constraints'],
            'each_world_has_demonstrated_valid_task': all(r['valid_tasks'] > 0 for r in rows),
            'scope': 'Independent task/evidence arithmetic and artifact checksums; no independent transport-path or contact-physics reconstruction',
            'limits': report['limits']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=PROJECT/'data/manifests/classical_feasibility.json')
    parser.add_argument('--output', type=Path, default=PROJECT/'data/manifests/classical_feasibility_audit.json')
    args = parser.parse_args(); result = audit(args.input)
    args.output.write_text(json.dumps(result, indent=2, sort_keys=True)+'\n')
    print(json.dumps({'output': str(args.output), 'valid_tasks': [r['valid_tasks'] for r in result['rows']],
                      'all_worlds_demonstrate_completion': result['each_world_has_demonstrated_valid_task']}))


if __name__ == '__main__': main()
