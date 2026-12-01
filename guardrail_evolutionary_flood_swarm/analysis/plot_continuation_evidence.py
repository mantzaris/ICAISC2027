#!/usr/bin/env python3
"""Four native-size panels from closed development audit projections."""
import hashlib,json
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
p=ROOT/'data/manifests/fig_dev_continuation_panels.json';d=json.loads(p.read_text());evidence=json.loads((ROOT/'manuscript/continuation_evidence_provenance.json').read_text())
if sha(p)!=evidence['panel_data']['sha256']:raise ValueError('stale projected figure data')
plt.rcParams.update({'font.family':'DejaVu Sans','font.size':8,'axes.titlesize':9,'axes.labelsize':8,'xtick.labelsize':8,'ytick.labelsize':8,'legend.fontsize':8,'pdf.fonttype':42,'svg.fonttype':'none','axes.spines.top':False,'axes.spines.right':False})
fig,axes=plt.subplots(2,2,figsize=(4.803,4.45));fig.subplots_adjust(left=.13,right=.98,bottom=.10,top=.92,wspace=.55,hspace=.65)
blue='#306B98';orange='#BD6C37';gray='#707070'
a=axes[0,0];x=np.arange(2)
for offset,rev,col in [(-.17,'v3',gray),(.17,'v4',blue)]:
 vals=[r['completion'] for r in sorted(d['qualification'],key=lambda r:r['seed']) if r['revision']==rev];a.bar(x+offset,vals,.32,color=col,label=rev)
 for i,v in enumerate(vals):a.text(i+offset,v+.012,f'{v:.2f}',ha='center',fontsize=8)
a.set(xticks=x,xticklabels=['100','2001'],ylim=(0,.32),ylabel='Weighted completion',xlabel='Development world seed');a.set_title('A  Qualification revisions',loc='left');a.legend(frameon=False,loc='upper right',handlelength=1)
a=axes[0,1];labels=['D1 + spread','D2','D0','Deadline','D1','Slack'];vals=[r['mean_completion'] for r in d['classical']];y=np.arange(6);a.scatter(vals,y,color=[blue]+[gray]*5,s=23);a.set(yticks=y,yticklabels=labels,xlim=(.65,.90),xlabel='Mean completion (48 worlds)');a.invert_yaxis();a.set_title('B  Conventional tuning',loc='left');a.grid(axis='x',alpha=.2)
a=axes[1,0];x=np.arange(len(d['typed_mutation']));a.bar(x-.18,[v['eligible'] for v in d['typed_mutation']],.34,label='Eligible',color=blue);a.bar(x+.18,[v['unique'] for v in d['typed_mutation']],.34,label='Distinct',color=orange);a.axhline(8,color=blue,ls='--',lw=.8);a.axhline(4,color=orange,ls=':',lw=.9);a.set(xticks=x,xticklabels=[v['revision'] for v in d['typed_mutation']],ylim=(0,12.5),yticks=[0,4,8,12],ylabel='Typed proposals / 12',xlabel='Closed operator pilot');a.set_title('C  Four typed-edit pilots',loc='left');a.legend(frameon=False,loc='upper left',handlelength=.9,labelspacing=.25)
a=axes[1,1];x=np.arange(2)
for offset,mode,col in [(-.17,'direct',blue),(.17,'process',orange)]:
 vals=[next(r['valid_tasks'] for r in d['process'] if r['bodies']==n and r['mode']==mode) for n in [4,8]];a.bar(x+offset,vals,.32,label=mode.capitalize(),color=col)
 for i,v in enumerate(vals):a.text(i+offset,v+.35,str(v),ha='center',fontsize=8)
a.set(xticks=x,xticklabels=['4 bodies','8 bodies'],ylim=(0,16),yticks=[0,4,8,12,16],ylabel='Valid tasks / 16',xlabel='One case per mode');a.set_title('D  Fresh process runs',loc='left');a.legend(frameon=False,loc='upper right',handlelength=1)
fig.suptitle('Closed development evidence; no confirmatory effects',fontsize=10,y=.985)
outputs={}
for ext in ['pdf','png','svg']:
 out=ROOT/f'figures/fig_dev_continuation.{ext}';kwargs={'dpi':220}
 if ext=='pdf':kwargs['metadata']={'CreationDate':None,'ModDate':None}
 fig.savefig(out,**kwargs)
 if ext=='svg':out.write_text('\n'.join(line.rstrip() for line in out.read_text().splitlines())+'\n')
 outputs[str(out.relative_to(ROOT))]=sha(out)
plt.close(fig)
provenance={'confirmatory':False,'minimum_font_points':8,'native_width_inches':4.803,'panel_data':{'path':str(p.relative_to(ROOT)),'sha256':sha(p)},'input_sha256':evidence['input_sha256']|{'manuscript/continuation_evidence_provenance.json':sha(ROOT/'manuscript/continuation_evidence_provenance.json')},'outputs':outputs,'plot_source_sha256':sha(__file__),'plot_path':'analysis/plot_continuation_evidence.py','scope':'Development only; revision pairs are reused worlds, conventional points are training selection, three mutation pilots fail; v5 passes under emitter-controlled target coverage, process cases are single stochastic realizations.'}
(ROOT/'figures/fig_dev_continuation_provenance.json').write_text(json.dumps(provenance,indent=2)+'\n')
print('Four development panels exported at native manuscript width.')
