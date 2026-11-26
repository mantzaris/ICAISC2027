"""Descriptive compute/failure accounting after the frozen analysis pipeline."""
import gzip
import hashlib
import json
from pathlib import Path

import pandas as pd
from .report import write_csv
from .statistics import tensor


def main():
    root = Path(__file__).resolve().parents[1]
    results = root / 'results'
    completion = json.loads((results / 'pipeline_completion.json').read_text())
    assert completion['status'] == 'complete'
    audit = json.loads((results / 'audit_manifest.json').read_text())
    episodes = pd.read_parquet(results / 'episodes.parquet')
    steps = pd.read_parquet(results / 'steps.parquet')
    with gzip.open(results / 'same_history_probes.jsonl.gz', 'rt') as stream:
        probes = [json.loads(line) for line in stream]
    assert all(row['gross_gpu_joules'] is not None for row in audit)
    energy = tensor([row['gross_gpu_joules'] for row in audit]).sum()
    durations = []
    for row in audit:
        path = root / 'runs' / row['run_id'] / 'telemetry.jsonl'
        readings = [json.loads(line) for line in path.read_text().splitlines()]
        endpoints = tensor([readings[0]['unix'], readings[-1]['unix']])
        durations.append((endpoints[1] - endpoints[0]).item())
    duration = tensor(durations).sum()
    calls = tensor(steps.generated.tolist()).sum()
    invalid = tensor(steps.invalid.tolist()).sum()
    summary = {
        'scope': 'Descriptive execution accounting; no new outcome test or selection.',
        'episodes': len(episodes),
        'decision_epochs': len(steps),
        'rollout_generations': int(calls.item()),
        'invalid_rollout_generations': int(invalid.item()),
        'invalid_rollout_fraction': (invalid / calls).item(),
        'rollout_prompt_tokens': int(tensor(steps.prompt_tokens.tolist()).sum().item()),
        'rollout_output_tokens': int(tensor(steps.output_tokens.tolist()).sum().item()),
        'same_history_generations': len(probes),
        'invalid_same_history_generations': int(tensor([r['parse_error'] is not None for r in probes]).sum().item()),
        'rollout_sampled_gross_gpu_joules': energy.item(),
        'rollout_sampled_gross_gpu_kwh': (energy / 3600000).item(),
        'rollout_telemetry_span_seconds': duration.item(),
        'rollout_sampled_mean_board_watts': (energy / duration).item(),
        'energy_excludes': 'Model startup, separate probes, postprocessing, development, CPU and other hardware.',
        'analysis_code_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    primary = []
    for method, frame in episodes[episodes.condition == 'primary'].groupby('method'):
        generated = tensor(frame.generation_calls.tolist()).sum()
        failures = tensor(frame.invalid_outputs.tolist()).sum()
        primary.append({
            'method': method, 'episodes': len(frame),
            'generations': int(generated.item()), 'invalid': int(failures.item()),
            'invalid_fraction': (failures / generated).item(),
            'allocated_batch_seconds_per_episode': tensor(frame.allocated_inference_seconds.tolist()).mean().item(),
            'mean_gate': tensor(frame.mean_gate.tolist()).mean().item(),
            'active_gate_fraction': tensor(frame.active_gate_fraction.tolist()).mean().item(),
        })
    write_csv(root / 'figures/data/primary_execution.csv', primary)
    usage = []
    for (method, regime), frame in episodes[episodes.condition == 'primary'].groupby(['method', 'regime']):
        counts = tensor(frame[[f'count_{i}' for i in range(4)]].values.tolist())
        means = counts.mean(0)
        row = {'method': method, 'regime': regime, 'worlds': len(frame)}
        row.update({f'mean_requests_{source}': means[i].item() for i, source in enumerate('ABCD')})
        row['mean_waits'] = (tensor(frame.horizon.tolist()) - counts.sum(1)).mean().item()
        usage.append(row)
    write_csv(root / 'figures/data/source_usage.csv', usage)
    (results / 'execution_summary.json').write_text(json.dumps(summary, indent=2) + '\n')
    print(json.dumps(summary, indent=2), flush=True)


if __name__ == '__main__':
    main()
