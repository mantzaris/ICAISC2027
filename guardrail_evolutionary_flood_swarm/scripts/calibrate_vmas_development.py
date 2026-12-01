#!/usr/bin/env python3
"""Execute the prospective finite contact grid; preserve every failed trial."""
import hashlib,importlib.util,json,math,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 contract=ROOT/'configs/vmas_contact_development.json';cfg=json.loads(contract.read_text())
 spec=importlib.util.spec_from_file_location('original_primitives',ROOT/'scripts/run_vmas_primitives.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 if sha(ROOT/'scripts/run_vmas_primitives.py')!=cfg['primitive_script_sha256']:raise RuntimeError('primitive source drift')
 module.torch.set_num_threads(1);out=ROOT/'work/fidelity'/('vmas-contact-'+sha(contract)[:12]);out.mkdir(parents=True,exist_ok=False)
 rows=[];began=time.monotonic()
 for steps in cfg['substeps']:
  for force in cfg['collision_force']:
   def make_world(pair=False,wall=False):
    w=module.World(batch_dim=1,device=module.torch.device('cpu'),dt=.1,drag=0,linear_friction=0,angular_friction=0,substeps=steps,collision_force=force)
    for i in range(2 if pair else 1):
     a=module.Agent(name=f'body{i}',shape=module.Sphere(radius=.25),collide=True,rotatable=True,u_range=[.5,1.],dynamics=module.DiffDrive(w,integration='rk4'));w.add_agent(a)
     a.set_pos(module.torch.tensor([(-1. if pair else 0.) if i==0 else 1.,0.]),batch_index=None);a.set_rot(module.torch.tensor([0. if i==0 else math.pi]),batch_index=None);a.set_vel(module.torch.zeros(2),batch_index=None);a.set_ang_vel(module.torch.zeros(1),batch_index=None)
    if wall:
     a=module.Landmark(name='wall',shape=module.Box(length=.2,width=4.),collide=True,movable=False);w.add_landmark(a);a.set_pos(module.torch.tensor([2.1,0.]),batch_index=None);a.set_rot(module.torch.zeros(1),batch_index=None)
    return w
   module.make_world=make_world;cases=[]
   with module.torch.no_grad():
    for name in cfg['cases']:
     result,trace=module.run_case(name);p=out/f'steps{steps}-force{force}-{name}.json';p.write_text(json.dumps(trace,separators=(',',':'))+'\n');result.update(trace_path=str(p.relative_to(ROOT)),trace_sha256=sha(p));cases.append(result)
   row={'substeps':steps,'collision_force':force,'cases':cases,'all_passed':all(c['passed'] for c in cases)};rows.append(row);print(steps,force,row['all_passed'],flush=True)
 selected=next(({'substeps':r['substeps'],'collision_force':r['collision_force']} for r in rows if r['all_passed']),None)
 report={'schema':1,'status':'development_calibration_executed','confirmatory':False,'model_calls':0,'gpu_work':False,'contract_sha256':sha(contract),'runner_sha256':sha(__file__),'wall_seconds':time.monotonic()-began,'rows':rows,'selected':selected,'selection_rule':cfg['selection_rule'],'limits':['Finite development-only calibration uses all seven original primitives and unchanged tolerances.','Selected contact parameters change the native numerical contact model; CPU exceptional projection is not imposed.','No heldout events, policy outcomes, full-episode transfer, or real-world outcomes used.']}
 (ROOT/'data/manifests/vmas_contact_development.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
