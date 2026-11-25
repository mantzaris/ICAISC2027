"""Final prospective development extension, before any held-out evaluation."""
import json
from pathlib import Path
import torch
from src.model import GenerativeModel
from runtime.run_suite import execute

def main():
    root=Path(__file__).resolve().parents[1]
    base=json.loads((root/'configs/frozen_base.json').read_text())
    tasks=[{'run_id':'dev_feedback_reference','methods':'bed_recent','config':base,'seeds':'12000:12012'}]
    for beta,gamma in [(0,4),(2,0),(2,4),(6,0),(6,4)]:
        tasks.append({'run_id':f'dev_feedback_b{beta}_g{gamma}','methods':'feedback','seeds':'12000:12012',
                      'config':dict(base,feedback_beta=beta,feedback_gamma=gamma)})
    (root/'development/feedback_schedule.json').write_text(json.dumps(tasks,indent=2)+'\n')
    model=GenerativeModel(root,max_sequences=48);model.build_likelihood_table('numeric')
    scores=[]
    for task in tasks:
        execute(model,task,batch_size=48)
        grouped={}
        for path in (root/'runs'/task['run_id']).glob('*/summary.json'):
            row=json.loads(path.read_text());grouped.setdefault(row['regime'],[]).append(row['post_brier'])
        means={k:torch.tensor(v,device='cuda').mean().item() for k,v in grouped.items()}
        scores.append({'task':task,'means':means,'corruption':(means['drift']+means['false_reports'])/2})
    reference=scores[0]['means']
    candidates=scores[1:]
    for row in candidates:
        row['guard_violation']=max(0,*[row['means'][r]-reference[r]-.02 for r in ('stable','world_change')])
    candidates.sort(key=lambda r:(r['guard_violation']>0,r['guard_violation'],r['corruption'],r['task']['run_id']))
    result={'reference':scores[0],'selected':candidates[0],'candidates':candidates,
            'rule':'Minimize corrupted error subject to +.02 stable and genuine-change mean guards versus BED recent; otherwise minimize guard violation first.',
            'scope':'Development only. All final evaluation seeds remain unopened.'}
    (root/'development/feedback_selection.json').write_text(json.dumps(result,indent=2)+'\n')
    (root/'configs/frozen_base.json').write_text(json.dumps(candidates[0]['task']['config'],indent=2)+'\n')
    print(json.dumps({'event':'feedback_development_selected',**result}),flush=True)

if __name__=='__main__': main()
