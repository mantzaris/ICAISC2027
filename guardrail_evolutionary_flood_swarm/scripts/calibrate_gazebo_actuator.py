#!/usr/bin/env python3
"""Two prospectively bounded, native-state-only Gazebo actuator calibrations."""
import argparse, hashlib, json, math, os, resource, shutil, subprocess, sys, time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];LIB=ROOT/'cache/gazebo/root/usr/lib/x86_64-linux-gnu'
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def one_case(name,gain,out,cfg):
    import gz.math7
    import gz.sim8 as sim
    from run_gazebo_primitives import sdf
    resource.setrlimit(resource.RLIMIT_CORE,(0,0));source=out/(name+'.sdf');source.write_text(sdf(name))
    fixture=sim.TestFixture(str(source));handles=[];trace=[];desired=[];commands=[]
    seconds={'straight_5s':5,'in_place_turn_2s':2,'curved_drive_4s':4,'bounded_acceleration_braking_6s':6,'decision_delay_2s_then_drive_2s':4,'wall_contact_6s':6,'two_body_contact_5s':5}[name]
    def pre(info,ecm):
        if not handles:
            world=sim.World(sim.world_entity(ecm))
            for index in range(2 if name=='two_body_contact_5s' else 1):
                model=sim.Model(world.model_by_name(ecm,f'body{index}'));body=sim.Link(model.link_by_name(ecm,'body'));body.enable_velocity_checks(ecm)
                left=sim.Joint(model.joint_by_name(ecm,'left_joint'));right=sim.Joint(model.joint_by_name(ecm,'right_joint'))
                left.enable_velocity_check(ecm);right.enable_velocity_check(ecm);handles.append((body,left,right));desired.append(0. if index==0 else math.pi)
        now=(info.iterations-1)*.01;outer=math.floor((now+1e-9)/.1)*.1
        if name=='in_place_turn_2s':v,w=0.,.5
        elif name=='curved_drive_4s':v,w=.5,.5
        elif name=='bounded_acceleration_braking_6s':
            midpoint=outer+.05;v,w=min(.5,.25*midpoint,.25*(6-midpoint)),0.
        elif name=='decision_delay_2s_then_drive_2s':v,w=(0. if outer<2 else .5),0.
        else:v,w=.5,0.
        commands.clear()
        for i,(body,left,right) in enumerate(handles):
            pose=body.world_pose(ecm);heading=pose.rot().yaw() if pose is not None else desired[i]
            error=(desired[i]-heading+math.pi)%(2*math.pi)-math.pi
            yaw=max(-cfg['yaw_command_limit_rad_per_s'],min(cfg['yaw_command_limit_rad_per_s'],w+gain*error))
            wheels=[(v-yaw*cfg['effective_rolling_track_m']/2)/.1,(v+yaw*cfg['effective_rolling_track_m']/2)/.1]
            left.set_velocity(ecm,[wheels[0]]);right.set_velocity(ecm,[wheels[1]])
            commands.append({'desired_twist':[v,w],'desired_heading':desired[i],'native_heading_before':heading,'heading_error':error,'actuator_yaw_command':yaw,'wheel_command':wheels})
            desired[i]+=w*.01
    def post(info,ecm):
        bodies=[]
        for i,(body,left,right) in enumerate(handles):
            pose=body.world_pose(ecm);v=body.world_linear_velocity(ecm);w=body.world_angular_velocity(ecm)
            if pose is None or v is None or w is None:raise RuntimeError('missing native state')
            bodies.append({'position':[pose.pos().x(),pose.pos().y()],'height':pose.pos().z(),'heading':pose.rot().yaw(),
                           'velocity':[v.x(),v.y()],'angular_velocity':w.z(),'wheel_velocity':[left.velocity(ecm)[0],right.velocity(ecm)[0]],**commands[i]})
        trace.append({'time':info.iterations*.01,'bodies':bodies})
    fixture.on_pre_update(pre);fixture.on_post_update(post);fixture.finalize();started=time.monotonic();fixture.server().run(True,round(seconds/.01),False)
    if len(trace)!=round(seconds/.01):raise RuntimeError('missing native steps')
    path=out/(name+'-trace.jsonl')
    with path.open('x') as stream:
        for row in trace:stream.write(json.dumps(row,separators=(',',':'))+'\n')
        stream.flush();os.fsync(stream.fileno())
    endpoint=trace[-1]['bodies'][0];expected={'straight_5s':(2.5,0,0),'in_place_turn_2s':(0,0,1.),'curved_drive_4s':(math.sin(2),1-math.cos(2),2.),'bounded_acceleration_braking_6s':(2.,0,0),'decision_delay_2s_then_drive_2s':(1.,0,0)}.get(name)
    result={'case':name,'gain':gain,'native_steps':len(trace),'wall_seconds':time.monotonic()-started,'endpoint':endpoint,'expected_analytic_endpoint':expected,'passed':True}
    tolerance=cfg['tolerances']
    if expected:
        result['endpoint_error_m']=math.dist(endpoint['position'],expected[:2]);result['heading_error_rad']=abs((endpoint['heading']-expected[2]+math.pi)%(2*math.pi)-math.pi)
        result['passed']=result['endpoint_error_m']<=tolerance['unobstructed_endpoint_error_m'] and result['heading_error_rad']<=tolerance['heading_error_rad']
    if name=='decision_delay_2s_then_drive_2s':
        result['maximum_pre_release_displacement_m']=max(math.hypot(*r['bodies'][0]['position']) for r in trace if r['time']<=2.)
        result['passed'] &= result['maximum_pre_release_displacement_m']<=tolerance['delay_position_before_release_m']
    if name=='wall_contact_6s':
        result['maximum_contact_penetration_m']=max(0.,max(r['bodies'][0]['position'][0]+.25-2 for r in trace));result['passed']=result['maximum_contact_penetration_m']<=tolerance['contact_penetration_m']
    if name=='two_body_contact_5s':
        result['maximum_contact_penetration_m']=max(0.,max(.5-math.dist(*[b['position'] for b in r['bodies']]) for r in trace));result['passed']=result['maximum_contact_penetration_m']<=tolerance['contact_penetration_m']
    result['maximum_actuator_yaw_command_rad_s']=max(abs(b['actuator_yaw_command']) for r in trace for b in r['bodies'])
    result.update(trace_path=str(path.relative_to(ROOT)),trace_sha256=sha(path),sdf_path=str(source.relative_to(ROOT)),sdf_sha256=sha(source))
    (out/(name+'-result.json')).write_text(json.dumps(result,indent=2)+'\n')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--case');parser.add_argument('--gain',type=float);parser.add_argument('--out',type=Path);args=parser.parse_args()
    cfgpath=ROOT/'configs/gazebo_actuator_development_v3.json';cfg=json.loads(cfgpath.read_text())
    if args.case:return one_case(args.case,args.gain,args.out,cfg)
    if sha(ROOT/'data/manifests/gazebo_instrumentation_v3.json')!=cfg['instrumentation_manifest_sha256'] or sha(ROOT/'scripts/run_gazebo_primitives.py')!=cfg['original_source_sha256']:raise RuntimeError('native calibration evidence/source changed')
    out=ROOT/'work/fidelity'/('gazebo-actuator-v3-'+sha(cfgpath)[:12]);out.mkdir(exist_ok=False)
    shutil.copyfile(cfgpath,out/'contract.json');shutil.copyfile(__file__,out/'runner.py')
    env=dict(os.environ,GZ_SIM_SERVER_CONFIG_PATH=str(ROOT/'cache/gazebo/root/usr/share/gz/gz-sim8/server.config'),GZ_PARTITION='gprme-actuator-'+str(os.getpid()),GZ_IP='127.0.0.1',GZ_SIM_SYSTEM_PLUGIN_PATH=str(LIB),GZ_SIM_PHYSICS_ENGINE_PATH=str(LIB),SDF_PATH=str(ROOT/'cache/gazebo/root/usr/share/sdformat14/1.11'),PYTHONPATH=str(ROOT/'cache/gazebo/root/usr/lib/python3/dist-packages'),LD_LIBRARY_PATH=str(LIB),CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
    started=time.monotonic();rows=[]
    for gain in cfg['heading_feedback_gains_per_s']:
        folder=out/f'gain{gain:g}';folder.mkdir();cases=[]
        for name in cfg['cases']:
            log=folder/(name+'.log')
            with log.open('x') as stream:result=subprocess.run(['/usr/bin/python3',__file__,'--case',name,'--gain',str(gain),'--out',str(folder)],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=90)
            if result.returncode:raise RuntimeError('retained native calibration failure: '+str(log))
            row=json.loads((folder/(name+'-result.json')).read_text());row['log_sha256']=sha(log);cases.append(row)
            print(json.dumps({'gain':gain,'case':name,'passed':row['passed']}),flush=True)
        rows.append({'heading_feedback_gain_per_s':gain,'cases':cases,'all_passed':all(c['passed'] for c in cases)})
    report={'schema':1,'status':'executed_native_actuator_development_calibration','independent_validation':False,'confirmatory':False,'model_calls':0,'gpu_work':False,'rows':rows,'wall_seconds':time.monotonic()-started,'config_sha256':sha(cfgpath),'runner_sha256':sha(__file__),'selected_gain':next((r['heading_feedback_gain_per_s'] for r in rows if r['all_passed']),None),'limits':cfg['limits']}
    (ROOT/'data/manifests/gazebo_actuator_development_v3.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
