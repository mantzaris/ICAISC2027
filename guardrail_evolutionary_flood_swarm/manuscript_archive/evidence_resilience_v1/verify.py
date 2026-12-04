#!/usr/bin/env python3
"""Independent aggregate arithmetic, cluster intervals, budget and paper bindings."""
import argparse,gzip,hashlib,json,math
from collections import Counter,defaultdict
from pathlib import Path
from statistics import fmean
import numpy as np
ROOT=Path(__file__).resolve().parents[2];HERE=Path(__file__).resolve().parent
ARMS=('current','observations_only','no_observations','no_retrieval','greedy_coverage','exact_fractional','evidence_sets')
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def checked(r):
 p=Path(r['path']);p=p if p.is_absolute() else ROOT/p
 assert sha(p)==r['sha256'],str(p);return p
def gz(p):
 with gzip.open(p,'rt') as stream:return [json.loads(x) for x in stream]
def means(rows,arm,phase='primary',faults=True,healthy=False,controller='generative',regime=None):
 groups=defaultdict(list)
 for r in rows:
  if r['condition']!=arm or r['phase']!=phase or r['controller']!=controller:continue
  if faults and r['regime']=='healthy':continue
  if healthy and r['regime']!='healthy':continue
  if regime is not None and r['regime']!=regime:continue
  groups[r['world_seed']].append(r['completion'])
 return {k:fmean(v) for k,v in groups.items()}
def compare(a,b,expected,seed):
 assert set(a)==set(b);worlds=sorted(a);differences=np.array([a[w]-b[w] for w in worlds]);rng=np.random.default_rng(seed)
 boot=differences[rng.integers(0,len(worlds),size=(20000,len(worlds)))].mean(axis=1)
 assert math.isclose(float(differences.mean()),expected['mean'],abs_tol=1e-13)
 assert np.allclose(differences,expected['world_differences'],rtol=0,atol=1e-13)
 for q,key in [(.025,'one_sided_97_5_lower'),(.05,'one_sided_95_lower')]:assert math.isclose(float(np.quantile(boot,q)),expected[key],abs_tol=1e-13)
 assert np.allclose(np.quantile(boot,[.025,.975]),expected['ci95_percentile'],rtol=0,atol=1e-13)

def main():
 p=argparse.ArgumentParser();p.add_argument('--report',required=True);p.add_argument('--local',action='store_true');p.add_argument('--review');a=p.parse_args();report_path=Path(a.report);report=read(report_path);assert report['status']=='complete_audited_results_reported'
 checked(report['reporter']);checked(report['bundle'])
 for name,expected in report['publication_files_sha256'].items():assert sha(report_path.parent/name)==expected
 result_path=checked(report['input']);result=read(result_path);rows=result['records'];assert result['status']=='all_declared_rows_independently_audited' and len(rows)==2328
 assert Counter(r['controller'] for r in rows)=={'generative':1692,'conventional':636}
 assert len({(r['world_id'],r['condition'],r['controller'],r['generation_repeat']) for r in rows})==2328
 bundle=result_path.parents[2];cfg=read(bundle/'configuration.json');scope=read(checked(cfg['protocol']));seed=scope['bootstrap_seed']
 for r in rows:
  assert math.isclose(r['completion'],r['weighted_numerator']/r['weighted_denominator'],abs_tol=1e-14)
  assert r['costs']['requests']<=1 and r['structural_violations']==0
 for i,arm in enumerate(ARMS):
  if arm!='evidence_sets':compare(means(rows,'evidence_sets'),means(rows,arm),result['primary_contrasts'][arm],seed+i)
 compare(means(rows,'evidence_sets'),means(rows,'evidence_sets',faults=False,healthy=True),result['retention'],seed+20)
 compare(means(rows,'evidence_sets','nonbinding'),means(rows,'exact_fractional','nonbinding'),result['nonbinding'],seed+21)
 sec=result['secondary_contrasts'];base={arm:means(rows,arm) for arm in ARMS[:4]}
 for i,(name,left,right) in enumerate([
  ('observation_effect_with_auxiliary','current','no_observations'),
  ('observation_effect_without_auxiliary','observations_only','no_retrieval'),
  ('auxiliary_effect_with_observations','current','observations_only'),
  ('auxiliary_effect_without_observations','no_observations','no_retrieval')]):
  compare(base[left],base[right],sec[name],seed+30+i)
 first={w:base['current'][w]-base['no_observations'][w] for w in base['current']}
 second={w:base['observations_only'][w]-base['no_retrieval'][w] for w in base['current']}
 compare(first,second,sec['factorial_interaction'],seed+34)
 for i,arm in enumerate(('exact_fractional','greedy_coverage')):
  compare(means(rows,'evidence_sets','broad'),means(rows,arm,'broad'),sec['broad_joint_minus_'+arm],seed+40+i)
 for i,arm in enumerate(ARMS):
  compare(means(rows,arm),means(rows,arm,controller='conventional'),sec['generative_minus_conventional_'+arm],seed+50+i)
 for i,regime in enumerate(('host_failure','partition')):
  compare(means(rows,'evidence_sets',regime=regime),means(rows,'evidence_sets',faults=False,healthy=True),sec[regime+'_minus_healthy'],seed+60+i)
 story=read(report_path.parent/'storyboard.json');assert story['world_seed']==scope['primary_seeds'][0] and story['generation_repeat']==0
 assert story['selection_rule']==scope['figure_selection']['storyboard']
 assert set(story['selected_rows'])=={'evidence_sets','exact_fractional'}
 for arm,item in story['selected_rows'].items():
  matching=[r for r in rows if r['world_seed']==story['world_seed'] and r['generation_repeat']==0 and r['condition']==arm and r['phase']=='primary' and r['regime']=='host_failure' and r['controller']=='generative']
  assert len(matching)==1 and matching[0]['world_id']==story['world_id']
  assert all(matching[0][k]==v for k,v in item.items())
 times=[v['time'] for v in story['selected_rows']['evidence_sets']['completed_tasks'].values()]
 assert story['first_joint_completion_time']==(min(times) if times else None)
 h=result['hypothesis_decisions'];assert h['H1_supported']==(h['exercise_gate_passed'] and all(result['primary_contrasts'][arm]['one_sided_97_5_lower']>.05 for arm in ['exact_fractional','greedy_coverage']))
 exercised=[r for r in rows if r['phase']=='primary' and r['controller']=='generative' and r['condition']=='evidence_sets' and r['regime']!='healthy']
 exposed=sum(all(r['counts'].get(k,0)>0 for k in ['joint_advantage_opportunities','record_pressure','two_source_complete_candidates']) for r in exercised)
 assert len(exercised)==144 and h['primary_joint_views']==144 and h['primary_exposed_views']==exposed and h['exercise_gate_passed']==(exposed/144>=.8)
 same={ (r['world_seed'],r['generation_repeat'],r['condition']):r['final_selected_ids'] for r in rows if r['phase']=='nonbinding' and r['controller']=='generative'}
 assert h['nonbinding_structural_choices_identical']==all(same[w,g,'evidence_sets']==same[w,g,'exact_fractional'] for w,g,a in same if a=='evidence_sets')
 sharing=[r for r in rows if r['phase']=='no_sharing'];assert len(sharing)==24
 assert h['sharing_control_passed']==all(r['counts'].get('two_source_complete_candidates',0)==0 and r['completed_two_source_tasks']==0 for r in sharing)
 assert h['H2_supported']==(result['retention']['one_sided_95_lower']>-.05)
 lo,hi=result['nonbinding']['ci95_percentile'];assert h['H3_supported']==(h['nonbinding_structural_choices_identical'] and lo>-.05 and hi<.05)
 census=read(checked(report['resource_census']));assert census['episode_count']==2436
 assert sum(x['bytes'] for x in census['inventory'])==census['bytes']
 for key in ('requests','gpu_seconds','known_gpu_energy_joules'):
  assert math.isclose(sum(s['costs'][key] for s in census['stages']),census['physical_costs'][key],abs_tol=1e-7)
 window=census['observed_server_window'];checked(window['receipt']);assert window['owned_server_processes_stopped'] and window['episode_windows_disjoint']
 assert math.isclose(window['closed_episode_collector_seconds'],census['physical_costs']['gpu_seconds'],abs_tol=1e-7)
 assert math.isclose(window['observed_window_seconds'],window['endpoint_sample']['wall_seconds']-window['first_sample']['wall_seconds'],abs_tol=1e-7)
 if window['board_energy_joules'] is not None:
  assert window['observed_counters_monotone']
  assert math.isclose(window['board_energy_joules'],(window['endpoint_sample']['total_energy_mj']-window['first_sample']['total_energy_mj'])/1000,abs_tol=1e-7)
  assert window['board_energy_joules']>=census['physical_costs']['known_gpu_energy_joules']
 if a.local:
  for item in window['telemetry_sources']:checked(item)
 views=read(report_path.parent/'view_diagnostics.json');assert set(views)=={r['result_path'] for r in rows}
 for arm,item in story['selected_rows'].items():assert story['final_view_support'][arm]==views[item['result_path']]
 statistics=read(report_path.parent/'statistics.json')
 assert statistics['primary_joint_presented_pair_episodes']==sum(views[r['result_path']]['model_presented_pair'] for r in exercised)
 assert statistics['primary_joint_delivered_two_source_episodes']==sum(r['completed_two_source_tasks']>0 for r in exercised)
 failures=read(report_path.parent/'failure_diagnostics.json');assert statistics['failure_diagnostics']==failures
 response_checks=defaultdict(Counter)
 for phase,expected in failures['generative_by_phase'].items():
  phase_rows=[r for r in rows if r['phase']==phase and r['controller']=='generative'];reasons=Counter()
  for row in phase_rows:reasons.update(row['plan_rejections'])
  assert expected['episodes']==len(phase_rows) and expected['admitted_plans']==sum(r['admitted_plans'] for r in phase_rows)
  assert expected['episodes_without_admission']==sum(r['admitted_plans']==0 for r in phase_rows)
  assert expected['zero_service_episodes']==sum(r['completion']==0 for r in phase_rows)
  assert expected['plan_rejection_reasons']==dict(reasons)
 assert statistics['evaluation_episodes_without_admission']==sum(v['episodes_without_admission'] for v in failures['generative_by_phase'].values())
 for controller,arms in failures['nonbinding_completion'].items():
  for arm,value in arms.items():assert math.isclose(value,fmean(means(rows,arm,phase='nonbinding',controller=controller).values()),abs_tol=1e-14)
 extra_task_checks=0;uplink_checks=0
 if a.local:
  for item in census['inventory']:
   path=checked(item);assert path.stat().st_size==item['bytes']
  for r in rows:
   assert sha(r['result_path'])==r['result_sha256']
   d=Path(r['directory']);events=gz(d/'events.jsonl.gz');network=gz(d/'network_events.jsonl.gz');w=cfg['world_registry']['worlds'][r['world_id']]
   model_calls=[call for call in gz(d/'raw_records.jsonl.gz') if call.get('server_request')]
   calculated={'model_view_exists':bool(model_calls),'records':0,'complete_weight':0,'complete_two_source_tasks':0,'model_presented_pair':False}
   for call in model_calls:
     response_checks[r['phase']][call['response']['choices'][0]['finish_reason']]+=1
     response_checks[r['phase']]['truncated']+=bool(call['truncated'])
     response_checks[r['phase']]['at_limit']+=call['completion_tokens']==call['request']['max_tokens']
     context=call['context'];now=context['time'];calculated['records']=len(context['observations'])
     for task in context['tasks']:
      independent=set()
      for observation in context['observations']:
       valid=(task['release']<=observation['acquired']<=now<=task['deadline'] and now-observation['acquired']<=task['max_age'] and observation['modality']==task['modality'] and (observation['x']-task['x'])**2+(observation['y']-task['y'])**2<=4)
       if valid:independent.add(observation['sensor'])
      if len(independent)>=task['sources']:
       calculated['complete_weight']+=task['weight'];calculated['complete_two_source_tasks']+=task['sources']>=2
     calculated['model_presented_pair']=calculated['complete_two_source_tasks']>0
     request=call['request'];assert call['request_id']=='r-1' and request['seed']==1800000001+r['world_seed']*10+r['generation_repeat']*2048
     assert request['temperature']==.7 and request['top_p']==.8 and request['top_k']==20 and request['max_tokens']==192 and request['chat_template_kwargs']['enable_thinking'] is False
   assert calculated==views[r['result_path']],'actual model-view support differs'
   wires={e['message']:e for e in events if e['kind']=='resilience_wire' and e['message'] is not None}
   known=defaultdict(dict)
   for delivery in sorted([e for e in network if e['kind']=='message_delivered'],key=lambda e:e['time']):
    wire=wires[delivery['message']];payload=wire['payload'];tasks=payload['tasks'] if payload['kind']=='tasks' else [payload['task']] if payload['kind']=='request' else []
    for task in tasks:known[wire['receiver']][task['id']]=min(known[wire['receiver']].get(task['id'],math.inf),delivery['time'])
   for event in events:
    if event['kind']!='resilience_selection':continue
    receipt=event['receipt'];at=event['time'];host='h'+event['agent'][1:]
    expected={t['id'] for t in w['world']['tasks'] if known[host].get(t['id'],math.inf)<=at and t['release']<=at<=t['deadline']}
    assert {t['id'] for t in receipt['tasks']}==expected,'a privately known active task was omitted';extra_task_checks+=1
   uploaded={o['id'] for e in events if e['kind']=='resilience_wire' and not e['prefix'] and e['time']>=12 and e['receiver'] in w['world']['gateways'] and e['payload']['kind']=='evidence' for o in e['payload']['observations']}
   assert len(uploaded)<=w['record_cap'];uplink_checks+=1
  for phase,expected in failures['generative_by_phase'].items():
   observed=response_checks[phase]
   assert {k:v for k,v in observed.items() if k not in ('truncated','at_limit')}==expected['finish_reasons']
   assert observed['truncated']==expected['truncated_outputs'] and observed['at_limit']==expected['outputs_at_token_limit']
 if a.review:
  review=read(a.review);assert review['status']=='all_pages_visually_reviewed_single_document';assert review['manual_page_review']==list(range(1,review['pages']+1));checked(review['pdf'])
  for item in review['bound_inputs']:checked(item)
  if a.local:
   for name,expected in review['render_sha256'].items():assert sha(ROOT/review['render_directory']/name)==expected
 print(json.dumps({'status':'aggregate_intervals_budgets_and_bindings_verified','evaluation_episodes':2328,'total_physical_episodes':census['episode_count'],'private_task_completeness_checks':extra_task_checks,'physical_uplink_budget_checks':uplink_checks,'predeclared_storyboard_verified':True,'all_secondary_intervals_verified':True,'control_failure_diagnostics_verified':True,'local_files_verified':a.local,'review_verified':bool(a.review),'hypothesis_decisions':h}))
if __name__=='__main__':main()
