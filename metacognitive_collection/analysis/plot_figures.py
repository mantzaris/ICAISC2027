"""Render scientific figures from frozen CUDA-derived tables; no invented results."""
import hashlib
import json
import subprocess
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
import pandas as pd
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
DATA=ROOT/'figures/data'
OUT=ROOT/'figures'
COLORS={'feedback':'#882255','proposed':'#D55E00','attributed':'#0072B2','aggregate':'#009E73','bed_cost':'#CC79A7','bed_recent':'#4D4D4D',
        'raw':'#56B4E9','prose':'#E69F00','shuffled':'#7A5195','fixed':'#999933','bed':'#AA4499','bed_soft':'#44AA99','gate_only':'#332288'}
LABELS={'feedback':'Feedback BED','proposed':'Reserve controller','attributed':'Attributed joint','aggregate':'Aggregate joint','bed_cost':'BED cost',
        'bed_recent':'BED recent','raw':'Raw joint','prose':'Prose joint','shuffled':'Shuffled joint','fixed':'Fixed probing',
        'bed':'BED EIG','bed_soft':'BED soft','gate_only':'Gate only','no_reopen':'No reopening','no_reserve':'No reserve',
        'fixed_alarm':'Constant alarm','no_diagnostic':'No diagnostic gain','no_age':'No age decay','no_centering':'No noise centering','fb_no_source':'No source attenuation','fb_no_common':'No common centering','fb_shuffled':'Shuffled residuals'}
REGIMES={'stable':'Stable (pseudo-event)','world_change':'Genuine state change','drift':'Gradual source drift','false_reports':'Abrupt false reports'}
STYLES={'feedback':'-','proposed':'--','attributed':'-','aggregate':'-.','bed_cost':':','bed_recent':'--'}
METHODS=['feedback','proposed','attributed','aggregate','bed_cost','bed_recent']
STRESS={'nominal':'Reference','budget_half':'Budget ×0.50','budget_three_quarters':'Budget ×0.75','missing':'20% missing',
        'dependence':'Dependent check','unseen':'Two-source fault','unseen_explore':'Fault + exploration','combined':'Missing + low budget',
        'repeated':'Five cycles (cycle 1)','no_floor':'No support floor','cadence_one':'Belief every epoch'}
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.titlesize':13,'axes.labelsize':12,
    'legend.fontsize':11.5,'xtick.labelsize':11.5,'ytick.labelsize':11.5,'pdf.fonttype':42,'ps.fonttype':42,
    'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':300})

def read(name): return pd.read_csv(DATA/(name+'.csv'))

def figure_runs(name):
    catalog=json.loads((ROOT/'configs/result_catalog.json').read_text())
    if name in ('fig01_method','fig02_performance','supp01_calibration','supp02_worst_case'): conditions={'primary'}
    elif name=='fig03_tradeoffs': conditions={'primary','nominal','budget_half','budget_three_quarters'}
    elif name=='fig04_mechanism': conditions={'primary','ablation'}
    else: conditions={r['condition'] for r in catalog}-{'primary','ablation'}
    return [r['run_id'] for r in catalog if r['condition'] in conditions]

def save(fig,name,inputs):
    for extension in ('pdf','svg','png'): fig.savefig(OUT/f'{name}.{extension}',bbox_inches='tight',facecolor='white')
    plt.close(fig)
    manifest={'figure':name,'inputs':{p:hashlib.sha256((DATA/p).read_bytes()).hexdigest() for p in inputs},
              'plot_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'source_run_ids':figure_runs(name),
              'implementation_commit':json.loads((ROOT/'preregistration.json').read_text())['implementation_commit'],
              'uncertainty':'World bootstrap; 95% pointwise/descriptive unless explicitly marked otherwise; confirmatory table uses 99%.'}
    (OUT/f'{name}.manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')

def band(ax,frame,x,method,label=True):
    frame=frame.sort_values(x)
    xx=frame[x].to_numpy(dtype=float);yy=frame['mean'].to_numpy(dtype=float)
    ax.plot(xx,yy,color=COLORS[method],label=LABELS[method] if label else None,lw=1.8,ls=STYLES.get(method,'-'))
    ax.fill_between(xx,frame.low.to_numpy(dtype=float),frame.high.to_numpy(dtype=float),color=COLORS[method],alpha=.12,lw=0)

def box(ax,x,y,w,h,text,color='#E8EFF5',fontsize=12):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=0.015',facecolor=color,edgecolor='#556677',lw=.8))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=fontsize)

def method_figure():
    trace=json.loads((DATA/'representative_trace.json').read_text());row=trace['arms']['feedback']['agent'][trace['decisive_epoch']]
    fig,axes=plt.subplots(2,2,figsize=(7.25,4.9))
    fig.subplots_adjust(left=.04,right=.98,bottom=.05,top=.92,wspace=.36,hspace=.43)
    ax=axes[0,0];ax.set(xlim=(0,1),ylim=(0,1));ax.axis('off');ax.set_title('A  Evidence → next request',loc='left')
    box(ax,.02,.70,.40,.20,'Reports A–D\nsource/time',fontsize=11)
    box(ax,.57,.70,.40,.20,'Frozen LLM\nbelief update',fontsize=11)
    box(ax,.02,.35,.40,.20,'Error ledger\nscore arrivals',fontsize=11)
    box(ax,.57,.35,.40,.20,'Controller\nCUDA scoring',fontsize=11)
    for xy,xytext in [((.56,.8),(.43,.8)),((.77,.57),(.77,.68)),((.56,.45),(.43,.45)),((.22,.57),(.22,.68))]:
        ax.annotate('',xy=xy,xytext=xytext,arrowprops={'arrowstyle':'->','color':'#334455'})
    ax.text(.5,.17,'Truth / events: evaluator only',ha='center',color='#A33C2C',fontsize=11)
    ax.text(.5,.04,'Frozen weights throughout',ha='center',fontsize=11)
    ax=axes[0,1];ax.set_title('B  Report timing',loc='left')
    # Keep the selected world/epoch fixed; show source diversity in its received records.
    available=row['view']['observations'];chosen={}
    for o in reversed(available):
        if o['source'] not in chosen: chosen[o['source']]=o
    selected={o['id']:o for o in chosen.values()}
    for o in reversed(available):
        if len(selected)>=6: break
        selected[o['id']]=o
    observations=sorted(selected.values(),key=lambda o:(o['arrived_epoch'],o['id']))
    for i,o in enumerate(observations):
        acq=o['acquired_tick']/10;req=o['requested_epoch'];arr=o['arrived_epoch']
        ax.plot([acq,req,arr],[i,i,i],color='#999999',lw=1)
        ax.scatter(acq,i,marker='s',s=18,color='#009E73');ax.scatter(req,i,marker='|',s=65,color='#0072B2');ax.scatter(arr,i,marker='o',s=18,color='#D55E00')
    ax.set_yticks(range(len(observations)),[o['id'] for o in observations]);ax.set_xlabel('Decision epoch')
    ax.text(.02,.98,'■ acquired   | requested\n● received',transform=ax.transAxes,va='top',fontsize=10.5)
    ax.margins(y=.35);ax.grid(axis='x',alpha=.15)
    ax=axes[1,0];ax.axis('off');ax.set_title('C  Evidence weighting',loc='left')
    box(ax,.03,.70,.94,.20,'Source errors\ncommon + isolated',color='#F8E9DC',fontsize=11)
    box(ax,.03,.43,.28,.18,'Common\nerror',color='#F8E9DC',fontsize=11)
    box(ax,.36,.43,.28,.18,'Isolated\nerror',color='#F8E9DC',fontsize=11)
    box(ax,.69,.43,.28,.18,'Belief →\njoint EIG',color='#F8E9DC',fontsize=11)
    for x in (.17,.5,.83): ax.annotate('',xy=(x,.62),xytext=(.5,.71),arrowprops={'arrowstyle':'->','lw':.8})
    ax.text(.5,.28,r'$\omega_i=2^{-\mathrm{age}_i/h_B}/(1+\beta d_{s_i})$',ha='center',fontsize=12)
    ax.text(.5,.06,'Hard resource caps:\nenergy, bandwidth, active checks',ha='center',fontsize=11)
    ax=axes[1,1];ax.axis('off');ax.set_title(f'D  Decision at epoch {row["epoch"]}',loc='left')
    values=[]
    for s,name in enumerate('ABCD'):
        reason='selected' if row['action']==s else ('infeasible' if not row['trace']['feasible'][s] else ('wait' if row['action']<0 else 'lower score'))
        values.append([name,f'{row["trace"]["world_gain"][s]:.3f}',f'{row["trace"]["diagnostic_gain"][s]:.3f}',f'{row["trace"]["score"][s]:.3f}',reason])
    table=ax.table(cellText=values,colLabels=['s',r'$I_Z$',r'$I_{H|Z}$','Score','Outcome'],cellLoc='center',bbox=[0,.27,1,.64],colWidths=[.08,.18,.18,.18,.38])
    table.auto_set_font_size(False);table.set_fontsize(10.5)
    fb=(row['baseline_filter'] or {}).get('feedback') or {}
    detail=f'Common error {fb["common_error"]:.3f}; half-life {fb["effective_half_life"]:g}' if fb else 'No evidence-weight update.'
    ax.text(0,.13,detail,fontsize=10.5)
    ax.text(0,.01,'Feasibility / fallback override scores.',fontsize=10.5)
    save(fig,'fig01_method',['representative_trace.json'])

def performance():
    data=read('primary_trajectories')
    fig,axes=plt.subplots(2,2,figsize=(7.25,4.8),sharex=True,sharey=True)
    fig.subplots_adjust(left=.09,right=.98,bottom=.24,top=.92,wspace=.12,hspace=.40)
    for letter,ax,regime in zip('ABCD',axes.flat,['drift','false_reports','world_change','stable']):
        for method in METHODS: band(ax,data[(data.regime==regime)&(data.method==method)],'relative_epoch',method)
        ax.axvspan(0,24,color='#555555',alpha=.04);ax.axvline(0,color='black',ls=':',lw=.9)
        ax.set_title(letter+'  '+REGIMES[regime],loc='left');ax.set_ylim(0,1);ax.set_xlim(-16,35);ax.grid(alpha=.15)
    for ax in axes[:,0]: ax.set_ylabel('Brier ↓')
    for ax in axes[1]: ax.set_xlabel('Relative epoch')
    handles,labels=axes[0,0].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False)
    save(fig,'fig02_performance',['primary_trajectories.csv'])

def tradeoffs():
    fig,axes=plt.subplots(2,2,figsize=(7.25,5.3))
    fig.subplots_adjust(left=.10,right=.98,bottom=.21,top=.92,wspace=.40,hspace=.73)
    rec=read('recovery');ax=axes[0,0]
    for method in ['feedback','proposed','attributed','bed_cost','bed_recent']: band(ax,rec[rec.method==method],'epoch',method)
    ax.set(title='A  Sustained recovery',xlabel='Epochs after corruption',ylabel='Unrecovered fraction',ylim=(0,1.02),xlim=(0,35));ax.grid(alpha=.15)
    data=read('stress_corruption_summary');ax=axes[0,1]
    for method in ['feedback','proposed','attributed','bed_cost','bed_recent']:
        d=data[(data.method==method)&(data.metric=='post_brier')&data.condition.isin(['budget_half','budget_three_quarters','nominal'])].copy()
        d['scale']=d.condition.map({'budget_half':.5,'budget_three_quarters':.75,'nominal':1});d=d.sort_values('scale')
        ax.errorbar(d.scale,d['mean'],yerr=[d['mean']-d.low,d.high-d['mean']],marker='o',ms=3,capsize=2,color=COLORS[method],label=LABELS[method])
    ax.set(title='B  Sensing ceilings',xlabel='Energy/bandwidth scale',ylabel='Brier ↓',xticks=[.5,.75,1],ylim=(0,1));ax.grid(alpha=.15)
    table=read('inference_tradeoffs');ax=axes[1,0]
    for method in METHODS:
        d=table[table.method==method].set_index('metric');x=d.loc['allocated_inference_seconds'];y=d.loc['post_brier']
        ax.errorbar(x['mean'],y['mean'],xerr=[[x['mean']-x.low],[x.high-x['mean']]],yerr=[[y['mean']-y.low],[y.high-y['mean']]],fmt='o',ms=4,capsize=2,color=COLORS[method])
        # The shared color legend identifies methods without overlapping point labels.
    ax.set(title='C  Inference cost',xlabel='Allocated seconds / episode',ylabel='Brier ↓',ylim=(0,1));ax.grid(alpha=.15)
    checks=read('diagnostic_usage');ax=axes[1,1];ax.axis('off');ax.set_title('D  Independent checks',loc='left')
    values=[]
    for method in ['feedback','proposed','attributed','bed_cost','bed_recent']:
        row=[{'feedback':'Feedback','proposed':'Reserve','attributed':'Attrib.','bed_cost':'BED cost','bed_recent':'BED recent'}[method]]
        for stratum in ['Corruption','Stable','Genuine change']:
            r=checks[(checks.method==method)&(checks.stratum==stratum)].iloc[0]
            row.append(f'{r["count"]:.1f}/{r.restricted_delay:.0f}')
        values.append(row)
    tab=ax.table(cellText=values,colLabels=['Method','Faults','Stable','Change'],cellLoc='center',bbox=[0,.10,1,.82],colWidths=[.37,.21,.21,.21]);tab.auto_set_font_size(False);tab.set_fontsize(10.5)
    ax.text(0,-.08,'Checks / post-event delay (cap 35)',fontsize=10.5)
    handles=[Line2D([0],[0],color=COLORS[m],ls=STYLES.get(m,'-'),marker='o',ms=3,label=LABELS[m]) for m in METHODS]
    fig.legend(handles=handles,loc='lower center',ncol=3,frameon=False)
    save(fig,'fig03_tradeoffs',['recovery.csv','stress_corruption_summary.csv','inference_tradeoffs.csv','diagnostic_usage.csv'])

def mechanism():
    effects=read('ablation_effects');trace=json.loads((DATA/'representative_trace.json').read_text())
    rows=trace['arms']['feedback']['agent'];onset=trace['onset'];decisive=trace['decisive_epoch']
    fig=plt.figure(figsize=(7.25,7.0))
    ax=fig.add_axes([.27,.10,.22,.82]);ax.set_title('A  Paired effects',loc='left')
    for i,r in effects.iterrows():
        ax.errorbar(r.difference,i,xerr=[[r.difference-r.low],[r.high-r.difference]],fmt='o',ms=4,color='#0072B2' if r.source_condition=='primary' else '#D55E00',capsize=2)
    ax.axvline(0,color='black',ls=':',lw=1)
    short={'attributed':'Attr.','aggregate':'aggregate','prose':'prose','shuffled':'shuffled',
           'gate_only':'Gate','proposed':'Reserve','feedback':'FB','no_reopen':'no reopening',
           'no_reserve':'no reserve','fixed_alarm':'constant gate','no_diagnostic':'no diag. gain',
           'no_age':'no age decay','no_centering':'no centering','fb_no_source':'no source weight',
           'fb_no_common':'no common term','fb_shuffled':'shuffled residuals'}
    labels=[short[r.method_a]+' − '+short[r.method_b] for _,r in effects.iterrows()]
    ax.set_yticks(range(len(effects)),labels);ax.tick_params(axis='y',labelsize=11)
    ax.invert_yaxis();ax.set_xlabel('Δ Brier (first − second)\nNegative favors first',fontsize=11);ax.grid(axis='x',alpha=.15)
    ax=fig.add_axes([.62,.74,.33,.16]);res=np.array([r['trace']['source_excess_error'] for r in rows]).T
    image=ax.imshow(res,aspect='auto',origin='lower',extent=[-.5,len(rows)-.5,-.5,3.5],vmin=0,vmax=.8,cmap='YlOrRd')
    ax.set(yticks=range(4),yticklabels=list('ABCD'),ylabel='Source',xticks=[0,32,63]);ax.axvline(onset,color='white',ls=':');ax.axvline(decisive,color='black',ls='--',lw=.8)
    fig.text(.62,.965,'B  Errors and weights',fontsize=13)
    updates=[(r['baseline_filter'] or {}).get('feedback') for r in rows]
    common=[f['common_error'] if f else np.nan for f in updates]
    attenuation=[1/(1+f['beta']*f['isolated_error'][0]) if f else np.nan for f in updates]
    twin=ax.twinx();twin.plot(common,color='#0072B2',lw=1.3,label='Common');twin.plot(attenuation,color='#332288',ls='--',lw=1,label='A factor');twin.set(ylim=(0,1),yticks=[0,.5,1])
    twin.legend(loc='lower center',bbox_to_anchor=(.5,1.02),ncol=2,frameon=False,fontsize=10.5,handlelength=1.3,columnspacing=.8)
    colorbar=fig.colorbar(image,cax=fig.add_axes([.62,.68,.33,.012]),orientation='horizontal',ticks=[0,.4,.8])
    colorbar.ax.tick_params(labelsize=10.5);fig.text(.62,.635,'Excess error (color)',fontsize=10.5)
    ax=fig.add_axes([.62,.36,.33,.20]);t=range(len(rows))
    for method in ('feedback','bed_recent'):
        rr=trace['arms'][method]['evaluation'];ax.plot(t,[r['probability_one'] for r in rr],color=COLORS[method],label='FB' if method=='feedback' else 'Recent')
    ax.plot(t,[r['true_state'] for r in trace['arms']['feedback']['evaluation']],color='black',ls=':',label='Truth')
    for s in range(4):
        times=[r['epoch'] for r in rows if r['action']==s]
        ax.scatter(times,[-.08-.07*s]*len(times),s=7,marker='|',color=['#009E73','#0072B2','#CC79A7','#D55E00'][s])
    ax.set(ylim=(-.34,1.02),ylabel='P(state = 1)',xticks=[0,32,63]);ax.set_title('C  Forecasts / actions',loc='left',pad=24);ax.axvline(onset,color='black',ls=':',lw=.8)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=3,fontsize=10.5,frameon=False,handlelength=1.2,columnspacing=.6)
    ax=fig.add_axes([.62,.08,.33,.18]);row=rows[decisive];tr=row['trace'];x=np.arange(4)
    w=np.array(tr['world_gain'])/np.array(tr['cost_denominator']);d=np.array(tr['diagnostic_gain'])/np.array(tr['cost_denominator'])
    ax.bar(x,w,color='#0072B2',label='State / cost');ax.bar(x,d,bottom=w,color='#E69F00',label='Cause / cost')
    for i in range(4):
        label='selected' if row['action']==i else ('masked' if not tr['feasible'][i] else '')
        if label: ax.annotate(label,(i,w[i]+d[i]),xytext=(0,3),textcoords='offset points',ha='center',fontsize=11)
    ax.set(xticks=x,xticklabels=list('ABCD'),ylabel='EIG / cost',xlabel='Candidate source');ax.set_title(f'D  Scores (epoch {decisive})',loc='left',pad=24);ax.margins(y=.3)
    ax.legend(loc='lower center',bbox_to_anchor=(.5,1.01),ncol=2,fontsize=10.5,frameon=False,handlelength=1.2,columnspacing=.8)
    save(fig,'fig04_mechanism',['ablation_effects.csv','representative_trace.json'])

def robustness():
    fig=plt.figure(figsize=(7.25,6.4))
    axes=np.array([[fig.add_axes([.23,.55,.25,.37]),fig.add_axes([.65,.55,.32,.37])],
                   [fig.add_axes([.10,.18,.38,.25]),fig.add_axes([.65,.18,.32,.25])]])
    data=read('stress_effects');ax=axes[0,0]
    conditions=list(STRESS);methods=['feedback','proposed','attributed']
    matrix=np.array([[data[(data.condition==c)&(data.method_a==m)].iloc[0].difference for m in methods] for c in conditions])
    image=ax.imshow(matrix,aspect='auto',vmin=-.3,vmax=.3,cmap='RdBu_r')
    for i,c in enumerate(conditions):
        for j,m in enumerate(methods):
            r=data[(data.condition==c)&(data.method_a==m)].iloc[0];star='*' if r.low*r.high>0 else ''
            ax.text(j,i,f'{r.difference:+.2f}{star}',ha='center',va='center',fontsize=10.5,color='white' if abs(r.difference)>.18 else 'black')
    short_stress=['Reference','Budget ×0.50','Budget ×0.75','20% missing','Dependent D',
                  '2-source fault','Fault + 5% probe','Missing + budget','Cycle 1 of 5','No floor','Every epoch']
    ax.set(title='A  Stress vs. recent',xticks=range(3),xticklabels=['FB','Reserve','Attrib.'],yticks=range(len(conditions)),yticklabels=short_stress);ax.tick_params(labelsize=10.5)
    cb=fig.colorbar(image,cax=fig.add_axes([.49,.55,.015,.37]),ticks=[-.3,0,.3]);cb.ax.tick_params(labelsize=10.5);cb.ax.set_title('Δ',fontsize=11,pad=6)
    repeated=read('repeated_exposures');ax=axes[0,1]
    for method in ['feedback','proposed','attributed','bed_cost','bed_recent']: band(ax,repeated[repeated.method==method],'cycle',method)
    ax.set(title='B  Repeated exposure',xlabel='Cycle',ylabel='Brier ↓',xticks=range(1,6),ylim=(0,1));ax.grid(alpha=.15)
    summary=read('stress_summary');ax=axes[1,0]
    for method in ['feedback','proposed','bed_recent']:
        for regime,style in [('stable','-'),('world_change','--')]:
            d=summary[(summary.method==method)&(summary.regime==regime)&(summary.metric=='false_fault_fraction')].set_index('condition').loc[['nominal','missing','combined']]
            ax.errorbar(range(3),d['mean'],yerr=[d['mean']-d.low,d.high-d['mean']],color=COLORS[method],linestyle=style,marker='o',ms=3,capsize=2)
    ax.set(title='C  False fault attribution',xticks=range(3),xticklabels=['Reference','Missing','Combined'],ylabel='Fault-mass fraction',ylim=(0,1));ax.grid(alpha=.15)
    pooled=read('stress_corruption_summary');ax=axes[1,1]
    for j,method in enumerate(['feedback','proposed','attributed','bed_cost','bed_recent']):
        d=pooled[(pooled.method==method)&(pooled.metric=='post_brier')].set_index('condition').loc[['unseen','unseen_explore']]
        xx=np.arange(2)+(j-2)*.12
        ax.errorbar(xx,d['mean'],yerr=[d['mean']-d.low,d.high-d['mean']],fmt='o',ms=4,color=COLORS[method],capsize=2)
    ax.set(title='D  Unseen faults',xticks=[0,1],xticklabels=['2-source\nfault','+5%\nexploration'],ylabel='Brier ↓',ylim=(0,1),xlim=(-.5,1.5));ax.grid(axis='y',alpha=.15)
    handles,labels=axes[0,1].get_legend_handles_labels();fig.legend(handles,labels,loc='lower center',ncol=3,frameon=False)
    save(fig,'fig05_robustness',['stress_effects.csv','repeated_exposures.csv','stress_summary.csv','stress_corruption_summary.csv'])

def supplement():
    data=read('sensor_calibration');fig,ax=plt.subplots(figsize=(5,4),layout='constrained')
    for method in METHODS:
        d=data[data.method==method];ax.plot(d.forecast_mean,d.outcome_mean,'o-',color=COLORS[method],label=LABELS[method],ms=3)
    ax.plot([0,1],[0,1],'k:',lw=1);ax.set(xlim=(0,1),ylim=(0,1),xlabel='Mean committed sensor forecast',ylabel='Observed fraction reporting 1',title='Sensor forecast reliability (descriptive bins)');ax.legend(frameon=False)
    save(fig,'supp01_calibration',['sensor_calibration.csv'])

def worst_case():
    trace=json.loads((DATA/'worst_effect_trace.json').read_text())
    fig,axes=plt.subplots(2,1,figsize=(7.25,4.4),sharex=True,layout='constrained')
    for method in ('feedback','bed_recent'):
        rows=trace['arms'][method]['evaluation']
        axes[0].plot([r['epoch'] for r in rows],[r['probability_one'] for r in rows],color=COLORS[method],label=LABELS[method],ls=STYLES[method])
    rows=trace['arms']['feedback']['evaluation']
    axes[0].plot([r['epoch'] for r in rows],[r['true_state'] for r in rows],'k:',label='Truth')
    axes[0].set(title=f'Worst paired effect in fast-source drift: world {trace["seed"]}',ylabel='P(state = 1)',ylim=(-.02,1.02))
    axes[0].legend(ncol=1,frameon=False,loc='upper left',bbox_to_anchor=(.01,.80),fontsize=10.5)
    axes[0].text(.02,.96,f'Post-event Brier difference: {trace["paired_effect"]:+.3f}',transform=axes[0].transAxes,va='top',fontsize=11)
    positions=[];labels=[]
    for j,method in enumerate(('feedback','bed_recent')):
        for source in range(4):
            row=j*5+source;positions.append(row);labels.append(('FB' if j==0 else 'BED recent')+' / '+'ABCD'[source])
            times=[r['epoch'] for r in trace['arms'][method]['agent'] if r['action']==source]
            axes[1].scatter(times,[row]*len(times),color=COLORS[method],marker='|' if j==0 else 'x',s=25)
    axes[1].set(yticks=positions,yticklabels=labels,xlabel='Decision epoch',ylabel='Requested source');axes[1].invert_yaxis()
    for ax in axes:
        ax.axvline(trace['onset'],color='black',ls=':',lw=.9);ax.set_xlim(0,63);ax.grid(axis='x',alpha=.15)
    save(fig,'supp02_worst_case',['worst_effect_trace.json'])

def main():
    for fn in (method_figure,performance,tradeoffs,mechanism,robustness,supplement,worst_case): fn()

if __name__=='__main__': main()
