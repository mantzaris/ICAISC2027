"""Render publication figures from the follow-up's CUDA-derived results."""
import hashlib
import json
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import FancyBboxPatch
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'followup/figures'
DATA=OUT/'data'
CORE=('bed_recent','feedback','paced','segmented')
METHODS=CORE+('bed_soft','fixed')
LABEL={'bed_recent':'Temporal BED','feedback':'Feedback BED','paced':'Paced + hold',
       'segmented':'Temporal explanations','bed_soft':'BED, no age decay','fixed':'Fixed probing'}
SHORT={'bed_recent':'Temporal BED','feedback':'Feedback BED','paced':'Paced','segmented':'Segmented',
       'bed_soft':'BED soft','fixed':'Fixed'}
COLOR={'bed_recent':'#555555','feedback':'#882255','paced':'#0072B2','segmented':'#009E73',
       'bed_soft':'#CC79A7','fixed':'#AA7733'}
STYLE={'bed_recent':'--','feedback':':','paced':'-.','segmented':'-','bed_soft':'-','fixed':'-'}
REGIMES=('stable','world_change','drift','false_reports')
REGIME_LABEL=('Stable','State\nchange','Drift','Reversal')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':12,'axes.titlesize':12.5,'axes.labelsize':12,
    'xtick.labelsize':11,'ytick.labelsize':11,'legend.fontsize':10.5,'pdf.fonttype':42,'ps.fonttype':42,
    'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False,'savefig.dpi':300})


def read(name): return pd.read_csv(DATA/(name+'.csv'))


def save(fig,name,inputs):
    OUT.mkdir(exist_ok=True)
    for extension in ('pdf','svg','png'):
        fig.savefig(OUT/f'{name}.{extension}',bbox_inches='tight',facecolor='white')
    plt.close(fig)
    record={'figure':name,'plot_code_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'protocol_sha256':hashlib.sha256((ROOT/'followup/protocol.json').read_bytes()).hexdigest(),
            'inputs':{name:hashlib.sha256((DATA/name).read_bytes()).hexdigest() for name in inputs},
            'uncertainty':'Prespecified corrected intervals for primary contrasts; otherwise descriptive 95% intervals. Real means give equal weight to five dates.'}
    (OUT/f'{name}.manifest.json').write_text(json.dumps(record,indent=2)+'\n')


def band(ax,frame,x,method):
    frame=frame.sort_values(x)
    xx=frame[x].to_numpy(float)
    ax.plot(xx,frame['mean'].to_numpy(float),color=COLOR[method],ls=STYLE[method],lw=1.8,label=SHORT[method])
    ax.fill_between(xx,frame.low.to_numpy(float),frame.high.to_numpy(float),color=COLOR[method],alpha=.12,lw=0)


def legend(fig,methods=CORE,y=1.):
    handles=[Line2D([],[],color=COLOR[m],ls=STYLE[m],lw=2,label=SHORT[m]) for m in methods]
    fig.legend(handles=handles,loc='upper center',bbox_to_anchor=(.51,y),ncol=len(methods),frameon=False,
               columnspacing=1.,handlelength=1.8)


def box(ax,x,y,w,h,text,color='#E8EFF5',size=12):
    ax.add_patch(FancyBboxPatch((x,y),w,h,boxstyle='round,pad=.01',edgecolor='#667788',facecolor=color,lw=.8))
    ax.text(x+w/2,y+h/2,text,ha='center',va='center',fontsize=size)


def method_figure():
    fig,axes=plt.subplots(2,2,figsize=(7.4,5.1))
    fig.subplots_adjust(left=.07,right=.98,top=.94,bottom=.10,wspace=.38,hspace=.52)
    ax=axes[0,0];ax.axis('off');ax.set(xlim=(-.03,1.03),ylim=(-.05,1));ax.set_title('A  Generative collection loop',loc='left')
    box(ax,0,.64,.43,.24,'Reports +\npast forecasts',size=11.5)
    box(ax,.57,.64,.43,.24,'Frozen Qwen3\nstate / causes',size=11.5)
    box(ax,0,.20,.43,.24,'Request +\nforecast',color='#E3F0E8',size=11.5)
    box(ax,.57,.20,.43,.24,'CUDA update\njoint EIG',color='#E3F0E8',size=11.5)
    for xy,xytext in [((.56,.76),(.44,.76)),((.79,.45),(.79,.62)),((.44,.32),(.56,.32)),((.22,.62),(.22,.45))]:
        ax.annotate('',xy=xy,xytext=xytext,arrowprops={'arrowstyle':'->','color':'#445566'})
    ax.text(.5,.13,'Truth and event labels:\nevaluator only',ha='center',va='top',fontsize=11,color='#A63B2B')
    ax=axes[0,1];ax.set_title('B  Paced resources and checks',loc='left')
    t=np.arange(64);limit=np.minimum(96*(t+1)/64+6,96)
    ax.plot(t,limit,color=COLOR['paced'],lw=2,label='Energy spending ceiling')
    ax.scatter([7,23,39,55],[18,42,66,90],marker='D',s=38,color=COLOR['segmented'],zorder=3,label='Check released')
    ax.set(xlabel='Decision epoch',ylabel='Cumulative energy',xlim=(0,64),ylim=(0,103),xticks=[0,16,32,48,64])
    ax.legend(loc='upper left',fontsize=10,frameon=False)
    ax.text(.48,.06,'Reserve funding for\nremaining checks',transform=ax.transAxes,fontsize=10.5)
    ax=axes[1,0];ax.axis('off');ax.set(xlim=(-.03,1.03));ax.set_title('C  Temporal explanation family',loc='left')
    for y,text,color in [( .78,'Nominal: one state throughout','#EBEBEB'),(.54,'World change\nall sources, before / after','#DDEDE5'),
                         (.30,'Source fault\none or two channels','#F4E3D5'),(.06,'Unresolved\nuninformative reports','#E4E4F1')]:
        box(ax,0,y,.99,.20,text,color,size=11)
    ax.text(.5,-.03,'Generated proposals ×\ntime-indexed likelihoods',ha='center',va='top',fontsize=11)
    ax=axes[1,1];ax.axis('off');ax.set(xlim=(-.03,1.03));ax.set_title('D  Real data: chronological split',loc='left')
    box(ax,0,.68,.99,.22,'22 Dec: calibration\n1,462 records','#F4E3D5',11.5)
    box(ax,0,.35,.99,.22,'23 Dec: development\n43 windows','#E8EFF5',11.5)
    box(ax,0,.02,.99,.22,'5 later dates: test\n89 windows','#DDEDE5',11.5)
    for y in (.61,.28): ax.annotate('',xy=(.5,y-.03),xytext=(.5,y+.05),arrowprops={'arrowstyle':'->','lw':.8})
    ax.text(.5,-.03,'Motion · CO₂ · light · sound\n64 records/window',ha='center',va='top',fontsize=11)
    save(fig,'followup01_method',['calibration.json','split_manifest.json'])


def synthetic_figure():
    summary=read('summary');effects=read('synthetic_effects')
    time=read('synthetic_time');budget=read('synthetic_budget')
    fig,axes=plt.subplots(2,2,figsize=(7.4,6.4))
    fig.subplots_adjust(left=.09,right=.98,bottom=.09,top=.88,wspace=.36,hspace=.62)
    legend(fig,CORE,y=1.)
    ax=axes[0,0];ax.set_title('A  Early error, all regimes',loc='left')
    for j,m in enumerate(METHODS):
        sub=summary[(summary.condition=='synthetic_primary')&(summary.metric=='post_brier')&(summary.method==m)].set_index('regime').loc[list(REGIMES)]
        x=np.arange(4)+(j-2.5)*.10
        ax.errorbar(x,sub['mean'],yerr=[sub['mean']-sub.low,sub.high-sub['mean']],fmt='o',markersize=3.6,color=COLOR[m],capsize=1.5,lw=1,label=SHORT[m])
    ax.set(xticks=np.arange(4),xticklabels=REGIME_LABEL,ylabel='Post-event Brier (24 epochs)',ylim=(0,None))
    ax.tick_params(axis='x',labelsize=9.7)
    ax.text(.02,.95,'96 worlds per regime',transform=ax.transAxes,va='top',fontsize=10)
    ax.legend(handles=[Line2D([],[],color=COLOR[m],marker='o',ls='',label=SHORT[m]) for m in ('bed_soft','fixed')],
              frameon=False,loc='upper left',bbox_to_anchor=(0,.83),fontsize=10)
    ax=axes[0,1];ax.set_title('B  Corruption contrasts',loc='left')
    labels=[]
    for y,r in enumerate(effects.to_dict('records')):
        ax.errorbar(r['difference'],y,xerr=[[r['difference']-r['low']],[r['high']-r['difference']]],
                    fmt='o' if r['metric']=='post_brier' else 's',color=COLOR[r['method_a']],capsize=2,markersize=4)
        labels.append(('P' if r['method_a']=='paced' else 'S')+'−'+('T' if r['method_b']=='bed_recent' else 'F')+(' early' if r['metric']=='post_brier' else ' late'))
    ax.axvline(0,color='#999999',lw=.8);ax.set(yticks=range(len(labels)),yticklabels=labels,xlabel='Brier difference (99.375% CI)');ax.invert_yaxis()
    ax.tick_params(axis='y',labelsize=10.5);ax.grid(axis='x',alpha=.15)
    ax=axes[1,0];ax.set_title('C  Error after a sensor fault',loc='left')
    for m in CORE: band(ax,time[time.method==m],'relative_epoch',m)
    ax.axvline(0,color='#555555',lw=.8);ax.axvspan(24,35,color='#888888',alpha=.07)
    ax.set(xlabel='Epoch relative to fault onset',ylabel='Mean world-state Brier',ylim=(0,None),xlim=(-10,35))
    ax.text(.97,.94,'Late endpoint',transform=ax.transAxes,ha='right',fontsize=10)
    ax=axes[1,1];ax.set_title('D  Sensing budget through time',loc='left')
    for m in CORE: band(ax,budget[(budget.method==m)&(budget.metric=='energy_remaining')],'epoch',m)
    for t in (7,23,39,55): ax.axvline(t,color=COLOR['segmented'],alpha=.25,ls=':',lw=1)
    ax.set(xlabel='Decision epoch',ylabel='Remaining energy',ylim=(-2,99),xlim=(0,63))
    ax.text(.97,.93,'Dotted: scheduled checks',transform=ax.transAxes,ha='right',fontsize=10)
    save(fig,'followup02_synthetic',['summary.csv','synthetic_effects.csv','synthetic_time.csv','synthetic_budget.csv'])


def real_figure():
    dates=read('real_dates');effects=read('native_real_effects');means=read('real_means');time=read('real_time')
    fig,axes=plt.subplots(2,2,figsize=(7.4,6.0))
    fig.subplots_adjust(left=.09,right=.98,top=.88,bottom=.10,wspace=.40,hspace=.65)
    legend(fig)
    ax=axes[0,0];ax.set_title('A  Untouched recordings by date',loc='left')
    ds=sorted(dates.date.unique())
    for j,m in enumerate(CORE):
        sub=dates[(dates.condition=='real_native')&(dates.method==m)].set_index('date').loc[ds]
        ax.plot(np.arange(5),sub.brier,marker='o',ms=4,lw=1.4,color=COLOR[m],ls=STYLE[m])
    ax.set(xticks=np.arange(5),xticklabels=['24 Dec','25 Dec','26 Dec','10 Jan','11 Jan'],ylabel='Date-mean Brier',ylim=(0,None))
    ax.tick_params(axis='x',rotation=30,labelsize=10)
    ax.text(.02,.96,'5 dates; 89 windows total',transform=ax.transAxes,va='top',fontsize=10)
    ax=axes[0,1];ax.set_title('B  Primary real-data contrasts',loc='left')
    labels=[]
    for y,r in enumerate(effects.to_dict('records')):
        ax.errorbar(r['difference'],y,xerr=[[r['difference']-r['low']],[r['high']-r['difference']]],fmt='o',color=COLOR[r['method_a']],capsize=3,ms=5)
        labels.append(('Paced' if r['method_a']=='paced' else 'Segmented')+' − '+('T' if r['method_b']=='bed_recent' else 'F'))
    ax.axvline(0,color='#888888',lw=.8);ax.set(yticks=range(len(labels)),yticklabels=labels,xlabel='Brier difference (98.75% CI)');ax.invert_yaxis()
    ax.tick_params(axis='y',labelsize=10.5);ax.grid(axis='x',alpha=.15)
    ax=axes[1,0];ax.set_title('C  Native versus injected faults',loc='left')
    conditions=['real_native','real_drift','real_reversal']
    for j,m in enumerate(CORE):
        sub=means[means.method==m].set_index('condition').loc[conditions]
        ax.errorbar(np.arange(3)+(j-1.5)*.13,sub['mean'],yerr=[sub['mean']-sub.low,sub.high-sub['mean']],
                    fmt='o',ms=4,color=COLOR[m],capsize=2)
    ax.set(xticks=np.arange(3),xticklabels=['Native','+ drift','+ reversal'],ylabel='Equal-date mean Brier',ylim=(0,None))
    ax.text(.03,.96,'95% descriptive date intervals',transform=ax.transAxes,va='top',fontsize=10)
    ax=axes[1,1];ax.set_title('D  Native error through time',loc='left')
    for m in CORE: band(ax,time[time.method==m],'epoch',m)
    ax.axvspan(0,15,color='#AAAAAA',alpha=.15);ax.axvline(16,color='#888888',lw=.8)
    ax.set(xlabel='Epoch within real window',ylabel='Equal-date mean Brier',xlim=(0,63),ylim=(0,None))
    ax.text(.97,.95,'Endpoint: epochs 16–63',transform=ax.transAxes,va='top',ha='right',fontsize=10)
    save(fig,'followup03_real',['real_dates.csv','native_real_effects.csv','real_means.csv','real_time.csv'])


def robustness_figure():
    components=read('component_effects');stress=read('stress_effects');repeat=read('repeated_cycles');valid=read('validity')
    fig,axes=plt.subplots(2,2,figsize=(7.4,6.4))
    fig.subplots_adjust(left=.22,right=.98,top=.89,bottom=.09,wspace=.72,hspace=.65)
    legend(fig)
    ax=axes[0,0];ax.set_title('A  What each addition contributes',loc='left')
    labels={'paced_no_hold':'P: no holding','paced_no_pacing':'P: no pacing','segmented_uniform':'S: uniform proposal',
            'segmented_single':'S: single faults','segmented_static':'S: no segmentation','segmented_unpaced':'S: no pacing'}
    methods=list(labels)
    for j,b in enumerate(methods):
        for off,metric,marker in [(-.13,'post_brier','o'),(.13,'late_brier','s')]:
            r=components[(components.method_b==b)&(components.metric==metric)].iloc[0]
            ax.errorbar(r.difference,j+off,xerr=[[r.difference-r.low],[r.high-r.difference]],fmt=marker,ms=4,color=COLOR[r.method_a],capsize=1.5)
    ax.axvline(0,color='#888888',lw=.8);ax.set(yticks=range(6),yticklabels=[labels[m] for m in methods],xlabel='Full − ablated Brier');ax.invert_yaxis()
    ax.tick_params(axis='y',labelsize=10)
    ax.text(.02,1.02,'● early   ■ late; 95% CI',transform=ax.transAxes,fontsize=10)
    ax=axes[0,1];ax.set_title('B  Stress tests',loc='left')
    conditions=['budget_half','missing','dependence','two_faults','repeated']
    names=['Half budget','20% missing','Dependent D','Two faults','Repeated: first']
    for j,condition in enumerate(conditions):
        for off,m in [(-.12,'paced'),(.12,'segmented')]:
            r=stress[(stress.condition==condition)&(stress.method_a==m)&(stress.method_b=='bed_recent')].iloc[0]
            ax.errorbar(r.difference,j+off,xerr=[[r.difference-r.low],[r.high-r.difference]],fmt='o',ms=4,color=COLOR[m],capsize=2)
    ax.axvline(0,color='#888888',lw=.8);ax.set(yticks=range(5),yticklabels=names,xlabel='New − temporal BED');ax.invert_yaxis()
    ax.tick_params(axis='y',labelsize=10)
    ax.text(.02,1.02,'12 corrupt worlds; 95% CI',transform=ax.transAxes,fontsize=10)
    ax=axes[1,0];ax.set_title('C  Repeated fault exposures',loc='left')
    for m in CORE: band(ax,repeat[repeat.method==m],'cycle',m)
    ax.set(xlabel='Exposure (24 affected epochs)',ylabel='World-state Brier',xticks=range(1,6),ylim=(0,None))
    ax=axes[1,1];ax.set_title('D  Invalid model responses',loc='left')
    sub=valid.set_index('method').loc[list(CORE)]
    ax.barh(np.arange(4),100*sub.invalid_fraction,color=[COLOR[m] for m in CORE],height=.6)
    ax.set(yticks=np.arange(4),yticklabels=['Temporal','Feedback','Paced','Segmented'],xlabel='Invalid generations (%)')
    ax.invert_yaxis();ax.tick_params(axis='y',labelsize=10.5)
    ax.text(.02,1.02,'All scheduled conditions retained',transform=ax.transAxes,fontsize=10)
    save(fig,'followup04_robustness',['component_effects.csv','stress_effects.csv','repeated_cycles.csv','validity.csv'])


def trace_column(axes,record,title):
    ax=axes[0];ax.set_title(title,loc='left')
    truth=record['arms']['segmented']['evaluation']
    epoch=np.arange(len(truth))
    ax.step(epoch,[r['true_state'] for r in truth],where='post',color='black',lw=1.6,label='Truth')
    for m in CORE:
        ax.plot(epoch,[r['probability_one'] for r in record['arms'][m]['evaluation']],color=COLOR[m],ls=STYLE[m],lw=1.3)
    ax.set(ylabel='P(state = 1)',ylim=(-.05,1.05),xlim=(0,len(truth)-1),yticks=[0,.5,1])
    ax=axes[1]
    for j,m in enumerate(CORE):
        rows=record['arms'][m]['agent']
        for source,marker in enumerate(('o','s','^','D')):
            times=[r['epoch'] for r in rows if r['action']==source]
            ax.scatter(times,np.full(len(times),j),marker=marker,s=18,color=COLOR[m],edgecolors='white',linewidths=.3)
    ax.set(yticks=range(4),yticklabels=['Temporal','Feedback','Paced','Segmented'],ylim=(3.5,-.5),xlim=(0,63))
    ax.tick_params(axis='y',labelsize=10.5)
    ax.set_ylabel('Issued requests')
    ax=axes[2]
    if 'native_encoded' in record:
        encoded=np.asarray(record['native_encoded']).T
        ax.imshow(encoded,aspect='auto',interpolation='nearest',cmap='Greys',vmin=0,vmax=1,extent=[-.5,63.5,3.5,-.5])
        ax.set(yticks=range(4),yticklabels=['Motion','CO₂','Light','Sound'],xlabel='Record within held-out window',ylabel='Native sensor bits')
        ax.tick_params(axis='y',labelsize=10)
    else:
        for m in CORE:
            ax.plot(epoch,[r['view']['remaining'][0] for r in record['arms'][m]['agent']],color=COLOR[m],ls=STYLE[m],lw=1.5)
        ax.set(xlabel='Decision epoch',ylabel='Energy remaining',ylim=(-2,100),xlim=(0,63))
    if record['regime']!='real_native':
        onset=record['arms']['segmented']['summary']['event_epoch']
        for ax in axes: ax.axvline(onset,color='#888888',lw=.8,ls=':')


def trace_figure():
    synthetic=json.loads((DATA/'synthetic_median.json').read_text())
    real=json.loads((DATA/'real_median.json').read_text())
    fig,axes=plt.subplots(3,2,figsize=(7.4,6.2),gridspec_kw={'height_ratios':[1.2,1,1]})
    fig.subplots_adjust(left=.12,right=.98,top=.88,bottom=.10,wspace=.47,hspace=.38)
    legend(fig)
    trace_column(axes[:,0],synthetic,'A  Median synthetic drift effect')
    trace_column(axes[:,1],real,'B  Median real-transition effect')
    for ax in axes[:2].flat: ax.tick_params(labelbottom=False)
    handles=[Line2D([],[],marker=marker,color='#555555',ls='',label=source,ms=5) for source,marker in zip('ABCD',('o','s','^','D'))]
    fig.legend(handles=handles,loc='lower center',ncol=4,frameon=False,bbox_to_anchor=(.51,-.005),title='Request source (blank positions are waits)',title_fontsize=10.5)
    save(fig,'followup05_traces',['synthetic_median.json','real_median.json'])
    worst=json.loads((DATA/'real_worst.json').read_text())
    fig,axes=plt.subplots(3,1,figsize=(7.4,5.7),gridspec_kw={'height_ratios':[1.2,1,1]})
    fig.subplots_adjust(left=.13,right=.98,top=.87,bottom=.10,hspace=.38)
    legend(fig)
    trace_column(axes,worst,'Largest adverse real-transition effect: segmented − temporal BED')
    for ax in axes[:2]: ax.tick_params(labelbottom=False)
    save(fig,'followup_supp01_real_worst',['real_worst.json'])


def main():
    method_figure();synthetic_figure();real_figure();robustness_figure();trace_figure()
    print(json.dumps({'status':'rendered','main_figures':5,'supplement_figures':1}),flush=True)


if __name__=='__main__': main()
