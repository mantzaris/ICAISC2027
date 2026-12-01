#!/usr/bin/env python3
"""Native local Gazebo/DART wheel-driven primitive checks, no rendering or GPU."""
import argparse,hashlib,json,math,os,resource,subprocess,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
LIB=ROOT/'cache/gazebo/root/usr/lib/x86_64-linux-gnu'
sha=lambda path:hashlib.sha256(Path(path).read_bytes()).hexdigest()

def robot(name,x=0.,yaw=0.):
    wheel=''
    for side,y in [('left',.22),('right',-.22)]:
        wheel+=f'''<link name="{side}"><pose>0 {y} 0.10 1.57079632679 0 0</pose><inertial><mass>0.1</mass><inertia><ixx>0.0005</ixx><iyy>0.0005</iyy><izz>0.0005</izz></inertia></inertial><collision name="wheel"><geometry><cylinder><radius>0.1</radius><length>0.04</length></cylinder></geometry><surface><friction><ode><mu>1</mu><mu2>1</mu2></ode></friction></surface></collision></link><joint name="{side}_joint" type="revolute"><parent>body</parent><child>{side}</child><axis><xyz expressed_in="__model__">0 1 0</xyz><limit><effort>100</effort><velocity>100</velocity></limit></axis></joint>'''
    casters=''
    for i,cx in enumerate([-.18,.18]):
        casters+=f'''<link name="caster{i}"><pose>{cx} 0 0.05 0 0 0</pose><inertial><mass>0.01</mass><inertia><ixx>0.00001</ixx><iyy>0.00001</iyy><izz>0.00001</izz></inertia></inertial><collision name="caster"><geometry><sphere><radius>0.05</radius></sphere></geometry><surface><friction><ode><mu>0</mu><mu2>0</mu2></ode></friction></surface></collision></link><joint name="caster{i}_joint" type="fixed"><parent>body</parent><child>caster{i}</child></joint>'''
    return f'''<model name="{name}"><pose>{x} 0 0 0 0 {yaw}</pose><link name="body"><pose>0 0 0.2 0 0 0</pose><inertial><mass>1</mass><inertia><ixx>0.019</ixx><iyy>0.019</iyy><izz>0.03125</izz></inertia></inertial><collision name="body"><geometry><cylinder><radius>0.25</radius><length>0.15</length></cylinder></geometry></collision></link>{wheel}{casters}</model>'''

def sdf(name):
    pair=name=='two_body_contact_5s';wall=name=='wall_contact_6s'
    models=robot('body0',-1 if pair else 0)+(robot('body1',1,math.pi) if pair else '')
    if wall:models+='<model name="wall"><static>true</static><pose>2.1 0 1 0 0 0</pose><link name="wall"><collision name="wall"><geometry><box><size>0.2 4 2</size></box></geometry></collision></link></model>'
    return f'''<?xml version="1.0"?><sdf version="1.10"><world name="fidelity"><gravity>0 0 -9.81</gravity><physics name="physics" type="ignored"><max_step_size>0.01</max_step_size><real_time_factor>0</real_time_factor></physics><plugin filename="{LIB/'libgz-sim8-physics-system.so.8.15.0'}" name="gz::sim::systems::Physics"><engine><filename>{LIB/'libgz-physics7-dartsim-plugin.so.7.9.0'}</filename></engine></plugin><model name="floor"><static>true</static><link name="floor"><collision name="floor"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry><surface><friction><ode><mu>1</mu><mu2>1</mu2></ode></friction></surface></collision></link></model>{models}</world></sdf>'''

def one_case(name,out):
    import gz.math7
    import gz.sim8 as sim
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    source=out/(name+'.sdf');source.write_text(sdf(name));fixture=sim.TestFixture(str(source));trace=[];handles=[]
    seconds={'straight_5s':5,'in_place_turn_2s':2,'curved_drive_4s':4,'bounded_acceleration_braking_6s':6,'decision_delay_2s_then_drive_2s':4,'wall_contact_6s':6,'two_body_contact_5s':5}[name]
    def pre(info,ecm):
        if not handles:
            world=sim.World(sim.world_entity(ecm))
            for i in range(2 if name=='two_body_contact_5s' else 1):
                model=sim.Model(world.model_by_name(ecm,f'body{i}'))
                handles.append((sim.Link(model.link_by_name(ecm,'body')),sim.Joint(model.joint_by_name(ecm,'left_joint')),sim.Joint(model.joint_by_name(ecm,'right_joint'))))
        now=(info.iterations-1)*.01
        # Match the 0.1s command contract; DART integrates ten native steps.
        command_time=math.floor((now+1e-9)/.1)*.1
        if name=='in_place_turn_2s':v,w=0.,.5
        elif name=='curved_drive_4s':v,w=.5,.5
        elif name=='bounded_acceleration_braking_6s':
            midpoint=command_time+.05;v,w=min(.5,.25*midpoint,.25*(6-midpoint)),0.
        elif name=='decision_delay_2s_then_drive_2s':v,w=(0. if command_time<2 else .5),0.
        else:v,w=.5,0.
        for body,left,right in handles:
            left.set_velocity(ecm,[(v-w*.44/2)/.1]);right.set_velocity(ecm,[(v+w*.44/2)/.1])
    def post(info,ecm):
        if info.iterations%10:return
        bodies=[]
        for body,left,right in handles:
            pose=body.world_pose(ecm)
            if pose is None:raise RuntimeError('native world pose missing')
            bodies.append({'position':[pose.pos().x(),pose.pos().y()],'height':pose.pos().z(),'heading':pose.rot().yaw()})
        trace.append({'time':info.iterations*.01,'bodies':bodies})
    fixture.on_pre_update(pre);fixture.on_post_update(post);fixture.finalize()
    began=time.monotonic();fixture.server().run(True,int(seconds/.01),False);elapsed=time.monotonic()-began
    if len(trace)!=int(seconds/.1):raise RuntimeError('missing native Gazebo steps')
    endpoint=trace[-1]['bodies'][0];expected={'straight_5s':(2.5,0,0),'in_place_turn_2s':(0,0,1.),'curved_drive_4s':(math.sin(2),1-math.cos(2),2.),'bounded_acceleration_braking_6s':(2.,0,0),'decision_delay_2s_then_drive_2s':(1.,0,0)}.get(name)
    result={'case':name,'native_steps':int(seconds/.01),'endpoint':endpoint,'expected_analytic_endpoint':expected,'wall_seconds':elapsed}
    if expected:
        result['endpoint_error_m']=math.dist(endpoint['position'],expected[:2]);result['heading_error_rad']=abs((endpoint['heading']-expected[2]+math.pi)%(2*math.pi)-math.pi)
        result['passed']=result['endpoint_error_m']<=.02 and result['heading_error_rad']<=.02
    if name=='decision_delay_2s_then_drive_2s':
        result['maximum_pre_release_displacement_m']=max(math.hypot(*r['bodies'][0]['position']) for r in trace if r['time']<=2.)
        result['passed']=result['passed'] and result['maximum_pre_release_displacement_m']<=.0001
    if name=='wall_contact_6s':
        penetration=max(0.,max(r['bodies'][0]['position'][0]+.25-2 for r in trace));result.update(maximum_contact_penetration_m=penetration,passed=penetration<=.05)
    if name=='two_body_contact_5s':
        penetration=max(0.,max(.5-math.dist(*[b['position'] for b in r['bodies']]) for r in trace));result.update(maximum_contact_penetration_m=penetration,passed=penetration<=.05)
    path=out/(name+'-trace.json');path.write_text(json.dumps(trace,separators=(',',':'))+'\n')
    result.update(trace_path=str(path.relative_to(ROOT)),trace_sha256=sha(path),sdf_path=str(source.relative_to(ROOT)),sdf_sha256=sha(source))
    (out/(name+'-result.json')).write_text(json.dumps(result,indent=2)+'\n')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--case');parser.add_argument('--out',type=Path);args=parser.parse_args()
    if args.case:return one_case(args.case,args.out)
    contract=ROOT/'configs/fidelity_primitive_validation.json';cfg=json.loads(contract.read_text());out=ROOT/'work/fidelity'/('gazebo-'+sha(contract)[:12]);out.mkdir(parents=True,exist_ok=False)
    env=dict(os.environ,GZ_SIM_SERVER_CONFIG_PATH=str(ROOT/'cache/gazebo/root/usr/share/gz/gz-sim8/server.config'),GZ_PARTITION='gprme-fidelity-'+str(os.getpid()),GZ_IP='127.0.0.1',GZ_SIM_SYSTEM_PLUGIN_PATH=str(LIB),GZ_SIM_PHYSICS_ENGINE_PATH=str(LIB),SDF_PATH=str(ROOT/'cache/gazebo/root/usr/share/sdformat14/1.11'),PYTHONPATH=str(ROOT/'cache/gazebo/root/usr/lib/python3/dist-packages'),LD_LIBRARY_PATH=str(LIB),CUDA_VISIBLE_DEVICES='')
    rows=[];started=time.monotonic()
    for name in cfg['cases']:
        log=out/(name+'.log')
        with log.open('w') as stream:
            result=subprocess.run(['/usr/bin/python3',__file__,'--case',name,'--out',str(out)],cwd=ROOT,env=env,stdout=stream,stderr=subprocess.STDOUT,timeout=90)
        if result.returncode:raise RuntimeError(f'Gazebo case failed to execute: {name}; see {log}')
        row=json.loads((out/(name+'-result.json')).read_text());row['log_sha256']=sha(log);rows.append(row);print(name,row['passed'],flush=True)
    report={'schema':1,'status':'executed_native_gazebo_dart_development_primitives','confirmatory':False,'gpu_work':False,'model_calls':0,'wall_seconds':time.monotonic()-started,'engine':'Gazebo Harmonic8.15.0/DART','contract_sha256':sha(contract),'script_sha256':sha(__file__),'dependency_manifest_sha256':sha(ROOT/'data/manifests/local_gazebo_dependencies.json'),'rows':rows,'all_cases_passed':all(r['passed'] for r in rows),'limits':['Real native DART contact and joint dynamics with procedural differential-drive wheel robot.','Robot contact embodiment differs from VMAS planar disks and CPU exceptional collision projection.','Open-loop primitives are not full unchanged-policy transfer or sim-to-real validation.','All frozen-tolerance failures are retained; no result-based tuning performed.']}
    (ROOT/'data/manifests/gazebo_primitive_validation.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
