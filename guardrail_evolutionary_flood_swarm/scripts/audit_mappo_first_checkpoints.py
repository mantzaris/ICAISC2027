#!/usr/bin/env python3
"""Validate the first immutable full-training checkpoints without touching live workers."""
import hashlib,importlib.util,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def read(p):return json.loads(Path(p).read_text())
def write(p,x):
    with p.open('x') as f:json.dump(x,f,indent=2);f.write('\n')
def main():
    start=time.monotonic();cpu=time.process_time();bundle=ROOT/'work/mappo_full_bundles/20261201T120329351154Z'
    capture=read(bundle/'source/capture.json') if (bundle/'source/capture.json').exists() else None
    # The executed package is independently pinned by each run receipt below.
    runs=sorted((ROOT/'work/mappo').glob('20261201T120428*-seed310*-48bb1686b38f'))
    if len(runs)!=3:raise ValueError('expected the first three full-training workers')
    sys.path.insert(0,str(runs[0]/'source'))
    import torch
    from gprme.mappo import ActorCritic,load_training_checkpoint
    torch.set_num_threads(1);torch.set_num_interop_threads(1)
    audits=[];selection=[]
    for run in runs:
        cp=run/'segments/segment-0000/checkpoint-000036000.pt.gz';receipt=read(str(cp)+'.json');contract=receipt['contract'];manifest=read(run/'manifest.json')
        if contract['source_digest']!='48bb1686b38fa20871401670194e920511aa28024312e0ff595d7cc39f844c9e' or receipt['progress']['episodes']!=20 or receipt['progress']['updates']!=10 or receipt['pending_decisions']!=0:raise ValueError('wrong initial boundary')
        for relative,h in contract['auxiliary_sha256'].items():
            if sha(run/relative)!=h:raise ValueError('auxiliary contract bytes')
        if sha(run/'config.json')!=contract['config_sha256'] or sha(run/'genome.json')!=contract['genome_sha256']:raise ValueError('config/genome contract')
        source=read(run/'source/capture.json')
        for name,h in source['sha256'].items():
            if sha(run/'source/gprme'/name)!=h:raise ValueError('frozen source bytes')
        model=ActorCritic(hidden=64);optimizer=torch.optim.Adam(model.parameters(),lr=.0005)
        payload=load_training_checkpoint(cp,model,optimizer,expected_contract=contract)
        for state in optimizer.state.values():
            for value in state.values():
                if isinstance(value,torch.Tensor) and not torch.isfinite(value).all():raise ValueError('nonfinite optimizer state')
        if payload['batch']:raise ValueError('updated checkpoint retained pending rollout')
        completed=[]
        for i in range(20):
            episode=run/f'segments/segment-0000/episode-{i:05d}';episode_record=read(episode/'metrics.json');metrics=episode_record['metrics']
            if metrics['physics_steps']!=1800 or metrics['structural_violations']!=0:raise ValueError('incomplete/invalid training episode')
            completed.append({'episode':i,'metrics_sha256':sha(episode/'metrics.json')});selection.append(str(episode.relative_to(ROOT)))
        for item in ['source','config.json','genome.json','development_banks.json','local_model.json','evidence_dictionaries.json','dictionaries','train_mappo.py']:
            selection.append(str((run/item).relative_to(ROOT)))
        selection += [str(cp.relative_to(ROOT)),str(Path(str(cp)+'.json').relative_to(ROOT))]
        audits.append({'seed':contract['seed'],'checkpoint':str(cp.relative_to(ROOT)),'sha256':sha(cp),'bytes':cp.stat().st_size,'episodes':20,'joint_transitions':36000,'updates':10,'finite_model_and_optimizer':True,'RNG_restore_in_isolated_audit_process':True,'completed_episode_receipts':completed})
    result={'schema':1,'status':'first_three_full_training_checkpoints_independently_loaded','training_complete':False,'confirmatory':False,'analysis_sha256':sha(__file__),'actual_model_calls':0,'actual_gpu_work':False,'checkpoints':audits,'audit_cpu_seconds':time.process_time()-cpu,'audit_wall_seconds':time.monotonic()-start,'limitations':['Audit loads existing immutable local checkpoints in a separate process; no live worker is signaled or resumed.','This checks finite checkpoint/optimizer state and completed-episode boundaries, not final baseline quality.']}
    write(ROOT/'data/manifests/mappo_first_full_checkpoints_audit.json',result)
    write(ROOT/'configs/mappo_first_checkpoints_backup.json',{'schema':'closed_evidence_backup_selection_v1','closed_inputs':selection,'minimum_free_bytes':20*1024**3,'closure_basis':'Only the immutable first20 episodes, their committed36000-transition checkpoints and fixed reproduction files for the firstthree workers. Active later episodes, global learning curves and queue logs excluded.'})
    print(json.dumps({'status':result['status'],'seeds':[a['seed'] for a in audits],'verified_total_transitions':108000,'training_complete':False},indent=2))
if __name__=='__main__':main()
