#!/usr/bin/env python3
"""Verify the integrated paper against separate immutable original and fresh evidence."""
import argparse,contextlib,gzip,hashlib,io,json,math,re,runpy
from collections import Counter,defaultdict
from pathlib import Path
from statistics import fmean
ROOT=Path(__file__).resolve().parents[2]
def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def checked(r):
 p=Path(r['path']);p=p if p.is_absolute() else ROOT/p
 assert sha(p)==r['sha256'],str(p)
 return p

def group(data,phase,variant,field,controller='generative'):
 d=defaultdict(list)
 for r in data:
  if (r['phase'],r['variant'],r['controller'])==(phase,variant,controller):d[str(r['world_seed'])].append(r[field])
 return {k:fmean(v) for k,v in sorted(d.items())}
def gz(p):
 with gzip.open(p,'rt') as f:return [json.loads(s) for s in f]
def verify(report_path,review_path=None):
 rep=read(report_path);assert rep['schema']=='gprme.execution_evidence_report.v3'
 for key in ['reporter','results','original_results','original_report','priority_results','fresh_summary','pilot_results','observed_server_window','figure_data','diagnostics']:checked(rep[key])
 fresh=read(rep['results']['path']);original=read(rep['original_results']['path']);oldreport=read(rep['original_report']['path']);summary=read(rep['fresh_summary']['path']);rows=fresh['records']
 # Independently recompute both frozen analyses, never combining their worlds.
 fresh_audit=runpy.run_path(str(ROOT/'analysis/verify_mobility_replication_v1.py'))['verify'](ROOT/'work/mobility_replication_v1/evaluation0')
 sink=io.StringIO()
 with contextlib.redirect_stdout(sink):runpy.run_path(str(ROOT/'manuscript/execution_evidence_v2/verify.py'))['main'](Path(rep['original_report']['path']),Path(rep['priority_results']['path']),ROOT/'manuscript/execution_evidence_v2/visual_review.json')
 old_audit=json.loads(sink.getvalue());assert old_audit['status']=='independent_arithmetic_intervals_resources_and_paper_bindings_verified'
 assert fresh_audit['model_calls']==234 and old_audit['actual_model_calls']==542
 assert not set(fresh['primary_compact_contrast']['worlds'])&set(original['primary_compact_contrast']['worlds'])
 for r in read(ROOT/'work/execution_evidence_publication_v3/revision_start.json')['preserved_inputs']:checked(r)
 # Recompute all plotted coordinates from result rows, including the historical controls.
 fd=read(rep['figure_data']['path'])
 assert fd['fresh_worlds']==fresh['primary_compact_contrast']['worlds'] and fd['fresh_primary_diff']==fresh['primary_compact_contrast']['world_differences']
 assert fd['study_contrasts']=={'original':original['primary_compact_contrast'],'fresh':fresh['primary_compact_contrast']}
 for study,controller in [('fresh_generative','generative'),('fresh_cpu','conventional')]:
  for phase,variants in fd[study].items():
   for variant,fields in variants.items():
    for field,coords in fields.items():
     expected=group(rows,phase,variant,field,controller);assert set(coords)==set(expected)
     for k,val in coords.items():assert math.isclose(val,expected[k],abs_tol=1e-13)
 hc=fd['historical_control_means'];old=original['records'];priority=read(rep['priority_results']['path'])
 for v,val in hc['primary_cpu'].items():assert math.isclose(val,fmean(group(old,'primary',v,'completion','conventional').values()),abs_tol=1e-13)
 assert math.isclose(hc['priority_cpu'],fmean(r['completion'] for r in priority['records'] if r['phase']=='primary'),abs_tol=1e-13)
 for v,val in hc['cap6'].items():assert math.isclose(val,fmean(group(old,'nonbinding',v,'completion').values()),abs_tol=1e-13)
 assert math.isclose(hc['cap6_cpu'],fmean(group(old,'nonbinding','complete_compact','completion','conventional').values()),abs_tol=1e-13)
 for name,digest in rep['figures'].items():assert sha(report_path.parent/'figures'/name)==digest,name
 assert len(rep['figures'])==8
 # Macros are derived from means and frozen intervals; original values retain a prefix.
 m=rep['macros'];pct=lambda x:f'{100*x:.1f}';num=lambda x:f'{x:.2f}';ci=lambda c:'['+', '.join(pct(x) for x in c['ci95_percentile'])+']'
 for k,val in oldreport['macros'].items():assert m['Old'+k]==val,k
 for k in ['StorySeed','StoryDeadline','StoryJointService','StoryMinService']:assert m[k]==oldreport['macros'][k]
 assert rep['storyboard']==oldreport['storyboard'] and rep['storyboard_study']=='original'
 h=fresh['primary_compact_contrast'];t=fresh['encoding_token_reduction'];e=fresh['encoding_generous_service_difference'];lat=fresh['encoding_latency_saving_seconds']
 expected={'CompactGain':pct(h['mean']),'CompactCI':ci(h),'CompactLower':pct(h['one_sided_95_lower']),'CompactCILo':pct(h['ci95_percentile'][0]),'CompactCIHi':pct(h['ci95_percentile'][1]),'TokenSaving':pct(t['mean']),'TokenSavingCI':ci(t),'TokenLower':pct(t['one_sided_95_lower']),'EncodingService':pct(e['mean']),'EncodingServiceCI':ci(e),'EncodingLower':pct(e['one_sided_95_lower']),'LatencySaving':num(lat['mean']),'LatencyCI':'['+', '.join(num(x) for x in lat['ci95_percentile'])+']','Exposure':pct(fresh['mechanism_exposure']),'Admission':pct(fresh['admitted_fraction']),'HOne':'supported','HTwo':'not supported','MechanismPairs':'18','WorldPositive':str(h['positive']),'WorldZero':str(h['zero']),'WorldNegative':str(h['negative'])}
 mean=lambda phase,v,field='completion',c='generative':fmean(group(rows,phase,v,field,c).values())
 for name,v in [('JointCompact','complete_compact'),('MinCompact','certificate_compact')]:expected[name]=pct(mean('primary',v))
 for name,v in [('Joint','complete_literal'),('Compact','complete_compact')]:expected[name+'Tokens']=num(mean('generous',v,'output_tokens'));expected[name+'Latency']=f"{mean('generous',v,'request_seconds'):.3f}"
 for name,v in [('Joint','complete_compact'),('Min','certificate_compact')]:
  expected['Primary'+name+'CPU']=pct(mean('primary',v,c='conventional'));expected['Generous'+name]=pct(mean('generous',v));expected['Generous'+name+'CPU']=pct(mean('generous',v,c='conventional'));expected['Generous'+name+'Ratio']=pct(mean('generous',v)/mean('generous',v,c='conventional'));expected['Primary'+name+'Latency']=num(mean('primary',v,'request_seconds'))
 pa=mean('primary','complete_compact','upload_bytes','conventional');pb=mean('primary','certificate_compact','upload_bytes','conventional')
 expected.update(PayloadJoint=num(pa),PayloadMin=num(pb),PayloadSaving=pct(1-pb/pa),LatencyPercent=pct(1-mean('generous','complete_compact','request_seconds')/mean('generous','complete_literal','request_seconds')))
 pilot=read(rep['pilot_results']['path']);costs=rep['costs']
 for key in ['requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds','gpu_energy_joules']:assert math.isclose(costs[key],sum(x['physical_costs'][key] for x in [fresh,pilot]),abs_tol=1e-7)
 window=read(rep['observed_server_window']['path']);storage=read(ROOT/'work/mobility_replication_v1/storage.json')
 expected.update(Calls=str(costs['requests']),InputTokens=f"{costs['input_tokens']:,}",OutputTokens=f"{costs['output_tokens']:,}",GPUHours=f"{costs['gpu_seconds']/3600:.4f}",EnergyMJ=f"{costs['gpu_energy_joules']/1e6:.4f}",ServerMinutes=f"{window['observed_window_seconds']/60:.2f}",ServerEnergyMJ=f"{window['board_energy_joules']/1e6:.4f}",StorageMiB=f"{storage['pilot_main_measurement_bytes']/2**20:.2f}",PeakVRAMGiB=num(window['sampled_peak_vram_bytes']/2**30))
 assert set(m)==set(expected)|{'Old'+k for k in oldreport['macros']}|{'StorySeed','StoryDeadline','StoryJointService','StoryMinService'}
 for k,val in expected.items():assert m[k]==val,(k,m[k],val)
 parsed=dict(re.findall(r'\\newcommand\{\\(\w+)\}\{([^\n]*)\}',(report_path.parent/'numbers.tex').read_text()));assert parsed==m
 # Reconstruct the 18 direct-upload pairs from raw message and delivery traces.
 cfg=read(ROOT/'work/mobility_replication_v1/evaluation0/configuration.json');pairs=defaultdict(dict)
 for r in rows:
  if r['phase']=='primary' and r['controller']=='generative':pairs[(r['world_seed'],r['generation_repeat'])][r['variant']]=r
 found={}
 for key,pair in pairs.items():
  a,b=(pair[v] for v in ['complete_compact','certificate_compact']);assert a['complete_mask']==b['complete_mask'] and a['selected_partial_score']>b['selected_partial_score']
  info=[]
  for r in [a,b]:
   events=gz(Path(r['directory'])/'events.jsonl.gz');net=gz(Path(r['directory'])/'network_events.jsonl.gz')
   wires=[x for x in events if x['kind']=='resilience_wire' and x['time']>=12 and x['receiver']=='g0' and x['payload']['kind']=='evidence']
   complete=len(wires)==1 and {o['id'] for o in wires[0]['payload']['observations']}==set(r['final_selected_ids'])
   arrivals=[x['time'] for x in net if x['kind']=='message_delivered' and x['message'] in {w['message'] for w in wires}]
   info.append({'sent_all_once':complete,'arrived':max(arrivals) if arrivals else None,'deadline':cfg['world_registry']['worlds'][r['world_id']]['uplink']['deadline']})
  if all(x['sent_all_once'] and x['arrived'] is not None for x in info) and info[0]['arrived']>info[0]['deadline'] and info[1]['arrived']<=info[1]['deadline'] and b['weighted_numerator']>=b['selected_complete_weight']:found[key]={'full':info[0],'certificate':info[1]}
 declared={(x['seed'],x['repeat']):{k:x[k] for k in ['full','certificate']} for x in summary['direct_late_full_timely_certificate_pairs']}
 assert found==declared and len(found)==18
 gen=[r for r in rows if r['controller']=='generative'];assert len(gen)==224 and all(r['action_sequence']==['transmit'] and not r['truncated'] and r['admitted_plans']>0 for r in gen)
 nav=read(ROOT/'data/manifests/mobility_navigation_diagnostic_v1.json');assert len(nav['cases'])==12
 for case in nav['cases']:
  checked(case['trajectory']);checked(case['raw_record']);assert case['maximum_displacement_m']>0 and case['energy_remaining']>0 and case['distance_to_target_at_horizon_m']>.25 and not case['completed_model_operations'] and case['upload_bytes']==0
 assert f"{min(c['maximum_displacement_m'] for c in nav['cases']):.2f}"=='0.48' and f"{max(c['maximum_displacement_m'] for c in nav['cases']):.2f}"=='6.99'
 source=(ROOT/'manuscript/execution_evidence_v3/main.tex').read_text()
 assert source.count('\\begin{figure}')==4 and source.count('\\begin{table}')==2 and source.count('\\begin{algorithm}')==1
 assert 'ProjectPrivateContext}(S,T,a,m)' in source and 'capability-aware prompt' in source
 assert not any(s in source for s in ['All have fixed positions','zero-speed physics','this static scenario','must be corrected and evaluated on fresh worlds'])
 if review_path:
  review=read(review_path);assert review['status']=='all_pages_visually_reviewed_single_document';checked(review['pdf']);assert review['manual_page_review']==list(range(1,review['pages']+1))
  for r in review['bound_inputs']:checked(r)
  for name,digest in review['render_sha256'].items():assert sha(ROOT/review['render_directory']/name)==digest
 return {'status':'both_studies_figures_macros_mechanism_and_preservation_verified','fresh_worlds':32,'fresh_main_episodes':352,'fresh_model_calls_with_pilot':234,'original_main_episodes':640,'original_model_calls_with_pilot':542,'new_model_calls_for_publication':0,'new_training':0,'fresh_hypotheses':fresh['hypothesis_decisions'],'original_hypotheses':original['hypothesis_decisions'],'fresh_mechanism_pairs_reconstructed':18,'numeric_macros_checked':len(m),'prior_artifacts_preserved':len(read(ROOT/'work/execution_evidence_publication_v3/revision_start.json')['preserved_inputs']),'review_verified':bool(review_path)}
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--review',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();result=verify(a.report.resolve(),a.review)
 if a.out:
  with a.out.open('x') as f:json.dump(result,f,indent=2);f.write('\n')
 print(json.dumps(result,indent=2))
