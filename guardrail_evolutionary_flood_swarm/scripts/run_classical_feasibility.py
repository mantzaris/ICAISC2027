#!/usr/bin/env python3
"""Run three untuned CPU development feasibility checks after GPU timing ends.

Uses the actual pilot worlds, preserves historical reference_checks.json, and
never retries or overwrites unresolved raw attempts. This is not a fair baseline
comparison or a demonstration that every task is physically feasible.
"""
import argparse
import hashlib
import json
import os
from pathlib import Path
import platform
import subprocess
import sys
import time
from gprme.schema import compile_genome, canonical

PROJECT = Path(__file__).resolve().parents[1]
WORLDS = [(8, 'healthy', 100), (16, 'mixed', 101), (24, 'mixed', 102)]


def checksum(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--execute', action='store_true', help='required; run only after clearance that GPU timing has finished')
    parser.add_argument('--genome', type=Path, default=PROJECT/'configs/pilot_genome.json',
                        help='same private-memory, trigger and message-priority protocol used by the live pilot')
    parser.add_argument('--output', type=Path, default=PROJECT/'data/manifests/classical_feasibility.json')
    args = parser.parse_args()
    if not args.execute:
        parser.error('--execute is required after live timing clearance; no episode started')
    source = {p.name: checksum(p) for p in sorted((PROJECT/'src/gprme').glob('*.py'))}
    source_hash = hashlib.sha256(json.dumps(source, sort_keys=True).encode()).hexdigest()
    genome = compile_genome(json.loads(args.genome.read_text()))
    genome_hash = hashlib.sha256(canonical(genome).encode()).hexdigest()
    genome_file_hash = checksum(args.genome)
    batch_key = hashlib.sha256(canonical({'runtime': source_hash, 'genome': genome_hash}).encode()).hexdigest()[:16]
    batch = PROJECT/'work/classical_feasibility'/batch_key
    if args.output.exists():
        prior_report = json.loads(args.output.read_text())
        if prior_report.get('source_sha256') != source_hash or prior_report.get('compiled_genome_sha256') != genome_hash:
            raise RuntimeError('existing feasibility report has different source/protocol; choose a new --output and preserve it')
    batch.mkdir(parents=True, exist_ok=True)
    environment = dict(os.environ, PYTHONPATH=str(PROJECT/'src'), PYTHONDONTWRITEBYTECODE='1')
    rows = []; started = time.monotonic()
    for bodies, regime, seed in WORLDS:
        output = batch/f'n{bodies}-{regime}-seed{seed}-attempt0'
        reused = output.exists()
        if reused:
            if not (output/'manifest.json').is_file():
                raise RuntimeError('unresolved raw attempt; preserve and inspect: '+str(output))
            prior = json.loads((output/'manifest.json').read_text())
            if (prior.get('status') != 'completed' or prior['source_file_sha256'] != source
                    or json.loads((output/'genome.json').read_text()) != genome):
                raise RuntimeError('nonreusable failed/partial/version-mismatched attempt: '+str(output))
            returncode = 0
        else:
            command = [sys.executable, '-m', 'gprme.cli', 'episode', '--backend', 'classical',
                       '--bodies', str(bodies), '--regime', regime, '--seed', str(seed),
                       '--genome', str(args.genome.resolve()), '--out', str(output)]
            result = subprocess.run(command, cwd=PROJECT.parent, env=environment, capture_output=True, text=True)
            returncode = result.returncode
            # Logs sit in the ignored batch; the report explicitly hashes them.
            (batch/(output.name+'.stdout.txt')).write_text(result.stdout)
            (batch/(output.name+'.stderr.txt')).write_text(result.stderr)
        manifest_path, metrics_path = output/'manifest.json', output/'metrics.json'
        manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
        metrics = json.loads(metrics_path.read_text()) if metrics_path.exists() else None
        if manifest.get('source_file_sha256') != source:
            raise RuntimeError('source changed during feasibility batch; evidence retained')
        if checksum(args.genome) != genome_file_hash or json.loads((output/'genome.json').read_text()) != genome:
            raise RuntimeError('genome changed during batch or executor protocol differs; evidence retained')
        if manifest.get('genome_sha256') != checksum(output/'genome.json'):
            raise RuntimeError('executor genome snapshot checksum mismatch')
        rows.append({'bodies': bodies, 'regime': regime, 'seed': seed, 'path': str(output),
                     'manifest_sha256': checksum(manifest_path),
                     'metrics_sha256': checksum(metrics_path) if metrics_path.exists() else None,
                     'status': manifest.get('status', 'missing_manifest'), 'returncode': returncode,
                     'reused_prior_complete_attempt': reused, 'metrics': metrics})
        print(json.dumps({'bodies': bodies, 'status': rows[-1]['status'],
                          'valid_tasks': metrics.get('valid_tasks') if metrics else None}), flush=True)
    report = {'status': 'executed_development_feasibility' if all(r['status'] == 'completed' for r in rows) else 'incomplete_development_feasibility',
              'confirmatory': False, 'method': 'CLASSICAL_DEVELOPMENT_UNTUNED',
              'source_sha256': source_hash, 'source_files': source, 'worlds': WORLDS, 'rows': rows,
              'genome_config_path': str(args.genome.resolve()), 'genome_config_file_sha256': genome_file_hash,
              'compiled_genome_sha256': genome_hash, 'genome': genome, 'batch_key': batch_key,
              'matched_protocol_constraints': {k: genome[k] for k in ('memory', 'triggers', 'message_priorities')},
              'runner_sha256': checksum(__file__), 'python': platform.python_version(),
              'batch_wall_seconds_this_invocation': time.monotonic()-started,
              'summed_episode_wall_seconds': sum(r['metrics']['wall_seconds'] or 0 for r in rows if r['metrics']),
              'raw_evidence_location': str(batch), 'model_requests': sum(r['metrics']['model_requests'] for r in rows if r['metrics']),
              'gpu_work_launched': False,
              'runner_log_sha256': {str(p): checksum(p) for p in batch.glob('*.txt')},
              'limits': ['Untuned classical development feasibility; not a fair generative-method comparison',
                         'Uses the three actual pilot world seeds; no training or held-out test performance was inspected',
                         'Successful tasks establish those realized task opportunities, not universal or all-task feasibility',
                         'Private-memory selection, trigger policy and message priority constraints use the same explicit pilot genome as live LLM episodes',
                         'Classical controller retains actual cheap inference timing and is not charged model-request caps; decision/model budget equivalence is not claimed',
                         'Historical reference_checks.json and reference_evidence_audit.json remain untouched']}
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False)+'\n')
    print('Wrote '+str(args.output), flush=True)
    if any(r['status'] != 'completed' for r in rows):
        raise SystemExit(2)


if __name__ == '__main__': main()
