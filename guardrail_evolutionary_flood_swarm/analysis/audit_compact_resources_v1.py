#!/usr/bin/env python3
"""Closed-study supplemental energy/storage census; never dispatches model work."""
import argparse,gzip,hashlib,json,math,os
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
GPU='GPU-10d1f16f-9e79-08bb-b2ba-3353c04422cf'
def read(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  while c:=f.read(8*1024**2):h.update(c)
 return h.hexdigest()
def require(value,message):
 if not value:raise ValueError(message)
def near(a,b,message):require(math.isclose(a,b,rel_tol=1e-10,abs_tol=1e-6),message)
def ref(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def checked(r):
 require(sha(r['path'])==r['sha256'],'source reference changed: '+r['path']);return read(r['path'])
def records(p):
 with (gzip.open(p,'rt') if str(p).endswith('.gz') else Path(p).open()) as f:return [json.loads(x) for x in f]
def meter(summary,path,phase):
 samples=records(path);times=[r['wall_seconds'] for r in samples]
 require(samples and times==sorted(set(times)),'empty or unordered telemetry')
 require(all(r.get('gpu_uuid') in (GPU,None) for r in samples) and any(r.get('gpu_uuid')==GPU for r in samples),'wrong telemetry GPU')
 start,end=summary['wall_start'],summary['wall_end'];require(start<=times[0]<=times[-1]<=end,'sample outside allocation')
 near(end-start,summary['allocated_gpu_seconds'],'allocation mismatch')
 method=summary['energy_method'];energy=None;covered=0.
 counters=[(r['wall_seconds'],r['total_energy_mj']) for r in samples if r.get('total_energy_mj') is not None]
 if method=='nvml_counter_delta':
  require(len(counters)>=2 and all(b[1]>=a[1] for a,b in zip(counters,counters[1:])),'energy counter absent/reset')
  energy=(counters[-1][1]-counters[0][1])/1000;covered=counters[-1][0]-counters[0][0]
 elif method=='trapezoidal_power_estimate':
  require(len(samples)>=2 and all(r.get('power_mw') is not None for r in samples),'incomplete power integration')
  energy=sum((a['power_mw']+b['power_mw'])/2000*(b['wall_seconds']-a['wall_seconds']) for a,b in zip(samples,samples[1:]));covered=times[-1]-times[0]
 else:require(method=='unavailable' and summary['gpu_energy_joules'] is None,'unsupported energy method')
 if energy is not None:near(energy,summary['gpu_energy_joules'],'energy differs from raw readings')
 memory=[r['memory_used_bytes'] for r in samples if r.get('memory_used_bytes') is not None]
 peak=max(memory) if memory else None;require(peak==summary['peak_vram_bytes'],'sampled peak memory differs')
 return {'phase':phase,'raw':ref(path),'start':start,'end':end,'gpu_seconds':end-start,'gpu_energy_joules':energy,'energy_method':method,'energy_covered_seconds':covered,'sampled_peak_vram_bytes':peak}
def inventory(roots):
 files={}
 for p in roots:
  p=Path(p).resolve();require(p==ROOT or ROOT in p.parents,'inventory outside project')
  for f in ([p] if p.is_file() else p.rglob('*')):
   require(not f.is_symlink(),'no symlink inventory')
   if f.is_file():files[str(f.relative_to(ROOT))]={'bytes':f.stat().st_size,'sha256':sha(f)}
 return files

def audit(bundle,results_path):
 bundle=Path(bundle).resolve();cfg=read(bundle/'configuration.json');root=Path(cfg['run_root'])
 require((root/'analysis_complete.json').exists(),'complete audited study required before resource census')
 done=read(root/'analysis_complete.json');require(done['status']=='audited_compact_results_four_figures_two_tables','analysis not complete')
 results=checked(done['results']);require(sha(results_path)==done['results']['sha256'],'result identity differs')
 require(results['status']=='all_scoped_rows_independently_audited_and_descriptively_analyzed','unqualified result')
 checked(results['study_completion']);queue=checked(cfg['search_queue']);windows=[];roots=[bundle,Path(cfg['search_queue']['path']).parent,Path(cfg['figure_output'])]
 for item,search in zip(queue['items'],results['searches']):
  require(item['id']==search['id'],'search order changed');directory=Path(item['directory']);local=[]
  mutations=sorted((directory/'search/proposals').glob('*/mutation_meter.json'));require(len(mutations)==6,'incomplete mutation census')
  for p in mutations:local.append(meter(read(p),p.parent/'mutation_telemetry.jsonl','search_mutation'))
  panels=sorted((directory/'evaluation').glob('candidate-*/**/settlement.json'));expected=8*sum(h['status']=='evaluated' for h in search['history']);require(len(panels)==expected,'candidate stage census differs')
  for p in panels:
   s=read(p);require(not s['unknown_usage_request_ids'] and s['error'] is None,'unsettled candidate usage')
   local.append(meter(s['telemetry'],p.parent/'telemetry.jsonl.gz','search_episode'))
  near(sum(r['gpu_seconds'] for r in local),search['costs']['gpu_seconds'],'search allocation census differs');windows+=local
 native_roots=[]
 for row in results['records']:
  if row['status']=='data_unavailable':continue
  result=checked({'path':row['result_path'],'sha256':row['result_sha256']});d=Path(result['metrics']['directory']);settlement=read(d/'settlement.json')
  require(not settlement['unknown_usage_request_ids'] and settlement['error'] is None,'unsettled evaluation usage')
  if settlement['telemetry'] is not None:
   w=meter(settlement['telemetry'],d/'telemetry.jsonl.gz',row['phase']);near(w['gpu_seconds'],row['costs']['gpu_seconds'],'evaluation allocation census differs');windows.append(w)
  else:require(row['costs']['gpu_seconds']==0,'nonzero unmetered evaluation GPU')
  n=read(d/'compact_native_settlement.json')
  for filename,expected in n['native_artifacts'].items():
   p=Path(filename);require(p.stat().st_size==expected['bytes'] and sha(p)==expected['sha256'],'native raw artifact changed');native_roots.append(p)
 windows.sort(key=lambda r:r['start']);require(all(a['end']<=b['start']+1e-6 for a,b in zip(windows,windows[1:])),'overlapping GPU windows cannot be summed')
 expected_gpu=sum(s['costs']['gpu_seconds'] for s in results['searches'])+sum(r['costs']['gpu_seconds'] for r in results['records']);near(sum(w['gpu_seconds'] for w in windows),expected_gpu,'whole-study allocation census differs')
 files=inventory(roots+native_roots);missing=sum(w['gpu_energy_joules'] is None for w in windows);energies=[w['gpu_energy_joules'] for w in windows if w['gpu_energy_joules'] is not None]
 request_count=sum(s['costs']['requests'] for s in results['searches'])+sum(r['costs']['requests'] for r in results['records'])
 return {'schema':'gprme.compact_resource_census.v1','status':'closed_energy_and_storage_census_verified','auditor_sha256':sha(__file__),'results':ref(results_path),'analysis_completion':ref(root/'analysis_complete.json'),
  'actual_new_model_calls':0,'compact_model_requests':request_count,'compact_gpu_allocation_seconds':expected_gpu,'gpu_windows':len(windows),'energy_windows_available':len(energies),'energy_windows_unavailable':missing,
  'gpu_energy_joules_known_windows':sum(energies),'gpu_energy_joules_all_windows':sum(energies) if not missing else None,'energy_methods':sorted({w['energy_method'] for w in windows}),
  'sampled_peak_vram_bytes':max((w['sampled_peak_vram_bytes'] for w in windows if w['sampled_peak_vram_bytes'] is not None),default=None),
  'primary_inventory_bytes':sum(r['bytes'] for r in files.values()),'primary_inventory_files':len(files),'primary_inventory_scope':'Sealed compact search/evaluation bundles, first frozen figures and referenced native raw artifacts; excludes this later census, paper, backups, environments, models, caches and prior study evidence.',
  'files':files,'windows':windows,'excluded_costs':'GPU setup/loaded-server idle outside measurement windows; CPU/host energy; all original development and training costs are reported separately. Board readings can include other work on the same physical GPU.'}

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--bundle',required=True);p.add_argument('--results',required=True);p.add_argument('--out',required=True);a=p.parse_args();r=audit(a.bundle,a.results)
 with Path(a.out).open('x') as f:json.dump(r,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
 print(json.dumps({k:v for k,v in r.items() if k not in ('files','windows')}),flush=True)
