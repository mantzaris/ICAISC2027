#!/usr/bin/env python3
"""Wait for closed audited experiments, then census, typeset, render and back up.

No model/training action; no automatic retry; visual review remains an explicit
human/agent step and is never asserted by this unattended finish pipeline.
"""
import argparse,fcntl,hashlib,json,os,subprocess,sys,time
from pathlib import Path
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
def read(p):return json.loads(Path(p).read_text())
def sha(p):
 h=hashlib.sha256()
 with Path(p).open('rb') as f:
  while c:=f.read(8*1024**2):h.update(c)
 return h.hexdigest()
def require(v,m):
 if not v:raise ValueError(m)
def ref(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def checked(r):
 require(sha(r['path'])==r['sha256'],'changed frozen input '+r['path']);return read(r['path'])
def once(p,value):
 with Path(p).open('x') as f:json.dump(value,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())
def alive(identity):
 p=Path('/proc')/str(identity['pid'])
 try:
  # Linux stat field22 follows the parenthesized command; argv is exact bytes.
  start=int((p/'stat').read_text().split(') ',1)[1].split()[19]);argv=(p/'cmdline').read_bytes().hex()
  return start==identity['start_ticks'] and argv==identity['argv_hex']
 except FileNotFoundError:return False

def run(capture):
 capture=Path(capture).resolve();cfg=read(capture/'configuration.json')
 for path,digest in cfg['source_sha256'].items():require(sha(capture/path)==digest,'captured reporting source changed')
 for r in cfg['fixed_evidence']:checked(r)
 require(sha(cfg['backup_script']['path'])==cfg['backup_script']['sha256'],'backup implementation changed')
 bundle=Path(cfg['evaluation_bundle']['path']).parent;checked(cfg['evaluation_bundle']);evaluation=read(bundle/'configuration.json');root=Path(evaluation['run_root']);queue=Path(evaluation['search_queue']['path']).parent
 env=dict(os.environ,GPRME_PROJECT_ROOT=str(ROOT),PYTHONPATH=str(bundle/'source'),PYTHONDONTWRITEBYTECODE='1',CUDA_VISIBLE_DEVICES='',MPLCONFIGDIR=str(capture/'mpl-cache'),OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
 with (capture/'finish.lock').open('a+b') as lock:
  fcntl.flock(lock.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB);require(not (capture/'started.json').exists(),'already started; inspect rather than automatic retry')
  once(capture/'started.json',{'pid':os.getpid(),'started_time_ns':time.time_ns(),'configuration':ref(capture/'configuration.json'),'automatic_retry':False})
  try:
   while not (root/'analysis_complete.json').exists():
    q=read(queue/'queue_state.json');require(q['status']!='requires_inspection','search queue requires inspection')
    if q['status']!='all_six_compact_searches_completed':require(alive(cfg['search_process']),'search supervisor exited before completion; inspect its logs')
    require(alive(cfg['evaluation_process']),'evaluation supervisor exited before audited completion; inspect its logs')
    time.sleep(30)
   completion=read(root/'analysis_complete.json');result=checked(completion['results']);require(completion['status']=='audited_compact_results_four_figures_two_tables','whole analysis is incomplete')
   results_path=completion['results']['path'];resources=capture/'resource_census.json'
   with (capture/'resources.log').open('xb') as log:subprocess.run([sys.executable,str(capture/'analysis/audit_compact_resources_v1.py'),'--bundle',str(bundle),'--results',results_path,'--out',str(resources)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
   resource=read(resources);summary={k:v for k,v in resource.items() if k not in ('files','windows')};summary['detailed_census']=ref(resources);once(ROOT/'data/manifests/compact_resource_census_v1.json',summary)
   figures=Path(cfg['publication_figures']);require(not figures.exists(),'publication output already exists; preserve and inspect')
   with (capture/'publication-figures.log').open('xb') as log:subprocess.run([sys.executable,str(capture/'analysis/render_compact_publication_v1.py'),'--results',results_path,'--out',str(figures)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
   build=capture/'build'
   with (capture/'paper.log').open('xb') as log:subprocess.run([sys.executable,str(capture/'manuscript/build.py'),'--source-dir',str(capture/'manuscript'),'--results',results_path,'--resources',str(resources),'--figures',str(figures),'--out',str(build)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
   b=read(build/'build.json');require(b['preview'] is False and b['visual_review_complete'] is False,'unreviewed PDF must be identified honestly')
   # All selected files are closed; do not include this active controller/log.
   inputs=list(resource['files']);inputs += [str(figures.relative_to(ROOT)),str(build.relative_to(ROOT)),str(resources.relative_to(ROOT)),str((capture/'configuration.json').relative_to(ROOT)),str((ROOT/'work/descriptor_pilot_v1/20261201T141000Z').relative_to(ROOT))]
   selection=capture/'closed-backup-selection.json';once(selection,{'schema':'closed_evidence_backup_selection_v1','closed_inputs':sorted(set(inputs)),'minimum_free_bytes':21474836480,'scope':'Closed full original pilot, compact raw/source/native evidence, rendered results and publication files; active controller and server excluded.'})
   before=set((ROOT/'data/manifests').glob('closed_evidence_backup_*.json'))
   with (capture/'backup.log').open('xb') as log:subprocess.run([sys.executable,cfg['backup_script']['path'],'--selection',str(selection)],cwd=ROOT,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
   after=set((ROOT/'data/manifests').glob('closed_evidence_backup_*.json'))-before;require(len(after)==1,'ambiguous backup receipt');backup=next(iter(after));require(read(backup)['status']=='every_member_verified_and_sources_stable','backup not verified')
   receipt={'schema':'gprme.compact_reporting.v1','status':'audited_results_paper_rendered_backed_up_pending_visual_review','results':ref(results_path),'resource_census':ref(resources),'figures':ref(figures/'figure_manifest.json'),'paper_build':ref(build/'build.json'),'pdf':b['pdf'],'backup':ref(backup),'visual_review_complete':False,'manuscript_complete':False,'original_confirmatory_study_complete':False,'no_submission':True,'no_push':True,'actual_model_calls_by_reporting':0,'completed_time_ns':time.time_ns()}
   once(capture/'reporting_complete.json',receipt);once(ROOT/'data/manifests/compact_reporting_v1.json',receipt);print(json.dumps(receipt),flush=True)
  except BaseException as error:
   once(capture/'requires_inspection.json',{'status':'requires_inspection','type':type(error).__name__,'message':str(error),'automatic_retry':False,'time_ns':time.time_ns()});raise

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--capture',required=True);p.add_argument('--execute',action='store_true');a=p.parse_args()
 if not a.execute:raise SystemExit('Explicit --execute required')
 run(a.capture)
