#!/usr/bin/env python3
"""Complete matched development episodes with independently integrated bodies."""
import argparse,hashlib,json,math,time
from pathlib import Path
import gprme
from gprme.world import development_world
from gprme.engine import Engine
from gprme.controllers import ClassicalController
from gprme.serving import FixtureBackend
from gprme.evidence import DurableRecords
from gprme.schema import canonical,compile_genome

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--engine',choices=('reference','vmas','gazebo'),required=True);parser.add_argument('--contract',default='configs/native_episode_development.json');parser.add_argument('--report-label',default='');args=parser.parse_args()
 if args.report_label and not args.report_label.replace('_','').isalnum():raise ValueError('invalid report label')
 if args.engine=='vmas':
  import torch;torch.set_num_threads(1)
  from gprme.fidelity_vmas import VmasWorld
 if args.engine=='gazebo':from gprme.fidelity_gazebo import GazeboWorld
 contract=ROOT/args.contract;cfg=json.loads(contract.read_text());runtime=Path(gprme.__file__).resolve().parent
 sources={p.name:sha(p) for p in sorted(runtime.glob('*.py'))};external={str(p.relative_to(ROOT)):sha(p) for p in [Path(__file__),ROOT/'scripts/gazebo_world_worker.py',ROOT/'scripts/run_gazebo_primitives.py']}
 genome=compile_genome(json.loads((ROOT/cfg['genome']).read_text()));key=hashlib.sha256(canonical({'sources':sources,'external':external,'contract':sha(contract),'genome':genome}).encode()).hexdigest()[:16]
 output=ROOT/'work/fidelity/episodes'/key/args.engine;output.mkdir(parents=True,exist_ok=False);snapshot=output/'source_snapshot';snapshot.mkdir()
 for name in sources:(snapshot/name).write_bytes((runtime/name).read_bytes())
 for name in external:(snapshot/Path(name).name).write_bytes((ROOT/name).read_bytes())
 rows=[];started=time.monotonic()
 for seed in cfg['seeds']:
  path=output/str(seed);path.mkdir();world=development_world(seed,cfg['bodies'],cfg['condition']);world.horizon=cfg['horizon']
  if args.engine=='vmas':world=VmasWorld.from_world(world,substeps=cfg['vmas']['substeps'],contact_force=cfg['vmas']['collision_force'])
  elif args.engine=='gazebo':world=GazeboWorld.from_world(world)
  identity=world.backend_identity() if hasattr(world,'backend_identity') else {'engine':'cpu_reference_v1'}
  actor=ClassicalController();backend=FixtureBackend(actor.decide);backend.name='CLASSICAL_NATIVE_DEVELOPMENT'
  engine=Engine(world,backend,genome=genome,journal=path/'credits.jsonl');streams=[]
  for name in ('events','requests_log','trajectory'):
   stream=DurableRecords(path/(name+'.jsonl'),getattr(engine,name));setattr(engine,name,stream);streams.append(stream)
  stream=DurableRecords(path/'network.jsonl',engine.network.events);engine.network.events=stream;streams.append(stream)
  physics=DurableRecords(path/'physics_ticks.jsonl');streams.append(physics)
  initial_positions={b.id:[b.x,b.y] for b in world.bodies}
  max_penetration=0.;max_speed=0.;max_obstacle_penetration=0.;travel={b.id:0. for b in world.bodies};previous={b.id:(b.x,b.y) for b in world.bodies};began=time.monotonic()
  try:
   while engine.now<world.horizon-1e-9:
    engine.advance_until(min(world.horizon,(engine.tick_index+1)*world.dt))
    physics.append({'time':engine.now,'bodies':{b.id:{'position':[b.x,b.y],'heading':b.heading,'speed':b.speed,'energy':b.energy,'alive':b.alive} for b in world.bodies},'native_states':getattr(world,'native_states',None)})
    for i,b in enumerate(world.bodies):
     travel[b.id]+=math.dist(previous[b.id],(b.x,b.y));previous[b.id]=(b.x,b.y);max_speed=max(max_speed,b.speed)
     for other in world.bodies[i+1:]:max_penetration=max(max_penetration,.5-math.dist((b.x,b.y),(other.x,other.y)))
     for x0,y0,x1,y1 in world.obstacles:
      d=math.hypot(b.x-max(x0,min(x1,b.x)),b.y-max(y0,min(y1,b.y)));max_obstacle_penetration=max(max_obstacle_penetration,.25-d)
   # run() performs normal terminal accounting/drain and metrics, with no steps
   # remaining after the explicit measured loop.
   metrics=engine.run();metrics['wall_seconds']=time.monotonic()-began
  finally:
   engine.close()
   for stream in streams:stream.close()
   if hasattr(world,'close'):world.close()
  if metrics['engine']!=identity['engine']:raise AssertionError('engine provenance mismatch')
  (path/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
  native_artifacts={}
  if getattr(world,'native_run_path',None):
   folder=ROOT/world.native_run_path;native_artifacts={str(p.relative_to(ROOT)):sha(p) for p in folder.iterdir() if p.is_file()}
  row={'seed':seed,'initial_positions':initial_positions,'metrics':metrics,'backend_identity':identity,'native_control_steps':getattr(world,'native_steps',None),'maximum_pair_penetration_m':max_penetration,'maximum_obstacle_penetration_m':max_obstacle_penetration,'maximum_endpoint_speed_m_per_s':max_speed,'0.1s_trajectory_chord_sum_m':sum(travel.values()),'path':str(path.relative_to(ROOT)),'artifact_sha256':{p.name:sha(p) for p in path.iterdir() if p.is_file()},'native_artifact_sha256':native_artifacts}
  rows.append(row);print(args.engine,seed,metrics['status'],metrics['valid_tasks'],'pair_penetration',max_penetration,'wall',metrics['wall_seconds'],flush=True)
 drift={name:sha(runtime/name) for name in sources if sha(runtime/name)!=sources[name]};drift.update({name:sha(ROOT/name) for name in external if sha(ROOT/name)!=external[name]})
 report={'schema':1,'status':'executed_full_native_development' if not drift else 'source_drift_requires_review','engine':args.engine,'confirmatory':False,'fidelity_gate_passed':False,'contract_sha256':sha(contract),'source_sha256':sources,'external_sha256':external,'source_drift':drift,'source_snapshot_path':str(snapshot.relative_to(ROOT)),'rows':rows,'wall_seconds':time.monotonic()-started,'model_calls':0,'gpu_work':False,'heldout_events_loaded':False,'limits':['Only two fixed healthy development seeds; no selected-policy ranking or confirmatory inference.','High-level policy, public route planner, bounded desired commands, sensing and radio code shared; physical integration/contact independent.','Native soft contacts/wheel dynamics and simultaneous integration differ from reference sequential exceptional projection.','Original primitive failures and all finite contact-calibration failures remain failures.','Gazebo snapshot restoration and failed-host entity removal not yet supported.']}
 (ROOT/'data/manifests'/('native_'+args.engine+'_development'+args.report_label+'.json')).write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
