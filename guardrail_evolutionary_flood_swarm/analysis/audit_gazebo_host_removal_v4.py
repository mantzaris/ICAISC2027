#!/usr/bin/env python3
"""Independent artifact-only audit; never imports or runs a native simulator."""
import argparse, hashlib, json, math
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
MANIFEST = 'data/manifests/gazebo_host_removal_development_v4.json'
def sha(path): return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def require(condition, message):
    if not condition: raise ValueError(message)
def read(path): return json.loads(Path(path).read_text(), parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON '+x)))
def lines(path): return [json.loads(s, parse_constant=lambda x: (_ for _ in ()).throw(ValueError('nonfinite JSON '+x))) for s in Path(path).read_text().splitlines()]
def checked(root, relative):
    path = (root / relative).resolve()
    require(path.is_relative_to(root.resolve()), 'path outside project')
    require(path.is_file(), 'missing evidence '+str(relative))
    return path

def verify_native(records, spec, initial, *, control=False):
    requests = [r for r in records if r.get('event') == 'request_received']
    steps = [r for r in records if r.get('status') == 'stepped']
    require(len(steps) == spec['ticks'] and len(requests) == len(steps)+1, 'native request/step count')
    require(requests[-1]['request'] == {'operation':'close'}, 'missing orderly native close')
    require(initial['native_steps_per_tick'] == 10, 'native tick geometry')
    all_hosts = {b['id'] for b in initial['bodies']}
    pending = None; pauses = []; chronological_steps = []
    for record in records:
        if record.get('event') == 'request_received':
            require(pending is None, 'request without prior completion')
            if record['request']['operation'] == 'close': continue
            require(record['request']['operation'] == 'step', 'unknown native operation')
            pending = record; pauses = []
        elif record.get('event') == 'paused_removal_audit':
            require(pending is not None, 'paused audit without request')
            pauses.append({k:v for k,v in record.items() if k != 'event'})
        elif record.get('status') == 'stepped':
            require(pending is not None, 'completion without request')
            tick = len(chronological_steps)+1
            expected_removed = set() if control or tick < spec['remove_tick'] else {spec['remove_host']}
            new_removed = expected_removed if tick == spec['remove_tick'] and not control else set()
            active = all_hosts-expected_removed
            require(pending['request']['commands'] == record['commands'], 'request/response command disagreement')
            require(set(pending['request']['remove']) == new_removed, 'removal request boundary')
            require(abs(pending['prior_sim_time']-(tick-1)/10) <= 1e-9, 'request prior clock')
            require(record['iterations'] == tick*10 and abs(record['sim_time']-tick/10) <= 1e-9, 'native clock/iteration mismatch')
            require(set(record['states']) == active and set(record['commands']) == active, 'removed native state or command remains')
            require(set(record['removed']) == expected_removed, 'removed-set mismatch')
            require(record['removal_audit'] == pauses, 'paused audit chronology disagreement')
            if new_removed:
                require(len(pauses) >= 2 and any(pauses[0]['presence'].values()) and not any(pauses[-1]['presence'].values()), 'missing native present-to-absent evidence')
                for row in pauses:
                    require(row['paused'] is True and row['dt'] == 0 and row['sim_time'] == pending['prior_sim_time'] and row['iteration'] == (tick-1)*10, 'paused deletion advanced time')
                    require(set(row['presence']) == new_removed, 'wrong paused removal target')
            else: require(not pauses, 'unexpected paused updates')
            require(len(record['microstates']) == 10, 'wrong microstep count')
            for i, micro in enumerate(record['microstates'], 1):
                require(micro['iteration'] == (tick-1)*10+i and abs(micro['sim_time']-micro['iteration']/100) <= 1e-9, 'microstep clock mismatch')
                require(set(micro['states']) == active and set(micro['actuator']) == active and set(micro['removed']) == expected_removed, 'removed host in native microstate/actuator')
            require(record['states'] == record['microstates'][-1]['states'], 'endpoint/microstate disagreement')
            chronological_steps.append(record); pending = None
        else: raise ValueError('unknown native trace record')
    require(pending is None and chronological_steps == steps, 'incomplete native trace')
    return steps

def audit(root=ROOT):
    root = Path(root).resolve(); manifest = read(root/MANIFEST); raw = root/manifest['raw_directory']; capture = raw/'captured'
    contract = read(capture/'contract.json'); inventory = read(capture/'source_inventory.json')
    require(manifest == read(raw/'result.json'), 'compact/raw result disagreement')
    require(sha(capture/'contract.json') == manifest['contract_sha256'], 'contract hash')
    require(sha(capture/'source_inventory.json') == manifest['source_inventory_sha256'], 'source inventory hash')
    require(set(inventory) == {str(p.relative_to(capture)) for p in (capture/'source').rglob('*.py')} | {str(p.relative_to(capture)) for p in (capture/'scripts').rglob('*.py')}, 'capture inventory membership')
    for p, expected in inventory.items(): require(sha(checked(capture,p)) == expected, 'captured source hash '+p)
    for p, expected in contract['source_sha256'].items(): require(sha(capture/p.replace('src/gprme/','source/gprme/')) == expected, 'prospective source pin '+p)
    deps = contract['native_dependencies']
    require(sha(root/'data/manifests/local_gazebo_dependencies.json') == deps['dependency_manifest_sha256'], 'dependency manifest hash')
    plugin = root/'cache/gazebo/root/usr/lib/x86_64-linux-gnu/libgz-sim8-user-commands-system.so.8.15.0'
    require(sha(plugin) == deps['user_commands_plugin_sha256'], 'UserCommands live binary hash')
    require(manifest['all_cases_passed'] is True and manifest['full_fidelity_gate_passed'] is False and manifest['model_calls'] == 0 and manifest['gpu_work'] is False, 'incorrect declared scope')
    require([r['case'] for r in manifest['rows']] == contract['cases'] and len(manifest['rows']) == 3, 'case matrix')
    folders = []; summaries = []; total_ticks = 0
    for row in manifest['rows']:
        name = row['case']; spec = contract['case_specs'][name]
        require(row['status'] == 'passed' and row['returncode'] == 0 and row['ticks'] == spec['ticks'] and row['removal_tick'] == spec['remove_tick'], 'case outcome/spec')
        require(row['source_inventory_sha256'] == manifest['source_inventory_sha256'] and row['model_calls'] == 0 and row['gpu_work'] is False, 'case provenance/scope')
        case_result = read(raw/(name+'-result.json')); terminal = read(raw/(name+'-terminal.json'))
        require(all(row[k] == v for k,v in case_result.items()) and terminal == {k:v for k,v in row.items() if k != 'log_sha256'}, 'case result/terminal join')
        require(sha(raw/(name+'.log')) == row['log_sha256'] and sha(raw/(name+'-trace.json')) == row['trace_sha256'], 'case raw hashes')
        parent = read(raw/(name+'-trace.json')); require(parent == lines(raw/(name+'-partial-trace.jsonl')) and len(parent) == spec['ticks'], 'partial/parent trace mismatch')
        journal_path = checked(root,row['native_path_journal']['path']); require(sha(journal_path) == row['native_path_journal']['sha256'], 'native journal hash')
        journal = lines(journal_path); require([j['native_run_path'] for j in journal] == row['native_run_paths'], 'native path join')
        expected_worlds = 2 if 'control' in spec else 1; require(len(journal) == expected_worlds and len(row['backend_identities']) == expected_worlds, 'native world count')
        native = []
        for index, entry in enumerate(journal):
            folder = root/entry['native_run_path']; require(folder.is_dir() and folder.resolve().is_relative_to(root), 'native folder missing')
            folders.append(folder); owner = read(folder/'owner.json'); identity = entry['backend_identity']
            require(owner['backend_identity'] == identity == row['backend_identities'][index], 'backend identity join')
            require(owner['owner']['case'] == name and Path(owner['owner']['native_paths_journal']) == journal_path and owner['parent_pid'] == entry['parent_pid'], 'owner join')
            require(all(identity[k] == v for k,v in deps.items()), 'native dependency identity')
            require(identity['worker_sha256'] == inventory['scripts/gazebo_world_worker_v4.py'] and identity['geometry_source_sha256'] == inventory['scripts/run_gazebo_primitives.py'], 'native source identity')
            require(identity['pose_or_velocity_injection'] is False and identity['snapshot_supported'] is False and identity['capability_validation_required'] is True, 'native capability scope')
            initial = read(folder/'initial_config.json'); expected_hosts = ['h0'] if index else [h for h in spec if h.startswith('h') and h[1:].isdigit()]
            require([b['id'] for b in initial['bodies']] == expected_hosts and initial['obstacles'] == [], 'declared native geometry')
            for body in initial['bodies']:
                declared = spec[body['id']]; require([body['x'],body['y'],body['heading']] == declared[:3], 'initial native pose')
            native.append(verify_native(lines(folder/'native_trace.jsonl'),spec,initial,control=bool(index)))
        primary = native[0]
        for tick, (p,n) in enumerate(zip(parent,primary),1):
            require(p['tick'] == tick and all(p[k] == n[k] for k in ('states','microstates','removal_audit')), 'parent/native tick mismatch')
            require(p['baseline_states'] == (native[1][tick-1]['states'] if len(native)>1 else None), 'baseline/native mismatch')
            if len(native)>1: require(p['states']['h0'] == p['baseline_states']['h0'], 'survivor state differs from absent control')
            events = [e for e in p['events'] if e['kind'] == 'native_host_removed']
            require(len(events) == int(tick == spec['remove_tick']), 'parent removal-event count')
            if events: require(events[0]['host'] == spec['remove_host'] and events[0]['native_sim_time'] == (tick-1)/10, 'parent removal event boundary')
        prior = initial_position = spec[spec['remove_host']][:2]
        if spec['remove_tick'] > 1: prior = primary[spec['remove_tick']-2]['states'][spec['remove_host']]['position']
        require(row['failed_host_last_position'] == prior and row['maximum_survivor_difference_vs_absent_control'] == 0, 'failed-position/survivor summary')
        require(row['removal_audit'] == primary[spec['remove_tick']-1]['removal_audit'], 'removal summary')
        clearance = primary[-1]['states']['h0']['position'][0]-prior[0] if 'survivor_must_pass_failed_last_x_by_m' in spec else None
        if clearance is not None: require(clearance > spec['survivor_must_pass_failed_last_x_by_m'], 'survivor did not cross former failed position')
        total_ticks += spec['ticks']*len(native)
        summaries.append({'case':name,'ticks':spec['ticks'],'native_worlds':len(native),'removal_tick':spec['remove_tick'],'max_survivor_difference':0.,'former_failed_x_passage_m':clearance})
    require(len(folders) == len(set(folders)) == 5, 'five distinct native folders required')
    files = sorted({p for directory in [raw,*folders] for p in directory.rglob('*') if p.is_file()})
    retained = {str(p.relative_to(root)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in files}
    return {'schema':1,'status':'passed_independent_artifact_audit','manifest':MANIFEST,'manifest_sha256':sha(root/MANIFEST),'auditor_sha256':sha(Path(__file__)),'source_modules':len([p for p in inventory if p.startswith('source/')]),'native_folders':5,'native_outer_ticks':total_ticks,'native_microsteps':total_ticks*10,'cases':summaries,'full_fidelity_gate_passed':False,'model_calls_by_auditor':0,'native_runs_by_auditor':0,'limitations':['Three development API cases only; no selected-policy fidelity result.','Gazebo hidden solver snapshot and translational motor-force certification remain unsupported.','Dependency manifest and UserCommands live hash verified; no retrospective full shared-library process-memory attestation.'],'raw_inventory':retained}

if __name__ == '__main__':
    parser = argparse.ArgumentParser(); parser.add_argument('--output',type=Path,default=ROOT/'data/manifests/gazebo_host_removal_v4_independent_audit.json'); args=parser.parse_args()
    result = audit(); inventory=result.pop('raw_inventory'); out=ROOT/'work/fidelity/gazebo-host-removal-v4-independent-inventory.json'
    out.write_text(json.dumps(inventory,indent=2,sort_keys=True)+'\n');result.update(raw_inventory=str(out.relative_to(ROOT)),raw_inventory_sha256=sha(out),raw_files=len(inventory),raw_bytes=sum(r['bytes'] for r in inventory.values()))
    args.output.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
