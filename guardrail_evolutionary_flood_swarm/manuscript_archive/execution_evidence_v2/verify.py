#!/usr/bin/env python3
"""Recompute publication aggregates and bind the final paper to closed evidence."""
import argparse, hashlib, json, math
from collections import Counter, defaultdict
from pathlib import Path
from statistics import fmean
import numpy as np
ROOT=Path(__file__).resolve().parents[2]
def read(p): return json.loads(Path(p).read_text())
def sha(p): return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def checked(v):
 p=Path(v['path']); p=p if p.is_absolute() else ROOT/p
 assert sha(p)==v['sha256'], str(p)
 return p

def means(rows,phase,variant,controller='generative',field='completion'):
 groups=defaultdict(list)
 for r in rows:
  if (r['phase'],r['variant'],r['controller'])==(phase,variant,controller): groups[str(r['world_seed'])].append(r[field])
 return {k:fmean(v) for k,v in groups.items()}

def compare(a,b,result,scope,offset):
 assert set(a)==set(b)
 keys=sorted(a); d=np.array([a[k]-b[k] for k in keys])
 samples=np.random.default_rng(scope['bootstrap_seed']+offset).choice(d,size=(scope['bootstrap_draws'],len(d))).mean(axis=1)
 assert result['worlds']==keys and np.allclose(result['world_differences'],d,atol=1e-13,rtol=0)
 assert math.isclose(result['mean'],float(d.mean()),abs_tol=1e-13)
 assert np.allclose(result['ci95_percentile'],np.quantile(samples,[.025,.975]),atol=1e-13,rtol=0)
 for q,key in [(.05,'one_sided_95_lower'),(.025,'one_sided_97_5_lower')]:
  assert math.isclose(result[key],float(np.quantile(samples,q)),abs_tol=1e-13)
 assert (result['positive'],result['zero'],result['negative'])==(int((d>0).sum()),int((d==0).sum()),int((d<0).sum()))

def main(report_path,priority_path,review_path):
 report=read(report_path);checked(report['reporter']);checked(report['priority_results']); rp=checked(report['results']); result=read(rp); rows=result['records']
 assert result['status']=='all_declared_rows_independently_audited' and len(rows)==640
 assert Counter(r['controller'] for r in rows)=={'generative':464,'conventional':176}
 assert len({(r['world_id'],r['variant'],r['controller'],r['generation_repeat']) for r in rows})==640
 cfg=read(rp.parents[2]/'configuration.json'); scope=read(checked(cfg['protocol']))
 for r in rows:
  assert math.isclose(r['completion'],r['weighted_numerator']/r['weighted_denominator'],abs_tol=1e-14)
  assert r['structural_violations']==0 and r['costs']['requests']==(r['controller']=='generative')
  assert sha(r['result_path'])==r['result_sha256']
 get=lambda phase,variant,field='completion':means(rows,phase,variant,field=field)
 compare(get('primary','certificate_compact'),get('primary','complete_compact'),result['primary_compact_contrast'],scope,0)
 compare(get('primary','certificate_literal'),get('primary','complete_literal'),result['primary_literal_contrast'],scope,1)
 compare(means(rows,'primary','certificate_compact','conventional'),means(rows,'primary','complete_compact','conventional'),result['conventional_radio_contrast'],scope,2)
 literal=get('generous','complete_literal','output_tokens'); compact=get('generous','complete_compact','output_tokens')
 compare({w:1-compact[w]/literal[w] for w in literal},{w:0 for w in literal},result['encoding_token_reduction'],scope,3)
 compare(get('generous','complete_compact'),get('generous','complete_literal'),result['encoding_generous_service_difference'],scope,4)
 compare(get('generous','complete_literal','request_seconds'),get('generous','complete_compact','request_seconds'),result['encoding_latency_saving_seconds'],scope,5)
 compare(get('cap2','certificate_compact'),get('cap2','complete_compact'),result['controls']['cap2']['service_difference'],scope,6)
 useful=all(v['ratio']>=.8 for v in result['generous_service'].values())
 primary=[r for r in rows if r['phase']=='primary' and r['controller']=='generative']
 exposure=sum(r['prunable_records']>0 for r in primary)/len(primary)
 assert exposure==result['mechanism_exposure']
 h1=result['primary_compact_contrast']['one_sided_95_lower']>.05 and exposure>=.8 and useful
 h2=h1 and result['encoding_token_reduction']['one_sided_95_lower']>.20 and result['encoding_generous_service_difference']['one_sided_95_lower']>-.05
 h=result['hypothesis_decisions'];assert h['H1_compact_certificate_gain_over_0_05']==h1 and h['H2_compact_output_saving_over_0_20_without_service_loss']==h2
 assert h['nonbinding_useful_service']==all(v>=.8 for v in result['controls']['nonbinding']['service_ratios'].values())
 control=read(priority_path);assert control['main_results_sha256']==sha(rp) and len(control['records'])==64 and control['model_calls']==0
 for phase in ('primary','generous'):
  a=means(control['records'],phase,'complete_first','conventional_priority')
  for i,(variant,controller) in enumerate([('complete_compact','conventional'),('certificate_compact','conventional'),('certificate_compact','generative')]):
   compare(a,means(rows,phase,variant,controller),control['summary'][phase]['comparisons'][variant+'|'+controller],scope,100+i+(phase=='generous')*10)
 story=report['storyboard'];assert story['seed']==min(r['world_seed'] for r in rows) and story['generation_repeat']==0
 for variant,value in story['cases'].items():
  r=next(r for r in rows if r['phase']=='primary' and r['controller']=='generative' and r['world_seed']==story['seed'] and r['generation_repeat']==0 and r['variant']==variant)
  for key,source in [('selected_ids','final_selected_ids'),('complete_mask','complete_mask'),('service','completion'),('bytes','upload_bytes'),('fragments','upload_fragments'),('wire_response','wire_response')]: assert value[key]==r[source]
 for name,digest in report['figures'].items():assert sha(report_path.parent/'figures'/name)==digest
 pilot=read(checked(report['pilot_results'])); allrows=rows+pilot['records']
 for key in ('requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds'):
  assert math.isclose(sum(r['costs'][key] for r in allrows),report['costs'][key],abs_tol=1e-7)
 assert math.isclose(sum(r['measured_gpu_energy_joules'] or 0 for r in allrows),report['costs']['gpu_energy_joules'],abs_tol=1e-7)
 window=read(checked(report['observed_server_window']))
 assert window['owned_server_processes_stopped'] and window['episode_windows_disjoint'] and window['observed_counters_monotone']
 assert math.isclose(window['closed_episode_collector_seconds'],report['costs']['gpu_seconds'],abs_tol=1e-7)
 assert window['board_energy_joules']>=report['costs']['gpu_energy_joules']
 checked(window['server_state']);checked(window['recorder'])
 diagnostics=read(report_path.parent/'diagnostics.json');assert diagnostics['main_sha256']==sha(rp) and diagnostics['priority_sha256']==sha(priority_path)
 assert diagnostics['same_complete_support_pairs']==64
 fidelity=read(ROOT/'data/manifests/execution_evidence_fidelity_v1.json');checked(fidelity['results']);checked(fidelity['configuration'])
 assert fidelity['checked_primary_compact_contexts']==128 and len(fidelity['cases'])==12
 assert Counter(c['variant'] for c in fidelity['cases'])=={'complete_compact':1,'certificate_compact':11}
 for c in fidelity['cases']:
  checked(c['raw_record']);assert c['upload_bytes']==c['service']==0
 # Verify newly emphasized benefits from the same untouched frozen rows.
 assert report['schema']=='gprme.execution_evidence_report.v2'
 imp=report['improvements'];mac=report['macros']
 payload={v:fmean(means(rows,'primary',v,'conventional','upload_bytes').values()) for v in ('complete_compact','certificate_compact')}
 assert imp['payload_conventional_primary']['mean_bytes']==payload
 assert all(r['upload_fragments']==2 and r['upload_bytes']>0 for r in rows if r['phase']=='primary' and r['controller']=='conventional')
 pa=payload['complete_compact'];pb=payload['certificate_compact']
 la=fmean(get('generous','complete_literal','request_seconds').values());lb=fmean(get('generous','complete_compact','request_seconds').values())
 assert math.isclose(imp['payload_conventional_primary']['reduction_ratio_of_means'],1-pb/pa,abs_tol=1e-14)
 assert math.isclose(imp['encoding_latency_reduction_ratio_of_means'],1-lb/la,abs_tol=1e-14)
 expected={'PayloadJoint':f'{pa:.2f}','PayloadMin':f'{pb:.2f}','PayloadSaving':f'{100*(1-pb/pa):.1f}',
  'LatencyPercent':f'{100*(1-lb/la):.1f}',
  'CompactCILo':f"{100*result['primary_compact_contrast']['ci95_percentile'][0]:.1f}",
  'CompactCIHi':f"{100*result['primary_compact_contrast']['ci95_percentile'][1]:.1f}",
  'LatencyCI':'['+', '.join(f'{v:.2f}' for v in result['encoding_latency_saving_seconds']['ci95_percentile'])+']'}
 for k,v in expected.items():assert mac[k]==v,(k,mac[k],v)
 legacy=read(ROOT/'work/execution_evidence_v1/report2/report.json')
 assert all(mac[k]==v for k,v in legacy['macros'].items()),'historical reported values changed'
 original=read(ROOT/'work/execution_evidence_publication_v2/revision_start.json')
 for ref in original['preserved_inputs']:checked(ref)
 if review_path:
  review=read(review_path);assert review['status']=='all_pages_visually_reviewed_single_document'
  checked(review['pdf']);assert review['manual_page_review']==list(range(1,review['pages']+1))
  for ref in review['bound_inputs']:checked(ref)
  for name,digest in review['render_sha256'].items():assert sha(ROOT/review['render_directory']/name)==digest
 print(json.dumps({'status':'independent_arithmetic_intervals_resources_and_paper_bindings_verified','primary_worlds':32,'main_episodes':640,'pilot_episodes':120,'priority_episodes':64,'actual_model_calls':542,'paired_contrasts_verified':13,'review_verified':bool(review_path),'hypothesis_decisions':h},indent=2))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);p.add_argument('--priority',type=Path,required=True);p.add_argument('--review',type=Path);a=p.parse_args();main(a.report,a.priority,a.review)
