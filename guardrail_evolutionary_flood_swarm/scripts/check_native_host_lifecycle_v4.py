#!/usr/bin/env python3
"""Prospective CPU-only lifecycle integration: explicit scripted correctness fixture."""
import copy,hashlib,importlib.util,json,os,resource,shutil,sys,time,traceback
from datetime import datetime,timezone
from pathlib import Path
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'cache/gazebo/root/usr/lib').is_dir())
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def write(p,value):Path(p).write_text(json.dumps(value,indent=2,allow_nan=False)+'\n')
def main():
    setup_wall=time.monotonic();setup_cpu=time.process_time()
    if sys.argv[1:]!=['--execute']:raise SystemExit('requires --execute')
    os.environ.update(CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONDONTWRITEBYTECODE='1');sys.dont_write_bytecode=True
    cfgpath=ROOT/'configs/native_host_lifecycle_validation_v4.json';cfg=json.loads(cfgpath.read_text())
    for p,h in cfg['source_sha256'].items():
        if sha(ROOT/p)!=h:raise ValueError('declared source drift: '+p)
    out=ROOT/'work/fidelity'/('native-host-lifecycle-v4-'+datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ'));out.mkdir()
    source=out/'source';(source/'gprme').mkdir(parents=True);workers=out/'workers';workers.mkdir()
    inventory={}
    for p in sorted((ROOT/'src/gprme').glob('*.py')):
        target=source/'gprme'/p.name;shutil.copyfile(p,target);inventory[str(target.relative_to(out))]=sha(target)
    for name in ['gazebo_world_worker_v4.py','run_gazebo_primitives.py']:
        shutil.copyfile(ROOT/'scripts'/name,workers/name);inventory[str((workers/name).relative_to(out))]=sha(workers/name)
    shutil.copyfile(__file__,out/'runner.py');shutil.copyfile(cfgpath,out/'contract.json')
    for p,h in cfg['source_sha256'].items():
        target=out/'runner.py' if p=='scripts/check_native_host_lifecycle_v4.py' else (source/'gprme'/Path(p).name if p.startswith('src/') else workers/Path(p).name)
        if sha(target)!=h:raise ValueError('captured declared source differs: '+p)
    write(out/'source_inventory.json',inventory);write(out/'started.json',{'status':'captured_before_execution','source_inventory_sha256':sha(out/'source_inventory.json'),'contract_sha256':sha(out/'contract.json'),'model_calls':0,'gpu_work':False})
    sys.path.insert(0,str(source));import torch,gprme
    assert Path(gprme.__file__).resolve().parent==(source/'gprme').resolve()
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    from gprme.world import World,Body
    from gprme.schema import Task
    from gprme.engine import Engine,Agent
    from gprme.serving import FixtureBackend
    from gprme.fidelity_vmas_v3 import MotorBoundedVmasWorld
    from gprme.fidelity_gazebo_v4 import HostRemovalGazeboWorld
    setup_cost={'wall_seconds':time.monotonic()-setup_wall,'cpu_seconds_parent':time.process_time()-setup_cpu};rows=[];began=time.monotonic();cpu=time.process_time();children0=resource.getrusage(resource.RUSAGE_CHILDREN)
    for kind in cfg['engines']:
        directory=out/kind;directory.mkdir();world=None;engine=None;row={'engine':kind,'status':'running','model_calls':0,'gpu_work':False};write(directory/'started.json',row);trace=[];contexts=[];case_start=time.monotonic()
        try:
            task=Task('lifecycle-only',0.,6.,5.,5.,sources=1);base=World(70002,[Body('h0',5.,5.,target=(8.,5.)),Body('h1',8.,8.,target=(8.,11.))],[task],horizon=6.,obstacles=(),host_failure=(2.,'h1'),gateways={'g0':(5.,5.)},loss=0.,delay=(.1,.1))
            world=base if kind=='reference' else (MotorBoundedVmasWorld.from_world(base) if kind=='motor_bounded_vmas_v3' else HostRemovalGazeboWorld.from_world(base,worker_path=workers/'gazebo_world_worker_v4.py'))
            if hasattr(world,'evidence_owner'):raise AssertionError('unexpected preexisting native owner')
            if kind=='host_removal_gazebo_v4':world.evidence_owner={'case':kind,'native_paths_journal':str(directory/'native-paths.jsonl')}
            identity=world.backend_identity() if hasattr(world,'backend_identity') else {'engine':'cpu_reference_v1'};row['backend_identity']=identity
            assert identity==cfg['backend_identities'][kind], 'native backend identity changed'
            def decide(context):
                contexts.append(copy.deepcopy(context));op='wait' if context['agent']['parent'] else 'sample'
                return {'expires':context['time']+1.,'requires':[],'steps':[{'op':op,'args':[]}],'fallback':'wait'}
            backend=FixtureBackend(decide,delay=.3);backend.name='SCRIPTED_NATIVE_LIFECYCLE_CORRECTNESS_ONLY'
            engine=Engine(world,backend,journal=directory/'credits.jsonl')
            engine.ledger.reserve('fixture:child','h1','a-child','a1');engine.ledger.launch('fixture:child');engine.ledger.acknowledge('fixture:child');engine.agents['a-child']=Agent('a-child','h1','fixture:child',parent='a1')
            engine.ledger.reserve('fixture:pending','h1','a-pending','a0');engine.spawns['fixture:pending']=0.
            engine.local_starts.append((2.1,'h1',{'operation':'fixture:pending','agent':'a-pending','origin':'h0','parent':'a0','role':'sampler','observations':[],'tasks':[]}))
            bytes_before_failure=None;removed_request_count=None;obs_before_failure=None
            with (directory/'partial-physics.jsonl').open('x') as partial:
                while engine.now<world.horizon-1e-9:
                    engine.step()
                    if engine.now==1.9:
                        engine.network.send('h1','g0',{'kind':'evidence','observations':[],'fixture_padding':'x'*4096},engine.now,5.)
                        bytes_before_failure=engine.network.bytes_by_sender.get('h1',0);removed_request_count=engine.host_requests['h1'];obs_before_failure=sum(o.host=='h1' for o in engine.observation_registry.values())
                    if engine.now>=2.:
                        assert 'h1' not in engine.positions()
                        assert not engine.agents['a1'].alive and not engine.agents['a-child'].alive
                        assert 'a-pending' not in engine.agents
                        assert engine.host_requests['h1']==removed_request_count
                        assert sum(o.host=='h1' for o in engine.observation_registry.values())==obs_before_failure
                        assert engine.network.bytes_by_sender.get('h1',0)==bytes_before_failure
                        if kind=='host_removal_gazebo_v4':assert 'h1' not in world.native_states and 'h1' in world.removed_native_hosts
                        if kind=='motor_bounded_vmas_v3':assert world.native_states['h1']['velocity']==[0.,0.]
                    engine.ledger.assert_invariants()
                    record={'time':engine.now,'bodies':{b.id:vars(b).copy() for b in world.bodies},'native_states':getattr(world,'native_states',None),'native_microstates':getattr(world,'native_microstates',None),'native_removal_audit':getattr(world,'native_removal_audit',None),'ledger_counts':engine.ledger.counts()}
                    trace.append(copy.deepcopy(record));partial.write(json.dumps(record,allow_nan=False)+'\n');partial.flush();os.fsync(partial.fileno())
            assert len(trace)==60 and engine.structural_violations==0
            assert not engine.infrastructure_errors and not engine.execution_errors
            assert engine.ledger.counts()=={'F':0,'P':0,'A':1,'Q':3}
            assert len([e for e in engine.events if e['kind']=='host_failed'])==1
            assert len([o for o in engine.observation_registry.values() if o.host=='h1'])>0
            assert not any(c['host']['id']=='h1' and c['time']>=2. for c in contexts)
            row.update(status='passed',physics_ticks=len(trace),failed_host_request_count=removed_request_count,failed_host_observations=obs_before_failure,failed_host_radio_bytes=bytes_before_failure,final_ledger_counts=engine.ledger.counts(),structural_violations=engine.structural_violations)
        except BaseException as error:row.update(status='failed',error=repr(error),traceback=traceback.format_exc())
        finally:
            if engine is not None:
                try:engine.close()
                except BaseException as error:row.setdefault('cleanup_errors',[]).append(repr(error));row['status']='failed'
                write(directory/'engine_events.json',engine.events);write(directory/'request_outcomes.json',engine.requests_log);write(directory/'network_events.json',engine.network.events)
                if engine.infrastructure_errors or engine.execution_errors or engine.structural_violations:
                    row.update(status='failed',terminal_infrastructure_errors=engine.infrastructure_errors,terminal_execution_errors=engine.execution_errors,terminal_structural_violations=engine.structural_violations)
            write(directory/'actor_contexts.json',contexts)
            if world is not None and hasattr(world,'close'):
                row['native_run_path']=getattr(world,'native_run_path',None)
                try:world.close()
                except BaseException as error:row.setdefault('cleanup_errors',[]).append(repr(error));row['status']='failed'
            row['wall_seconds']=time.monotonic()-case_start
            row['artifact_sha256']={str(p.relative_to(ROOT)):sha(p) for p in directory.iterdir() if p.is_file()}
            if row.get('native_run_path'):row['native_artifact_sha256']={str(p.relative_to(ROOT)):sha(p) for p in (ROOT/row['native_run_path']).iterdir() if p.is_file()}
            write(directory/'result.json',row);rows.append(row);print(kind,row['status'],flush=True)
    children=resource.getrusage(resource.RUSAGE_CHILDREN)
    report={'schema':1,'status':'closed_scripted_native_lifecycle_correctness','all_cases_passed':all(r['status']=='passed' for r in rows),'full_fidelity_gate_passed':False,'source_inventory_sha256':sha(out/'source_inventory.json'),'contract_sha256':sha(out/'contract.json'),'raw_directory':str(out.relative_to(ROOT)),'rows':rows,'model_calls':0,'gpu_work':False,'wall_seconds':time.monotonic()-began,'cpu_seconds_parent':time.process_time()-cpu,'cpu_seconds_native_children':children.ru_utime+children.ru_stime-children0.ru_utime-children0.ru_stime,'limitations':cfg['limitations'],'setup_cost_separate':setup_cost}
    write(out/'result.json',report);write(ROOT/'data/manifests/native_host_lifecycle_validation_v4.json',report)
    return 0 if report['all_cases_passed'] else 1
if __name__=='__main__':raise SystemExit(main())
