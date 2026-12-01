#!/usr/bin/env python3
"""Independent read-only reconciliation of the closed scripted lifecycle fixture."""
import hashlib,json
from pathlib import Path
from audit_gazebo_host_removal_v4 import sha,read,lines,require,verify_native
ROOT=Path(__file__).resolve().parents[1]
def digest(value):return hashlib.sha256(json.dumps(value,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
def audit():
    path=ROOT/'data/manifests/compact_native_lifecycle_v1.json';m=read(path);raw=ROOT/m['raw_directory'];cfg=read(raw/'contract.json');inventory=read(raw/'source_inventory.json')
    require(m==read(raw/'result.json') and sha(raw/'contract.json')==m['contract_sha256'] and sha(raw/'source_inventory.json')==m['source_inventory_sha256'],'top-level receipt join')
    require(m['all_cases_passed'] and not m['full_fidelity_gate_passed'] and m['model_calls']==0 and m['gpu_work'] is False,'scope')
    for relative,h in inventory.items():require(sha(raw/relative)==h,'captured source '+relative)
    for relative,h in cfg['source_sha256'].items():
        captured=raw/'runner.py' if relative=='scripts/check_compact_native_lifecycle_v1.py' else (raw/'source/gprme'/Path(relative).name if relative.startswith('src/') else raw/'workers'/Path(relative).name)
        require(sha(captured)==h,'declared capture '+relative)
    require([r['engine'] for r in m['rows']]==cfg['engines'] and len(m['rows'])==3,'three-engine matrix')
    folders=[raw];summaries=[]
    for r in m['rows']:
        kind=r['engine'];directory=raw/kind;require(r==read(directory/'result.json'),'case receipt join')
        require(r['status']=='passed' and r['physics_ticks']==60 and r['structural_violations']==0,'case status')
        require(r['backend_identity']==cfg['backend_identities'][kind],'backend contract')
        for field in ['artifact_sha256','native_artifact_sha256']:
            for relative,h in r.get(field,{}).items():require(sha(ROOT/relative)==h,'retained artifact '+relative)
        trace=lines(directory/'partial-physics.jsonl');events=read(directory/'engine_events.json');contexts=read(directory/'actor_contexts.json');requests=read(directory/'request_outcomes.json');network=read(directory/'network_events.json');ledger=lines(directory/'credits.jsonl')
        require([t['time'] for t in trace]==[i/10 for i in range(1,61)],'exact60ticks')
        failures=[e for e in events if e['kind']=='host_failed'];require(failures==[{'time':2.,'kind':'host_failed','host':'h1'}],'failure boundary')
        attempts=[e for e in events if e['kind']=='request_attempted'];require(len(attempts)==len(contexts)==len(requests)==5,'submitted/context/drained response counts')
        require({a['request_id'] for a in attempts}=={r['request_id'] for r in requests} and len({r['request_id'] for r in requests})==5,'response completeness after drain')
        require(all(not r['generated'] and r['prompt_tokens']==r['completion_tokens']==0 for r in requests),'scripted zero-model usage')
        for a,c in zip(attempts,contexts):require(a['context_hash']==digest(c) and a['time']==c['time'] and a['agent']==c['agent']['id'],'causal request/context join')
        require(sum(c['host']['id']=='h1' for c in contexts)==r['failed_host_request_count']==2,'failed host request count')
        require(not any(c['host']['id']=='h1' and c['time']>=2 for c in contexts),'postfailure actor request')
        observations=[e for e in events if e['kind']=='observation' and e['host']=='h1'];require(len(observations)==r['failed_host_observations']==1 and all(e['time']<2 for e in observations),'failed-host sensing exclusion')
        queued=[e for e in network if e.get('sender')=='h1'];require(len(queued)==1 and queued[0]['kind']=='message_queued' and queued[0]['time']==1.9 and queued[0]['fragments']==9,'known pre-failure queue')
        expired=[e for e in network if e['kind']=='packet_expired' and e['message']==queued[0]['message']]
        require([e['fragment'] for e in expired]==list(range(9)) and all(e['time']==2 for e in expired),'every queued fragment discarded before transmission')
        require(r['failed_host_radio_bytes']==0 and not any(e.get('sender')=='h1' and e['time']>=2 for e in network),'postfailure sender radio')
        previous='0'*64
        for index,record in enumerate(ledger):
            p=record['payload'];require(p['sequence']==index and p['previous_hash']==previous and digest(p)==record['sha256'],'ledger hash chain');previous=record['sha256']
            credits=p['data']['credits'];require(len(credits)==4 and all(c['state'] in 'FPAQ' for c in credits),'credit conservation')
        final=ledger[-1]['payload']['data'];counts={state:sum(c['state']==state for c in final['credits']) for state in 'FPAQ'}
        require(counts==r['final_ledger_counts']=={'F':0,'P':0,'A':1,'Q':3},'final charged credits')
        for op in ['initial:a1','fixture:child','fixture:pending']:
            require(final['credits'][final['operations'][op]['credit']]['state']=='Q','failed-host allocation not quarantined')
        require(final['operations']['fixture:pending']['launched'] is False,'pending child launched')
        require([e for e in events if e['kind']=='spawn_quarantined']==[{'time':5.1,'kind':'spawn_quarantined','operation':'fixture:pending'}],'unchanged pending timeout')
        for t in trace:
            expected={'F':0,'P':1,'A':3,'Q':0} if t['time']<2 else ({'F':0,'P':1,'A':1,'Q':2} if t['time']<=5 else {'F':0,'P':0,'A':1,'Q':3})
            require(t['ledger_counts']==expected,'per-tick credit phase')
            if t['time']>=2:
                require(t['bodies']['h1']['alive'] is False and [t['bodies']['h1'][axis] for axis in ('x','y')]==[trace[18]['bodies']['h1'][axis] for axis in ('x','y')] and t['bodies']['h1']['last_sample']==.4 and t['bodies']['h1']['_last_bytes']==0,'failed host physical/sensor/radio phase')
                if kind=='motor_bounded_vmas_v3':require(t['native_states']['h1']['velocity']==[0.,0.] and t['native_states']['h1']['angular_velocity']==0.,'VMAS disabled velocity')
        if kind=='motor_bounded_vmas_v3':
            for relative,h in r['backend_identity']['source_sha256'].items():require(sha(ROOT/'cache/fidelity_packages/vmas'/relative)==h,'VMAS dependency source')
        if kind=='host_removal_gazebo_v4':
            identity=r['backend_identity'];require(sha(ROOT/'data/manifests/local_gazebo_dependencies.json')==identity['dependency_manifest_sha256'],'Gazebo dependencies')
            require(sha(ROOT/'cache/gazebo/root/usr/lib/x86_64-linux-gnu/libgz-sim8-user-commands-system.so.8.15.0')==identity['user_commands_plugin_sha256'],'UserCommands binary')
            folder=ROOT/r['native_run_path'];folders.append(folder);owner=read(folder/'owner.json');journal=lines(directory/'native-paths.jsonl');require(len(journal)==1 and journal[0]['native_run_path']==r['native_run_path'] and owner['backend_identity']==identity==journal[0]['backend_identity'],'native owner/path identity')
            steps=verify_native(lines(folder/'native_trace.jsonl'),{'ticks':60,'remove_tick':20,'remove_host':'h1'},read(folder/'initial_config.json'))
            for t,n in zip(trace,steps):require(t['native_states']==n['states'] and t['native_microstates']==n['microstates'] and t['native_removal_audit']==n['removal_audit'],'native/Engine physics phase join')
        summaries.append({'engine':kind,'physics_ticks':60,'scripted_requests':5,'failed_host_prefailure_requests':2,'failed_host_observations':1,'discarded_queued_fragments':9,'final_credits':counts})
    files=sorted({p for folder in folders for p in folder.rglob('*') if p.is_file()});retained={str(p.relative_to(ROOT)):{'sha256':sha(p),'bytes':p.stat().st_size} for p in files}
    return {'schema':1,'status':'passed_independent_lifecycle_artifact_audit','manifest':str(path.relative_to(ROOT)),'manifest_sha256':sha(path),'auditor_sha256':sha(__file__),'shared_native_auditor_sha256':sha(ROOT/'analysis/audit_gazebo_host_removal_v4.py'),'rows':summaries,'total_physics_ticks':180,'actual_model_calls':0,'native_runs_by_auditor':0,'full_fidelity_gate_passed':False,'limitations':['Scripted six-second correctness fixture, not selected-policy transfer or inference-timing validation.','Hosted software death is supported by quarantine, absence of later actions and executed source assertions; raw per-tick agent.alive fields were not serialized.','No actual terminal-drained response occurred in these traces; all five requests per engine completed before horizon. Drain ordering is source-pinned, not stress-tested by this fixture.'],'raw_inventory':retained}
if __name__=='__main__':
    result=audit();inventory=result.pop('raw_inventory');p=ROOT/'work/fidelity/compact-native-lifecycle-v1-independent-inventory.json';p.write_text(json.dumps(inventory,indent=2,sort_keys=True)+'\n');result.update(raw_inventory=str(p.relative_to(ROOT)),raw_inventory_sha256=sha(p),raw_files=len(inventory),raw_bytes=sum(v['bytes'] for v in inventory.values()));out=ROOT/'data/manifests/compact_native_lifecycle_v1_independent_audit.json';out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps(result,indent=2))
