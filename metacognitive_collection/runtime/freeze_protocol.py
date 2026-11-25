"""Write the prospective local protocol after development, before evaluation."""
import hashlib
import json
import subprocess
import time
from pathlib import Path

def main():
    root=Path(__file__).resolve().parents[1]
    if (root/'preregistration.json').exists(): raise RuntimeError('Protocol already exists; do not overwrite')
    selection=json.loads((root/'development/selection.json').read_text())
    base=json.loads((root/'configs/frozen_base.json').read_text())
    threshold=selection['selected_filter']['bed_threshold']
    schedule=[]
    def add(condition,seeds,methods,changes=None,phase='stress'):
        schedule.append({'run_id':'eval_'+condition,'condition':condition,'seeds':seeds,'methods':methods,
                         'phase':phase,'bed_threshold':threshold,'config':dict(base,**(changes or {}))})
    add('primary','30000:30042','raw,aggregate,attributed,prose,shuffled,fixed,bed,bed_cost,bed_soft,bed_recent,gate_only,proposed,feedback',phase='evaluation')
    add('ablation','60000:60012','proposed,no_reopen,no_reserve,fixed_alarm,no_diagnostic,no_age,no_centering,feedback,fb_no_source,fb_no_common,fb_shuffled',phase='evaluation')
    stress={'nominal':{},'budget_half':{'budget_scale':.5},'budget_three_quarters':{'budget_scale':.75},
            'missing':{'missing':.2},'dependence':{'diagnostic_dependence':.5},'unseen':{'unrepresented':True},
            'unseen_explore':{'unrepresented':True,'exploration':.05},'combined':{'missing':.2,'budget_scale':.75},
            'repeated':{'repeated':True,'horizon':224,'energy':336,'bandwidth':336,'active':14},
            'no_floor':{'support_floor':0},'cadence_one':{'belief_period':1}}
    for name,changes in stress.items(): add(name,'50000:50006','proposed,attributed,bed_cost,bed_recent,feedback',changes)
    source=hashlib.sha256()
    for path in sorted((root/'src').glob('*.py')): source.update(path.name.encode());source.update(path.read_bytes())
    episodes=decisions=calls=0
    for task in schedule:
        lo,hi=map(int,task['seeds'].split(':'));n=(hi-lo)*4*len(task['methods'].split(','))
        episodes+=n;decisions+=n*task['config']['horizon'];calls+=n*((task['config']['horizon']-1)//task['config']['belief_period']+1)
    record={'frozen_unix':time.time(),'status':'Prospective local freeze, not a public registry',
            'implementation_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=root,text=True).strip(),
            'source_sha256':source.hexdigest(),'batch_size':48,'schedule':schedule,
            'model_file_sha256':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                for p in [root/'runtime/model_manifest.json',*sorted((root/'runtime/likelihoods').glob('*.json'))]},
            'expected':{'episodes':episodes,'decision_epochs':decisions,'rollout_generations':calls,'same_history_probe_generations':432},
            'file_sha256':{str(p.relative_to(root)):hashlib.sha256(p.read_bytes()).hexdigest()
                for directory in ('src','analysis','runtime','development') for p in sorted((root/directory).glob('*')) if p.is_file()},
            'primary_contrasts':[['attributed','aggregate'],['proposed','attributed'],['feedback','bed_cost'],['feedback','bed_recent'],['feedback','proposed']],
            'primary_outcome':'Mean state Brier over 24 post-event epochs; equal drift/false-report weight.',
            'bootstrap':{'samples':10000,'seed':7382,'unit':'independent world','primary_two_sided_alpha':.01},
            'randomization':{'sign_flips':20000,'seed':7383,'adjustment':'Holm across five corruption contrasts; secondary to effect intervals'},
            'specificity':{'regimes':['stable','world_change'],'margin':.02,'upper_bound_level':.995,'guards':10},
            'probe':{'source_method':'attributed','base_seeds':'30000:30012','regimes':'all four','relative_epochs':[4,12,20],
                     'formats':['attributed','aggregate','shuffled'],'scope':'Exploratory same-history forecast/action comparisons; average within world.'},
            'trace_rule':'Among drift worlds with faulty source A, nearest median feedback-minus-bed_recent post Brier; smallest seed breaks ties. Also show largest-effect (worst) case. First post-event D request, else largest maximum source residual in first 24 post-event epochs.'}
    (root/'preregistration.json').write_text(json.dumps(record,indent=2)+'\n')
    (root/'configs/evaluation_schedule.json').write_text(json.dumps(schedule,indent=2)+'\n')
    (root/'configs/result_catalog.json').write_text(json.dumps([{'run_id':t['run_id'],'condition':t['condition']} for t in schedule],indent=2)+'\n')
    print(json.dumps({'expected':record['expected'],'source_sha256':record['source_sha256'],'implementation_commit':record['implementation_commit']},indent=2))

if __name__=='__main__': main()
