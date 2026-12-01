#!/usr/bin/env python3
"""Execute only the two frozen development events with the untuned classical actor."""
import gzip,hashlib,json,time
import gprme
from pathlib import Path
from gprme.replay import load_replay,ReplayWorld
from gprme.world import development_world
from gprme.engine import Engine
from gprme.controllers import ClassicalController
from gprme.serving import FixtureBackend
from gprme.evidence import DurableRecords
from gprme.schema import canonical,compile_genome

ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()

def main():
 runtime_dir=Path(gprme.__file__).resolve().parent
 sources={f'src/gprme/{p.name}':sha(p) for p in sorted(runtime_dir.glob('*.py'))}
 manifest=ROOT/'data/manifests/usgs_data_manifest.json';genome=compile_genome(json.loads((ROOT/'configs/pilot_genome.json').read_text()))
 key=hashlib.sha256(canonical({'source':sources,'data':sha(manifest),'genome':genome}).encode()).hexdigest()[:16]
 output=ROOT/'work/usgs/development'/key;output.mkdir(parents=True,exist_ok=False)
 snapshots=output/'source_snapshot';snapshots.mkdir()
 for name in sources:(snapshots/Path(name).name).write_bytes((runtime_dir/Path(name).name).read_bytes())
 events=[row for row in json.loads(manifest.read_text())['events'] if row['split']=='development']
 rows=[];began=time.monotonic()
 for index,event in enumerate(events):
  path=output/event['id'];path.mkdir()
  replay=load_replay(ROOT,event['id']);world=ReplayWorld.from_world(development_world(4200+index,8,'healthy'),replay)
  controller=ClassicalController();backend=FixtureBackend(controller.decide);backend.name='CLASSICAL_USGS_DEVELOPMENT'
  engine=Engine(world,backend,genome=genome,journal=path/'credits.jsonl');streams=[]
  for name in ('events','requests_log','trajectory'):
   stream=DurableRecords(path/(name+'.jsonl'),getattr(engine,name));setattr(engine,name,stream);streams.append(stream)
  stream=DurableRecords(path/'network.jsonl',engine.network.events);engine.network.events=stream;streams.append(stream)
  try:metrics=engine.run()
  finally:
   engine.close()
   for stream in streams:stream.close()
  (path/'metrics.json').write_text(json.dumps(metrics,indent=2)+'\n')
  observation_events=[row for row in engine.events if row['kind']=='observation']
  missing=sum(row['kind']=='sample_unavailable' for row in engine.events)
  if metrics['status']!='completed':raise RuntimeError('development replay execution failed; retained raw run')
  if any('measurement_metadata' not in row for row in observation_events):
   raise AssertionError('real observation provenance missing from engine event')
  result={'event_id':event['id'],'world_seed':world.seed,'metrics':metrics,'observations':len(observation_events),'unavailable_samples':missing,'path':str(path.relative_to(ROOT)),'artifact_sha256':{p.name:sha(p) for p in path.iterdir() if p.is_file()}}
  rows.append(result);print(event['id'],'valid_tasks',metrics['valid_tasks'],'observations',len(observation_events),'missing_samples',missing,flush=True)
 drift={name:sha(runtime_dir/Path(name).name) for name in sources if sha(runtime_dir/Path(name).name)!=sources[name]}
 report={'schema':1,'status':'development_replay_executed' if not drift else 'executed_source_drift_requires_review','confirmatory':False,'heldout_events_loaded':False,'data_manifest_sha256':sha(manifest),'runner_sha256':sha(__file__),'source_sha256':sources,'source_drift':drift,'source_snapshot_path':str(snapshots.relative_to(ROOT)),'rows':rows,'wall_seconds':time.monotonic()-began,'model_calls':0,'gpu_work':False,'limits':['Only the two predetermined development events are evaluated.','Uniform normalized station-stream temporal forcing; geometry, tasks, radio, sensors/noise are synthetic.','Later-revised observed values are assumed available at their observation time; actual USGS telemetry arrival is unknown.','Untuned conventional controller; not a generative method comparison or independent-engine fidelity.']}
 (ROOT/'data/manifests/usgs_development_replay.json').write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
