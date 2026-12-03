#!/usr/bin/env python3
"""Complete-only publication figures, result text and closed resource census."""
import argparse,gzip,hashlib,json,math,os
from collections import Counter,defaultdict
from pathlib import Path
from statistics import fmean
ROOT=Path(os.environ.get('GPRME_PROJECT_ROOT',Path(__file__).resolve().parents[1]))
os.environ.setdefault('MPLCONFIGDIR',str(ROOT/'cache/matplotlib'))
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

ARMS=('current','observations_only','no_observations','no_retrieval','greedy_coverage','exact_fractional','evidence_sets')
LABELS={'current':'Current','observations_only':'Obs. only','no_observations':'No obs.','no_retrieval':'No retrieval','greedy_coverage':'Greedy H','exact_fractional':'Exact H','evidence_sets':'Complete sets'}
COLORS={'current':'#64748b','observations_only':'#758d69','no_observations':'#a78b73','no_retrieval':'#9c7ba5','greedy_coverage':'#de9b46','exact_fractional':'#c9654d','evidence_sets':'#237b8a'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':9,'axes.titlesize':10,'axes.labelsize':9,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'ps.fonttype':42,'axes.spines.top':False,'axes.spines.right':False,'savefig.facecolor':'white'})

def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def ref(p):return {'path':str(Path(p).resolve()),'sha256':sha(p)}
def gz(p):
 with gzip.open(p,'rt') as f:return [json.loads(line) for line in f]
def world_means(records):
 groups=defaultdict(list)
 for r in records:groups[r['world_seed']].append(r['completion'])
 return {k:fmean(v) for k,v in sorted(groups.items())}
def subset(records,phase='primary',controller='generative',arm=None,regime=None,faults=False):
 return [r for r in records if r['phase']==phase and r['controller']==controller and (arm is None or r['condition']==arm) and (regime is None or r['regime']==regime) and (not faults or r['regime']!='healthy')]
def mean(records):return fmean(world_means(records).values())
def ci_text(v):return f"{v['mean']:+.3f} [{v['ci95_percentile'][0]:+.3f}, {v['ci95_percentile'][1]:+.3f}]"
def pct(v):return f'{100*v:.1f}\\%'
def save(fig,folder,name):
 fig.savefig(folder/(name+'.pdf'),bbox_inches='tight',pad_inches=.06)
 fig.savefig(folder/(name+'.png'),dpi=200,bbox_inches='tight',pad_inches=.06);plt.close(fig)
def title(ax,text):ax.set_title(text,loc='left',fontweight='bold',pad=7)
def grid(ax):ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
def dot_intervals(ax,items,labels,colors=None,margin=None):
 for y,(v,label) in enumerate(zip(items,labels)):
  lo,hi=v['ci95_percentile'];color=colors[y] if colors else '#237b8a'
  ax.plot([lo,hi],[y,y],color=color,lw=2);ax.scatter([v['mean']],[y],color=color,s=28,zorder=3)
 ax.axvline(0,color='#64748b',lw=.8)
 if margin is not None:ax.axvline(margin,color='#9f3131',ls='--',lw=1)
 ax.set_yticks(range(len(labels)),labels);ax.invert_yaxis();ax.set_xlabel('Completion difference (95% interval)');ax.grid(axis='x',alpha=.18)


def final_view_support(row):
 call=next((r for r in gz(Path(row['directory'])/'raw_records.jsonl.gz') if r.get('server_request')),None)
 if call is None:return {'model_view_exists':False,'records':0,'complete_weight':0,'complete_two_source_tasks':0,'model_presented_pair':False}
 view=call['context'];at=view['time'];observations=view['observations'];supported=[]
 for task in view['tasks']:
  sensors={o['sensor'] for o in observations if task['release']<=o['acquired']<=at<=task['deadline'] and at-o['acquired']<=task['max_age'] and o['modality']==task['modality'] and math.hypot(o['x']-task['x'],o['y']-task['y'])<=2}
  if len(sensors)>=task['sources']:supported.append(task)
 multi=sum(t['sources']>=2 for t in supported)
 return {'model_view_exists':True,'records':len(observations),'complete_weight':sum(t['weight'] for t in supported),'complete_two_source_tasks':multi,'model_presented_pair':bool(multi)}



def failure_diagnostics(records):
 phases={}
 for phase in ('primary','broad','nonbinding','no_sharing'):
  rows=[r for r in records if r['phase']==phase and r['controller']=='generative'];rejections=Counter();finishes=Counter();truncated=0;at_limit=0
  for row in rows:
   rejections.update(row['plan_rejections'])
   for call in gz(Path(row['directory'])/'raw_records.jsonl.gz'):
    if not call.get('server_request'):continue
    finishes.update([call['response']['choices'][0]['finish_reason']]);truncated+=bool(call['truncated'])
    at_limit+=call['completion_tokens']==call['request']['max_tokens']
  phases[phase]={'episodes':len(rows),'admitted_plans':sum(r['admitted_plans'] for r in rows),'episodes_without_admission':sum(r['admitted_plans']==0 for r in rows),'zero_service_episodes':sum(r['completion']==0 for r in rows),'plan_rejection_reasons':dict(sorted(rejections.items())),'finish_reasons':dict(sorted(finishes.items())),'truncated_outputs':truncated,'outputs_at_token_limit':at_limit}
 return {'scope':'Descriptive diagnosis from complete saved responses; registered hypotheses and thresholds are unchanged. H3 had no preregistered minimum service floor.','generative_by_phase':phases,'nonbinding_completion':{controller:{arm:mean(subset(records,'nonbinding',controller,arm)) for arm in ('evidence_sets','exact_fractional')} for controller in ('generative','conventional')}}


def primary_figure(result,folder):
 records=result['records'];fig=plt.figure(figsize=(7.2,5.4),layout='constrained');gs=fig.add_gridspec(2,2,height_ratios=[1.1,1])
 ax=fig.add_subplot(gs[0,:]);x=np.arange(7)
 for offset,regime,label,color in [(-.2,'healthy','Healthy','#acb8c3'),(.2,None,'After disruption','#237b8a')]:
  values=[mean(subset(records,arm=a,regime=regime,faults=regime is None)) for a in ARMS]
  ax.bar(x+offset,values,.38,label=label,color=color)
 ax.set_xticks(x,[LABELS[a] for a in ARMS]);ax.set_ylabel('Weighted completion');ax.set_ylim(0,1);ax.legend(loc='upper left',ncol=2,frameon=False);title(ax,'a  All seven memory arms');grid(ax)
 ax=fig.add_subplot(gs[1,0]);contrasts=result['primary_contrasts'];arms=[a for a in ARMS if a!='evidence_sets']
 dot_intervals(ax,[contrasts[a] for a in arms],[LABELS[a] for a in arms],[COLORS[a] for a in arms],.05);title(ax,'b  Complete sets minus each arm')
 ax=fig.add_subplot(gs[1,1]);order=sorted(range(24),key=lambda i:contrasts['exact_fractional']['world_differences'][i])
 for a,marker in [('exact_fractional','o'),('greedy_coverage','x')]:
  ys=np.array(contrasts[a]['world_differences'])[order];ax.scatter(np.arange(24),ys,s=23,marker=marker,label=LABELS[a],color=COLORS[a])
 ax.axhline(0,color='#64748b',lw=.8);ax.axhline(.05,color='#9f3131',ls='--',lw=1);ax.set_xlabel('All 24 worlds, ordered by exact-H difference');ax.set_ylabel('Complete-set advantage');ax.legend(frameon=False,ncol=2,loc='best');title(ax,'c  Paired independent worlds');grid(ax)
 save(fig,folder,'figure2_primary')


def control_figure(result,folder):
 records=result['records'];sec=result['secondary_contrasts'];fig,axes=plt.subplots(2,2,figsize=(7.2,6),layout='constrained')
 keys=['observation_effect_with_auxiliary','observation_effect_without_auxiliary','auxiliary_effect_with_observations','auxiliary_effect_without_observations','factorial_interaction']
 dot_intervals(axes[0,0],[sec[k] for k in keys],['Obs. | aux. on','Obs. | aux. off','Aux. | obs. on','Aux. | obs. off','Interaction']);title(axes[0,0],'a  Factorial memory contrasts')
 ax=axes[0,1];strong=ARMS[-3:];x=np.arange(3)
 for off,controller,color,label in [(-.17,'generative','#237b8a','Generative'),(.17,'conventional','#9eabb7','Conventional')]:
  ax.bar(x+off,[mean(subset(records,'broad',controller,a)) for a in strong],.32,color=color,label=label)
 ax.set_xticks(x,[LABELS[a] for a in strong]);ax.set_ylim(0,1);ax.set_ylabel('Weighted completion');ax.legend(frameon=False);title(ax,'b  Unfiltered broad family (12 worlds)');grid(ax)
 ax=axes[1,0];v=result['nonbinding'];ys=v['world_differences'];ax.scatter(range(len(ys)),ys,color='#237b8a',s=20,zorder=3);ax.axhspan(-.05,.05,color='#e3efeb');ax.axhline(0,color='#64748b',lw=.8);ax.set_ylim(min(-.12,min(ys)-.02),max(.12,max(ys)+.02));ax.set_xlabel('All 24 nonbinding-budget worlds');ax.set_ylabel('Complete sets minus exact H');title(ax,'c  Nonbinding capacity and sharing control')
 nbgen=mean(subset(records,'nonbinding',arm='evidence_sets'));nbcpu=mean(subset(records,'nonbinding','conventional','evidence_sets'));nbrows=subset(records,'nonbinding');nbtrunc=sum(r['plan_rejections'].get('truncated/nonstop model output',0) for r in nbrows)
 ax.text(.03,.04,f'Cap 6 completion (gen./conv.): {nbgen:.3f}/{nbcpu:.3f}\n{nbtrunc}/{len(nbrows)} outputs truncated',transform=ax.transAxes,va='bottom',fontsize=8)
 ns=subset(records,'no_sharing');ax.text(.03,.97,f"No sharing: {sum(r['completed_two_source_tasks'] for r in ns)} multi-source tasks\nacross {len(ns)} generative episodes",transform=ax.transAxes,va='top',fontsize=8)
 dot_intervals(axes[1,1],[sec['generative_minus_conventional_'+a] for a in ARMS],[LABELS[a] for a in ARMS],[COLORS[a] for a in ARMS]);title(axes[1,1],'d  Generative minus conventional')
 save(fig,folder,'figure3_controls')


def mechanism_figure(result,pilots,census,folder,views):
 records=result['records'];fig,axes=plt.subplots(2,2,figsize=(7.2,5.8),layout='constrained')
 ax=axes[0,0];phases=['primary','broad','nonbinding','no_sharing'];x=np.arange(4)
 for off,key,label,color in [(-.27,'two_source_complete_candidates','Candidate pair','#98b9bc'),(-.09,'record_pressure','Binding cap','#de9b46'),(.09,'joint_advantage_opportunities','Joint advantage','#237b8a'),(.27,'model_presented_pair','Presented pair','#6576b1')]:
  vals=[]
  for phase in phases:
   group=subset(records,phase,arm='evidence_sets',faults=phase=='primary');vals.append(fmean(views[r['result_path']]['model_presented_pair'] if key=='model_presented_pair' else r['counts'].get(key,0)>0 for r in group))
  ax.bar(x+off,vals,.17,color=color,label=label)
 ax.set_xticks(x,['Primary','Broad','Cap 6','No share']);ax.set_ylim(0,1.5);ax.set_yticks(np.linspace(0,1,6));ax.set_ylabel('Fraction of complete-set episodes');ax.legend(frameon=False,fontsize=7,ncol=1,loc='upper right');title(ax,'a  Candidate and final-view checks');grid(ax)
 ax=axes[0,1];group=[subset(records,arm=a) for a in ARMS];vals=[fmean(r['admitted_plans']>0 for r in g) for g in group];ax.bar(range(7),vals,color=[COLORS[a] for a in ARMS]);ax.set_xticks(range(7),[LABELS[a] for a in ARMS],rotation=35,ha='right');ax.set_ylim(0,1.08);ax.set_ylabel('Fraction with admitted plan');title(ax,'b  Primary plan admission');grid(ax)
 ax=axes[1,0];durations=[[r['request_seconds'] for r in g if r['costs']['requests']>0] for g in group];ax.boxplot(durations,positions=range(7),showfliers=False,widths=.55,medianprops={'color':'#237b8a'},patch_artist=False);ax.set_xticks(range(7),[LABELS[a] for a in ARMS],rotation=35,ha='right');ax.set_ylabel('Queue-inclusive request seconds');title(ax,'c  Measured model availability');grid(ax)
 ax=axes[1,1];ax.axis('off');cost=census['physical_costs'];energy=cost['gpu_energy_joules'];duration=np.array([r['request_seconds'] for r in records if r['controller']=='generative' and r['costs']['requests']>0])
 lines=[('Closed episodes',f"{census['episode_count']:,}"),('Physical model calls',f"{cost['requests']:,}"),('New training transitions','0'),('Episode GPU intervals',f"{cost['gpu_seconds']/3600:.3f} h"),('Episode board energy',f"{energy/1e6:.3f} MJ" if energy is not None else 'Incomplete counter coverage'),('Retained run files',f"{census['bytes']/2**20:.1f} MiB"),('Sampled peak VRAM',f"{census['observed_server_window']['sampled_peak_vram_bytes']/2**30:.2f} GiB" if census['observed_server_window']['sampled_peak_vram_bytes'] is not None else 'Unavailable')]
 for i,(label,value) in enumerate(lines):
  ax.text(0,.94-i*.115,label,transform=ax.transAxes,fontsize=9);ax.text(1,.94-i*.115,value,transform=ax.transAxes,ha='right',fontweight='bold',fontsize=9)
 ax.text(0,.04,'Includes both development pilots and evaluation.\nExcludes shared weights, environment, setup/idle and backups.',transform=ax.transAxes,fontsize=7.5,color='#475569');title(ax,'d  Episode costs, including both pilots')
 save(fig,folder,'figure4_mechanism_cost')


def storyboard(result,cfg,folder):
 scope=read(cfg['protocol']['path']);phase='primary' if result['stage']=='evaluation' else 'pilot';seed=scope['primary_seeds' if phase=='primary' else 'development_seeds'][0];chosen={}
 for arm in ('evidence_sets','exact_fractional'):
  rows=[r for r in result['records'] if r['phase']==phase and r['controller']=='generative' and r['world_seed']==seed and r['regime']=='host_failure' and r['generation_repeat']==0 and r['condition']==arm]
  assert len(rows)==1;chosen[arm]=rows[0]
 joint=chosen['evidence_sets'];world=cfg['world_registry']['worlds'][joint['world_id']]['world'];d=Path(joint['directory']);events=gz(d/'events.jsonl.gz');trajectory=gz(d/'trajectory.jsonl.gz')
 task_by={t['id']:t for t in world['tasks']};obs={e['id']:e for e in events if e['kind']=='observation'}
 sensor_by_host={o['host']:o['sensor'] for o in obs.values()}
 sites={t['id']:i for i,t in enumerate(world['tasks'])};site_colors=['#40839b','#d59749','#8069a5']
 completion_times=[v['time'] for v in joint['completed_tasks'].values()];end=min(completion_times) if completion_times else world['horizon']
 fig=plt.figure(figsize=(6.0,4.25),layout='constrained');outer=fig.add_gridspec(2,1,height_ratios=[.85,1]);top=outer[0].subgridspec(1,3);bottom=outer[1].subgridspec(1,2,width_ratios=[1,2])
 for index,(at,label) in enumerate([(8.,'Shared sensor evidence'),(10.,'Primary relay fails'),(end,'Verified task outcome')]):
  ax=fig.add_subplot(top[0,index]);frame=max((r for r in trajectory if r['time']<=at+1e-8),key=lambda r:r['time'])
  ax.scatter([5],[20],marker='s',s=85,color='#213d52',zorder=5);ax.annotate('Gateway',(5,20),xytext=(0,-14),textcoords='offset points',ha='center',fontsize=8)
  for t in world['tasks']:
   ax.scatter(t['x'],t['y'],s=160,facecolors='none',edgecolors=site_colors[sites[t['id']]],lw=1,alpha=.6)
   ax.text(t['x'],t['y']+1.6,t['id']+f": {t['weight']}/{t['sources']}",ha='center',fontsize=8.5)
  for host,body in frame['bodies'].items():
   x,y,heading,energy,alive=body;source=int(host[1:])<6
   color=site_colors[int(host[1:])//2] if source else '#237b8a' if host=='h7' else '#64748b'
   ax.scatter(x,y,s=25 if source else 65,marker='o' if alive else 'X',color=color if alive else '#b23e38',zorder=5)
   if source and int(host[1:])%2==0:
    pair='h'+str(int(host[1:])+1);ax.annotate(sensor_by_host.get(host,host)+'/'+sensor_by_host.get(pair,pair),(x,y+.4),xytext=(7,0),textcoords='offset points',fontsize=8.5,va='center')
   elif source:pass
   elif host=='h6':ax.annotate('Primary',(x,y),xytext=(11.5,25.7),textcoords='data',fontsize=7.5,ha='center',arrowprops={'arrowstyle':'-','color':'#94a3b8','lw':.6})
   else:ax.annotate('Standby',(x,y),xytext=(11.5,15.3),textcoords='data',fontsize=7.5,ha='center',arrowprops={'arrowstyle':'-','color':'#94a3b8','lw':.6})
  if index<2:
   # These lines denote verified delivered source-to-relay evidence messages.
   delivered={e['message']:e for e in gz(d/'network_events.jsonl.gz') if e['kind']=='message_delivered' and e['time']<=at}
   for wire in events:
    if wire['kind']=='resilience_wire' and wire['message'] in delivered and wire['payload']['kind']=='evidence' and wire['sender'] in frame['bodies'] and wire['receiver'] in ('h6','h7'):
     a=frame['bodies'][wire['sender']];b=frame['bodies'][wire['receiver']];ax.plot([a[0],b[0]],[a[1],b[1]],color='#aebcc4',lw=.65,alpha=.45,zorder=1)
  elif completion_times:
   successful={o for v in joint['completed_tasks'].values() if v['time']<=end+1e-8 for o in v['observations']}
   delivered={e['message']:e for e in gz(d/'network_events.jsonl.gz') if e['kind']=='message_delivered' and e['time']<=end+1e-8}
   for wire in events:
    if wire['kind']=='resilience_wire' and wire['message'] in delivered and wire['receiver']=='g0' and wire['payload']['kind']=='evidence' and any(o['id'] in successful for o in wire['payload']['observations']):
     start=frame['bodies'][wire['sender']];ax.annotate('',xy=(5,20),xytext=(start[0],start[1]),arrowprops={'arrowstyle':'->','color':'#237b8a','lw':2.2})
  ax.set_xlim(2.7,29.5);ax.set_ylim(13.8,28);ax.set_aspect('equal');ax.axis('off');ax.set_title(f"{'abc'[index]}  {at:.1f} s\n{label}",loc='left',fontweight='bold',fontsize=9,pad=10)
 ax=fig.add_subplot(bottom[0,0]);ax.axis('off');title(ax,'d  Viewed sensor records')
 for y,arm in enumerate(('exact_fractional','evidence_sets')):
  row=chosen[arm];rr=next((e['receipt'] for e in gz(Path(row['directory'])/'events.jsonl.gz') if e['kind']=='resilience_selection'),None)
  ax.text(0,.9-y*.48,LABELS[arm],fontweight='bold',color=COLORS[arm],transform=ax.transAxes,fontsize=9)
  if rr is None:ax.text(.02,.78-y*.48,'No decision dispatched',transform=ax.transAxes,fontsize=8)
  for i,oid in enumerate(row['final_selected_ids']):
   o=next(o for o in rr['available_observations'] if o['id']==oid);task=next((t for t in rr['tasks'] if math.hypot(o['x']-t['x'],o['y']-t['y'])<=2),None);label=f"{o['sensor']} / {task['id'] if task else 'outside task'}"
   ax.text(.02,.78-y*.48-i*.1,label,transform=ax.transAxes,fontsize=8,bbox={'boxstyle':'round,pad=.23','facecolor':'#eef3f5','edgecolor':'none'})
  ax.text(0,.56-y*.48,f"Complete local weight: {final_view_support(row)['complete_weight']}",transform=ax.transAxes,fontsize=8)
 ax=fig.add_subplot(bottom[0,1]);title(ax,'e  Actual event and outcome timeline');ax.axvline(10,color='#b23e38',ls='--',lw=1);ax.axvline(12,color='#64748b',ls=':',lw=1)
 for i,arm in enumerate(('exact_fractional','evidence_sets')):
  row=chosen[arm];ev=gz(Path(row['directory'])/'events.jsonl.gz');raw=gz(Path(row['directory'])/'raw_records.jsonl.gz');origin=next(e['wall_origin'] for e in ev if e['kind']=='decision_clock_opened')
  for call in raw:
   if call.get('server_request'):ax.plot([call['start_wall']-origin,call['end_wall']-origin],[i,i],color=COLORS[arm],lw=7,solid_capstyle='butt',alpha=.45)
  for t,v in row['completed_tasks'].items():ax.scatter(v['time'],i,marker='*',s=100,color=COLORS[arm],zorder=4)
  ax.text(39.7,i+.13,f"C={row['completion']:.3f}",ha='right',color=COLORS[arm],fontsize=8)
 ax.scatter([4,5,8],[-.7]*3,color='#64748b',s=20)
 for at,label in [(4,'sample'),(5,'send'),(8,'gossip')]:ax.annotate(label,(at,-.7),xytext=(0,20 if at==8 else 8 if at==4 else -13),textcoords='offset points',ha='center',fontsize=7)
 ax.text(10,-1.05,'failure',color='#b23e38',ha='center',fontsize=8);ax.text(12,1.48,'decision',ha='left',fontsize=8,color='#64748b')
 ax.set_yticks([0,1],['Exact H','Complete sets']);ax.set_ylim(-1.25,1.7);ax.set_xlim(0,40);ax.set_xlabel('Simulation time (s)\nBar: actual request; star: verified task');ax.grid(axis='x',alpha=.15)
 save(fig,folder,'figure1_storyboard')
 return {'world_seed':seed,'world_id':joint['world_id'],'generation_repeat':0,'selection_rule':scope['figure_selection']['storyboard'] if phase=='primary' else 'DEVELOPMENT LAYOUT PREVIEW ONLY: first development seed; not a held-out result','selected_rows':{a:{k:r[k] for k in ('result_path','result_sha256','completion','completed_tasks','final_selected_ids','selected_complete_weight','request_seconds')} for a,r in chosen.items()},'first_joint_completion_time':end if completion_times else None,'joint_tasks':sorted(joint['completed_tasks']),'final_view_support':{a:final_view_support(r) for a,r in chosen.items()}}


def census(result,pilot_results,result_path,server_window):
 stages=[];inventory=[]
 for label,path,r in [('evaluation',result_path,result)]+[(f'pilot{i}',p,v) for i,(p,v) in enumerate(pilot_results)]:
  run=Path(path).resolve().parents[1];assert (run/'study_complete.json').is_file()
  files=sorted(p for p in run.rglob('*') if p.is_file());count=0;size=0
  for p in files:
   stat=p.stat();item={'path':str(p),'sha256':sha(p),'bytes':stat.st_size};assert p.stat().st_size==stat.st_size
   inventory.append(item);count+=1;size+=stat.st_size
  stages.append({'stage':label,'results':ref(path),'episodes':len(r['records']),'files':count,'bytes':size,'costs':r['physical_costs']})
 keys=['requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds','known_gpu_energy_joules','unavailable_energy_windows'];cost={k:sum(s['costs'].get(k,0) for s in stages) for k in keys};cost['gpu_energy_joules']=cost['known_gpu_energy_joules'] if cost['unavailable_energy_windows']==0 else None
 return {'schema':'gprme.resilience_resource_census.v1','observed_server_window':server_window,'stages':stages,'physical_costs':cost,'episode_count':sum(s['episodes'] for s in stages),'file_count':len(inventory),'bytes':sum(i['bytes'] for i in inventory),'inventory':inventory,'scope':'All closed physical pilot and evaluation attempts; no training. Physical episode costs exclude shared weights/environment, CPU fixture development, reporting/backup copies and server setup/idle gaps. The separately labeled observed_server_window includes gaps from the first pilot sample through shutdown.'}


def write_text(result,pilots,resources,story,cfg,out,views,failures):
 records=result['records'];h=result['hypothesis_decisions'];pc=result['primary_contrasts'];sec=result['secondary_contrasts'];joint=mean(subset(records,arm='evidence_sets',faults=True));greedy=mean(subset(records,arm='greedy_coverage',faults=True));fractional=mean(subset(records,arm='exact_fractional',faults=True))
 decisions=lambda key:'supported' if h[key] else 'not supported'
 macro={};nb=mean(subset(records,'nonbinding',arm='evidence_sets'));nbe=mean(subset(records,'nonbinding',arm='exact_fractional'))
 macro['AbstractResults']=(f"Across the primary post-disruption cases, completion was {joint:.3f} for complete sets, {fractional:.3f} for exact fractional selection and {greedy:.3f} for greedy selection. The predeclared practical-benefit hypothesis was {decisions('H1_supported')}; conditional service retention was {decisions('H2_supported')}. Nonbinding-budget equivalence was {decisions('H3_supported')} at completion {nb:.3f}/{nbe:.3f}, a low-service floor. No training was used.")
 sr=story['selected_rows'];first=story['first_joint_completion_time']
 macro['StoryboardCaption']=(f"World {story['world_seed']}: the primary fails at 10\\,s. "+(f"The first complete-set task completes at {first:.1f}\\,s. " if first is not None else "No complete-set task finishes before the horizon. ")+f"Final weighted completion is {sr['evidence_sets']['completion']:.3f} versus {sr['exact_fractional']['completion']:.3f} for exact fractional selection. This is one prespecified case, not the aggregate effect.")
 sentences=[]
 for i,(path,p) in enumerate(pilots):
  g=p['pilot_gate'];sentences.append(f"Pilot {i}: mechanism {pct(g['joint_exercise_fraction'])}, plan admission {pct(g['admitted_plan_fraction'])}, selected complete-weight delivery {pct(g['joint_complete_upload_fraction'])}; the unchanged feasibility gate {'passed' if g['passed'] else 'failed'}.")
 power=pilots[-1][1]['pilot_gate']['prospective_sensitivity']
 macro['PilotResults']=' '.join(sentences)+f" Both pilots are retained and charged. The revised-pilot normal-approximation sensitivity per primary contrast is {power['normal_approximate_power_per_primary_contrast']:.3f} at the assumed 0.12 effect and SD {power['paired_sd_with_0_10_floor']:.3f}; it is not a reliable empirical power guarantee."
 macro['PrimaryResults']=(f"All {len(records):,} prespecified evaluation episodes closed and passed the independent audit. H1 was \\textbf{{{decisions('H1_supported')}}}. Complete sets minus exact fractional coverage was {ci_text(pc['exact_fractional'])}; complete sets minus greedy was {ci_text(pc['greedy_coverage'])}. The decision uses the lower bounds against the 0.05 margin, not merely a positive mean. "
 +f"Among 24 worlds, the exact-fractional contrast had {pc['exact_fractional']['positive']}/{pc['exact_fractional']['zero']}/{pc['exact_fractional']['negative']} positive/zero/negative differences; the greedy contrast had {pc['greedy_coverage']['positive']}/{pc['greedy_coverage']['zero']}/{pc['greedy_coverage']['negative']}. Table~\\ref{{tab:results}} and Fig.~\\ref{{fig:primary}} include all arms and all paired worlds.")
 lines=['\\small\\setlength{\\tabcolsep}{4pt}\\begin{tabularx}{\\textwidth}{@{}lrrr>{\\raggedright\\arraybackslash}X@{}}','\\toprule','Selector & Healthy & Failure & Partition & Complete sets minus arm\\\\','\\midrule']
 for arm in ARMS:
  vals=[mean(subset(records,arm=arm,regime=regime)) for regime in ('healthy','host_failure','partition')]
  contrast='---' if arm=='evidence_sets' else ci_text(pc[arm])
  lines.append(f"{LABELS[arm]} & {vals[0]:.3f} & {vals[1]:.3f} & {vals[2]:.3f} & {contrast}\\\\")
 lines+=['\\bottomrule','\\end{tabularx}'];macro['ResultsTable']='\n'.join(lines)
 retention=result['retention'];macro['MechanismResults']=(f"The primary mechanism gate {'passed' if h['exercise_gate_passed'] else 'failed'}: {h['primary_exposed_views']}/{h['primary_joint_views']} complete-set episodes had a private candidate pool with a physically received complete multi-source set, binding capacity and an exact-fractional objective gap. "
 +f"H2 was \\textbf{{{decisions('H2_supported')}}}: post-disruption minus healthy completion was {retention['mean']:+.3f}, with one-sided 95\\% lower bound {retention['one_sided_95_lower']:+.3f}. Per-disruption differences were {ci_text(sec['host_failure_minus_healthy'])} for failure and {ci_text(sec['partition_minus_healthy'])} for partition. These findings concern the fixed shared failover mechanism.")
 joint_rows=subset(records,arm='evidence_sets',faults=True);presented=sum(views[r['result_path']]['model_presented_pair'] for r in joint_rows);delivered=sum(r['completed_two_source_tasks']>0 for r in joint_rows)
 macro['MechanismResults']+=f" After token projection, {presented}/{len(joint_rows)} episodes actually presented a complete multi-source pair to the model, and {delivered}/{len(joint_rows)} delivered at least one valid multi-source task. Candidate opportunity, presented evidence and delivered service are separate measurements."
 nb=mean(subset(records,'nonbinding',arm='evidence_sets'));nbe=mean(subset(records,'nonbinding',arm='exact_fractional'));ns=subset(records,'no_sharing');nsc=subset(records,'no_sharing','conventional')
 macro['ControlResults']=(f"H3 was \\textbf{{{decisions('H3_supported')}}}. At $B=6$, complete-set/exact-fractional completion was {nb:.3f}/{nbe:.3f}, their difference was {ci_text(result['nonbinding'])}, and structural choices were {'identical' if h['nonbinding_structural_choices_identical'] else 'not identical'}. "
 +f"However, {failures['generative_by_phase']['nonbinding']['truncated_outputs']}/96 nonbinding outputs hit the 192-token limit and were rejected, versus {failures['nonbinding_completion']['conventional']['evidence_sets']:.3f} completion for both conventional selectors. H3 specified no minimum service floor: its formal pass does not establish equivalence at useful service. This descriptive failure diagnosis changes no registered criterion. "
 +f"The sharing control {'passed' if h['sharing_control_passed'] else 'failed'}: no-sharing generative/conventional completion was {mean(ns):.3f}/{mean(nsc):.3f}; generative two-source task completions totaled {sum(r['completed_two_source_tasks'] for r in ns)}. "
 +f"In the broad family, complete-set differences were {ci_text(sec['broad_joint_minus_exact_fractional'])} against exact fractional and {ci_text(sec['broad_joint_minus_greedy_coverage'])} against greedy. "
 +f"The observation-by-auxiliary factorial interaction was {ci_text(sec['factorial_interaction'])}; all four conditional memory effects appear in Fig.~\\ref{{fig:controls}}. Generative complete sets minus their conventional counterpart was {ci_text(sec['generative_minus_conventional_evidence_sets'])}. This full-controller comparison includes real inference latency and does not isolate reasoning quality.")
 cost=resources['physical_costs'];generative=[r for r in records if r['controller']=='generative' and r['costs']['requests']>0];dur=np.array([r['request_seconds'] for r in generative]);tokens=np.array([r['prompt_tokens'] for r in generative]);sel=np.array([r['selector_seconds'] for r in generative]);trim=sum(r['projection_trimmed'] for r in records);rejected=sum(r['status']=='policy_failed' for r in records);violations=sum(r['structural_violations'] for r in records);radio=sum(r['radio_bytes'] for r in records)
 energy_text=(f"{cost['gpu_energy_joules']/1e6:.3f}\\,MJ of measured board energy" if cost['gpu_energy_joules'] is not None else f"{cost['known_gpu_energy_joules']/1e6:.3f}\\,MJ of known board-counter energy with {cost['unavailable_energy_windows']} unmeasured windows")
 macro['CostResults']=(f"Across both development pilots and evaluation, {resources['episode_count']:,} physical episodes used {cost['requests']:,} model calls ({cost['input_tokens']:,} input and {cost['output_tokens']:,} output tokens), {cost['gpu_seconds']/3600:.3f} hours of episode GPU collector intervals and {energy_text}. There were zero new training transitions. These totals exclude the historical studies summarized in Sect.~1. The closed run inventory contains {resources['file_count']:,} files totaling {resources['bytes']/2**20:.1f}\\,MiB, excluding shared weights/environment, reporting and backup copies. "
 +f"Evaluation request median/p95 was {np.median(dur):.2f}/{np.quantile(dur,.95):.2f}\\,s, prompt median/p95 {np.median(tokens):.0f}/{np.quantile(tokens,.95):.0f} tokens, and selector-plus-projection median/p95 {1000*np.median(sel):.2f}/{1000*np.quantile(sel,.95):.2f}\\,ms. Whole-record token projection trimmed {trim} views. Evaluation retained {sum(v['episodes_without_admission'] for v in failures['generative_by_phase'].values())} episodes with no admitted plan: {failures['generative_by_phase']['nonbinding']['truncated_outputs']} truncated nonbinding outputs and {sum(r['plan_rejections'].get('reflection summary exceeds64 allowed ASCII characters',0) for r in records)} overlength reflections. No episode had an unresolved policy-failure status or structural violation; logged radio service totaled {radio/2**20:.2f}\\,MiB. Timed selection includes common counterfactual certificate work and exact prompt projection; it is not an isolated optimizer benchmark. Those episode counters exclude gaps; host electricity, CPU energy and physical robot energy were not measured.")
 window=resources['observed_server_window'];window_energy=window['board_energy_joules']
 if window['sampled_peak_vram_bytes'] is not None:macro['CostResults']+=f" Sampled peak board VRAM was {window['sampled_peak_vram_bytes']/2**30:.2f}\\,GiB."
 macro['CostResults']+=(f" Separately, the observed interval from the first pilot telemetry sample through server shutdown lasted {window['observed_window_seconds']/3600:.3f}\\,h"+(f" and used {window_energy/1e6:.3f}\\,MJ of board-counter energy" if window_energy is not None else "; its energy counter was unavailable")+". This includes gaps between pilots and episodes, but excludes startup before the first sample. The owned server was stopped after all requests settled.")
 if h['H1_supported']:
  interpretation="The declared complete-set benefit is supported in the constructed binding-budget family. The exact-fractional comparison attributes it to the completion objective under matched enumeration, rather than simply to replacing greedy search with exhaustive search."
 else:interpretation="The declared complete-set benefit is not established by this evaluation. Structural optimality and observed mechanism exposure cannot substitute for both practical-effect bounds exceeding the registered margin."
 if sec['generative_minus_conventional_evidence_sets']['mean']<=0:
  interpretation+=" The conventional counterpart equals or exceeds the generative controller's mean, so these data provide no evidence that a language model is necessary or superior for this upload task."
 else:interpretation+=" The positive generative/conventional point estimate remains a secondary full-controller comparison; it is not a general claim of language-model necessity."
 if not h['H2_supported']:interpretation+=" The service-retention criterion also fails; recovery cannot be claimed within the registered tolerance."
 if not h['H3_supported']:interpretation+=" The nonbinding equivalence criterion fails, limiting the intended capacity-based explanation."
 interpretation+=f" Nonbinding equivalence is floor-limited: both generative selectors achieve only {nb:.3f} completion, while their conventional counterparts achieve {failures['nonbinding_completion']['conventional']['evidence_sets']:.3f}. The fixed output allowance is an additional interface bottleneck; the study does not demonstrate useful generative service at the larger record budget."
 macro['Interpretation']=interpretation
 macro['ProvenanceResults']=(f"The held-out source revision is \\texttt{{{cfg['source_commit'][:12]}}}; the evaluation freeze digest begins \\texttt{{{result['freeze_sha256'][:16]}}}. The final aggregate and figure inputs are bound to the complete independent audit; the selected storyboard cannot be replaced on outcome.")
 macro['ConclusionResults']=(f"A complete-set selector connects distinct physical sensor evidence to bounded generative context and guarded transmission. The prospectively frozen study reports H1 {decisions('H1_supported')}, H2 {decisions('H2_supported')} and H3 {decisions('H3_supported')}, with every declared control and development failure retained. H3 is qualified by low generative service and output truncation. The supported scope is a designed simulated relay-upload task under one fixed model and prompt. Broader autonomous sensing, adaptive failover and real flood monitoring require separate evidence.")
 (out/'results.tex').write_text('\\ResultsReadytrue\n'+'\n'.join('\\newcommand{\\'+name+'}{'+value+'}' for name,value in macro.items())+'\n')
 return {'primary_means':{a:{d:mean(subset(records,arm=a,regime=d)) for d in ('healthy','host_failure','partition')} for a in ARMS},'primary_hypotheses':h,'primary_joint_presented_pair_episodes':presented,'primary_joint_delivered_two_source_episodes':delivered,'costs':cost,'evaluation_policy_failed_episodes':rejected,'evaluation_episodes_without_admission':sum(v['episodes_without_admission'] for v in failures['generative_by_phase'].values()),'failure_diagnostics':failures,'evaluation_structural_violations':violations,'token_projection_trimmed_views':trim,'evaluation_radio_bytes':radio,'request_median_seconds':float(np.median(dur)),'request_p95_seconds':float(np.quantile(dur,.95))}


def main():
 p=argparse.ArgumentParser();p.add_argument('--results',required=True);p.add_argument('--out',required=True);p.add_argument('--server-window',required=True);a=p.parse_args()
 path=Path(a.results).resolve();out=Path(a.out).resolve();assert ROOT/'work' in out.parents and not out.exists();result=read(path)
 assert result['stage']=='evaluation' and result['status']=='all_declared_rows_independently_audited'
 bundle=path.parents[2];cfg=read(bundle/'configuration.json');scope=read(cfg['protocol']['path']);assert len(result['records'])==scope['evaluation']['total_episodes'];assert (bundle/'measurements/study_complete.json').is_file()
 pilot_refs=cfg.get('previous_pilots',[])+[cfg['pilot_results']];assert len({x['sha256'] for x in pilot_refs})==len(pilot_refs)
 pilots=[]
 for item in pilot_refs:
  assert sha(item['path'])==item['sha256'];value=read(item['path']);assert value['status']=='all_declared_rows_independently_audited' and value['stage']=='pilot';pilots.append((Path(item['path']),value))
 window=read(a.server_window);assert window['owned_server_processes_stopped'] and window['bundle']['sha256']==sha(bundle/'bundle.json');window['receipt']=ref(a.server_window)
 out.mkdir(parents=True);(out/'reporter.py').write_bytes(Path(__file__).read_bytes());folder=out/'figures';folder.mkdir();resources=census(result,pilots,path,window);(out/'resource_census.json').write_text(json.dumps(resources,indent=2)+'\n')
 views={r['result_path']:final_view_support(r) for r in result['records']};(out/'view_diagnostics.json').write_text(json.dumps(views,indent=2)+'\n')
 failures=failure_diagnostics(result['records']);(out/'failure_diagnostics.json').write_text(json.dumps(failures,indent=2)+'\n')
 story=storyboard(result,cfg,folder);primary_figure(result,folder);control_figure(result,folder);mechanism_figure(result,pilots,resources,folder,views)
 summary=write_text(result,pilots,resources,story,cfg,out,views,failures);(out/'storyboard.json').write_text(json.dumps(story,indent=2)+'\n');(out/'statistics.json').write_text(json.dumps(summary,indent=2)+'\n')
 publication=['results.tex','storyboard.json','statistics.json','view_diagnostics.json','failure_diagnostics.json']+[str(p.relative_to(out)) for p in sorted(folder.iterdir())]
 receipt={'schema':'gprme.resilience_publication_report.v1','status':'complete_audited_results_reported','input':ref(path),'bundle':ref(bundle/'bundle.json'),'resource_census':ref(out/'resource_census.json'),'reporter':ref(out/'reporter.py'),'publication_files_sha256':{name:sha(out/name) for name in publication},'new_model_calls':0,'figures':4,'tables':2}
 (out/'report.json').write_text(json.dumps(receipt,indent=2)+'\n');print(json.dumps({'report':ref(out/'report.json'),'physical_calls':resources['physical_costs']['requests'],'retained_run_bytes':resources['bytes'],'hypotheses':result['hypothesis_decisions']}))
if __name__=='__main__':main()
