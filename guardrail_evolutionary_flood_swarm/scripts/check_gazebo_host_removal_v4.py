#!/usr/bin/env python3
"""Bounded API-development checks; no policy or heldout performance evaluation."""
import argparse,copy,datetime,hashlib,json,os,resource,shutil,signal,subprocess,sys,time,traceback
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'cache/gazebo/root/usr/lib').is_dir())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(path,value):
    Path(path).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def check_case(name,out,source):
    sys.path.insert(0,str(source/'source'))
    from gprme.world import World,Body
    from gprme.fidelity_gazebo_v4 import HostRemovalGazeboWorld
    from unittest.mock import patch
    worker=source/'scripts/gazebo_world_worker_v4.py'
    result={'case':name,'status':'running','source_inventory_sha256':sha(source/'source_inventory.json'),'model_calls':0,'gpu_work':False}
    write(out/(name+'-in-progress.json'),result)
    worlds=[];trace=[];started=time.monotonic();cpu=time.process_time();child_cpu=resource.getrusage(resource.RUSAGE_CHILDREN)
    def create(bodies):
        w=HostRemovalGazeboWorld.from_world(World(70001,bodies,[],horizon=8.,obstacles=()),worker_path=worker);w.evidence_owner={'case':name,'native_paths_journal':str(out/(name+'-native-paths.jsonl'))};worlds.append(w)
        identity=w.backend_identity();contract=json.loads((source/'contract.json').read_text())
        assert identity['dependency_manifest_sha256']==contract['native_dependencies']['dependency_manifest_sha256']
        assert identity['user_commands_plugin_sha256']==contract['native_dependencies']['user_commands_plugin_sha256']
        result.setdefault('backend_identities',[]).append(identity)
        return w
    try:
        if name=='moving_host_removal_with_live_survivor':
            world=create([Body('h0',5.,5.,target=(8.,5.)),Body('h1',6.5,5.,heading=1.5707963267948966,target=(6.5,8.))]);baseline=create([Body('h0',5.,5.,target=(8.,5.))]);remove_tick=6;ticks=80;removed='h1'
        elif name=='single_last_host_removal':
            world=create([Body('h0',5.,5.,target=(8.,5.))]);baseline=None;remove_tick=6;ticks=15;removed='h0'
        elif name=='removal_before_first_native_step':
            world=create([Body('h0',5.,5.,target=(8.,5.)),Body('h1',6.5,5.)]);baseline=create([Body('h0',5.,5.,target=(8.,5.))]);remove_tick=1;ticks=20;removed='h1'
        else:raise ValueError(name)
        max_difference=0.;removal_records=[];failed_pose=None
        with patch.object(World,'physics',side_effect=AssertionError('reference integrator forbidden')):
            for tick in range(1,ticks+1):
                if tick==remove_tick:
                    body=next(b for b in world.bodies if b.id==removed);failed_pose=[body.x,body.y];body.alive=False;body.target=None
                events=world.physics()
                if baseline:
                    baseline.physics()
                    left=world.native_states['h0'];right=baseline.native_states['h0']
                    differences=[abs(a-b) for key in left for a,b in zip(left[key] if isinstance(left[key],list) else [left[key]],right[key] if isinstance(right[key],list) else [right[key]])]
                    max_difference=max(max_difference,*differences)
                    assert max_difference<=1e-9,('survivor native trajectory differs from absent-host control',max_difference)
                if tick>=remove_tick:
                    assert removed not in world.native_states
                    assert removed in world.removed_native_hosts
                    for row in world.native_microstates:
                        assert removed not in row['states'] and removed not in row['actuator']
                        assert removed in row['removed']
                if tick==remove_tick:
                    removal_records=copy.deepcopy(world.native_removal_audit)
                    assert removal_records and not any(removal_records[-1]['presence'].values())
                    assert all(r['dt']==0 and r['sim_time']==(remove_tick-1)/10 for r in removal_records)
                trace.append({'tick':tick,'states':copy.deepcopy(world.native_states),'events':events,'microstates':copy.deepcopy(world.native_microstates),'removal_audit':copy.deepcopy(world.native_removal_audit),'baseline_states':copy.deepcopy(baseline.native_states) if baseline else None})
                with (out/(name+'-partial-trace.jsonl')).open('a') as partial:
                    partial.write(json.dumps(trace[-1],allow_nan=False)+'\n');partial.flush();os.fsync(partial.fileno())
        if name=='moving_host_removal_with_live_survivor':assert world.bodies[0].x>failed_pose[0]+.5
        assert world.native_steps==ticks
        result.update(status='passed',ticks=ticks,removal_tick=remove_tick,failed_host_last_position=failed_pose,maximum_survivor_difference_vs_absent_control=max_difference,removal_audit=removal_records)
    except BaseException as error:
        result.update(status='failed',error=repr(error),traceback=traceback.format_exc())
    finally:
        result['native_run_paths']=[w.native_run_path for w in worlds if w.native_run_path]
        for w in worlds:
            try:w.close()
            except BaseException as error:result.setdefault('cleanup_errors',[]).append(repr(error));result['status']='failed'
        after=resource.getrusage(resource.RUSAGE_CHILDREN)
        result.update(wall_seconds=time.monotonic()-started,cpu_seconds_parent=time.process_time()-cpu,cpu_seconds_native_children=(after.ru_utime+after.ru_stime)-(child_cpu.ru_utime+child_cpu.ru_stime))
        write(out/(name+'-trace.json'),trace);result['trace_sha256']=sha(out/(name+'-trace.json'));write(out/(name+'-result.json'),result)
    return 0 if result['status']=='passed' else 1

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');parser.add_argument('--case');parser.add_argument('--out',type=Path);parser.add_argument('--source',type=Path);args=parser.parse_args()
    if args.case:return check_case(args.case,args.out,args.source)
    if not args.execute:raise SystemExit('requires --execute; CPU development only')
    contract=ROOT/'configs/gazebo_host_removal_development_v4.json';cfg=json.loads(contract.read_text())
    for p,h in cfg['source_sha256'].items():
        if sha(ROOT/p)!=h:raise ValueError('declared source changed: '+p)
    out=ROOT/'work/fidelity'/('gazebo-host-removal-v4-'+datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir()
    source=out/'captured';(source/'source/gprme').mkdir(parents=True);(source/'scripts').mkdir()
    paths=list((ROOT/'src/gprme').glob('*.py'))+[ROOT/p for p in ('scripts/check_gazebo_host_removal_v4.py','scripts/gazebo_world_worker_v4.py','scripts/run_gazebo_primitives.py')]
    inventory={}
    for p in paths:
        rel=Path('source/gprme')/p.name if p.parent.name=='gprme' else Path('scripts')/p.name
        shutil.copyfile(p,source/rel);inventory[str(rel)]=sha(source/rel)
    write(source/'source_inventory.json',inventory);shutil.copyfile(contract,source/'contract.json')
    for path,expected in cfg['source_sha256'].items():
        rel=path.replace('src/gprme/','source/gprme/')
        if sha(source/rel)!=expected:raise ValueError('captured declared source changed: '+path)
    started=time.monotonic();rows=[];env=dict(os.environ,CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1')
    for name in cfg['cases']:
        with (out/(name+'.log')).open('x') as log:
            try:
                completed=subprocess.Popen([sys.executable,str(source/'scripts/check_gazebo_host_removal_v4.py'),'--case',name,'--out',str(out),'--source',str(source)],env=env,cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=True)
                completed.wait(timeout=cfg['native_case_timeout_seconds'])
                result_path=out/(name+'-result.json')
                row=json.loads(result_path.read_text()) if result_path.exists() else {'case':name,'status':'failed','error':'case exited without complete result'}
                row['returncode']=completed.returncode
                if completed.returncode:row['status']='failed'
            except subprocess.TimeoutExpired:
                try:os.killpg(completed.pid,signal.SIGTERM)
                except ProcessLookupError:pass
                try:completed.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    try:os.killpg(completed.pid,signal.SIGKILL)
                    except ProcessLookupError:pass
                    completed.wait(timeout=5)
                row={'case':name,'status':'failed','error':'bounded native case timeout; terminated only the newly created case process group','costs_unknown':True}
            except BaseException as error:
                row={'case':name,'status':'failed','error':repr(error),'traceback':traceback.format_exc(),'costs_unknown':True}
        journal=out/(name+'-native-paths.jsonl')
        if journal.exists():row['native_path_journal']={'path':str(journal.relative_to(ROOT)),'sha256':sha(journal)}
        write(out/(name+'-terminal.json'),row)
        row['log_sha256']=sha(out/(name+'.log'));rows.append(row);print(name,row['status'],flush=True)
    report={'schema':1,'status':'closed_native_api_development_check','all_cases_passed':all(r['status']=='passed' for r in rows),'full_fidelity_gate_passed':False,'contract_sha256':sha(contract),'source_inventory_sha256':sha(source/'source_inventory.json'),'raw_directory':str(out.relative_to(ROOT)),'rows':rows,'wall_seconds':time.monotonic()-started,'model_calls':0,'gpu_work':False,'automatic_retry':False}
    write(out/'result.json',report);write(ROOT/'data/manifests/gazebo_host_removal_development_v4.json',report);print(str(out.relative_to(ROOT)))
    return 0 if report['all_cases_passed'] else 1
if __name__=='__main__':raise SystemExit(main())
