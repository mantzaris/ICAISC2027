"""Run a declared suite while retaining one frozen model on the GPU."""
import argparse
import gzip
import hashlib
import json
import platform
import random
import shutil
import time
from dataclasses import replace
from pathlib import Path
import torch
from src.config import ALL_METHODS, REGIMES, Scenario
from src.model import GenerativeModel
from src.runner import parse_seeds, run_batch, source_hash
from src.telemetry import Telemetry


def execute(model, task, phase='development', batch_size=32):
    root=model.root
    config=Scenario(**task.get('config',{}))
    if set(task['methods'].split(','))-set(ALL_METHODS): raise ValueError('Unknown method')
    arguments={'run_id':task['run_id'],'phase':phase,'seeds':task['seeds'],
               'regimes':task.get('regimes',','.join(REGIMES)),'methods':task['methods'],
               'likelihood_mode':'numeric','batch_episodes':batch_size,'compiled':True,
               'decode_offset':task.get('decode_offset',0),'bed_threshold':task.get('bed_threshold',.02)}
    run_dir=root/'runs'/task['run_id']
    run_dir.mkdir(parents=True,exist_ok=True)
    manifest={'arguments':arguments,'source_sha256':source_hash(root),'config':config.to_dict(),
              'python':platform.python_version(),'torch':torch.__version__,'model':model.manifest,
              'likelihood':model.table_manifest,'started_unix':time.time(),'shared_model_process':True}
    path=run_dir/'manifest.json'
    if path.exists():
        old=json.loads(path.read_text())
        for field in ('source_sha256','arguments','config'):
            if old[field]!=manifest[field]: raise RuntimeError(f'Cannot change existing run: {task["run_id"]}, {field}')
        if (run_dir/'complete.json').exists(): return
    snapshot=run_dir/'source_snapshot'
    snapshot.mkdir(exist_ok=True)
    for f in (root/'src').glob('*.py'): shutil.copy2(f,snapshot/f.name)
    path.write_text(json.dumps(manifest,indent=2)+'\n')
    specs=[(seed+REGIMES.index(regime)*100000,regime,method)
           for seed in parse_seeds(arguments['seeds']) for regime in arguments['regimes'].split(',')
           for method in arguments['methods'].split(',')]
    random.Random(6841).shuffle(specs)
    telemetry=Telemetry(run_dir/'telemetry.jsonl').start()
    try:
        for start in range(0,len(specs),batch_size):
            run_batch(model,specs[start:start+batch_size],config,run_dir,None,
                      arguments['decode_offset'],arguments['bed_threshold'])
        (run_dir/'complete.json').write_text(json.dumps({'episodes':len(specs),'completed_unix':time.time()})+'\n')
    finally:
        telemetry.close()
    print(json.dumps({'event':'suite_task_complete','run_id':task['run_id'],'episodes':len(specs)}),flush=True)


def calibrate_gate(root,run_id):
    values=[]
    for folder in sorted((root/'runs'/run_id).glob('stable_*_attributed')):
        with gzip.open(folder/'agent.jsonl.gz','rt') as stream:
            for line in stream:
                row=json.loads(line)
                if row['epoch']>=4: values.append(row['trace']['source_excess_error'])
    x=torch.tensor(values,device='cuda').max(1).values
    threshold=float(torch.quantile(x,.95).clamp(0,.95).item())
    result={'source_run':run_id,'rule':'95th percentile of maximum source excess error; stable attributed arm, epochs >=4',
            'kappa':threshold,'epochs':len(values),'statistical_test':False}
    (root/'development/gate_calibration.json').write_text(json.dumps(result,indent=2)+'\n')
    return threshold


def select_development(root,tasks):
    scores={}
    for task in tasks:
        groups={}
        for path in (root/'runs'/task['run_id']).glob('*/summary.json'):
            row=json.loads(path.read_text())
            groups.setdefault((row['method'],row['regime']),[]).append(row['post_brier'])
        scores[task['run_id']]={f'{m}:{r}':float(torch.tensor(v,device='cuda').mean().item()) for (m,r),v in groups.items()}
    baseline=scores['dev_core_v5']
    proposals=[]
    for task in tasks:
        if not task['run_id'].startswith('dev_gate_'): continue
        s=scores[task['run_id']]
        loss=(s['proposed:drift']+s['proposed:false_reports'])/2
        violations=[max(0,s[f'proposed:{r}']-baseline[f'attributed:{r}']-.02) for r in ('stable','world_change')]
        proposals.append({'task':task,'corruption_brier':loss,'guard_violation':max(violations)})
    proposals.sort(key=lambda x:(x['guard_violation']>0,x['guard_violation'],x['corruption_brier'],x['task']['run_id']))
    filters=[task for task in tasks if task['run_id'].startswith('dev_filter_')]
    filters.sort(key=lambda t:(sum(scores[t['run_id']].values())/len(scores[t['run_id']]),t['bed_threshold']))
    recent=[task for task in tasks if task['run_id'].startswith('dev_recent_')]
    recent.sort(key=lambda t:(sum(scores[t['run_id']].values())/len(scores[t['run_id']]),t['config']['bed_half_life']))
    gates=[]
    for path in (root/'runs'/proposals[0]['task']['run_id']).glob('*/agent.jsonl.gz'):
        with gzip.open(path,'rt') as stream:
            gates.extend(json.loads(line)['trace']['gate'] for line in stream)
    fixed_gate=float(torch.tensor(gates,device='cuda').mean().item())
    result={'selected_proposal':proposals[0],'selected_filter':filters[0], 'all_proposals':proposals,
            'selected_recent':recent[0],'fixed_gate':fixed_gate,
            'scores':scores,'selection_time_unix':time.time(),
            'scope':'Development only; no evaluation seeds have been run.'}
    (root/'development/selection.json').write_text(json.dumps(result,indent=2)+'\n')
    frozen=dict(proposals[0]['task']['config'],bed_half_life=recent[0]['config']['bed_half_life'],fixed_gate=fixed_gate)
    (root/'configs/frozen_base.json').write_text(json.dumps(Scenario(**frozen).to_dict(),indent=2)+'\n')
    print(json.dumps({'event':'development_selection','proposal':proposals[0],'bed_threshold':filters[0]['bed_threshold']}),flush=True)


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--development',action='store_true')
    parser.add_argument('--schedule')
    parser.add_argument('--batch-size',type=int,default=32)
    args=parser.parse_args()
    root=Path(__file__).resolve().parents[1]
    (root/'development').mkdir(exist_ok=True)
    (root/'configs').mkdir(exist_ok=True)
    model=GenerativeModel(root,max_sequences=args.batch_size)
    model.build_likelihood_table('numeric')
    if args.development:
        tasks=[{'run_id':'dev_core_v5','seeds':'12000:12012','methods':'aggregate,attributed,bed_soft,gate_only'}]
        execute(model,tasks[0],batch_size=args.batch_size)
        kappa=calibrate_gate(root,tasks[0]['run_id'])
        for half in (4,8):
            for weight in (.5,1,2):
                tasks.append({'run_id':f'dev_gate_v5_h{half}_w{weight:g}','seeds':'12000:12012','methods':'proposed',
                              'config':{'half_life':half,'diagnostic_weight':weight,'gate_threshold':kappa}})
        for threshold in (.02,.1,.3,.7):
            tasks.append({'run_id':f'dev_filter_v5_{threshold:g}','seeds':'12000:12012','methods':'bed_cost','bed_threshold':threshold})
        for half in (4,8):
            tasks.append({'run_id':f'dev_recent_v5_h{half}','seeds':'12000:12012','methods':'bed_recent','config':{'bed_half_life':half}})
        (root/'development/schedule.json').write_text(json.dumps(tasks,indent=2)+'\n')
        for task in tasks[1:]: execute(model,task,batch_size=args.batch_size)
        select_development(root,tasks)
    else:
        schedule=json.loads(Path(args.schedule).read_text())
        protocol=json.loads((root/'preregistration.json').read_text())
        if source_hash(root)!=protocol['source_sha256']: raise RuntimeError('Implementation differs from frozen protocol')
        if schedule!=protocol['schedule']: raise RuntimeError('Schedule differs from frozen protocol')
        if args.batch_size!=protocol['batch_size']: raise RuntimeError('Batch size differs from frozen protocol')
        for relative,digest in protocol['model_file_sha256'].items():
            if hashlib.sha256((root/relative).read_bytes()).hexdigest()!=digest:
                raise RuntimeError(f'Frozen model metadata or probability table differs: {relative}')
        for task in schedule: execute(model,task,phase=task.get('phase','evaluation'),batch_size=args.batch_size)

if __name__=='__main__': main()
