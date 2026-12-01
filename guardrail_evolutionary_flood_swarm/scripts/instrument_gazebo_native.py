#!/usr/bin/env python3
"""Instrument original Gazebo wheel actuation without changing its mapping."""
import argparse, hashlib, importlib.util, json, math, os, resource, shutil, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/'cache/gazebo/root/usr/lib/x86_64-linux-gnu'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def one_case(name,out):
    import gz.math7
    import gz.sim8 as sim
    from run_gazebo_primitives import sdf
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    source=out/(name+'.sdf');source.write_text(sdf(name));fixture=sim.TestFixture(str(source))
    handles={};trace=[];seconds={'straight_5s':5,'in_place_turn_2s':2}[name]
    v,w=(.5,0.) if name=='straight_5s' else (0.,.5)
    targets=[(v-w*.44/2)/.1,(v+w*.44/2)/.1]
    def pre(info,ecm):
        if not handles:
            world=sim.World(sim.world_entity(ecm));model=sim.Model(world.model_by_name(ecm,'body0'))
            for name in ['body','left','right']:
                link=sim.Link(model.link_by_name(ecm,name));link.enable_velocity_checks(ecm);handles[name]=link
            for name in ['left_joint','right_joint']:
                joint=sim.Joint(model.joint_by_name(ecm,name));joint.enable_velocity_check(ecm);handles[name]=joint
        handles['left_joint'].set_velocity(ecm,[targets[0]]);handles['right_joint'].set_velocity(ecm,[targets[1]])
    def post(info,ecm):
        row={'time':info.iterations*.01,'command':[v,w],'wheel_command_rad_s':targets,'links':{},'wheel_measured_rad_s':[]}
        for name in ['body','left','right']:
            link=handles[name];pose=link.world_pose(ecm);vel=link.world_linear_velocity(ecm);angular=link.world_angular_velocity(ecm)
            if pose is None or vel is None or angular is None:raise RuntimeError('missing native link measurements')
            row['links'][name]={'position':[pose.pos().x(),pose.pos().y(),pose.pos().z()],
                                'rpy':[pose.rot().roll(),pose.rot().pitch(),pose.rot().yaw()],
                                'velocity':[vel.x(),vel.y(),vel.z()],'angular_velocity':[angular.x(),angular.y(),angular.z()]}
        for name in ['left_joint','right_joint']:
            measured=handles[name].velocity(ecm)
            if measured is None or len(measured)!=1:raise RuntimeError('missing joint velocity measurement')
            row['wheel_measured_rad_s'].append(measured[0])
        trace.append(row)
    fixture.on_pre_update(pre);fixture.on_post_update(post);fixture.finalize();started=time.monotonic()
    fixture.server().run(True,round(seconds/.01),False)
    if len(trace)!=round(seconds/.01):raise RuntimeError('missing native steps')
    path=out/(name+'-trace.jsonl')
    with path.open('x') as stream:
        for row in trace:stream.write(json.dumps(row,separators=(',',':'))+'\n')
        stream.flush();os.fsync(stream.fileno())
    late=[r for r in trace if r['time']>=.5]
    yaw=sum(r['links']['body']['angular_velocity'][2] for r in late)/len(late)
    wheel=[sum(r['wheel_measured_rad_s'][i] for r in late)/len(late) for i in range(2)]
    track=math.hypot(*[late[-1]['links']['left']['position'][i]-late[-1]['links']['right']['position'][i] for i in range(2)])
    report={'case':name,'native_steps':len(trace),'wall_seconds':time.monotonic()-started,
            'command':[v,w],'late_mean_body_yaw_rad_s':yaw,'late_mean_wheel_velocities_rad_s':wheel,
            'max_measured_wheel_command_error_rad_s':max(abs(r['wheel_measured_rad_s'][i]-targets[i]) for r in late for i in range(2)),
            'late_measured_wheel_center_track_m':track,'inferred_effective_rolling_track_m':.1*(wheel[1]-wheel[0])/yaw if abs(yaw)>.01 else None,
            'native_contact_locations_available':False,'contact_limit':'Installed Python Link/Joint APIs expose poses/twists/joint velocities, not contact points. Inner-edge explanation remains an inference.',
            'trace_path':str(path.relative_to(ROOT)),'trace_sha256':sha(path),'sdf_path':str(source.relative_to(ROOT)),'sdf_sha256':sha(source)}
    (out/(name+'-result.json')).write_text(json.dumps(report,indent=2)+'\n')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--case');parser.add_argument('--out',type=Path);args=parser.parse_args()
    if args.case:return one_case(args.case,args.out)
    cfgpath=ROOT/'configs/gazebo_instrumentation_v3.json';cfg=json.loads(cfgpath.read_text())
    if sha(ROOT/'scripts/run_gazebo_primitives.py')!=cfg['source_pin']['original_primitive_script']:raise RuntimeError('registered geometry source drift')
    out=ROOT/'work/fidelity'/('gazebo-instrumentation-v3-'+sha(cfgpath)[:12]+'-'+sha(__file__)[:12]);out.mkdir(exist_ok=False)
    shutil.copyfile(cfgpath,out/'contract.json');shutil.copyfile(__file__,out/'runner.py')
    env=dict(os.environ,GZ_SIM_SERVER_CONFIG_PATH=str(ROOT/'cache/gazebo/root/usr/share/gz/gz-sim8/server.config'),GZ_PARTITION='gprme-instrument-'+str(os.getpid()),GZ_IP='127.0.0.1',GZ_SIM_SYSTEM_PLUGIN_PATH=str(LIB),GZ_SIM_PHYSICS_ENGINE_PATH=str(LIB),SDF_PATH=str(ROOT/'cache/gazebo/root/usr/share/sdformat14/1.11'),PYTHONPATH=str(ROOT/'cache/gazebo/root/usr/lib/python3/dist-packages'),LD_LIBRARY_PATH=str(LIB),CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    rows=[];started=time.monotonic()
    for name in cfg['cases']:
        log=out/(name+'.log')
        with log.open('x') as stream:
            result=subprocess.run(['/usr/bin/python3',__file__,'--case',name,'--out',str(out)],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=90)
        if result.returncode:raise RuntimeError('retained instrumentation failure: '+str(log))
        row=json.loads((out/(name+'-result.json')).read_text());row['log_sha256']=sha(log);rows.append(row)
        print(json.dumps({'case':name,'effective_track':row['inferred_effective_rolling_track_m'],'wheel_error':row['max_measured_wheel_command_error_rad_s']}),flush=True)
    report={'schema':1,'status':'executed_original_native_actuator_instrumentation','calibration':False,'confirmatory':False,'model_calls':0,'gpu_work':False,
            'config_sha256':sha(cfgpath),'runner_sha256':sha(__file__),'original_source_sha256':cfg['source_pin'],
            'rows':rows,'wall_seconds':time.monotonic()-started,'limits':cfg['limits']+['Wheel joint and native body measurements support effective kinematic gain; contact point geometry is not directly measured.']}
    (ROOT/'data/manifests/gazebo_instrumentation_v3.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
