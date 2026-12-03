#!/usr/bin/env python3
"""Descriptive publication figures from a CLOSED independently audited study."""
import argparse,gzip,hashlib,json,math
from pathlib import Path
from statistics import mean,median
import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Circle,FancyArrowPatch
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
    fig.savefig(out/(name+'.pdf'),bbox_inches='tight');fig.savefig(out/(name+'.png'),dpi=180,bbox_inches='tight');plt.close(fig)

def build(bundle,out):
    cfg=read(bundle/'configuration.json');root=Path(cfg['run_root']);result=read(root/'analysis/results.json');pilot=read(cfg['pilot_results']['path'])
    assert result['status']=='all_declared_rows_independently_audited' and result['stage']=='evaluation'
    assert len(result['records'])==640 and len(pilot['records'])==120
    assert result['physical_costs']['requests']==464 and pilot['physical_costs']['requests']==78, 'inspect actual call count before using the fixed-count manuscript'
    priority_path=bundle.parent/'priority0/analysis/results.json';priority=read(priority_path)
    assert priority['status']=='all_64_controls_independently_audited' and priority['main_results_sha256']==sha(root/'analysis/results.json')
    out.mkdir(parents=True);data=result['records'];summary=result['summary'];figures=out/'figures';figures.mkdir()
    # Storyboard case is fixed by protocol; never search for a favorable seed.
    seed=min(r['world_seed'] for r in data)
    example={v:next(r for r in data if r['phase']=='primary' and r['controller']=='generative' and r['world_seed']==seed and r['generation_repeat']==0 and r['variant']==v) for v in ('complete_compact','certificate_compact')}
    scenario=cfg['world_registry']['worlds'][example['complete_compact']['world_id']];world=scenario['world'];deadline=scenario['uplink']['deadline']
    trace={v:{'events':rows(Path(r['directory'])/'events.jsonl.gz'),'network':rows(Path(r['directory'])/'network_events.jsonl.gz')} for v,r in example.items()}
    fig=plt.figure(figsize=(6.5,3.8));gs=fig.add_gridspec(2,3,height_ratios=[.8,1.3],hspace=.6,wspace=.25)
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
    fig.text(.5,.565,'G: gateway   P: primary   S: standby   dots: physical sensors',ha='center',fontsize=9)
    ax=fig.add_subplot(gs[1,:]);story={}
    for y,(variant,r) in enumerate(example.items()):
        e=trace[variant]['events'];n=trace[variant]['network'];color=BLUE if y==0 else ORANGE
        wires={x['message']:x for x in e if x['kind']=='resilience_wire' and x['time']>=12 and x['receiver']=='g0' and x['payload']['kind']=='evidence'}
        queued=[x for x in n if x['kind']=='message_queued' and x['message'] in wires];delivered=[x for x in n if x['kind']=='message_delivered' and x['message'] in wires]
        admit=[x['time'] for x in e if x['kind']=='plan_admitted'];queue=min((q['time'] for q in queued),default=None);arrival=max((d['time'] for d in delivered),default=None)
        if queue is not None:ax.barh(y,queue-12,left=12,height=.22,color=color,alpha=.25);ax.barh(y,(arrival or 40)-queue,left=queue,height=.22,color=color,alpha=.8)
        ax.scatter([12],[y],color=color,s=25)
        if arrival is not None:ax.scatter([arrival],[y],color=color,s=55,marker='o');ax.text(arrival+.35,y+.16,f'{arrival:.1f}s',fontsize=9,color=color)
        else:ax.text(30,y,'no delivered upload',fontsize=9,color=RED)
        ax.text(10.4,y-.26,f"{r['selected_records']} records; {r['upload_bytes']} bytes; service {r['completion']:.0%}",fontsize=9,color=color)
        story[variant]={'selected_ids':r['final_selected_ids'],'complete_mask':r['complete_mask'],'queue_time':queue,'delivery_time':arrival,'admission_time':admit,'service':r['completion'],'bytes':r['upload_bytes'],'fragments':r['upload_fragments'],'wire_response':r['wire_response']}
    ax.axvline(deadline,color=RED,ls='--',lw=1.3,label=f'task deadline {deadline:g}s');ax.set_yticks([0,1],['Complete','Certificate']);ax.invert_yaxis();ax.set(xlim=(10,40),ylim=(1.65,-.65),xlabel='Simulation time (s)')
    ax.set_title('D  Actual model decision and physical delivery',loc='left',fontsize=10);ax.legend(loc='lower right',fontsize=9);clean(ax)
    save(fig,figures,'01_storyboard')
    # Full factorial and all independent worlds.
    fig,axes=plt.subplots(1,3,figsize=(6.5,2.9),gridspec_kw={'width_ratios':[1,1.3,1]},layout='constrained')
    variants=['complete_literal','certificate_literal','complete_compact','certificate_compact']
    ax=axes[0];x=np.array([0,1,2.5,3.5]);bars=[mean(values(data,'primary',v)) for v in variants]
    ax.bar(x,bars,color=[BLUE,ORANGE,BLUE,ORANGE],width=.85)
    ax.set_xticks([.5,3],['Literal','Compact']);ax.set(ylim=(0,1),ylabel='Delivered weighted service');ax.set_title('A  Same-interface\ncomparisons',loc='left',fontsize=9)
    ax.plot([],[],lw=6,color=BLUE,label='Complete');ax.plot([],[],lw=6,color=ORANGE,label='Certificate');ax.legend(fontsize=9,loc='upper left');clean(ax)
    ax=axes[1];diff=result['primary_compact_contrast']['world_differences'];ax.axhline(0,color=GRAY,lw=1);ax.axhline(.05,color=RED,ls='--',lw=1)
    ax.scatter(range(1,len(diff)+1),diff,s=18,color=ORANGE);ax.set(xlabel='World in seed order',ylabel='Certificate − complete',ylim=(-1,1));ax.set_title('B  Every world\n(compact interface)',loc='left',fontsize=9);clean(ax)
    ax=axes[2]
    for v,color in [('complete_compact',BLUE),('certificate_compact',ORANGE)]:
        vals=[]
        for dl in (24,26,28):
            subset=[r['completion'] for r in data if r['phase']=='primary' and r['controller']=='generative' and r['variant']==v and cfg['world_registry']['worlds'][r['world_id']]['uplink']['deadline']==dl]
            vals.append(mean(subset))
        ax.plot([24,26,28],vals,'o-',color=color,label=v)
    ax.set(ylim=(0,1),xlabel='Deadline (s)',ylabel='Mean delivered service');ax.set_xticks([24,26,28]);ax.set_title('C  Prespecified\ndeadline range',loc='left',fontsize=9);clean(ax)
    save(fig,figures,'02_service')
    # Costs: same full-selector inputs; full sensor records on radio.
    fig,axes=plt.subplots(1,3,figsize=(6.5,2.9),layout='constrained')
    for ax,field,title,ylabel in zip(axes[:2],['output_tokens','request_seconds'],['A  Generated\noutput','B  Measured\nmodel latency'],['Output tokens','Seconds']):
        a=values(data,'generous','complete_literal',field);b=values(data,'generous','complete_compact',field)
        for left,right in zip(a,b):ax.plot([0,1],[left,right],color=GRAY,alpha=.2,lw=.8)
        ax.scatter(np.zeros(len(a)),a,s=12,color=BLUE,alpha=.6);ax.scatter(np.ones(len(b)),b,s=12,color=TEAL,alpha=.6)
        ax.plot([0,1],[mean(a),mean(b)],color='black',marker='D',lw=2,ms=5)
        ax.set_xticks([0,1],['Literal','Compact']);ax.set(xlim=(-.3,1.3),ylabel=ylabel);ax.set_title(title,loc='left',fontsize=9);clean(ax)
    ax=axes[2]
    for i,v in enumerate(('complete_compact','certificate_compact')):
        vals=values(data,'primary',v,'upload_bytes');ax.bar(i,mean(vals),color=[BLUE,ORANGE][i]);ax.scatter(np.repeat(i,len(vals)),vals,s=7,color='black',alpha=.25)
    ax.set_xticks([0,1],['Complete','Certificate'],rotation=20);ax.tick_params(axis='x',labelsize=10);ax.set(ylabel='Physical upload bytes');ax.set_title('C  Authentic\nradio payload',loc='left',fontsize=9);clean(ax)
    save(fig,figures,'03_costs')
    fig,axes=plt.subplots(2,2,figsize=(6.5,4.9),layout='constrained')
    ax=axes[0,0];x=np.arange(2)
    for j,(c,color) in enumerate([('generative',TEAL),('conventional',GRAY)]):
        vals=[mean(values(data,'generous',v,controller=c)) for v in ('complete_compact','certificate_compact')];ax.bar(x+(.18 if j else -.18),vals,width=.34,color=color,label=c.title())
    ax.set_xticks(x,['Complete','Certificate']);ax.set(ylabel='Delivered service',ylim=(0,1.05));ax.set_title('A  Generous link',loc='left',fontsize=10);ax.legend(fontsize=8,ncol=2,loc='lower left');clean(ax)
    ax=axes[0,1];vs=['complete_literal','complete_compact','complete_literal384'];vals=[mean(values(data,'nonbinding',v)) for v in vs]+[mean(values(data,'nonbinding','complete_compact',controller='conventional'))]
    ax.bar(range(4),vals,color=[BLUE,TEAL,BLUE,GRAY]);ax.set_xticks(range(4),['Literal\n192','Compact\n192','Literal\n384','CPU']);ax.set(ylim=(0,1.05),ylabel='Delivered service');ax.tick_params(axis='x',labelsize=9);ax.set_title('B  Nonbinding capacity (cap 6)',loc='left',fontsize=10);clean(ax)
    ax=axes[1,0];a=values(data,'cap2','complete_compact');b=values(data,'cap2','certificate_compact')
    for l,r in zip(a,b):ax.plot([0,1],[l,r],color=GRAY,alpha=.25)
    ax.scatter(np.zeros(len(a)),a,color=BLUE,s=18);ax.scatter(np.ones(len(b)),b,color=ORANGE,s=18);ax.set_xticks([0,1],['Complete','Certificate']);ax.set(xlim=(-.3,1.3),ylim=(0,1.05),ylabel='Delivered service');ax.set_title('C  Cap 2 selection control',loc='left',fontsize=10);clean(ax)
    ax=axes[1,1];cs=[result['primary_compact_contrast'],result['primary_literal_contrast'],result['conventional_radio_contrast'],priority['summary']['primary']['comparisons']['complete_compact|conventional']]
    for i,c in enumerate(cs):
        lo,hi=c['ci95_percentile'];ax.errorbar(c['mean'],i,xerr=[[c['mean']-lo],[hi-c['mean']]],fmt='o',color=[ORANGE,BLUE,GRAY,TEAL][i],capsize=3)
    ax.axvline(0,color=GRAY);ax.axvline(.05,color=RED,ls='--');ax.set_yticks(range(4),['Cert. compact','Cert. literal','Cert. CPU','Priority CPU']);ax.invert_yaxis();ax.set(xlabel='Service gain vs. complete bundle');ax.set_title('D  Paired world contrasts',loc='left',fontsize=10);ax.tick_params(axis='y',labelsize=9);ax.xaxis.label.set_size(9);ax.grid(axis='x',alpha=.18)
    save(fig,figures,'04_controls')
    # Exact macro values and trace manifest, kept separate from presentation prose.
    def pct(x):return f'{100*x:.1f}'
    def number(x):return f'{x:.2f}'
    def ci(c):return '['+pct(c['ci95_percentile'][0])+', '+pct(c['ci95_percentile'][1])+']'
    names={'JointLiteral':'complete_literal','MinLiteral':'certificate_literal','JointCompact':'complete_compact','MinCompact':'certificate_compact'}
    macros={}
    for name,v in names.items():macros[name]=pct(mean(values(data,'primary',v)))
    h=result['primary_compact_contrast'];l=result['primary_literal_contrast'];c=result['conventional_radio_contrast']
    macros.update(CompactGain=pct(h['mean']),CompactCI=ci(h),CompactLower=pct(h['one_sided_95_lower']),LiteralGain=pct(l['mean']),LiteralCI=ci(l),ConventionalGain=pct(c['mean']),ConventionalCI=ci(c),
        TokenSaving=pct(result['encoding_token_reduction']['mean']),TokenSavingCI=ci(result['encoding_token_reduction']),
        EncodingService=pct(result['encoding_generous_service_difference']['mean']),EncodingServiceCI=ci(result['encoding_generous_service_difference']),
        LatencySaving=number(result['encoding_latency_saving_seconds']['mean']),
        JointTokens=number(mean(values(data,'generous','complete_literal','output_tokens'))),CompactTokens=number(mean(values(data,'generous','complete_compact','output_tokens'))),
        JointLatency=number(mean(values(data,'generous','complete_literal','request_seconds'))),CompactLatency=number(mean(values(data,'generous','complete_compact','request_seconds'))),
        JointBytes=number(mean(values(data,'primary','complete_compact','upload_bytes'))),MinBytes=number(mean(values(data,'primary','certificate_compact','upload_bytes'))),
        Exposure=pct(result['mechanism_exposure']),Admission=pct(result['admitted_fraction']),
        HOne='supported' if result['hypothesis_decisions']['H1_compact_certificate_gain_over_0_05'] else 'not supported',
        HTwo=('not reached under the prespecified hierarchy' if not result['hypothesis_decisions']['H1_compact_certificate_gain_over_0_05'] else ('supported' if result['hypothesis_decisions']['H2_compact_output_saving_over_0_20_without_service_loss'] else 'not supported')),
        PilotAdmission=pct(pilot['admitted_fraction']),PilotExposure=pct(pilot['mechanism_exposure']))
    for name,v in [('GenerousJoint','complete_compact'),('GenerousMin','certificate_compact')]:
        macros[name]=pct(mean(values(data,'generous',v)));macros[name+'CPU']=pct(mean(values(data,'generous',v,controller='conventional')))
    for name,v in [('CapSixLiteral','complete_literal'),('CapSixCompact','complete_compact'),('CapSixLarge','complete_literal384')]:macros[name]=pct(mean(values(data,'nonbinding',v)))
    macros['CapSixCPU']=pct(mean(values(data,'nonbinding','complete_compact',controller='conventional')))
    allruns=data+pilot['records'];assert all(r['measured_gpu_energy_joules'] is not None for r in allruns if r['controller']=='generative')
    costs={k:sum(r['costs'].get(k,0.) for r in allruns) for k in ('requests','gpu_seconds','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
    costs['gpu_energy_joules']=sum(r['measured_gpu_energy_joules'] or 0 for r in allruns)
    physical_files=[p for b in (bundle,Path(cfg['pilot_results']['path']).parents[2]) for p in (b/'measurements').rglob('*') if p.is_file()]
    costs['physical_files']=len(physical_files);costs['physical_bytes']=sum(p.stat().st_size for p in physical_files)
    window_path=bundle.parent/'server_window0.json';window=read(window_path)
    assert window['owned_server_processes_stopped'] and window['observed_counters_monotone']
    macros.update(ServerHours=number(window['observed_window_seconds']/3600),ServerEnergyMJ=number(window['board_energy_joules']/1e6),PeakVRAMGiB=number(window['sampled_peak_vram_bytes']/2**30))
    macros.update(Calls=str(int(costs['requests'])),InputTokens=f"{int(costs['input_tokens']):,}",OutputTokens=f"{int(costs['output_tokens']):,}",GPUHours=number(costs['gpu_seconds']/3600),EnergyMJ=number(costs['gpu_energy_joules']/1e6),StorageMiB=f"{costs['physical_bytes']/2**20:.1f}",
        Truncations=str(sum(r['truncated'] for r in data)),PilotTruncations=str(sum(r['truncated'] for r in pilot['records'])),
        StorySeed=str(seed),StoryDeadline=str(int(deadline)),StoryJointService=pct(example['complete_compact']['completion']),StoryMinService=pct(example['certificate_compact']['completion']))
    (out/'numbers.tex').write_text('\n'.join('\\newcommand{\\'+k+'}{'+v+'}' for k,v in macros.items())+'\n')
    report={'schema':'gprme.execution_evidence_report.v1','results':{'path':str(root/'analysis/results.json'),'sha256':sha(root/'analysis/results.json')},
        'pilot_results':cfg['pilot_results'],'priority_results':{'path':str(priority_path),'sha256':sha(priority_path)},'reporter':{'path':str(Path(__file__).resolve()),'sha256':sha(__file__)},'observed_server_window':{'path':str(window_path),'sha256':sha(window_path)},'storyboard':{'seed':seed,'regime':scenario['regime'],'generation_repeat':0,'deadline':deadline,'cases':story},
        'costs':costs,'macros':macros,'figures':{p.name:sha(p) for p in figures.iterdir()},'scope':'Descriptive reporting of closed frozen results; no changed outcomes or hypothesis rules.'}
    (out/'report.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps({'report':str(out/'report.json'),'figures':4,'storyboard_seed':seed,'calls':costs['requests']}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();build(a.bundle,a.out)
