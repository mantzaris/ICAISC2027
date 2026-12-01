#!/usr/bin/env python3
"""Reconcile retained full-episode native artifacts without accessing heldout data."""
import argparse,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read_lines(path):return [json.loads(line) for line in path.read_text().splitlines()]
def main():
 parser=argparse.ArgumentParser();parser.add_argument('--label',default='');args=parser.parse_args()
 if args.label and not args.label.replace('_','').isalnum():raise ValueError('invalid label')
 manifests={};rows=[];checks=0
 for backend in ['reference','vmas','gazebo']:
  p=ROOT/'data/manifests'/f'native_{backend}_development{args.label}.json';x=json.loads(p.read_text());manifests[str(p.relative_to(ROOT))]=sha(p)
  assert not x['source_drift'] and x['model_calls']==0 and not x['heldout_events_loaded'];checks+=1
  snapshot=ROOT/x['source_snapshot_path']
  for name,expected in x['source_sha256'].items():assert sha(snapshot/name)==expected;checks+=1
  for name,expected in x['external_sha256'].items():assert sha(snapshot/Path(name).name)==expected;checks+=1
  for row in x['rows']:
   directory=ROOT/row['path']
   for name,expected in row['artifact_sha256'].items():assert sha(directory/name)==expected;checks+=1
   for name,expected in row['native_artifact_sha256'].items():assert sha(ROOT/name)==expected;checks+=1
   metrics=json.loads((directory/'metrics.json').read_text());assert metrics==row['metrics'] and metrics['status']=='completed' and metrics['physics_steps']==1800 and metrics['model_requests']==0;checks+=1
   events=read_lines(directory/'events.jsonl');assert events[0]['engine']==metrics['engine'];checks+=1
   raw_pose_scope='1Hz persisted; runner-only0.1s summary cannot be independently rederived'
   derived={}
   if (directory/'physics_ticks.jsonl').exists():
    ticks=read_lines(directory/'physics_ticks.jsonl');assert len(ticks)==1800;previous=row['initial_positions'];travel=0.;penetration=0.;speed=0.;boundary=0.
    for i,tick in enumerate(ticks):
     assert abs(tick['time']-(i+1)*.1)<1e-7
     bodies=tick['bodies'];names=list(bodies)
     for j,name in enumerate(names):
      body=bodies[name];position=body['position'];travel+=math.dist(previous[name],position);previous[name]=position;speed=max(speed,body['speed']);boundary=max(boundary,.25-position[0],.25-position[1],position[0]-39.75,position[1]-39.75)
      for other in names[j+1:]:penetration=max(penetration,.5-math.dist(position,bodies[other]['position']))
      if backend!='reference':
       native=tick['native_states'][name];assert native['position']==position and native['heading']==body['heading'];assert abs(math.hypot(*native['velocity'])-body['speed'])<1e-12
    assert abs(travel-row['0.1s_trajectory_chord_sum_m'])<1e-8 and abs(penetration-row['maximum_pair_penetration_m'])<1e-12 and abs(speed-row['maximum_endpoint_speed_m_per_s'])<1e-12;checks+=len(ticks)
    raw_pose_scope='fsynced0.1s body/native state; all motion/pair-penetration/speed metrics independently rederived'
    derived={'trajectory_chord_sum_m':travel,'maximum_pair_penetration_m':penetration,'maximum_endpoint_speed_m_per_s':speed,'maximum_boundary_penetration_m':max(0.,boundary)}
   if backend=='gazebo':
    paths=[ROOT/name for name in row['native_artifact_sha256'] if name.endswith('/native_trace.jsonl')];assert len(paths)==1;native=read_lines(paths[0]);assert len(native)==1800 and [r['iterations'] for r in native]==list(range(10,18001,10));checks+=1
    if (directory/'physics_ticks.jsonl').exists():
     assert all(r['states']==t['native_states'] for r,t in zip(native,ticks));checks+=1
   rows.append({'engine':backend,'seed':row['seed'],'valid_tasks':metrics['valid_tasks'],'weighted_completion':metrics['completion'],'p95_latency_s':metrics['p95_valid_latency_seconds'],'wall_seconds':metrics['wall_seconds'],'recorded_0.1s_trajectory_chord_sum_m':row['0.1s_trajectory_chord_sum_m'],'raw_pose_scope':raw_pose_scope,'derived':derived})
 report={'schema':1,'status':'passed_independent_artifact_reconciliation','confirmatory':False,'fidelity_gate_passed':False,'manifest_sha256':manifests,'audit_script_sha256':sha(__file__),'checks':checks,'rows':rows,'limits':['Reconciliation does not validate real hardware or hydrodynamics.','Two development seeds do not establish method ranking or independent flood generalization.','Original primitive tolerances and finite native contact calibration remain failed.','Native physical integration and contact differ from reference; source versions remain separate.']}
 (ROOT/'data/manifests'/f'native_development_audit{args.label}.json').write_text(json.dumps(report,indent=2)+'\n');print('reconciled',checks,'checks')
if __name__=='__main__':main()
