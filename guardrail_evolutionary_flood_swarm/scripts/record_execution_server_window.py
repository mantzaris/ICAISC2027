#!/usr/bin/env python3
"""Record the observed board-energy window after the owned server has stopped.

This descriptive accounting is separate from frozen episode cost accounting.
It begins at the first pilot NVML sample, includes gaps between episodes and
pilots, and ends at this post-shutdown sample. Startup before that first sample,
host-system electricity and physical robots are not covered.
"""
import argparse
from datetime import datetime, timezone
import gzip
import hashlib
import json
import shutil
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from gprme.telemetry import NVMLReader


def sha(path):
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def read(path):
    return json.loads(Path(path).read_text())


def ref(path):
    return {'path': str(Path(path).resolve()), 'sha256': sha(path)}


def process_live(pid):
    stat = Path('/proc') / str(pid) / 'stat'
    if not stat.exists():
        return False
    return stat.read_text().split(') ', 1)[1].split()[0] != 'Z'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle', required=True)
    parser.add_argument('--engine-pid', required=True, type=int)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    bundle = Path(args.bundle).resolve()
    out = Path(args.out).resolve()
    assert ROOT / 'work' in out.parents and not out.exists()
    cfg = read(bundle / 'configuration.json')
    closure = Path(cfg['run_root']) / 'study_complete.json'
    assert read(closure)['status'] == 'all_prespecified_rows_closed'
    state_path = ROOT / 'work/local_gpu_setup/server.json'
    state = read(state_path)
    preserved_state = out.parent / 'server_stopped.json'
    assert not preserved_state.exists()
    shutil.copyfile(state_path, preserved_state)
    state_path = preserved_state
    assert 'stop_requested_utc' in state
    assert not process_live(state['pid']) and not process_live(args.engine_pid)
    assert state['gpu_uuid'] == cfg['worker_contract']['gpu_uuid']
    pilot_refs = cfg.get('previous_pilots', []) + [cfg['pilot_results']]
    roots = [Path(cfg['run_root'])]
    for item in pilot_refs:
        assert sha(item['path']) == item['sha256']
        roots.append(Path(item['path']).resolve().parents[1])
    samples = []
    sources = []
    intervals = []
    for root in roots:
        assert (root / 'study_complete.json').is_file()
        for path in sorted((root / 'episodes').glob('*/*/telemetry.jsonl.gz')):
            with gzip.open(path, 'rt') as stream:
                values = [json.loads(line) for line in stream]
            if not values:
                continue
            assert all(v['gpu_uuid'] == state['gpu_uuid'] for v in values)
            samples.extend(values)
            sources.append(ref(path))
            settlement = read(path.parent / 'settlement.json')['telemetry']
            intervals.append((settlement['wall_start'], settlement['wall_end']))
    assert samples
    samples.sort(key=lambda v: v['wall_seconds'])
    intervals.sort()
    assert all(a[1] <= b[0] for a, b in zip(intervals, intervals[1:]))
    reader = NVMLReader(state['gpu_uuid'])
    try:
        started = time.monotonic()
        endpoint = reader.read()
        endpoint.update(query_started_wall=started, wall_seconds=time.monotonic())
    finally:
        reader.close()
    assert endpoint['wall_seconds'] > samples[-1]['wall_seconds']
    valid = [v for v in samples + [endpoint] if v.get('total_energy_mj') is not None]
    ordered = all(a['total_energy_mj'] <= b['total_energy_mj'] for a, b in zip(valid, valid[1:]))
    boundaries = samples[0].get('total_energy_mj') is not None and endpoint.get('total_energy_mj') is not None
    energy = (endpoint['total_energy_mj'] - samples[0]['total_energy_mj']) / 1000 if boundaries and ordered else None
    receipt = {
        'schema': 'gprme.execution_observed_server_window.v1',
        'recorded_utc': datetime.now(timezone.utc).isoformat(),
        'scope': __doc__.strip(), 'gpu_uuid': state['gpu_uuid'],
        'bundle': ref(bundle / 'bundle.json'), 'closure': ref(closure),
        'server_state': ref(state_path), 'recorder': ref(__file__),
        'owned_api_pid': state['pid'], 'owned_engine_pid': args.engine_pid,
        'owned_server_processes_stopped': True,
        'first_sample': samples[0], 'endpoint_sample': endpoint,
        'observed_window_seconds': endpoint['wall_seconds'] - samples[0]['wall_seconds'],
        'board_energy_joules': energy,
        'observed_counters_monotone': ordered,
        'energy_method': 'nvml_counter_delta' if energy is not None else 'unavailable',
        'closed_episode_collector_seconds': sum(b - a for a, b in intervals),
        'episode_windows_disjoint': True, 'raw_sample_count': len(samples),
        'sampled_peak_vram_bytes': max((v['memory_used_bytes'] for v in samples if v.get('memory_used_bytes') is not None), default=None),
        'peak_vram_scope': 'Maximum observed board VRAM in closed episode samples; startup and shorter unsampled peaks may be missed.',
        'telemetry_sources': sources,
    }
    out.write_text(json.dumps(receipt, indent=2) + '\n')
    print(json.dumps({k: receipt[k] for k in ('owned_server_processes_stopped', 'observed_window_seconds', 'board_energy_joules', 'closed_episode_collector_seconds')}))


if __name__ == '__main__':
    main()
