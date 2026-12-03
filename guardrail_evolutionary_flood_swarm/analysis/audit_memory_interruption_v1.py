#!/usr/bin/env python3
"""Timing/usage-only interruption audit; never accesses task scores or outcomes."""
import gzip,hashlib,json
from pathlib import Path
from datetime import datetime,timezone
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def ref(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def journal(path):
 previous='0'*64;values=[]
 for i,line in enumerate(Path(path).read_text().splitlines()):
  r=json.loads(line);p=r['payload'];assert p['sequence']==i and p['previous_hash']==previous;assert hashlib.sha256(canonical(p).encode()).hexdigest()==r['sha256'];previous=r['sha256'];values.append(p['value'])
 return values
b=ROOT/'work/memory_evaluation_v1/run0';m=b/'measurements';failure=read(m/'requires_inspection.json');d=Path(failure['directory']);matrix=read(b/'matrix.json')['rows'];frozen=read(b/'freeze.json')
import sys
sys.path.insert(0,str(ROOT/'src'))
from gprme.jobs import JobSpec
failedrow=next(r for r in matrix if JobSpec(**dict(r['job'],protocol_hash=frozen['protocol_hash'])).key==failure['job_key'])
assert failedrow['block_index']==16 and failedrow['position_in_block']==3
checked=[];calls=0
for row in matrix:
 spec=JobSpec(**dict(row['job'],protocol_hash=frozen['protocol_hash']));job=m/'jobs'/spec.key
 if not (job/'complete.json').exists():continue
 assert read(job/'complete.json')['result_sha256']==sha(job/'result.json')
 episodes=list((m/'episodes'/spec.key).iterdir());assert len(episodes)==1;episode=episodes[0];values=journal(episode/'inference_journal.jsonl');seals={v['ticket']:v for v in values if v['event']=='completion'}
 collections=[v for v in values if v['event']=='collection'];assert all(v['phase']!='ordinary_controller_collection' or v['time']+1e-8>=seals[v['ticket']]['available_sim_time'] for v in collections)
 settlement=read(episode/'settlement.json');assert not settlement['cleanup_errors'] and not settlement['unknown_usage_request_ids'] and settlement['error'] is None;calls+=settlement['costs']['requests']
 checked.append({'block_index':row['block_index'],'position_in_block':row['position_in_block'],'job_key':spec.key,'journal':ref(episode/'inference_journal.jsonl'),'ordinary_collections':sum(v['phase']=='ordinary_controller_collection' for v in collections),'settlement':ref(episode/'settlement.json'),'costs':settlement['costs']})
assert len(checked)==67
values=journal(d/'inference_journal.jsonl');seals={v['ticket']:v for v in values if v['event']=='completion'};ticket='validation:'+failure['job_key']+':r-90';available=seals[ticket]['available_sim_time']
with gzip.open(d/'events.jsonl.gz','rt') as f:
 events=[json.loads(line) for line in f]
errors=[v for v in events if v['kind']=='inference_failed' and v.get('request')=='r-90'];assert len(errors)==1;event=errors[0]
assert available>event['time'] and not any(v['kind']=='plan_admitted' and v.get('request_id')=='r-90' for v in events)
settlement=read(d/'settlement.json');assert not settlement['cleanup_errors'] and not settlement['unknown_usage_request_ids'];calls+=settlement['costs']['requests']
result={'schema':'gprme.memory_interruption_audit.v1','created_utc':datetime.now(timezone.utc).isoformat(),'status':'timing_race_identified_usage_settled_scores_unread','source_sha256':sha(__file__),'original_bundle':ref(b/'bundle.json'),'closed_episodes':67,'completed_journal_causality_failures':0,'completed':checked,'failed_attempt':{'job_key':failure['job_key'],'attempt':failure['attempt'],'block_index':16,'position_in_block':3,'failure':ref(d/'failure.json'),'settlement':ref(d/'settlement.json'),'costs':settlement['costs'],'request_id':'r-90','collection_attempt_time':event['time'],'causal_available_sim_time':available,'prematurity_seconds':available-event['time'],'plan_admitted':False,'unknown_usage_request_ids':[]},'actual_calls_to_stop':calls,'task_outcomes_inspected':False,'scope':'Journal ordering, causal receipt times, terminal usage and execution error only; no completion score, valid-task count or arm performance readout.'}
out=ROOT/'data/manifests/memory_interruption_audit_v1.json';assert not out.exists();out.write_text(json.dumps(result,indent=2)+'\n');print(json.dumps({k:v for k,v in result.items() if k not in ('completed','failed_attempt')},indent=2));print(json.dumps(result['failed_attempt'],indent=2))
