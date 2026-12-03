#!/usr/bin/env python3
"""Describe the previous frozen mechanism traces; no new causal claim or model call."""
import argparse,collections,gzip,hashlib,json,math
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def load(p):return json.loads(Path(p).read_text())
def rows(p):
 with gzip.open(p,'rt') as f:
  yield from (json.loads(s) for s in f)
def eligible(o,t,now):
 return (t['release']<=o['acquired']<=now<=t['deadline'] and now-o['acquired']<=t['max_age']+1e-9
         and o['modality']==t['modality'] and math.dist((o['x'],o['y']),(t['x'],t['y']))<=2)
def main():
 p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);assert not out.exists()
 result=ROOT/'data/manifests/compact_study_results_v1.json';previous=load(result);summaries=[];contexts=[];bindings=[]
 for row in previous['records']:
  if row['phase']!='mechanism' or row['condition'] not in ('base','private_memory_disabled'):continue
  rp=Path(row['result_path']);assert sha(rp)==row['result_sha256'];saved=load(rp);d=Path(saved['metrics']['directory'])
  refs=saved['metrics']['artifacts']
  for name in ['raw_records.jsonl.gz','events.jsonl.gz']:
   file=d/name
   expected=refs[name] if name in refs else refs[str(file)]
   expected=expected['sha256'] if isinstance(expected,dict) else expected
   assert sha(file)==expected
   bindings.append({'path':str(file),'sha256':expected})
  count=collections.Counter();support=collections.Counter();reasons=collections.Counter();tokens=[];latencies=[]
  for r in rows(d/'raw_records.jsonl.gz'):
   if not r.get('server_request'):continue
   c=r['context'];now=c['time'];obs=c['observations'];tasks=c['tasks'];assertions=c['assertions'];sent=c['sent'];valid_tasks=[t for t in tasks if t['release']<=now<=t['deadline']]
   count.update(requests=1,observation_records=len(obs),assertion_records=len(assertions),sent_records=len(sent),task_records=len(tasks),requests_with_observations=bool(obs),requests_with_assertions=bool(assertions),requests_with_sent=bool(sent),observation_cap_reached=len(obs)>=8)
   good=[o for o in obs if any(eligible(o,t,now) for t in valid_tasks)]
   count.update(eligible_observation_records=len(good),ineligible_observation_records=len(obs)-len(good),requests_with_only_ineligible_observations=bool(obs) and not good,duplicated_sensor_records=len(obs)-len({o['sensor'] for o in obs}))
   for o in obs:
    candidates=[t for t in valid_tasks if o['modality']==t['modality'] and math.dist((o['x'],o['y']),(t['x'],t['y']))<=2]
    if not candidates:reasons['no_live_matching_local_task']+=1
    elif not any(t['release']<=o['acquired'] for t in candidates):reasons['acquired_before_matching_task_release']+=1
    elif not any(now-o['acquired']<=t['max_age']+1e-9 and t['release']<=o['acquired'] for t in candidates):reasons['expired_for_matching_tasks']+=1
   for t in valid_tasks:
    sensors={o['sensor'] for o in obs if eligible(o,t,now)};support['known_live_tasks']+=1;support['complete_structural_support']+=len(sensors)>=t['sources'];support['two_source_tasks']+=t['sources']>=2;support['complete_two_source_support']+=t['sources']>=2 and len(sensors)>=t['sources'];support['partial_two_source_support']+=t['sources']>=2 and 0<len(sensors)<t['sources']
   tokens.append(r['prompt_tokens']);latencies.append(r['queue_inclusive_seconds'])
   if row['condition']=='base':contexts.append({'world':row['world_id'],'request_id':r['request_id'],'context':c})
  events=list(rows(d/'events.jsonl.gz'));count['projection_trim_events']=sum(bool(e['receipt']['removed_records']) for e in events if e['kind']=='context_projected')
  for e in events:
   if e['kind']=='plan_rejected':reasons['plan_rejected:'+str(e.get('reason'))]+=1
  summaries.append({'world':row['world_id'],'condition':row['condition'],'completion':row['completion'],'counts':dict(count),'support':dict(support),'reasons':dict(reasons),'prompt_tokens_mean':sum(tokens)/len(tokens),'queue_seconds_mean':sum(latencies)/len(latencies),'result_sha256':row['result_sha256']})
 report={'schema':'gprme.memory_lead_audit.v1','status':'prior_observed_contexts_described_without_new_experiment','source_results':{'path':str(result),'sha256':sha(result)},'source_sha256':sha(__file__),'episodes':summaries,'raw_bindings':bindings,'limitations':['Observational inspection of earlier outcomes now used only as development evidence for a new study.','Eligibility is structural from the agent private view, not hidden-truth accuracy or guaranteed future delivery.','The original intervention jointly removed observations, assertions and sent history.','Token counts, execution changes and model timing confound isolated memory-effect interpretations.','Selected contexts do not reveal every raw private-store record omitted before projection.'],'new_model_calls':0}
 out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(report,indent=2)+'\n')
 cp=out.with_name('observed_base_contexts.jsonl.gz')
 with gzip.open(cp,'xt') as f:
  for c in contexts:f.write(json.dumps(c,sort_keys=True)+'\n')
 print(json.dumps({'report':str(out),'contexts':len(contexts),'episodes':summaries},indent=2))
if __name__=='__main__':main()
