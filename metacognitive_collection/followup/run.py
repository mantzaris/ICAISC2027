"""Checkpointed follow-up experiments on CUDA with original baselines preserved."""
import argparse
import gzip
import hashlib
import json
import random
import shutil
import time
from pathlib import Path

import torch

from src.config import REGIMES, Scenario
from src.runner import parse_seeds, source_hash, summarize
from src.simulator import World
from src.telemetry import Telemetry
from followup.data import RealData, RealWorld
from followup.model import FollowupModel
from followup.policies import FollowupEpisode, Options, step

ROOT = Path(__file__).resolve().parents[1]
SCIENTIFIC_FILES = ('followup/policies.py', 'followup/model.py', 'followup/data.py', 'followup/run.py')


def code_hashes():
    return {p: hashlib.sha256((ROOT/p).read_bytes()).hexdigest() for p in SCIENTIFIC_FILES}


def specs_for(task, data):
    if task.get('domain') == 'real':
        windows = [w for w in data.windows if w['split'] == task['split']]
        if task.get('max_windows') is not None: windows = windows[:task['max_windows']]
        return [(w, task.get('mode', 'real_native'), m) for w in windows for m in task['methods']]
    return [(seed+REGIMES.index(r)*100000, r, m) for seed in parse_seeds(task['seeds'])
            for r in task.get('regimes', REGIMES) for m in task['methods']]


def run_batch(model, specs, task, folder, data):
    scenario = Scenario(**task['config'])
    options = Options(**task.get('options', {}))
    episodes, files = [], []
    predictions, errors, invalid, elapsed, policy_elapsed = [], [], [], [], []
    for source, regime, method in specs:
        world = RealWorld(source, regime, scenario, data) if task.get('domain') == 'real' else World(source, regime, scenario)
        e = FollowupEpisode(world, method, options)
        path = folder/f'{regime}_{world.seed}_{method}'
        path.mkdir(exist_ok=True)
        if (path/'summary.json').exists(): continue
        for name in ('agent.jsonl.gz', 'evaluation.jsonl.gz'):
            if (path/name).exists(): (path/name).rename(path/(name+f'.interrupted_{time.time_ns()}'))
        files.append((path, gzip.open(path/'agent.jsonl.gz', 'wt'), gzip.open(path/'evaluation.jsonl.gz', 'wt')))
        episodes.append(e); predictions.append([]); errors.append([])
        invalid.append(0); elapsed.append(0.); policy_elapsed.append(0.)
    if not episodes: return
    try:
        for epoch in range(scenario.horizon):
            for e in episodes:
                e.epoch = epoch
                e.receive()
            if epoch % scenario.belief_period == 0:
                outputs = model.generate_beliefs(episodes, decode_offset=task.get('decode_offset', 0))
            else:
                outputs = [{'text': None, 'finish_reason': 'reused_belief', 'prompt_tokens': 0, 'output_tokens': 0,
                            'batch_seconds': 0., 'batch_size': len(episodes)} for e in episodes]
            for j, (e, output) in enumerate(zip(episodes, outputs)):
                start = time.monotonic()
                record, p = step(e, model, output)
                policy_elapsed[j] += time.monotonic()-start
                forecast_id = f'{e.world.seed}:{e.policy_id}:{epoch}'
                record['forecast_id'] = forecast_id
                truth = e.world.evaluator(epoch)
                loss = (p-truth['true_state']).square()
                e.records.append({'action': record['action']})
                if record['action'] >= 0:
                    e.request(record['action'], record['trace']['forecast_one'][record['action']], forecast_id)
                assert bool((e.resources >= -1e-6).all().item())
                predictions[j].append(p); errors[j].append(loss)
                invalid[j] += record['parse_error'] is not None
                elapsed[j] += output['batch_seconds']/output['batch_size']
                files[j][1].write(json.dumps(record, separators=(',', ':'))+'\n')
                files[j][2].write(json.dumps({'epoch': epoch, **truth, 'probability_one': p.item(), 'brier': loss.item()}, separators=(',', ':'))+'\n')
            if epoch % 16 == 0:
                for _, agent, evaluator in files: agent.flush(); evaluator.flush()
                print(json.dumps({'event': 'progress', 'run': task['run_id'], 'epoch': epoch,
                                  'episodes': len(episodes), 'invalid': sum(invalid)}), flush=True)
        for j, e in enumerate(episodes):
            result = summarize(e, predictions[j], errors[j], invalid[j], elapsed[j])
            loss = torch.stack(errors[j]); onset = e.world.onset
            epoch_states=e.world.state[torch.arange(scenario.horizon,device='cuda')*scenario.tick_scale]
            result.update(method=e.policy_id, options=e.options.to_dict(), domain=task.get('domain', 'synthetic'),
                          followup_brier=loss[onset:onset+36].mean().item(),
                          late_brier=loss[onset+24:onset+36].mean().item(),
                          after_warmup_brier=loss[16:].mean().item(),
                          policy_wall_seconds=policy_elapsed[j],
                          natural_state_transitions=int((epoch_states[1:] != epoch_states[:-1]).sum().item()))
            if task.get('domain') == 'real': result['window'] = e.world.window
            (files[j][0]/'summary.json').write_text(json.dumps(result, indent=2)+'\n')
        print(json.dumps({'event': 'batch_complete', 'run': task['run_id'], 'episodes': len(episodes)}), flush=True)
    finally:
        for _, agent, evaluator in files: agent.close(); evaluator.close()


def execute(model, task, batch_size, data):
    model.set_domain(task.get('domain', 'synthetic'))
    folder = ROOT/'followup/runs'/task['run_id']; folder.mkdir(parents=True, exist_ok=True)
    manifest = {'task': task, 'batch_size': batch_size, 'code_hashes': code_hashes(),
                'original_source_sha256': source_hash(ROOT), 'model': model.manifest,
                'likelihood': model.table_manifest, 'started_unix': time.time()}
    path = folder/'manifest.json'
    if path.exists():
        previous = json.loads(path.read_text())
        for key in ('task', 'batch_size', 'code_hashes', 'original_source_sha256', 'likelihood'):
            if previous[key] != manifest[key]: raise RuntimeError(f'Cannot modify existing {task["run_id"]}: {key}')
        if (folder/'complete.json').exists(): return
    path.write_text(json.dumps(manifest, indent=2)+'\n')
    snapshot = folder/'source_snapshot'; snapshot.mkdir(exist_ok=True)
    for name in SCIENTIFIC_FILES: shutil.copy2(ROOT/name, snapshot/Path(name).name)
    specs = specs_for(task, data)
    random.Random(6841).shuffle(specs)
    telemetry = Telemetry(folder/'telemetry.jsonl').start()
    try:
        for i in range(0, len(specs), batch_size): run_batch(model, specs[i:i+batch_size], task, folder, data)
        actual = list(folder.glob('*/summary.json'))
        if len(actual) != len(specs): raise RuntimeError('Incomplete coverage')
        (folder/'complete.json').write_text(json.dumps({'episodes': len(specs), 'completed_unix': time.time()})+'\n')
    finally:
        telemetry.close()
    print(json.dumps({'event': 'task_complete', 'run': task['run_id'], 'episodes': len(specs)}), flush=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--schedule', required=True)
    parser.add_argument('--batch-size', type=int, default=64)
    args = parser.parse_args()
    original = json.loads((ROOT/'preregistration.json').read_text())
    if source_hash(ROOT) != original['source_sha256']: raise RuntimeError('Original scientific source changed')
    tasks = json.loads(Path(args.schedule).read_text())
    if any(t['phase'] == 'evaluation' for t in tasks):
        protocol = json.loads((ROOT/'followup/protocol.json').read_text())
        if code_hashes() != protocol['code_hashes']: raise RuntimeError('Follow-up implementation changed after freeze')
        if tasks != protocol['schedule'] or args.batch_size != protocol['batch_size']:
            raise RuntimeError('Follow-up schedule differs from freeze')
        for relative, digest in protocol['resource_sha256'].items():
            if hashlib.sha256((ROOT/relative).read_bytes()).hexdigest() != digest: raise RuntimeError(f'Frozen resource changed: {relative}')
    data = RealData()
    model = FollowupModel(ROOT, max_sequences=args.batch_size)
    for task in tasks: execute(model, task, args.batch_size, data)
    print(json.dumps({'event': 'followup_schedule_complete', 'tasks': len(tasks)}), flush=True)


if __name__ == '__main__': main()
