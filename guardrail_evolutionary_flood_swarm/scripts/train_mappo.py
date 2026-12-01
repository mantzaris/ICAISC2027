#!/usr/bin/env python3
"""Measured on-policy training; source-frozen, append-only, no held-out access."""
import argparse
from datetime import datetime,timezone
import gzip
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

PROJECT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def write(p,v):
    with p.open('x') as f:
        json.dump(v,f,indent=2,allow_nan=False);f.write('\n');f.flush();os.fsync(f.fileno())

def main():
    p=argparse.ArgumentParser();p.add_argument('--execute',action='store_true');p.add_argument('--pilot',action='store_true')
    p.add_argument('--seed',type=int,default=3100);p.add_argument('--threads',type=int,default=1)
    args=p.parse_args()
    if not args.execute:raise SystemExit('Use --execute for the registered development run')
    if not 1<=args.threads<=4:raise ValueError('1–4 CPU threads')
    os.environ['CUDA_VISIBLE_DEVICES']='';os.environ['PYTHONDONTWRITEBYTECODE']='1'
    cfg=json.loads((PROJECT/'configs/mappo_development.json').read_text())
    if args.seed not in cfg['training_seeds']:raise ValueError('unregistered training seed')
    if args.pilot and args.seed!=cfg['pilot_seed']:raise ValueError('unregistered pilot seed')
    genome=json.loads((PROJECT/'configs/pilot_genome.json').read_text())
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    out=PROJECT/'work/mappo'/f'{stamp}-seed{args.seed}';out.mkdir(parents=True)
    import importlib.util
    helper_spec=importlib.util.spec_from_file_location('_source_bundle',PROJECT/'src/gprme/source_bundle.py')
    helper=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(helper)
    copied=helper.capture_source(PROJECT,out/'source')
    source={'src/gprme/'+name:value for name,value in copied.items()}
    for rel in ('scripts/train_mappo.py','configs/mappo_development.json'):source[rel]=sha(PROJECT/rel)
    digest=hashlib.sha256(json.dumps(source,sort_keys=True).encode()).hexdigest()
    shutil.copyfile(__file__,out/'train_mappo.py');sys.path.insert(0,str(out/'source'))
    import numpy as np
    import torch
    from gprme.engine import Engine
    from gprme.world import development_world
    from gprme.serving import FixtureBackend
    from gprme.mappo import ActorCritic,MAPPOController,encode_context,finish_trajectory,ppo_update
    from gprme.evidence import DurableRecords
    from gprme.prompting import RuntimePromptCounter
    from transformers import AutoTokenizer
    model_manifest=json.loads((PROJECT/'data/manifests/local_model.json').read_text())
    tokenizer=AutoTokenizer.from_pretrained(model_manifest['local_path'],revision=model_manifest['tokenizer_revision'],local_files_only=True)
    context_counter=RuntimePromptCounter(tokenizer,genome,model_manifest['tokenizer_revision'])
    torch.set_num_threads(args.threads);torch.manual_seed(args.seed);np.random.seed(args.seed)
    model=ActorCritic(cfg['hidden']);optimizer=torch.optim.Adam(model.parameters(),lr=cfg['learning_rate'],eps=1e-5)
    target=cfg['implementation_pilot_joint_transitions'] if args.pilot else cfg['joint_transitions_per_seed']
    write(out/'manifest.json',{'source':source,'source_digest':digest,'config':cfg,'seed':args.seed,'genome':genome,
        'target_joint_transitions':target,'device':'cpu','threads':args.threads,'torch':torch.__version__,
        'cuda_visible_devices':'','pilot':args.pilot,'status':'started','utc':stamp,'context_counter_id':context_counter.contract_id})
    curve=DurableRecords(out/'learning_curve.jsonl');batch=[];episodes=0;steps=0;updates=0
    started=time.monotonic();cpu_start=time.process_time();summary=[]
    print(json.dumps({'event':'started','directory':str(out),'target_joint_transitions':target}),flush=True)
    try:
        while steps<target:
            seed=cfg['training_world_seeds'][episodes%len(cfg['training_world_seeds'])]
            regime=cfg['regimes'][episodes%len(cfg['regimes'])]
            d=out/f'episode-{episodes:05}';d.mkdir()
            policy=MAPPOController(model,genome['roles'],seed=args.seed*100000+episodes)
            backend=FixtureBackend(policy.decide);backend.name='MAPPO'
            engine=Engine(development_world(seed,cfg['bodies'],regime),backend,genome=genome,journal=d/'credits.jsonl',context_token_counter=context_counter)
            # The centralized training signal is created only in this collector.
            def central():
                vectors=np.stack([encode_context(engine.actor_context(a)) for a in engine.agents.values() if a.alive])
                reward=sum(t.weight for t in engine.world.tasks if t.id in engine.completed)/sum(t.weight for t in engine.world.tasks)
                return np.concatenate((vectors.mean(0),vectors.max(0))),reward
            policy.training_state=central
            recorders=[]
            for attr in ('events','requests_log','trajectory'):
                r=DurableRecords(d/(attr+'.jsonl'));setattr(engine,attr,r);recorders.append(r)
            r=DurableRecords(d/'network.jsonl');engine.network.events=r;recorders.append(r)
            episode_start=time.monotonic();episode_cpu=time.process_time();reward_events=[];previous_reward=0.
            try:
                while engine.now+engine.world.dt<=engine.world.horizon+1e-8:
                    engine.step();steps+=1
                    reward=sum(t.weight for t in engine.world.tasks if t.id in engine.completed)/sum(t.weight for t in engine.world.tasks)
                    if reward>previous_reward:
                        reward_events.append((engine.now,reward-previous_reward));previous_reward=reward
                engine._drain_terminal_requests()
                metrics=engine.metrics(time.monotonic()-episode_start)
                if metrics['status']!='completed':raise RuntimeError('training execution failure: '+metrics['status'])
                batch.extend(finish_trajectory(policy.records,metrics['completion'],engine.now,
                    gamma=cfg['gamma_per_second'],lam=cfg['gae_lambda_per_second'],reward_events=reward_events))
                row={'event':'episode','episode':episodes,'joint_transitions':steps,'world_seed':seed,'regime':regime,
                    'metrics':metrics,'decisions':len(policy.records),'cpu_seconds':time.process_time()-episode_cpu,
                    'wall_seconds':time.monotonic()-episode_start}
                write(d/'metrics.json',row);write(d/'reward_events.json',reward_events);curve.append(row);summary.append(row)
                print(json.dumps({k:row[k] for k in ('event','episode','joint_transitions','decisions','wall_seconds')}|{'completion':metrics['completion']}),flush=True)
            except BaseException as error:
                write(d/'failure.json',{'error':str(error),'type':type(error).__name__,'time':engine.now,'steps':steps})
                raise
            finally:
                engine.close()
                for r in recorders:r.close()
            episodes+=1
            if episodes%cfg['episodes_per_update']==0 or steps>=target:
                update_start=time.monotonic();stats=ppo_update(model,optimizer,batch,epochs=cfg['ppo_epochs'],clip=cfg['clip'],
                    entropy=cfg['entropy'],max_grad_norm=cfg['gradient_norm'])
                updates+=1
                curve.append({'event':'update','update':updates,'joint_transitions':steps,'actor_decisions':len(batch),
                    'losses':stats,'wall_seconds':time.monotonic()-update_start})
                checkpoint=out/f'checkpoint-{steps:09}.pt'
                torch.save({'model':model.state_dict(),'optimizer':optimizer.state_dict(),'config':cfg,'genome':genome,
                            'source_digest':digest,'joint_transitions':steps,'torch_rng':torch.get_rng_state()},checkpoint)
                batch=[]
                print(json.dumps({'event':'update','joint_transitions':steps,'wall_seconds':time.monotonic()-update_start}),flush=True)
        result={'status':'completed_implementation_pilot' if args.pilot else 'completed_training_run',
            'directory':str(out),'episodes':episodes,'joint_transitions':steps,'actor_decisions':sum(r['decisions'] for r in summary),
            'updates':updates,'model_requests':0,'cpu_seconds':time.process_time()-cpu_start,'wall_seconds':time.monotonic()-started,
            'source_digest':digest,'final_checkpoint':str(checkpoint),'checkpoint_sha256':sha(checkpoint),
            'mean_training_completion':sum(r['metrics']['completion'] for r in summary)/len(summary),
            'learning_curve':str(out/'learning_curve.jsonl'),'adequate_baseline':False,'seed':args.seed,
            'limitations':['Development training only; no independent selection/evaluation yet.','Actor representation uses feature hashing with possible collisions.',
                          'Actual physics transitions, not agent decisions, define the joint transition count.']}
        write(out/'result.json',result)
        result['result_sha256']=sha(out/'result.json');result['learning_curve_sha256']=sha(out/'learning_curve.jsonl')
        target_path=PROJECT/'data/manifests'/f'mappo_{stamp}.json';write(target_path,result)
        print(json.dumps({'event':'finished','manifest':str(target_path)}),flush=True)
    finally:curve.close()

if __name__=='__main__':main()
