#!/usr/bin/env python3
"""Publication figures from two separate CLOSED independently audited studies."""
import argparse,gzip,hashlib,json,math
from pathlib import Path
from statistics import mean,median
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,FancyBboxPatch
ROOT=Path(__file__).resolve().parents[1]
BLUE='#3267a8';ORANGE='#d17c20';TEAL='#188977';RED='#b83d45';GRAY='#66717d'
plt.rcParams.update({'font.size':11,'axes.spines.top':False,'axes.spines.right':False,'pdf.fonttype':42,'svg.fonttype':'none','axes.titleweight':'bold'})

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def rows(p):
    with gzip.open(p,'rt') as f:return [json.loads(v) for v in f]
def wm(data,phase,variant,field='completion',controller='generative'):
    groups={}
    for r in data:
        if (r['phase'],r['variant'],r['controller'])==(phase,variant,controller):groups.setdefault(r['world_seed'],[]).append(r[field])
    return {w:mean(v) for w,v in sorted(groups.items())}
def values(data,phase,variant,field='completion',controller='generative'):return list(wm(data,phase,variant,field,controller).values())
def clean(ax):ax.grid(axis='y',alpha=.18);ax.set_axisbelow(True)
def save(fig,out,name):
    fig.savefig(out/(name+'.pdf'),bbox_inches='tight',metadata={'CreationDate':None,'ModDate':None});fig.savefig(out/(name+'.png'),dpi=180,bbox_inches='tight');plt.close(fig)

def build(bundle,out):
    assert not out.exists();out.mkdir(parents=True);figures=out/'figures';figures.mkdir()
    fresh_cfg=read(bundle/'configuration.json');fresh_path=Path(fresh_cfg['run_root'])/'analysis/results.json';fresh=read(fresh_path)
    final=read(bundle.parent/'report1/summary.json');pilot=read(fresh_cfg['pilot_results']['path'])
    original_path=ROOT/'work/execution_evidence_v1/evaluation0/measurements/analysis/results.json';original=read(original_path)
    original_report_path=ROOT/'work/execution_evidence_publication_v2/report2/report.json';original_report=read(original_report_path)
    priority_path=ROOT/'work/execution_evidence_v1/priority0/analysis/results.json';priority=read(priority_path)
    assert fresh['status']==original['status']=='all_declared_rows_independently_audited'
    assert len(fresh['records'])==352 and len(original['records'])==640 and len(pilot['records'])==18
    assert sha(fresh_path)==final['results']['sha256'] and sha(original_path)==original_report['results']['sha256']
    assert fresh['physical_costs']['requests']==224 and pilot['physical_costs']['requests']==10
    # Preserve the original prospectively selected anecdote, not a new favorable-case search.
    cfg=read(ROOT/'work/execution_evidence_v1/evaluation0/configuration.json');data=original['records']
    # Storyboard case is fixed by protocol; never search for a favorable seed.
    seed=min(r['world_seed'] for r in data)
    example={v:next(r for r in data if r['phase']=='primary' and r['controller']=='generative' and r['world_seed']==seed and r['generation_repeat']==0 and r['variant']==v) for v in ('complete_compact','certificate_compact')}
    scenario=cfg['world_registry']['worlds'][example['complete_compact']['world_id']];world=scenario['world'];deadline=scenario['uplink']['deadline']
    trace={v:{'events':rows(Path(r['directory'])/'events.jsonl.gz'),'network':rows(Path(r['directory'])/'network_events.jsonl.gz')} for v,r in example.items()}
    fig=plt.figure(figsize=(6.5,5.4));gs=fig.add_gridspec(5,3,height_ratios=[.8,.12,1.3,.22,.8],hspace=.45,wspace=.25)
    positions={b['id']:(b['x'],b['y']) for b in world['bodies']};positions['g0']=(5,20)
    def map_panel(ax,stage):
        for task in world['tasks']:
            ax.add_patch(Circle((task['x'],task['y']),1.5,color=TEAL,alpha=.07));ax.text(task['x']+2,task['y'],f"{task['id']}({task['weight']},{task['sources']})",fontsize=9,va='center')
        for host,(x,y) in positions.items():
            if host=='g0':ax.scatter(x,y,s=95,marker='s',color=TEAL);ax.text(x,y-3,'G',fontsize=10,ha='center')
            elif host in ('h6','h7'):
                ax.scatter(x,y,s=75,marker='X' if stage>=1 and host=='h6' else 'D',color=RED if stage>=1 and host=='h6' else BLUE)
                ax.annotate('P' if host=='h6' else 'S',(x,y),xytext=(x,y+(4 if host=='h6' else -4)),fontsize=10,ha='center',va='center',arrowprops={'arrowstyle':'-','color':GRAY,'lw':.7})
            else:ax.scatter(x,y,s=10,facecolor='white',edgecolor=TEAL,linewidth=.8,zorder=4)
        ax.set(xlim=(2,39),ylim=(12,28));ax.set_aspect('equal');ax.set_xticks([]);ax.set_yticks([])
        if stage==0:
            wires={e['message']:e for e in trace['complete_compact']['events'] if e['kind']=='resilience_wire' and e['payload']['kind']=='evidence' and e['time']<10}
            delivered={e['message'] for e in trace['complete_compact']['network'] if e['kind']=='message_delivered' and e['time']<10}
            for mid,w in wires.items():
                if mid in delivered and w['sender'] in positions and w['receiver'] in positions:
                    a=positions[w['sender']];b=positions[w['receiver']];ax.plot([a[0],b[0]],[a[1],b[1]],color=GRAY,alpha=.2,lw=.7)
        if stage==2:ax.annotate('',positions['g0'],positions['h7'],arrowprops={'arrowstyle':'->','color':ORANGE,'lw':2})
    for i,title in enumerate(('A  Gather evidence','B  Failure at 10 s','C  Standby uploads')):
        ax=fig.add_subplot(gs[0,i]);map_panel(ax,i);ax.set_title(title,fontsize=10,loc='left')
    key=fig.add_subplot(gs[1,:]);key.axis('off')
    key.text(.5,.5,'G: gateway   P: primary   S: standby   dots: physical sensors',ha='center',va='center',fontsize=10)
    ax=fig.add_subplot(gs[2,:]);story={}
    for y,(variant,r) in enumerate(example.items()):
        e=trace[variant]['events'];n=trace[variant]['network'];color=BLUE if y==0 else ORANGE
        wires={x['message']:x for x in e if x['kind']=='resilience_wire' and x['time']>=12 and x['receiver']=='g0' and x['payload']['kind']=='evidence'}
        queued=[x for x in n if x['kind']=='message_queued' and x['message'] in wires];delivered=[x for x in n if x['kind']=='message_delivered' and x['message'] in wires]
        admit=[x['time'] for x in e if x['kind']=='plan_admitted'];queue=min((q['time'] for q in queued),default=None);arrival=max((d['time'] for d in delivered),default=None)
        if queue is not None:ax.barh(y,queue-12,left=12,height=.22,color=color,alpha=.25);ax.barh(y,(arrival or 40)-queue,left=queue,height=.22,color=color,alpha=.8)
        ax.scatter([12],[y],color=color,s=25)
        if arrival is not None:ax.scatter([arrival],[y],color=color,s=55,marker='o');ax.text(arrival+.35,y+.16,f'{arrival:.1f}s',fontsize=9,color=color)
        else:ax.text(30,y,'no delivered upload',fontsize=9,color=RED)
        ax.text(10.4,y-.26,f"{r['selected_records']} records; {r['upload_bytes']} bytes; service {r['completion']:.1%}",fontsize=9,color=color)
        story[variant]={'selected_ids':r['final_selected_ids'],'complete_mask':r['complete_mask'],'queue_time':queue,'delivery_time':arrival,'admission_time':admit,'service':r['completion'],'bytes':r['upload_bytes'],'fragments':r['upload_fragments'],'wire_response':r['wire_response']}
    ax.axvline(deadline,color=RED,ls='--',lw=1.3,label=f'task deadline {deadline:g}s');ax.set_yticks([0,1],['Full J','Certificate M']);ax.invert_yaxis();ax.set(xlim=(10,40),ylim=(1.65,-.65),xlabel='Simulation time (s)')
    ax.set_title('D  Original study: actual decision and physical delivery',loc='left',fontsize=10);ax.legend(loc='lower right',fontsize=9);clean(ax)
    ax=fig.add_subplot(gs[4,:]);ax.axis('off');ax.set(xlim=(0,1),ylim=(0,1))
    ax.set_title('E  Preserve task support; shorten references separately',loc='left',fontsize=10)
    assert story['complete_compact']['complete_mask']==story['certificate_compact']['complete_mask']==['t0','t2']
    boxes=[('Full J: 4 records\nC = {t0, t2}',BLUE),('Certificate M: 3\nsame C',ORANGE),('Scoped aliases\nactual model',TEAL),('Validate / decode\nfull-record radio',GRAY)]
    for i,(label,color) in enumerate(boxes):
        x=.005+i*.255
        ax.add_patch(FancyBboxPatch((x,.26),.225,.65,boxstyle='round,pad=.005,rounding_size=.025',edgecolor=color,facecolor='white',lw=1.2))
        ax.text(x+.1125,.585,label,ha='center',va='center',fontsize=9.5,linespacing=1.6)
        if i<3:ax.annotate('',(x+.255,.585),(x+.23,.585),arrowprops={'arrowstyle':'->','lw':1,'color':GRAY})
    ax.text(.5,.03,'Pruning drops a partial t1 record. Aliases do not compress sensor data.',ha='center',va='center',fontsize=9)
    save(fig,figures,'01_storyboard')

    assert story==original_report['storyboard']['cases']
    # All remaining primary figures use the fresh bank; original controls are labeled.
    cfg=fresh_cfg;result=fresh;data=fresh['records'];historical=original['records']
    fig,axes=plt.subplots(1,3,figsize=(6.5,2.75),gridspec_kw={'width_ratios':[.9,1.2,1.2]},layout='constrained')
    ax=axes[0];bars=[mean(values(data,'primary',v)) for v in ('complete_compact','certificate_compact')]
    ax.bar([0,1],bars,color=[BLUE,ORANGE],width=.65)
    for i,v in enumerate(bars):ax.text(i,v+.035,f'{100*v:.1f}%',ha='center',fontsize=10)
    ax.set_xticks([0,1],['Full J','Cert. M']);ax.set(ylim=(0,1),ylabel='Delivered weighted service');ax.set_title('A  Fresh study\ncompact interface',loc='left',fontsize=10);clean(ax)
    ax=axes[1];diff=np.array(result['primary_compact_contrast']['world_differences'])*100
    ax.axhline(0,color=GRAY,lw=1);ax.axhline(5,color=RED,ls='--',lw=1);ax.scatter(range(1,33),diff,s=17,color=ORANGE)
    ax.set(xlabel='World in seed order',ylabel='M minus J (points)',ylim=(-25,100));ax.set_title('B  Fresh study\n32 paired worlds',loc='left',fontsize=10);clean(ax)
    ax=axes[2]
    for i,(r,color) in enumerate(((original,GRAY),(fresh,ORANGE))):
        c=r['primary_compact_contrast'];lo,hi=np.array(c['ci95_percentile'])*100;avg=c['mean']*100
        ax.errorbar(avg,i,xerr=[[avg-lo],[hi-avg]],fmt='o',color=color,capsize=3,ms=5)
        ax.scatter(c['one_sided_95_lower']*100,i,marker='>',s=35,color=color)
    ax.axvline(0,color=GRAY,lw=1);ax.axvline(5,color=RED,ls='--',lw=1)
    ax.set(yticks=[0,1],yticklabels=['Original','Fresh'],ylim=(1.6,-.6),xlim=(-2,42),xlabel='Service gain (points)')
    ax.set_title('C  Separate studies\nH1 threshold: 5 points',loc='left',fontsize=10);ax.tick_params(axis='y',labelsize=9);ax.grid(axis='x',alpha=.18)
    ax.plot([],[],color=GRAY,marker='o',label='Mean + 95% CI');ax.scatter([],[],marker='>',color=GRAY,label='One-sided lower')
    ax.legend(loc='lower right',fontsize=7.5,frameon=False)
    save(fig,figures,'02_service')
    # Separate token/latency, physical payload and the failed service component of H2.
    fig,axes=plt.subplots(2,2,figsize=(6.5,4.8),layout='constrained')
    for ax,field,title,ylabel in zip(axes[0],['output_tokens','request_seconds'],['A  Fresh encoding: output','B  Fresh encoding: latency'],['Output tokens','Response time (s)']):
        a=values(data,'generous','complete_literal',field);b=values(data,'generous','complete_compact',field)
        for left,right in zip(a,b):ax.plot([0,1],[left,right],color=GRAY,alpha=.2,lw=.8)
        ax.scatter(np.zeros(len(a)),a,s=11,color=BLUE,alpha=.6);ax.scatter(np.ones(len(b)),b,s=11,color=TEAL,alpha=.6)
        ax.plot([0,1],[mean(a),mean(b)],color='black',marker='D',lw=2,ms=5)
        ax.set_xticks([0,1],['Literal','Compact']);ax.set(xlim=(-.3,1.3),ylabel=ylabel);ax.set_title(title,loc='left',fontsize=10);clean(ax)
    payload={};ax=axes[1,0]
    for i,v in enumerate(('complete_compact','certificate_compact')):
        vals=values(data,'primary',v,'upload_bytes',controller='conventional');payload[v]=mean(vals)
        rr=[r for r in data if (r['phase'],r['variant'],r['controller'])==('primary',v,'conventional')]
        assert len(vals)==32 and all(r['upload_fragments']==2 and r['upload_bytes']>0 for r in rr)
        ax.bar(i,mean(vals),color=[BLUE,ORANGE][i]);ax.scatter(np.repeat(i,len(vals)),vals,s=8,color='black',alpha=.25)
        ax.text(i,mean(vals)+25,f'{mean(vals):.1f}',ha='center',fontsize=10)
    ax.set_xticks([0,1],['Full J','Cert. M']);ax.set(ylabel='Physical upload bytes',ylim=(0,1020));ax.set_title('C  Fresh same-CPU payload',loc='left',fontsize=10);clean(ax)
    ax=axes[1,1];c=result['encoding_generous_service_difference'];avg=c['mean']*100;lo,hi=np.array(c['ci95_percentile'])*100;lower=c['one_sided_95_lower']*100
    ax.errorbar(avg,.7,xerr=[[avg-lo],[hi-avg]],fmt='o',color=TEAL,capsize=4)
    ax.scatter(lower,.7,marker='>',s=55,color=RED);ax.axvline(-5,color=RED,ls='--',lw=1.2);ax.axvline(0,color=GRAY,lw=.8)
    ax.set(xlim=(-14,16),ylim=(0,1.35),yticks=[],xlabel='Compact minus literal (points)');ax.set_title('D  Fresh H2 service criterion',loc='left',fontsize=10)
    ax.text(.5,.9,'Required lower bound > -5',transform=ax.transAxes,ha='center',fontsize=9,bbox={'facecolor':'white','edgecolor':'none','pad':2})
    ax.text(.5,.15,f'Observed lower bound: {lower:.1f}\nH2 not supported',transform=ax.transAxes,ha='center',fontsize=9,color=RED,bbox={'facecolor':'white','edgecolor':'none','pad':2});ax.grid(axis='x',alpha=.18)
    save(fig,figures,'03_costs')
    fig,axes=plt.subplots(2,2,figsize=(6.5,4.8),layout='constrained')
    ax=axes[0,0];x=np.arange(2)
    for j,(c,color) in enumerate([('generative',TEAL),('conventional',GRAY)]):
        vals=[mean(values(data,'primary',v,controller=c)) for v in ('complete_compact','certificate_compact')]
        ax.bar(x+(.18 if j else -.18),vals,width=.34,color=color,label='Model' if c=='generative' else 'CPU')
        for pos,val in zip(x+(.18 if j else -.18),vals):ax.text(pos,val+.025,f'{100*val:.1f}',ha='center',fontsize=8)
    ax.set_xticks(x,['Full J','Cert. M']);ax.set(ylabel='Delivered service',ylim=(0,1.02));ax.set_title('A  Fresh: constrained link',loc='left',fontsize=10);ax.legend(fontsize=8,ncol=2,loc='lower left');clean(ax)
    ax=axes[0,1];ratios=[result['generous_service'][v]['ratio'] for v in ('complete_compact','certificate_compact')]
    ax.bar(x,ratios,color=[BLUE,ORANGE],width=.6);ax.axhline(.8,color=RED,ls='--')
    for pos,val in zip(x,ratios):ax.text(pos,val+.025,f'{100*val:.1f}%',ha='center',fontsize=9)
    ax.set_xticks(x,['Full J','Cert. M']);ax.set(ylim=(0,1.1),ylabel='Model / CPU service');ax.set_title('B  Fresh: generous-link gate',loc='left',fontsize=10);clean(ax)
    ax=axes[1,0];vals=[mean(values(historical,'primary',v,controller='conventional')) for v in ('complete_compact','certificate_compact')]+[mean(r['completion'] for r in priority['records'] if r['phase']=='primary')]
    ax.bar(range(3),vals,color=[GRAY,ORANGE,TEAL]);ax.set_xticks(range(3),['Full J','Cert. M','M first']);ax.set(ylim=(0,1.05),ylabel='CPU delivered service');ax.set_title('C  Original: ordering control',loc='left',fontsize=10)
    for pos,val in enumerate(vals):ax.text(pos,val+.025,f'{100*val:.1f}%',ha='center',fontsize=9)
    clean(ax)
    ax=axes[1,1];vs=['complete_literal','complete_compact','complete_literal384'];vals=[mean(values(historical,'nonbinding',v)) for v in vs]+[mean(values(historical,'nonbinding','complete_compact',controller='conventional'))]
    ax.bar(range(4),vals,color=[BLUE,TEAL,BLUE,GRAY]);ax.set_xticks(range(4),['Literal\n192','Compact\n192','Literal\n384','CPU']);ax.set(ylim=(0,1.05),ylabel='Delivered service');ax.tick_params(axis='x',labelsize=9);ax.set_title('D  Original: nonbinding cap 6',loc='left',fontsize=10);clean(ax)
    save(fig,figures,'04_controls')
    pct=lambda x:f'{100*x:.1f}';num=lambda x:f'{x:.2f}';ci=lambda c:'['+', '.join(pct(x) for x in c['ci95_percentile'])+']'
    macros={'Old'+k:v for k,v in original_report['macros'].items()}
    for name in ('StorySeed','StoryDeadline','StoryJointService','StoryMinService'):macros[name]=original_report['macros'][name]
    for name,v in [('JointCompact','complete_compact'),('MinCompact','certificate_compact')]:macros[name]=pct(mean(values(data,'primary',v)))
    h=result['primary_compact_contrast'];token=result['encoding_token_reduction'];enc=result['encoding_generous_service_difference'];lat=result['encoding_latency_saving_seconds']
    macros.update(CompactGain=pct(h['mean']),CompactCI=ci(h),CompactLower=pct(h['one_sided_95_lower']),CompactCILo=pct(h['ci95_percentile'][0]),CompactCIHi=pct(h['ci95_percentile'][1]),
        TokenSaving=pct(token['mean']),TokenSavingCI=ci(token),TokenLower=pct(token['one_sided_95_lower']),EncodingService=pct(enc['mean']),EncodingServiceCI=ci(enc),EncodingLower=pct(enc['one_sided_95_lower']),
        LatencySaving=num(lat['mean']),LatencyCI='['+', '.join(num(x) for x in lat['ci95_percentile'])+']',LatencyPercent=pct(final['latency_reduction_ratio_of_means']),
        HOne='supported' if result['hypothesis_decisions']['H1_compact_certificate_gain_over_0_05'] else 'not supported',HTwo='supported' if result['hypothesis_decisions']['H2_compact_output_saving_over_0_20_without_service_loss'] else 'not supported',
        PayloadJoint=num(payload['complete_compact']),PayloadMin=num(payload['certificate_compact']),PayloadSaving=pct(final['conventional_payload_reduction']),Exposure=pct(result['mechanism_exposure']),Admission=pct(result['admitted_fraction']),
        MechanismPairs=str(len(final['direct_late_full_timely_certificate_pairs'])),WorldPositive=str(h['positive']),WorldZero=str(h['zero']),WorldNegative=str(h['negative']))
    for name,v in [('Joint','complete_literal'),('Compact','complete_compact')]:
        macros[name+'Tokens']=num(mean(values(data,'generous',v,'output_tokens')));macros[name+'Latency']=f"{mean(values(data,'generous',v,'request_seconds')):.3f}"
    for name,v in [('Joint','complete_compact'),('Min','certificate_compact')]:
        macros['Primary'+name+'CPU']=pct(mean(values(data,'primary',v,controller='conventional')))
        macros['Generous'+name]=pct(mean(values(data,'generous',v)));macros['Generous'+name+'CPU']=pct(mean(values(data,'generous',v,controller='conventional')))
        macros['Generous'+name+'Ratio']=pct(result['generous_service'][v]['ratio'])
        macros['Primary'+name+'Latency']=num(mean(values(data,'primary',v,'request_seconds')))
    costs=final['all_model_costs'];window=read(bundle.parent/'server_window0.json');storage=read(bundle.parent/'storage.json')
    assert costs['requests']==234 and window['owned_server_processes_stopped']
    macros.update(Calls=str(costs['requests']),InputTokens=f"{costs['input_tokens']:,}",OutputTokens=f"{costs['output_tokens']:,}",GPUHours=f"{costs['gpu_seconds']/3600:.4f}",EnergyMJ=f"{costs['gpu_energy_joules']/1e6:.4f}",ServerMinutes=f"{window['observed_window_seconds']/60:.2f}",ServerEnergyMJ=f"{window['board_energy_joules']/1e6:.4f}",StorageMiB=f"{storage['pilot_main_measurement_bytes']/2**20:.2f}",PeakVRAMGiB=num(window['sampled_peak_vram_bytes']/2**30))
    (out/'numbers.tex').write_text('\n'.join('\\newcommand{\\'+k+'}{'+v+'}' for k,v in macros.items())+'\n')
    diagnostics={'schema':'gprme.execution_publication_diagnostics.v3','fresh_results_sha256':sha(fresh_path),'original_results_sha256':sha(original_path),'same_complete_support_pairs':final['same_complete_support_pairs'],'more_fractional_support_pairs':final['strictly_more_fractional_support_pairs'],'direct_late_full_timely_certificate_pairs':final['direct_late_full_timely_certificate_pairs'],'action_audit':final['primary_action_audit'],'hypothesis_decisions':result['hypothesis_decisions'],'interpretation':'Distinct frozen studies, never pooled. H1 passes in fresh study; H2 service preservation fails. No navigation or general generative superiority claim.'}
    (out/'diagnostics.json').write_text(json.dumps(diagnostics,indent=2)+'\n')
    (out/'diagnostics.tex').write_text('Fresh H1 is supported; fresh H2 is not supported. Original H1 failed and original H2 was not reached. The studies remain separate.\n')
    plot_data={'fresh_worlds':result['primary_compact_contrast']['worlds'],'fresh_primary_diff':result['primary_compact_contrast']['world_differences'],'study_contrasts':{'original':original['primary_compact_contrast'],'fresh':h},'fresh_generative':{phase:{v:{field:wm(data,phase,v,field) for field in ['completion','output_tokens','request_seconds']} for v in (['complete_compact','certificate_compact'] if phase=='primary' else ['complete_literal','complete_compact','certificate_compact'])} for phase in ['primary','generous']},'fresh_cpu':{phase:{v:{field:wm(data,phase,v,field,'conventional') for field in ['completion','upload_bytes']} for v in ['complete_compact','certificate_compact']} for phase in ['primary','generous']},'historical_control_means':{'primary_cpu':{v:mean(values(historical,'primary',v,controller='conventional')) for v in ['complete_compact','certificate_compact']},'priority_cpu':mean(r['completion'] for r in priority['records'] if r['phase']=='primary'),'cap6':{v:mean(values(historical,'nonbinding',v)) for v in ['complete_literal','complete_compact','complete_literal384']},'cap6_cpu':mean(values(historical,'nonbinding','complete_compact',controller='conventional'))}}
    (out/'figure_data.json').write_text(json.dumps(plot_data,indent=2)+'\n')
    ref=lambda p:{'path':str(p),'sha256':sha(p)}
    report={'schema':'gprme.execution_evidence_report.v3','results':ref(fresh_path),'original_results':ref(original_path),'original_report':ref(original_report_path),'priority_results':ref(priority_path),'fresh_summary':ref(bundle.parent/'report1/summary.json'),'pilot_results':fresh_cfg['pilot_results'],'reporter':ref(Path(__file__).resolve()),'observed_server_window':ref(bundle.parent/'server_window0.json'),'storyboard':original_report['storyboard'],'storyboard_study':'original','costs':costs,'macros':macros,'figure_data':ref(out/'figure_data.json'),'diagnostics':ref(out/'diagnostics.json'),'figures':{p.name:sha(p) for p in figures.iterdir()},'scope':'Integrate the separate completed fresh replication; preserve original outcomes, four omitted fresh controls and a previously fixed original episode. No new runs or changed hypothesis rules.'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'report':str(out/'report.json'),'figures':4,'fresh_calls':costs['requests'],'storyboard_original_seed':seed,'H1':macros['HOne'],'H2':macros['HTwo']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.bundle.resolve(),a.out.resolve())
