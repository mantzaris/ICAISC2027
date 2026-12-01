#!/usr/bin/env python3
"""Publication typography for the same frozen compact figures and tables; analysis unchanged."""
import argparse,hashlib,json,math
from pathlib import Path
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

LABELS={'FULL':'GPR-ME','ORDINARY_QD':'Ordinary QD','SCALAR_EVOLUTION':'Scalar (fixed λ)','FIXED_LLM':'Fixed LLM','CLASSICAL':'Classical','MAPPO':'MAPPO 360k'}
COLORS=['#007f86','#b44f12','#7659a6','#d1a221','#3366a6','#707070']
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':13,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'savefig.dpi':180})

def panel(ax,title,ylabel=None):
    ax.set_title(title,loc='left',fontweight='bold',fontsize=14)
    if ylabel:ax.set_ylabel(ylabel)
    ax.grid(axis='y',alpha=.2);ax.set_axisbelow(True)

def save(fig,out,name,caption):
    fig.savefig(out/(name+'.pdf'),bbox_inches='tight');fig.savefig(out/(name+'.png'),bbox_inches='tight');plt.close(fig)
    return {'name':name,'caption':caption,'pdf_sha256':hashlib.sha256((out/(name+'.pdf')).read_bytes()).hexdigest(),'png_sha256':hashlib.sha256((out/(name+'.png')).read_bytes()).hexdigest()}

def render(result,out):
    assert result['status']=='all_scoped_rows_independently_audited_and_descriptively_analyzed' and result['confirmatory'] is False
    out=Path(out);out.mkdir(parents=True,exist_ok=True);records=result['records'];summary=result['summary'];table=summary['core_table'];methods=[r['method'] for r in table];figures=[]
    fig,axs=plt.subplots(2,2,figsize=(10.2,6.5),layout='constrained')
    ax=axs[0,0];ax.set_axis_off();ax.set_title('(a) Executed information and control',loc='left',fontweight='bold')
    boxes=[(.02,.66,.27,.22,'Private sensor\nobservations'),(.36,.66,.27,.22,'Qwen3-8B\nbounded plans'),(.70,.66,.27,.22,'Typed guards\nand credit ledger'),(.36,.17,.27,.23,'Async physics\nand communication')]
    for x,y,w,h,label in boxes:ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.015',fc='#e5f2f2',ec='#49777b'));ax.text(x+w/2,y+h/2,label,ha='center',va='center')
    for start,end in [((.29,.77),(.36,.77)),((.63,.77),(.70,.77)),((.83,.66),(.63,.29)),((.36,.29),(.15,.66))]:ax.annotate('',xy=end,xytext=start,arrowprops={'arrowstyle':'->','color':'#354349','lw':1.5})
    ax.text(.5,.02,'Fixed sensors; bounded software copies',ha='center',fontsize=13)
    ax=axs[0,1];panel(ax,'(b) Compact search trajectories','Mean TRAIN completion')
    for run in result['searches']:
        v=[x for x in run['history'] if 'quality' in x];color=COLORS[methods.index(run['method'])]
        ax.plot([x['proposal']+1 for x in v],[x['quality'] for x in v],marker='o',ms=3,color=color,ls='-' if run['policy_seed']==3100 else '--',label=LABELS[run['method']] if run['policy_seed']==3100 else None)
    ax.set(ylim=(0,1),xlabel='Proposal attempt (invalid attempts retained)',xticks=range(1,7));ax.legend(fontsize=13,loc='best')
    ax=axs[1,0];panel(ax,'(c) Retained archive / population','Distinct retained genomes')
    for i,method in enumerate(methods[:3]):
        vals=[r['occupied'] for r in result['searches'] if r['method']==method];ax.scatter([i-.08,i+.08],vals,c=COLORS[i],s=42)
    ax.axhline(4,color='.4',ls=':',label='Declared capacity');ax.set(xticks=range(3),xticklabels=[LABELS[m] for m in methods[:3]],ylim=(0,4.5),yticks=range(5));ax.legend(fontsize=13)
    ax=axs[1,1];panel(ax,'(d) Resource scope reduction','Declared quantity (log scale)')
    x=np.arange(2);ax.bar(x-.17,[960,10008000],.34,label='Original plan',color='#cbd2d4');ax.bar(x+.17,[36,720000],.34,label='Compact selected budget',color=COLORS[0]);ax.set(yscale='log',xticks=x,xticklabels=['Search attempts','MAPPO transitions']);ax.legend(fontsize=13)
    ax.text(.02,.03,'1,180,800 transitions actually spent.\nUnused training is retained and charged.\nMAPPO is a lightly trained baseline.',transform=ax.transAxes,fontsize=13)
    figures.append(save(fig,out,'figure1_design_search','System, six prospective search trajectories, retained capacity and declared scope reduction. Dashed search lines denote the second registered cohort. All invalid attempts count. The smaller MAPPO budget is not an adequacy claim; excess prior training remains charged.'))
    fig,axs=plt.subplots(1,3,figsize=(10.2,4.4),layout='constrained')
    ax=axs[0];panel(ax,'(a) Eight-world core comparison','Weighted task completion')
    for i,row in enumerate(table):
        points=list(row['world_means'].values());ax.bar(i,row['mean_completion'],color=COLORS[i],alpha=.35,width=.7);ax.scatter(i+np.linspace(-.22,.22,8),points,c=COLORS[i],s=20,zorder=3)
    ax.set(xticks=range(6),xticklabels=[LABELS[m] for m in methods],ylim=(0,1));ax.tick_params(axis='x',rotation=55)
    ax=axs[1];panel(ax,'(b) Paired world differences')
    contrasts=summary['paired_contrasts'];matrix=np.array([list(r['paired_world_differences'].values()) for r in contrasts]).T
    scale=max(.01,float(np.abs(matrix).max()));im=ax.imshow(matrix,cmap='RdBu',vmin=-scale,vmax=scale,aspect='auto');ax.grid(False);ax.set(xticks=range(5),xticklabels=[LABELS[m] for m in methods[1:]],yticks=range(8),yticklabels=['H1','P1','F1','M1','H2','P2','F2','M2']);ax.tick_params(axis='x',rotation=55);fig.colorbar(im,ax=ax,label='GPR-ME minus comparator',shrink=.8)
    ax=axs[2];panel(ax,'(c) Every policy-cohort mean','Mean across eight worlds')
    for i,row in enumerate(table):
        v=list(row['cohort_means'].values());ax.scatter([i+o for o in np.linspace(-.12,.12,len(v))] if len(v)>1 else [i],v,c=COLORS[i],s=45)
    ax.set(xticks=range(6),xticklabels=[LABELS[m] for m in methods],ylim=(0,1));ax.tick_params(axis='x',rotation=55)
    figures.append(save(fig,out,'figure2_comparison','All eight core worlds and all policy cohorts. World points first average the two searched or MAPPO policies; fixed LLM and classical each have one cohort. H/P/F/M denote healthy, partition, host failure and mixed. Differences and cohort spreads are descriptive, not confidence intervals.'))
    fig,axs=plt.subplots(2,2,figsize=(10.2,6.4),layout='constrained');arms=['base','replication_disabled','private_memory_disabled','role_changes_disabled'];short=['Base','No replication','No memory\nretrieval','Fixed roles'];mech=[r for r in records if r['phase']=='mechanism'];worlds=sorted({r['world_id'] for r in mech})
    values=np.array([[next(r['completion'] for r in mech if r['condition']==arm and r['world_id']==w) for arm in arms] for w in worlds])
    ax=axs[0,0];panel(ax,'(a) Every paired intervention world','Task completion')
    for i,v in enumerate(values):ax.plot(range(4),v,marker='o',ms=4,alpha=.8,label=['Healthy','Partition','Host failure','Mixed'][i])
    ax.set(xticks=range(4),xticklabels=short,ylim=(0,1));ax.tick_params(axis='x',rotation=18);ax.legend(fontsize=13)
    ax=axs[0,1];panel(ax,'(b) Change from the same-world base','Intervention minus base')
    for j in range(1,4):ax.scatter(j+np.linspace(-.12,.12,4),values[:,j]-values[:,0],s=32,color=COLORS[j])
    ax.axhline(0,color='.35',lw=.8);ax.set(xticks=range(1,4),xticklabels=short[1:]);ax.tick_params(axis='x',rotation=18)
    ax=axs[1,0];panel(ax,'(c) Intervention exercise coverage','Worlds with a recorded removal')
    counts=[]
    for arm,key in [('replication_disabled','spawn_disabled'),('private_memory_disabled','private_memory_views_removed'),('role_changes_disabled','role_change_disabled')]:counts.append(sum(r['mechanism_counts'].get(key,0)>0 for r in mech if r['condition']==arm))
    ax.bar(range(3),counts,color=COLORS[1:4]);ax.set(xticks=range(3),xticklabels=short[1:],ylim=(0,4.5),yticks=range(5));ax.tick_params(axis='x',rotation=18);ax.text(.02,.95,'Counts retrieval views,\nincluding empty ones.',transform=ax.transAxes,va='top',fontsize=13)
    ax=axs[1,1];panel(ax,'(d) Measured intervention inference cost','GPU allocation seconds')
    for i,arm in enumerate(arms):
        rr=[r for r in mech if r['condition']==arm];ax.scatter([r['costs']['requests'] for r in rr],[r['costs']['gpu_seconds'] for r in rr],label=short[i],color=COLORS[i],s=28)
    ax.set_xlabel('Actual model requests');ax.legend(fontsize=13)
    figures.append(save(fig,out,'figure3_mechanisms','Three enforced removals on the first registered GPR-ME cohort, four fixed worlds, no retraining. An unexercised removal cannot establish that a mechanism is unimportant. Private evidence remains auditable while retrieval is removed. No uncertainty or population-causal claim is implied.'))
    fig,axs=plt.subplots(2,2,figsize=(10.6,6.7),layout='constrained');scale=[r for r in records if r['phase']=='scaling']
    ax=axs[0,0];panel(ax,'(a) Per-body-resource scaling','Mean completion over four worlds')
    for method in ('FULL','FIXED_LLM','CLASSICAL'):
        yy=[np.mean([r['completion'] for r in scale if r['method']==method and r['bodies']==n]) for n in (16,24)];ax.plot([16,24],yy,'o-',label=LABELS[method],color=COLORS[methods.index(method)])
    ax.set(xticks=[16,24],ylim=(0,1),xlabel='Fixed physical bodies');ax.legend(fontsize=13)
    ax=axs[0,1];panel(ax,'(b) Selected-policy native sensitivity','GPR-ME minus Ordinary QD')
    native=[r for r in records if r['phase']=='native'];engines=['motor_bounded_vmas_v3','host_removal_gazebo_v4'];worlds=sorted({r['world_id'] for r in native})
    for i,w in enumerate(worlds):
        yy=[next(r['completion'] for r in native if r['world_id']==w and r['engine']==eng and r['method']=='FULL')-next(r['completion'] for r in native if r['world_id']==w and r['engine']==eng and r['method']=='ORDINARY_QD') for eng in engines];ax.plot([0,1],yy,'o-',alpha=.7,ms=4)
    ax.axhline(0,color='.35',lw=.8);ax.set(xticks=[0,1],xticklabels=['VMAS v3','Gazebo v4'])
    ax=axs[1,0];panel(ax,'(c) Preselected gauge-stream transfer','Task completion')
    transfer=[r for r in records if r['phase']=='transfer'];names=['red-river-2009','cumberland-2010','souris-2011','colorado-2013']
    for j,method in enumerate(('FULL','FIXED_LLM','CLASSICAL')):
        for i,name in enumerate(names):
            rr=next(r for r in transfer if r['method']==method and r['world_id']=='transfer-ext-'+name)
            if rr['completion'] is not None:ax.bar(i+(j-1)*.23,rr['completion'],.22,color=COLORS[methods.index(method)],label=LABELS[method] if i==0 else None)
    ax.axvspan(.62,1.38,facecolor='.9',hatch='///',edgecolor='.7');ax.text(1,.5,'Data\nunavailable',ha='center',va='center',fontsize=13);ax.set(xticks=range(4),xticklabels=['Red River','Cumberland','Souris','Colorado'],ylim=(0,1));ax.tick_params(axis='x',rotation=18);ax.legend(fontsize=13)
    ax=axs[1,1];panel(ax,'(d) Local GPU allocation by stage','Allocation hours')
    phase_order=['search','validation','test','mechanism','scaling','native','transfer'];costs=[sum(s['costs']['gpu_seconds'] for s in result['searches'])]+[sum(r['costs']['gpu_seconds'] for r in records if r['phase']==phase) for phase in phase_order[1:]]
    ax.bar(range(7),np.array(costs)/3600,color='#497f86');ax.set(xticks=range(7),xticklabels=phase_order);ax.tick_params(axis='x',rotation=40)
    figures.append(save(fig,out,'figure4_scope_transfer_cost','Scaling retains per-body resources. Native results compare two independently executed physics engines on four fixed worlds; no reference-engine equivalence is claimed. Gauge replay uses synthetic geometry, causal previous-only values and three available events from four preselected events. GPU allocation excludes historical development and loaded-server idle outside measured intervals.'))
    design=[['Search','2 cohorts × 3 methods × 6 attempts','36 attempts; 4-cell archive'],['Selection','4 worlds × up to2finalists per search','Up to48 ordinary episodes'],['Core','8 worlds ×10policy cohorts','80 episodes'],['Mechanism','4 worlds ×4conditions','16 episodes'],['Scaling','4 worlds ×2sizes ×3methods','24 episodes'],['Native','4 worlds ×2engines ×2methods','16 episodes'],['Transfer','4 events ×3methods','9 episodes;3 unavailable rows']]
    table2=[{'method':LABELS[r['method']],'cohorts':r['cohorts'],'episodes':r['episodes'],'mean_completion':r['mean_completion'],'full_minus_method':0. if r['method']=='FULL' else next(c['mean_difference'] for c in summary['paired_contrasts'] if c['comparison']=='FULL minus '+r['method']),'mean_requests':r['mean_requests'],'mean_gpu_seconds':r['mean_gpu_seconds'],'violations':r['observed_structural_violations']} for r in table]
    tables={'design':design,'core_results':table2,'scope':'Descriptive realized-policy results; no confidence intervals or adequacy claim for MAPPO.'}
    (out/'tables.json').write_text(json.dumps(tables,indent=2)+'\n');(out/'figure_manifest.json').write_text(json.dumps({'figures':figures,'tables':tables,'renderer_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'source_result_sha256':hashlib.sha256(json.dumps(result,sort_keys=True,separators=(',',':')).encode()).hexdigest()},indent=2)+'\n')
    return figures

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--results',required=True);p.add_argument('--out',required=True);a=p.parse_args();result=json.loads(Path(a.results).read_text());figs=render(result,a.out);print(json.dumps({'status':'four_figures_two_tables_written','figures':[f['name'] for f in figs]}))
