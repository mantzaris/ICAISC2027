#!/usr/bin/env python3
"""Create publication plots and a closed resource census from audited results only."""
import argparse,hashlib,json,os,shutil
from collections import Counter
from pathlib import Path
from statistics import fmean
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
ARMS=('current','no_retrieval','greedy_coverage','evidence_sets')
LABELS=('Current','No retrieval','Greedy','Evidence sets')
COLORS=('#52657a','#c58b32','#248786','#844f9b')
REGIMES={'healthy':('#2a7f62','o','H'),'partition':('#b87924','s','P'),'host':('#79539b','^','F')}
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def require(value,message):
 if not value:raise ValueError(message)
def ref(path):return {'path':str(Path(path).resolve()),'sha256':sha(path)}
def validate(path):
 r=read(path);require(r['status']=='all_72_rows_independently_audited' and not r['confirmatory'],'complete audited extension required')
 require(len(r['records'])==72 and Counter(x['condition'] for x in r['records'])==dict.fromkeys(ARMS,18),'fixed denominator changed')
 require(len({(x['world_id'],x['generation_repeat'],x['condition']) for x in r['records']})==72,'duplicate episode')
 for x in r['records']:
  require(sha(x['result_path'])==x['result_sha256'],'sealed result changed')
  require(x['completion']==x['weighted_numerator']/x['weighted_denominator'],'score arithmetic changed')
 require(r['static_diagnostic']['evidence_class']=='synthetic_static_memory_views' and r['static_diagnostic']['case_count']==128,'synthetic diagnostic scope changed')
 require(r['actual_model_calls']==sum(x['costs']['requests'] for x in r['records']),'request census mismatch')
 return r

def census(results_path,bundle,out):
 r=validate(results_path);root=Path(bundle).resolve();require((root/'measurements/study_complete.json').exists(),'open study cannot be inventoried')
 require(read(root/'measurements/study_complete.json')['status']=='all_72_prespecified_rows_closed','incomplete study')
 require(sha(root/'freeze.json')==r['freeze_sha256'],'freeze differs')
 require(not (root/'measurements/requires_inspection.json').exists(),'unresolved experiment failure')
 roots=[root]
 if r.get('recovery'):
  original=Path(r['recovery']['original_bundle']['path']).parent
  require(read(original/'measurements/interruption_closed.json')['status']=='original_queue_stopped_execution_failure_inspected','original interruption unresolved')
  roots.append(original)
 files=sorted({p for folder in roots for p in folder.rglob('*') if p.is_file()})
 inventory=[{'path':str(p.relative_to(ROOT)),'bytes':p.stat().st_size,'sha256':sha(p)} for p in files]
 energy=[x['measured_gpu_energy_joules'] for x in r['records']]
 physical=r.get('physical_costs_total',{'requests':r['actual_model_calls'],'gpu_seconds':r['gpu_allocation_seconds'],'gpu_energy_joules':sum(energy) if all(e is not None for e in energy) else None,'known_gpu_energy_joules':sum(e for e in energy if e is not None),'energy_windows_available':sum(e is not None for e in energy),'energy_windows_unavailable':sum(e is None for e in energy),'attempts':72})
 summary={}
 for arm in ARMS:
  rows=[x for x in r['records'] if x['condition']==arm];calls=sum(x['costs']['requests'] for x in rows)
  summary[arm]={'actual_calls':calls,'mean_prompt_tokens':sum(x['costs']['input_tokens'] for x in rows)/calls,
   'mean_queue_seconds':sum(x['memory_audit']['queue_seconds_mean']*x['costs']['requests'] for x in rows)/calls,
   'selector_wall_seconds_total':sum(x['memory_audit']['selector_seconds_total'] for x in rows),
   'selector_wall_seconds_max':max(x['memory_audit']['selector_seconds_max'] for x in rows),
   'gpu_seconds':sum(x['costs']['gpu_seconds'] for x in rows),'policy_error_count':sum(x['policy_error_count'] for x in rows),
   'plan_rejections':dict(sum((Counter(x['memory_audit']['plan_rejections']) for x in rows),Counter()))}
 result={'schema':'gprme.memory_resources.v1','status':'closed_memory_evidence_census_verified','results':ref(results_path),
  'bundle':ref(root/'bundle.json'),'completion':ref(root/'measurements/study_complete.json'),'primary_files':len(inventory),
  'primary_bytes':sum(x['bytes'] for x in inventory),'inventory':inventory,'model_requests':physical['requests'],'primary_model_requests':r['actual_model_calls'],'physical_attempts':physical['attempts'],
  'gpu_allocation_seconds':physical['gpu_seconds'],'primary_gpu_allocation_seconds':r['gpu_allocation_seconds'],'gpu_energy_joules':physical['gpu_energy_joules'],
  'known_gpu_energy_joules':physical['known_gpu_energy_joules'],'energy_windows_available':physical['energy_windows_available'],
  'energy_windows_unavailable':physical['energy_windows_unavailable'],'by_arm':summary,'training_transitions':0,
  'scope':'Closed original and amended captured run directories, including superseded and failed evidence, before figures, manuscript, resource census and backup. Shared model/environment, earlier evidence and later reporting copies are excluded. Board energy excludes host power and server idle outside metered windows. Selector timing includes receipt creation and common final projection; not isolated optimizer microbenchmark.',
  'actual_new_model_calls_in_report':0}
 Path(out).write_text(json.dumps(result,indent=2)+'\n');return result

def plots(results_path,out,original_results):
 os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'cache/matplotlib'))
 import matplotlib
 matplotlib.use('Agg')
 import matplotlib.pyplot as plt
 import numpy as np
 r=validate(results_path);old=read(original_results);require(old['status']=='all_scoped_rows_independently_audited_and_descriptively_analyzed','audited original study required');out=Path(out);out.mkdir(parents=True,exist_ok=False)
 plt.rcParams.update({'font.size':11,'axes.titlesize':11,'axes.labelsize':10.5,'xtick.labelsize':10,'ytick.labelsize':10,'font.family':'DejaVu Sans','axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'ps.fonttype':42})
 fig,axes=plt.subplots(2,2,figsize=(7,6.5),gridspec_kw={'width_ratios':[1,1.08]},layout='constrained')
 ax=axes[0,0]
 for i,arm in enumerate(ARMS):
  rows=sorted((x for x in r['records'] if x['condition']==arm),key=lambda x:(x['world_id'],x['generation_repeat']))
  for j,x in enumerate(rows):
   color,marker,_=REGIMES[x['regime']];ax.scatter(i+(j-8.5)*.018,x['completion'],s=18,c=color,marker=marker,alpha=.8,linewidths=.25,edgecolors='white',zorder=3)
  mean=r['summary'][arm]['mean_completion'];ax.plot([i-.29,i+.29],[mean,mean],color='black',lw=2.1,zorder=4)
  ax.text(i,1.04,f'{mean:.3f}',ha='center',fontsize=10.5,transform=ax.get_xaxis_transform())
 ax.set_xticks(range(4),['Current','No\nretrieval','Greedy','Evidence\nsets']);ax.set_ylim(-.025,1.01);ax.set_xlim(-.55,3.55);ax.set_ylabel('Weighted task completion');ax.set_title('(a) Live outcomes and arm means',loc='left',pad=28);ax.grid(axis='y',alpha=.15)
 for regime,(color,marker,label) in REGIMES.items():ax.scatter([],[],c=color,marker=marker,s=20,label=label)
 ax.legend(loc='upper left',ncols=3,frameon=False,handlelength=.6,columnspacing=1)
 ax=axes[0,1];primary=next(x for x in r['contrasts'] if x['primary']);pairs=primary['paired_world_repeat_differences'];worlds=sorted({x['world'] for x in pairs});regime={x['world_id']:x['regime'] for x in r['records']}
 for j,w in enumerate(worlds):
  color,marker,label=REGIMES[regime[w]]
  for x in [x for x in pairs if x['world']==w]:
   pos=j+(x['repeat']-1)*.20;ax.vlines(pos,0,x['difference'],color=color,lw=1.2,alpha=.7);ax.scatter(pos,x['difference'],s=25,color=color,marker=marker,zorder=3)
 ax.axhline(0,c='#596270',lw=.8);ax.axhline(primary['mean_difference'],c='black',lw=1,ls='--',label=f"Mean {primary['mean_difference']:+.3f}")
 span=max(.15,max(abs(x['difference']) for x in pairs)*1.2);ax.set_ylim(-span,span);ax.set_xticks(range(6),[REGIMES[regime[w]][2]+str(j//3+1) for j,w in enumerate(worlds)]);ax.set_xlabel('Fresh world; three repeats each');ax.set_ylabel('Evidence sets − greedy');ax.set_title('(b) 18 primary paired differences',loc='left',pad=28);ax.legend(frameon=False,loc='best',fontsize=10);ax.grid(axis='y',alpha=.15)
 ax=axes[1,0];earlier=[x for x in old['records'] if x['phase']=='mechanism'];require(len(earlier)==16,'earlier mechanism denominator changed')
 oldarms=('base','replication_disabled','private_memory_disabled','role_changes_disabled');oldworlds=sorted({x['world_id'] for x in earlier});regimes=dict(REGIMES,mixed=('#b54c5b','D','M'))
 for j,w in enumerate(oldworlds):
  rows={x['condition']:x for x in earlier if x['world_id']==w};color,marker,label=regimes[rows['base']['regime']]
  positions=np.arange(4)+(j-1.5)*.05;values=[rows[a]['completion'] for a in oldarms];ax.plot(positions,values,c=color,marker=marker,ms=4,lw=.8,alpha=.85,label=label)
 ax.set_xticks(range(4),['Base','No\nreplication','No\nretrieval','No\nroles']);ax.set_ylim(-.025,1.01);ax.set_xlim(-.35,3.35);ax.set_ylabel('Earlier weighted completion');ax.set_title('(c) Earlier mechanism removals',loc='left',pad=18);ax.legend(frameon=False,loc='upper left',ncols=4,handlelength=.6,columnspacing=.7,fontsize=9);ax.grid(axis='y',alpha=.15)
 ax=axes[1,1];static=r['static_diagnostic']['rows'];diff=[]
 for case in sorted({x['case'] for x in static},key=lambda x:int(x.rsplit('-',1)[1])):
  rows={x['arm']:x for x in static if x['case']==case};diff.append((rows['evidence_sets']['record_cap'],rows['evidence_sets']['complete_task_weight']-rows['greedy_coverage']['complete_task_weight']))
 for j,budget in enumerate((2,4,8)):
  values=[d for k,d in diff if k==budget];offsets=np.linspace(-.23,.23,len(values));ax.scatter(j+offsets,values,s=13,c=COLORS[3],alpha=.55,edgecolors='none');ax.plot([j-.28,j+.28],[fmean(values)]*2,c='black',lw=2)
  ax.text(j,1.02,f'n={len(values)}',transform=ax.get_xaxis_transform(),ha='center',fontsize=10)
 ax.axhline(0,c='#596270',lw=.7);ax.set_xticks(range(3),['2 records','4 records','8 records']);ax.set_ylim(-.25,max([d for k,d in diff]+[1])*1.15);ax.set_xlabel('Different cases at each budget');ax.set_ylabel('Complete-weight gap: joint − greedy');ax.set_title('(d) Synthetic selection only',loc='left',pad=22);ax.grid(axis='y',alpha=.15)
 name='figure_memory';fig.savefig(out/(name+'.pdf'),metadata={'Title':'Training-free private-evidence memory study','Author':''});fig.savefig(out/(name+'.png'),dpi=220);plt.close(fig)
 manifest={'schema':'gprme.memory_figures.v1','results':ref(results_path),'source_result_sha256':sha(results_path),'original_results':ref(original_results),'generator_sha256':sha(__file__),
  'figures':[{'name':name,'pdf_sha256':sha(out/(name+'.pdf')),'png_sha256':sha(out/(name+'.png'))}],
  'live_episodes':72,'primary_paired_differences':18,'synthetic_cases':128,'inference':'Descriptive finite-world outcomes; dispersion is not a confidence interval. Synthetic cases are not live episodes.'}
 (out/'figure_manifest.json').write_text(json.dumps(manifest,indent=2)+'\n');return manifest
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--results',required=True);p.add_argument('--original-results',default=str(ROOT/'data/manifests/compact_study_results_v1.json'));p.add_argument('--bundle',required=True);p.add_argument('--out',required=True);a=p.parse_args();out=Path(a.out).resolve();require(ROOT/'work' in out.parents and not out.exists(),'fresh project work directory required');out.mkdir(parents=True)
 resource=census(a.results,a.bundle,out/'resource_census.json');figures=plots(a.results,out/'figures',a.original_results);print(json.dumps({'resource_census':ref(out/'resource_census.json'),'figures':ref(out/'figures/figure_manifest.json'),'model_requests':resource['model_requests'],'new_report_model_calls':0}))
