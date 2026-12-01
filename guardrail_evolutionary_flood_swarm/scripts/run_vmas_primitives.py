#!/usr/bin/env python3
"""Execute native VMAS CPU primitives against the frozen development contract."""
import hashlib,json,math,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'cache/fidelity_packages'))
import torch
import vmas
from vmas.simulator.core import Agent,World,Sphere,Landmark,Box
from vmas.simulator.dynamics.diff_drive import DiffDrive

def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def make_world(pair=False,wall=False):
 world=World(batch_dim=1,device=torch.device('cpu'),dt=.1,drag=0,linear_friction=0,angular_friction=0,substeps=1)
 for i in range(2 if pair else 1):
  agent=Agent(name=f'body{i}',shape=Sphere(radius=.25),collide=True,rotatable=True,u_range=[.5,1.],dynamics=DiffDrive(world,integration='rk4'))
  world.add_agent(agent)
  agent.set_pos(torch.tensor([(-1. if pair else 0.) if i==0 else 1.,0.]),batch_index=None)
  agent.set_rot(torch.tensor([0. if i==0 else math.pi]),batch_index=None)
  agent.set_vel(torch.zeros(2),batch_index=None);agent.set_ang_vel(torch.zeros(1),batch_index=None)
 if wall:
  obstacle=Landmark(name='wall',shape=Box(length=.2,width=4.),collide=True,movable=False)
  world.add_landmark(obstacle);obstacle.set_pos(torch.tensor([2.1,0.]),batch_index=None);obstacle.set_rot(torch.zeros(1),batch_index=None)
 return world

def run_case(name):
 pair=name=='two_body_contact_5s';wall=name=='wall_contact_6s';world=make_world(pair,wall)
 seconds={'straight_5s':5,'in_place_turn_2s':2,'curved_drive_4s':4,'bounded_acceleration_braking_6s':6,'decision_delay_2s_then_drive_2s':4,'wall_contact_6s':6,'two_body_contact_5s':5}[name]
 trace=[]
 for tick in range(int(seconds/.1)):
  now=tick*.1
  if name=='in_place_turn_2s':linear,angular=0.,.5
  elif name=='curved_drive_4s':linear,angular=.5,.5
  elif name=='bounded_acceleration_braking_6s':
   midpoint=now+.05;linear=min(.5,.25*midpoint,.25*(6-midpoint));angular=0.
  elif name=='decision_delay_2s_then_drive_2s':linear,angular=(0. if now<2 else .5),0.
  else:linear,angular=.5,0.
  for agent in world.agents:
   agent.action.u=torch.tensor([[linear,angular]],dtype=torch.float32)
   agent.dynamics.process_action()
  world.step()
  trace.append({'time':(tick+1)*.1,'command':[linear,angular],'bodies':[{'position':a.state.pos[0].tolist(),'heading':float(a.state.rot[0,0]),'velocity':a.state.vel[0].tolist()} for a in world.agents]})
 endpoint=trace[-1]['bodies'][0]; expected={'straight_5s':(2.5,0,0),'in_place_turn_2s':(0,0,1.),'curved_drive_4s':(math.sin(2),1-math.cos(2),2.),'bounded_acceleration_braking_6s':(2.,0,0),'decision_delay_2s_then_drive_2s':(1.,0,0)}.get(name)
 result={'case':name,'native_steps':len(trace),'endpoint':endpoint,'expected_analytic_endpoint':expected}
 if expected:
  result['endpoint_error_m']=math.dist(endpoint['position'],expected[:2]);result['heading_error_rad']=abs((endpoint['heading']-expected[2]+math.pi)%(2*math.pi)-math.pi)
  result['passed']=result['endpoint_error_m']<=.02 and result['heading_error_rad']<=.02
 if name=='decision_delay_2s_then_drive_2s':
  result['maximum_pre_release_displacement_m']=max(math.hypot(*row['bodies'][0]['position']) for row in trace if row['time']<=2.)
  result['passed']=result['passed'] and result['maximum_pre_release_displacement_m']<=.0001
 if wall:
  penetration=max(0.,max(row['bodies'][0]['position'][0]+.25-2 for row in trace))
  result.update(maximum_contact_penetration_m=penetration,passed=penetration<=.05)
 if pair:
  penetration=max(0.,max(.5-math.dist(*[b['position'] for b in row['bodies']]) for row in trace))
  result.update(maximum_contact_penetration_m=penetration,passed=penetration<=.05)
 return result,trace

def main():
 torch.set_num_threads(1);contract=ROOT/'configs/fidelity_primitive_validation.json';cfg=json.loads(contract.read_text())
 stamp=digest(contract)[:12];out=ROOT/'work/fidelity'/('vmas-'+stamp);out.mkdir(parents=True,exist_ok=False)
 started=time.monotonic();rows=[]
 with torch.no_grad():
  for name in cfg['cases']:
   result,trace=run_case(name);path=out/(name+'.json');path.write_text(json.dumps(trace,separators=(',',':'))+'\n');result['trace_path']=str(path.relative_to(ROOT));result['trace_sha256']=digest(path);rows.append(result);print(name,result['passed'],flush=True)
 report={'schema':1,'status':'executed_independent_native_vmas_development_primitives','confirmatory':False,'gpu_work':False,'model_calls':0,'wall_seconds':time.monotonic()-started,'engine':'VMAS','version':vmas.__version__,'torch_version':torch.__version__,'device':'cpu','contract_sha256':digest(contract),'script_sha256':digest(__file__),'source_sha256':{str(p.relative_to(ROOT)):digest(p) for p in [ROOT/'cache/fidelity_packages/vmas/simulator/core.py',ROOT/'cache/fidelity_packages/vmas/simulator/dynamics/diff_drive.py']},'rows':rows,'all_cases_passed':all(row['passed'] for row in rows),'limits':['Native VMAS forces and integration run independently of gprme.World.physics.','Open-loop differential-drive commands isolate primitives; this is not a common-controller full-episode transfer or Gazebo comparison.','Soft contact forces differ from the CPU reference exceptional collision projection; every discrepancy is retained.','These development tolerances do not establish real robot or flood-physics validity.']}
 (ROOT/'data/manifests/vmas_primitive_validation.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
