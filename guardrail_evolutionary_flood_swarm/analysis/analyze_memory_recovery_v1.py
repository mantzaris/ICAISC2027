#!/usr/bin/env python3
"""Complete-only memory-study audit; prior-study audit functions stay unchanged."""
import argparse,collections,hashlib,importlib.util,itertools,json,math,os,sys,time
from dataclasses import asdict
from fractions import Fraction
from pathlib import Path
from statistics import fmean
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def canonical(v):return json.dumps(v,sort_keys=True,separators=(',',':'),allow_nan=False)
def digest(v):return hashlib.sha256(canonical(v).encode()).hexdigest()
def require(ok,message):
 if not ok:raise AssertionError(message)
def matches(o,t,now):
 return t['release']<=o['acquired']<=now<=t['deadline'] and now-o['acquired']<=t['max_age']+1e-9 and o['modality']==t['modality'] and math.hypot(o['x']-t['x'],o['y']-t['y'])<=2
def coverage(observations,tasks,now):
 return {t['id']:len(set(o['sensor'] for o in observations if matches(o,t,now))) for t in tasks}
def weight(observations,tasks,now):
 c=coverage(observations,tasks,now);return sum(t['weight'] for t in tasks if c[t['id']]>=t['sources'])
def score(observations,tasks,now):
 c=coverage(observations,tasks,now);den=math.lcm(*(t['sources'] for t in tasks)) if tasks else 1
 return (sum(t['weight'] for t in tasks if c[t['id']]>=t['sources']),sum(t['weight']*min(c[t['id']],t['sources'])*(den//t['sources']) for t in tasks))
def oracle(pool,tasks,now,limit):
 return max(((*score(sub,tasks,now),-len(sub)) for k in range(min(limit,len(pool))+1) for sub in itertools.combinations(pool,k)),default=(0,0,0))

def memory_audit(directory,helper):
 events=helper.rows(directory/'events.jsonl.gz');raw=helper.rows(directory/'raw_records.jsonl.gz')
 receipt={(e['agent'],e['time']):e['receipt'] for e in events if e['kind']=='memory_selection'}
 count=collections.Counter();fields=('id','sensor','host','acquired','x','y','value','modality','quality')
 acquired={e['id']:{k:e[k] for k in fields} for e in events if e['kind']=='observation'}
 delays=[];tokens=[];selectors=[]
 for item in raw:
  if not item.get('server_request'):continue
  view=item['context'];r=receipt.pop((view['agent']['id'],view['time']));now=view['time'];available=r['available_observations'];by={o['id']:o for o in available};tasks=r['tasks'];chosen=[by[x] for x in r['selected_ids']];pool=[by[x] for x in r['candidate_ids']]
  require(digest(view)==r['output_context_sha256'],'memory output hash differs')
  require(len(available)==len(by) and len(pool)<=12 and len(chosen)<=8,'memory bounds or identities')
  require(all(acquired.get(o['id'])==o and o['acquired']<=now for o in available),'private candidate is not a prior trusted acquisition')
  require(all(by.get(o['id'])==o for o in view['observations']),'projected evidence fabricated/changed')
  require([o['id'] for o in view['observations']]==r['final_ids'],'final selector receipt differs')
  require(r['limit']==8 and r['candidate_cap']==12,'declared live record/candidate cap differs')
  require(set(o['id'] for o in view['observations'])<=set(r['selected_ids']),'final projection added evidence')
  require(all(t in tasks for t in view['tasks']),'projection added or changed a task')
  require(all(any(matches(o,t,now) for t in tasks) for o in pool),'ineligible candidate in pool')
  require(item['prompt_tokens']<=3904 and item['completion_tokens']<=192,'shared prompt/output cap exceeded')
  if r['arm']=='no_retrieval':require(not view['observations'] and not view['assertions'] and not view['sent'],'retrieval removal not executed')
  if r['arm'] in ('greedy_coverage','evidence_sets'):require(all(o in pool for o in chosen),'optimized selector left declared private pool')
  if r['arm']=='evidence_sets':require((*score(chosen,tasks,now),-len(chosen))==oracle(pool,tasks,now,8),'joint selector not optimal within declared pool/record cap')
  for key,records in [('pre_projection_support',chosen),('final_support',view['observations']),('candidate_support',pool)]:
   counts=coverage(records,tasks,now)
   require({w['task']:len(w['sensor_records']) for w in r[key]}==counts,'support receipt differs')
   for w,t in zip(r[key],tasks):
    expected={}
    for o in records:
     if matches(o,t,now):expected.setdefault(o['sensor'],[]).append(o['id'])
    expected={sensor:sorted(ids) for sensor,ids in expected.items()}
    require(w['task']==t['id'] and w['required_sources']==t['sources'] and w['weight']==t['weight'] and w['sensor_records']==expected and w['complete']==(counts[t['id']]>=t['sources']),'support certificate differs')
  final=coverage(view['observations'],tasks,now);pre=coverage(chosen,tasks,now);allc=coverage(pool,tasks,now)
  count.update(requests=1,observations=len(view['observations']),eligible_observations=sum(any(matches(o,t,now) for t in tasks) for o in view['observations']),assertions=len(view['assertions']),sent=len(view['sent']),candidate_pool_truncated=r['candidate_pool_truncated'],projection_changed_selection=set(r['selected_ids'])!=set(o['id'] for o in item['context']['observations']),record_pressure=len(pool)>8,projection_trimmed=bool(r.get('projection',{}).get('removed_records')))
  for t in tasks:
   count['known_task_views']+=1;count['complete_support_views']+=final[t['id']]>=t['sources'];count['candidate_complete_support_views']+=allc[t['id']]>=t['sources'];count['two_source_task_views']+=t['sources']>=2
   count['two_source_candidate_complete_views']+=t['sources']>=2 and allc[t['id']]>=t['sources'];count['two_source_final_complete_views']+=t['sources']>=2 and final[t['id']]>=t['sources'];count['support_lost_at_token_projection']+=pre[t['id']]>=t['sources'] and final[t['id']]<t['sources']
  from gprme.evidence_memory import select_records
  greedy=select_records(pool,tasks,now,'greedy_coverage',8)
  optimum=oracle(pool,tasks,now,8)
  count['joint_complete_weight_advantage_opportunities']+=optimum[0]>weight(greedy,tasks,now)
  delays.append(item['queue_inclusive_seconds']);tokens.append(item['prompt_tokens']);selectors.append(r['selector_wall_seconds'])
 require(not receipt,'memory receipts lack corresponding physical requests')
 reasons=collections.Counter(e.get('reason','unknown') for e in events if e['kind']=='plan_rejected')
 return {'counts':dict(count),'plan_rejections':dict(reasons),'prompt_tokens_mean':fmean(tokens),'queue_seconds_mean':fmean(delays),'selector_seconds_total':sum(selectors),'selector_seconds_max':max(selectors,default=0)}

def static_diagnostic(spec):
 from gprme.evidence_memory import ARMS,transform,candidate_pool
 rows=[]
 for case in spec['cases']:
  v=case['view'];pool,_=candidate_pool(case['available'],v['tasks'],v['time']);best=oracle(pool,v['tasks'],v['time'],case['limit'])
  for arm in ARMS:
   selected,receipt=transform(v,case['available'],arm,case['limit']);obs=selected['observations']
   require(all(o in case['available'] for o in obs),'synthetic selector changed record')
   if arm=='evidence_sets':require((*score(obs,v['tasks'],v['time']),-len(obs))==best,'synthetic independent optimum differs')
   rows.append({'case':case['id'],'arm':arm,'record_cap':case['limit'],'complete_task_weight':weight(obs,v['tasks'],v['time']),'candidate_optimum_weight':best[0],'selected_records':len(obs),'eligible_equivalence_classes':receipt['eligible_equivalence_classes'],'candidate_pool_truncated':receipt['candidate_pool_truncated']})
 return {'evidence_class':spec['evidence_class'],'case_count':len(spec['cases']),'rows':rows,'scope':spec['scope'],'optimality':'Checked against an independent exhaustive oracle within the declared candidate pool and record cap; not a swarm outcome.'}

def analyze(bundle):
 manifest=read(bundle/'bundle.json');cfg=read(bundle/'configuration.json');matrix=read(bundle/'matrix.json');freeze=read(bundle/'freeze.json');root=Path(cfg['run_root'])
 require((root/'study_complete.json').exists(),'all 72 rows must close before outcome analysis')
 completion=read(root/'study_complete.json');require(completion['status']=='all_72_prespecified_rows_closed' and len(completion['results'])==72,'incomplete study')
 require(completion['freeze']['sha256']==sha(bundle/'freeze.json'),'completion refers to another freeze')
 for key,name in [('configuration','configuration.json'),('matrix','matrix.json'),('freeze','freeze.json')]:require(sha(bundle/name)==manifest[key]['sha256'],'frozen input changed')
 sys.path.insert(0,str(bundle/'source'))
 from gprme.memory_study import validate_freeze
 from gprme.memory_recovery import validate_recovery,bound_spec,validate_retained_job
 from gprme.selection_evaluation import source_inventory
 from gprme.fixed_llm_tuning import verify_artifacts
 from gprme.evidence_memory import ARMS
 validate_freeze(cfg,freeze,matrix);validate_recovery(cfg,matrix);require(source_inventory()==manifest['source_sha256'],'captured source changed')
 helper_ref=cfg['analysis_sources']['analyze_compact_study_v2.py'];require(sha(helper_ref['path'])==helper_ref['sha256'],'service auditor changed')
 spec=importlib.util.spec_from_file_location('memory_service_auditor',helper_ref['path']);helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
 results={}
 for ref in completion['results']:
  require(sha(ref['path'])==ref['sha256'],'result binding changed');r=read(ref['path']);require(r['job_key'] not in results,'duplicate job');results[r['job_key']]=r
 from gprme.jobs import JobSpec
 records=[]
 for row in matrix['rows']:
  job=bound_spec(row,cfg,freeze);r=results.pop(job.key);require(r['metrics']['row']==row,'result row changed')
  jobdir=root/'jobs'/job.key;marker=read(jobdir/'complete.json')
  if row['block_index']<16:validate_retained_job(row,cfg,freeze,jobdir)
  require(read(jobdir/'spec.json')==asdict(job) and marker['job_key']==job.key and marker['result_sha256']==sha(jobdir/'result.json'),'job identity or completion seal changed')
  require(read(jobdir/'result.json')==r,'result reference differs from sealed job')
  d=Path(r['metrics']['directory']);verify_artifacts(d,r['metrics']['artifacts'])
  record=helper.audit_row(cfg,root,row,r,cfg['policy']);record.update(generation_repeat=row['generation_repeat'],block_index=row['block_index'],position_in_block=row['position_in_block'])
  record['memory_audit']=memory_audit(d,helper)
  record['execution_source_commit']=row['job']['source_commit']
  taskmap={t['id']:t for t in cfg['world_registry']['worlds'][row['world_id']]['world']['tasks']};events=helper.rows(d/'events.jsonl.gz')
  valid=[e for e in events if e['kind']=='valid_task'];record['completed_by_required_sources']={str(k):sum(taskmap[e['task']]['sources']==k for e in valid) for k in (1,2)}
  record['issued_by_required_sources']={str(k):sum(t['sources']==k for t in taskmap.values()) for k in (1,2)}
  records.append(record)
 require(not results,'extra unregistered result')
 summary={};worlds=list(cfg['world_registry']['worlds'])
 for arm in ARMS:
  subset=[r for r in records if r['condition']==arm];require(len(subset)==18,'arm denominator changed')
  byworld={wid:helper.mean_exact([r for r in subset if r['world_id']==wid]) for wid in worlds}
  counts=collections.Counter()
  for r in subset:counts.update(r['memory_audit']['counts'])
  summary[arm]={'mean_completion':float(sum(byworld.values(),Fraction())/6),'world_means':{k:float(v) for k,v in byworld.items()},'episodes':18,
    'requests':sum(r['costs']['requests'] for r in subset),'gpu_seconds':sum(r['costs']['gpu_seconds'] for r in subset),'input_tokens':sum(r['costs']['input_tokens'] for r in subset),'output_tokens':sum(r['costs']['output_tokens'] for r in subset),'memory_counts':dict(counts),'completed_two_source_tasks':sum(r['completed_by_required_sources']['2'] for r in subset)}
 contrasts=[]
 for comparator in ('greedy_coverage','current','no_retrieval'):
  paired=[]
  for wid in worlds:
   for rep in range(3):
    get=lambda arm:next(r['completion'] for r in records if r['condition']==arm and r['world_id']==wid and r['generation_repeat']==rep)
    paired.append({'world':wid,'repeat':rep,'difference':get('evidence_sets')-get(comparator)})
  contrasts.append({'comparison':'evidence_sets minus '+comparator,'primary':comparator=='greedy_coverage','mean_difference':fmean(x['difference'] for x in paired),'paired_world_repeat_differences':paired,'positive':sum(x['difference']>0 for x in paired),'zero':sum(x['difference']==0 for x in paired),'negative':sum(x['difference']<0 for x in paired)})
 recovery=cfg['recovery'];oldcfg=read(recovery['original_configuration']['path']);oldroot=Path(oldcfg['run_root']);superseded=[]
 for ref in recovery['superseded_results']:
  require(sha(ref['path'])==ref['sha256'],'superseded result changed');prior=read(ref['path']);row=prior['metrics']['row'];d=Path(prior['metrics']['directory']);verify_artifacts(d,prior['metrics']['artifacts'])
  require(row['block_index']==16 and row['position_in_block']<3,'unregistered exclusion')
  marker=read(Path(ref['path']).with_name('complete.json'));require(marker['result_sha256']==ref['sha256'],'superseded seal changed')
  extra=helper.audit_row(oldcfg,oldroot,row,prior,cfg['policy']);extra['memory_audit']=memory_audit(d,helper);extra['primary']=False;extra['exclusion_reason']='entire interrupted four-arm block repeated before score readout';superseded.append(extra)
 failedref=recovery['failed_settlement'];require(sha(failedref['path'])==failedref['sha256'],'failed settlement changed');failed=read(failedref['path']);require(not failed['unknown_usage_request_ids'] and not failed['cleanup_errors'],'failed usage unsettled')
 allcost=[r['costs'] for r in records+superseded]+[failed['costs']];physical={key:sum(c.get(key,0) for c in allcost) for key in ('requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
 require(physical['requests']==completion['costs']['requests'] and math.isclose(physical['gpu_seconds'],completion['costs']['gpu_seconds'],abs_tol=1e-6),'all-attempt accounting differs')
 energies=[r['measured_gpu_energy_joules'] for r in records+superseded]+[failed['costs'].get('gpu_energy_joules')]
 physical.update(gpu_energy_joules=sum(energies) if all(e is not None for e in energies) else None,known_gpu_energy_joules=sum(e for e in energies if e is not None),energy_windows_available=sum(e is not None for e in energies),energy_windows_unavailable=sum(e is None for e in energies),attempts=76,primary_episodes=72,superseded_completed_episodes=3,failed_partial_episodes=1)
 fixture=cfg['diagnostic_fixtures'];require(sha(fixture['path'])==fixture['sha256'],'synthetic fixtures changed')
 return {'schema':'gprme.memory_results.v1','status':'all_72_rows_independently_audited','confirmatory':False,'configuration_sha256':digest(cfg),'freeze_sha256':sha(bundle/'freeze.json'),'auditor_sha256':sha(__file__),'source_commit':cfg['source_commit'],'records':records,'recovery':{'protocol':cfg['protocol'],'interruption_audit':recovery['interruption_audit'],'original_bundle':recovery['original_bundle'],'original_source_commit':oldcfg['source_commit'],'corrected_source_commit':cfg['source_commit'],'original_source_primary_episodes':64,'corrected_source_primary_episodes':8,'superseded_records':superseded,'failed_settlement':failedref,'failed_score':None,'score_readout_before_amendment':False,'note':'The entire interrupted block was repeated; every four-arm block uses one source version. All76 physical attempts are retained and charged.'},'physical_costs_total':physical,'summary':summary,'contrasts':contrasts,'static_diagnostic':static_diagnostic(read(fixture['path'])),
  'interpretation_limits':['A prospectively frozen outcome-blind amendment follows a guarded completion-poll race:64 original-source and8 corrected-source episodes form the primary matrix, with3 superseded completions and1 failed partial attempt separately retained and charged.','One fixed previously selected policy, six fresh worlds and three generation realizations; no algorithm-population claim.','Shared generation seeds do not make divergent request streams identical; actual latency remains part of each treatment.','No-retrieval jointly removes observations, assertions and sent history. Greedy/set arms change observation selection only.','The exact objective concerns structural current-time evidence coverage in at most twelve candidates, not measurement accuracy or future delivery.','Final shared token projection can discard selected support; all such events are counted.','Synthetic static views demonstrate selector properties only. Novel set-selection benefit in live swarms requires actual exercise coverage.'],'new_training_transitions':0,'actual_model_calls':sum(r['costs']['requests'] for r in records),'gpu_allocation_seconds':sum(r['costs']['gpu_seconds'] for r in records)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out);require(not out.exists(),'new analysis output required');started=time.monotonic();result=analyze(Path(a.bundle).resolve());out.parent.mkdir(parents=True,exist_ok=True);out.write_text(json.dumps(result,indent=2,allow_nan=False)+'\n');print(json.dumps({'status':result['status'],'wall_seconds':time.monotonic()-started,'sha256':sha(out)}))
