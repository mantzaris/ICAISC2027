"""Parameter-sharing MAPPO with private actors and a training-only central critic.

The finite action dictionary enumerates executable primitives using received
records and public map coordinates. It does not rank or select them. All tools
are represented; typed move/sample/transmit macros are additional actions.
The critic receives pooled current actor projections only while collecting
training data; deployment never constructs a critic input. This first local
implementation needs learning-curve and adequacy validation before comparison.
"""
from __future__ import annotations
from dataclasses import dataclass
import hashlib
import math
import numpy as np
import torch
from torch import nn
from .schema import canonical, plan, OPS

CONTEXT_DIM=320
ACTION_DIM=48


def _hash_features(value, dimensions=256):
    # Fixed feature hashing retains all serialized fields without tail truncation;
    # collisions are an explicit representation limitation, not private access.
    text=canonical(value).encode()
    out=np.zeros(dimensions,dtype=np.float32)
    for i in range(0,len(text),4):
        h=hashlib.blake2b(text[i:i+8],digest_size=8).digest()
        out[int.from_bytes(h[:4],'little')%dimensions] += 1 if h[4]&1 else -1
    out/=max(1.,math.sqrt(len(text)/4))
    return out


def encode_context(c):
    f=np.zeros(CONTEXT_DIM,dtype=np.float32)
    h=c['host']; f[:10]=[c['time']/180,*[v/40 for v in h['position']],h['heading']/math.pi,
        h['energy']/100,h['requests_remaining']/12,h['charged_local_slots']/4,
        len(c['tasks'])/24,len(c['observations'])/24,len(c['neighbors'])/26]
    # Essential measurements/tasks have explicit bounded summaries in addition
    # to the full-field hashed representation. Action features retain targets.
    for i,key in enumerate(('tasks','observations','assertions','sent')):
        f[10+i]=len(c.get(key,[]))/32
    if c['tasks']:
        f[16:20]=[min(t['deadline']-c['time'] for t in c['tasks'])/180,
                  max(t['weight'] for t in c['tasks'])/3,
                  min(math.dist(h['position'],(t['x'],t['y'])) for t in c['tasks'])/57,
                  sum(t['sources'] for t in c['tasks'])/(2*len(c['tasks']))]
    if c['observations']:
        f[20:23]=[min(c['time']-o['acquired'] for o in c['observations'])/180,
                  sum(o['value'] for o in c['observations'])/len(c['observations']),
                  len({o['sensor'] for o in c['observations']})/24]
    f[64:]=_hash_features(c)
    return f


@dataclass
class ActionSet:
    plans: list
    features: np.ndarray


def action_set(c, roles):
    """Enumerate from private data; expiration/geometry remain executor checks."""
    now=c['time']; pos=c['host']['position']; entries=[]; seen=set()
    def add(steps, *, target=None, task=None, observation=None, peer=None, role=None):
        p=plan(now,*steps,ttl=60)
        key=canonical(p)
        if key in seen:return
        seen.add(key)
        f=np.zeros(ACTION_DIM,dtype=np.float32)
        for op,args in steps: f[OPS.index(op)]+=1/4
        f[9]=len(steps)/4
        if target is not None:
            f[10:14]=[target[0]/40,target[1]/40,math.dist(pos,target)/57,math.dist(pos,target)/.5/180]
        if task is not None:
            valid=[o for o in c['observations'] if o['acquired']>=task['release']
                   and now-o['acquired']<=task['max_age'] and o['modality']==task['modality']
                   and math.dist((o['x'],o['y']),(task['x'],task['y']))<=2]
            own='s'+c['host']['id'][1:]
            f[14:23]=[task['release']/180,task['deadline']/180,(task['deadline']-now)/180,
                task['weight']/3,task['sources']/2,task['max_age']/15,len(valid)/24,
                len({o['sensor'] for o in valid})/max(1,task['sources']),any(o['sensor']==own for o in valid)]
        if observation is not None:
            f[23:29]=[observation['x']/40,observation['y']/40,(now-observation['acquired'])/180,
                      observation['value'],observation['sensor']=='s'+c['host']['id'][1:],1]
        if peer is not None:
            f[29:34]=[peer['position'][0]/40,peer['position'][1]/40,
                peer['id'] in c['map']['gateways'],math.dist(pos,peer['position'])/12,
                bool(observation and f'{peer["id"]}:{observation["id"]}' in c['sent'])]
        if role is not None:f[34+roles.index(role)]=1
        f[38:]=_hash_features(steps,10)
        entries.append((p,f))
    add([('wait',[])])
    add([('sample',[])])
    add([('retire',[])])
    for role in roles:add([('role',[role])],role=role)
    peers=list(c['neighbors'])
    hosts=[{'id':c['host']['id'],'position':pos}]+[p for p in peers if p['id'].startswith('h')]
    for peer in hosts:
        for role in roles:add([('spawn',[peer['id'],role])],peer=peer,role=role)
    for peer in peers:
        for t in c['tasks']:add([('request',[peer['id'],t['id']])],task=t,peer=peer)
        for o in c['observations']:
            add([('transmit',[peer['id'],o['id']])],observation=o,peer=peer)
        if len(c['observations'])>1:
            add([('transmit',[peer['id'],*[o['id'] for o in c['observations'][:7]]])],peer=peer)
    for o in c['observations']:add([('inspect',[o['id']])],observation=o)
    for gid,xy in sorted(c['map']['gateways'].items()):
        add([('move',list(xy))],target=xy)
    for t in c['tasks']:
        xy=[t['x'],t['y']]
        add([('move',xy)],target=xy,task=t)
        add([('move',xy),('sample',[])],target=xy,task=t)
        add([('sample',[]),('transmit',[t['gateway'],'$sample'])],target=xy,task=t)
        add([('move',xy),('sample',[]),('transmit',[t['gateway'],'$sample'])],target=xy,task=t)
    return ActionSet([e[0] for e in entries],np.stack([e[1] for e in entries]))


class ActorCritic(nn.Module):
    def __init__(self, hidden=64):
        super().__init__()
        self.actor_context=nn.Sequential(nn.Linear(CONTEXT_DIM,hidden),nn.Tanh())
        self.actor_action=nn.Sequential(nn.Linear(ACTION_DIM,hidden),nn.Tanh())
        self.actor_score=nn.Sequential(nn.Linear(hidden*2,hidden),nn.Tanh(),nn.Linear(hidden,1))
        # Agent-specific local features plus current live-team mean and max.
        self.critic=nn.Sequential(nn.Linear(CONTEXT_DIM*3,hidden),nn.Tanh(),nn.Linear(hidden,hidden),nn.Tanh(),nn.Linear(hidden,1))
        for module in self.modules():
            if isinstance(module,nn.Linear):
                nn.init.orthogonal_(module.weight,math.sqrt(2));nn.init.zeros_(module.bias)
        nn.init.orthogonal_(self.actor_score[-1].weight,.01)
        nn.init.orthogonal_(self.critic[-1].weight,1.)
    def distribution(self,context,actions):
        x=self.actor_context(context)
        a=self.actor_action(actions)
        logits=self.actor_score(torch.cat((x.expand(a.shape[0],-1),a),dim=-1)).squeeze(-1)
        return torch.distributions.Categorical(logits=logits)
    def value(self,central):return self.critic(central).squeeze(-1)


class MAPPOController:
    name='MAPPO'
    generative=False
    def __init__(self,model,roles,seed=0,deterministic=False):
        self.model=model;self.roles=list(roles);self.deterministic=deterministic
        self.generator=torch.Generator(device='cpu').manual_seed(seed)
        self.records=[];self.training_state=None
    def decide(self,c):
        context=encode_context(c);actions=action_set(c,self.roles)
        device=next(self.model.parameters()).device
        with torch.no_grad():
            dist=self.model.distribution(torch.tensor(context,device=device),torch.tensor(actions.features,device=device))
            probabilities=dist.probs.cpu()
            choice=int(torch.argmax(probabilities)) if self.deterministic else int(torch.multinomial(probabilities,1,generator=self.generator))
            logp=float(dist.log_prob(torch.tensor(choice,device=device)))
            value=0.;central=None
            if self.training_state is not None:
                pooled,reward=self.training_state()
                central=np.concatenate((context,pooled))
                value=float(self.model.value(torch.tensor(central,device=device)))
                self.records.append({'agent':c['agent']['id'],'time':c['time'],'reward_before':reward,
                    'context':context,'actions':actions.features,'choice':choice,'old_logp':logp,'old_value':value,'central':central})
        return actions.plans[choice]


def finish_trajectory(records,terminal_reward,terminal_time,*,reward_events,gamma=.99,lam=.95):
    """Semi-Markov GAE with timestamped interval rewards.

    A retired/dead actor has no later decision or value bootstrap, but its last
    action receives the remaining team return: evidence sent before retirement
    can still complete a task later. Discount reward at its actual delivery time.
    """
    if not 0<gamma<=1 or not 0<=lam<=1:
        raise ValueError('invalid temporal discount')
    events=list(reward_events)
    if any(not math.isfinite(t) or not math.isfinite(r) or r<0 or t<0 or t>terminal_time for t,r in events):
        raise ValueError('invalid timestamped team reward')
    if [t for t,r in events]!=sorted(t for t,r in events):
        raise ValueError('team reward events must be chronological')
    if abs(sum(r for t,r in events)-terminal_reward)>1e-8:
        raise ValueError('timestamped reward does not reconcile to completion')
    grouped={}
    # Unexecuted terminal/inactive-only completions carry no policy outcome.
    # The collector marks them by physical request ID; ordinary rejections stay.
    eligible=[row for row in records if row.get('actor_training_eligible',True)]
    for r in eligible:grouped.setdefault(r['agent'],[]).append(r)
    for aid,rows in grouped.items():
        advantage=0.
        for i in range(len(rows)-1,-1,-1):
            row=rows[i];last=i==len(rows)-1
            next_time=terminal_time if last else rows[i+1]['time']
            if next_time<row['time']:raise ValueError('nonmonotonic actor decisions')
            expected_before=sum(r for t,r in events if t<=row['time']+1e-8)
            if abs(expected_before-row['reward_before'])>1e-8:
                raise ValueError('collector reward/context boundary mismatch')
            reward=sum((gamma**(t-row['time']))*r for t,r in events
                       if row['time']+1e-8<t<=next_time+1e-8)
            elapsed=next_time-row['time'];discount=gamma**elapsed
            next_value=0. if last else rows[i+1]['old_value']
            delta=reward+discount*next_value-row['old_value']
            advantage=delta+(0. if last else discount*(lam**elapsed)*advantage)
            row['advantage']=advantage;row['return']=advantage+row['old_value']
    return eligible


def ppo_update(model,optimizer,records,*,epochs=5,clip=.2,entropy=.01,max_grad_norm=.5):
    if not records:raise ValueError('empty on-policy rollout')
    device=next(model.parameters()).device
    adv=np.array([r['advantage'] for r in records]);mean,std=float(adv.mean()),float(adv.std())
    stats=[]
    for epoch in range(epochs):
        optimizer.zero_grad();totals=np.zeros(4)
        # Accumulate a single full-rollout minibatch without retaining every
        # variable-size action graph simultaneously. This is one optimizer step.
        for row in records:
            context=torch.as_tensor(row['context'],device=device)
            dist=model.distribution(context,torch.as_tensor(row['actions'],device=device))
            logp=dist.log_prob(torch.tensor(row['choice'],device=device))
            ratio=torch.exp(logp-row['old_logp'])
            advantage=(row['advantage']-mean)/max(std,1e-8)
            policy=-torch.minimum(ratio*advantage,torch.clamp(ratio,1-clip,1+clip)*advantage)
            value=model.value(torch.as_tensor(row['central'],device=device))
            clipped=row['old_value']+torch.clamp(value-row['old_value'],-clip,clip)
            value_loss=.5*torch.maximum((value-row['return'])**2,(clipped-row['return'])**2)
            ent=dist.entropy();loss=(policy+.5*value_loss-entropy*ent)/len(records)
            loss.backward()
            totals+=np.array([float(policy.detach()),float(value_loss.detach()),float(ent.detach()),float((row['old_logp']-logp).detach())])/len(records)
        norm=float(nn.utils.clip_grad_norm_(model.parameters(),max_grad_norm))
        optimizer.step();stats.append({'epoch':epoch,'policy_loss':totals[0],'value_loss':totals[1],
            'entropy':totals[2],'approx_kl':totals[3],'grad_norm':norm})
    return stats


class CentralCriticState:
    """Training-only pool fixed at the first actual decision in each tick.

    Subsequent decisions in that tick reuse an earlier/current, never future,
    private-view pool. The actor input is untouched. Team reward is evaluated
    afresh at each decision so event-time credit boundaries remain exact.
    """
    def __init__(self,engine):
        self.engine=engine;self.phase=None;self.pooled=None
        self.calls=0;self.pool_builds=0;self.views_encoded=0;self.cpu_wall_seconds=0.
    def __call__(self):
        import time
        began=time.perf_counter();self.calls+=1;engine=self.engine
        phase=(engine.tick_index,engine.now)
        if self.phase!=phase:
            vectors=np.stack([encode_context(engine.actor_context(a,apply_budget=False))
                              for a in engine.agents.values() if a.alive])
            self.pooled=np.concatenate((vectors.mean(0),vectors.max(0)))
            self.phase=phase;self.pool_builds+=1;self.views_encoded+=len(vectors)
        reward=sum(t.weight for t in engine.world.tasks if t.id in engine.completed)/sum(t.weight for t in engine.world.tasks)
        self.cpu_wall_seconds+=time.perf_counter()-began
        return self.pooled,reward
    def meters(self):
        return {'calls':self.calls,'pool_builds':self.pool_builds,'views_encoded':self.views_encoded,
                'cache_hits':self.calls-self.pool_builds,'cpu_wall_seconds':self.cpu_wall_seconds,
                'phase':'first_actual_decision_per_physics_tick','token_budget_applied_to_critic':False}


def save_training_checkpoint(path,model,optimizer,*,contract,progress,batch,last_policy_rng=None):
    """Commit a complete episode boundary, including an unupdated rollout batch.

    The hash receipt is the commit marker. A partial file or absent receipt is
    never a resumable checkpoint. Only project-generated local files are loaded
    by the runner; this helper does not accept remote/untrusted checkpoints.
    """
    import gzip,json,os,random,sys
    from pathlib import Path
    path=Path(path);receipt=Path(str(path)+'.json');partial=Path(str(path)+'.partial')
    if path.exists() or receipt.exists():raise FileExistsError(path)
    _validate_training_progress(progress,contract,batch)
    payload={'schema':1,'phase':'completed_episode_boundary','contract':contract,'progress':progress,
             'model':model.state_dict(),'optimizer':optimizer.state_dict(),'batch':batch,
             'python_rng':random.getstate(),'numpy_rng':np.random.get_state(),'torch_rng':torch.get_rng_state(),
             'last_policy_rng':last_policy_rng}
    with partial.open('xb') as raw:
        with gzip.GzipFile(fileobj=raw,mode='wb',compresslevel=6,mtime=0) as stream:torch.save(payload,stream)
        raw.flush();os.fsync(raw.fileno())
    partial.replace(path)
    checksum=hashlib.sha256(path.read_bytes()).hexdigest()
    metadata={'schema':1,'phase':payload['phase'],'sha256':checksum,'contract':contract,
              'progress':progress,'pending_decisions':len(batch),'bytes':path.stat().st_size}
    temp=Path(str(receipt)+'.partial')
    with temp.open('x') as stream:json.dump(metadata,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    temp.replace(receipt)
    descriptor=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(descriptor)
    finally:os.close(descriptor)
    return metadata


def _validate_training_progress(progress,contract,batch):
    for key in ('episodes','joint_transitions','updates'):
        if type(progress.get(key)) is not int or progress[key]<0:raise ValueError('invalid checkpoint progress')
    if progress['episodes']<1 or progress['joint_transitions']!=progress['episodes']*contract['steps_per_episode']:
        raise ValueError('checkpoint is not a completed episode boundary')
    if progress['joint_transitions']>contract['target_joint_transitions']:raise ValueError('checkpoint exceeds registered target')
    if progress['next_actor_seed']!=contract['seed']*100000+progress['episodes']:raise ValueError('actor RNG derivation mismatch')
    if progress['updates']>progress['episodes']:raise ValueError('invalid update counter')
    if progress['episodes']%contract['episodes_per_update']==0 and batch:raise ValueError('updated boundary retains stale rollout')


def load_training_checkpoint(path,model,optimizer,*,expected_contract):
    """Verify metadata and bytes before local pickle loading; restore all RNGs."""
    import gzip,json,random
    from pathlib import Path
    path=Path(path);receipt=json.loads(Path(str(path)+'.json').read_text())
    if receipt.get('schema')!=1 or receipt.get('phase')!='completed_episode_boundary':raise ValueError('uncommitted checkpoint')
    if canonical(receipt.get('contract'))!=canonical(expected_contract):raise ValueError('checkpoint source/config/genome/counter/runtime contract mismatch')
    if hashlib.sha256(path.read_bytes()).hexdigest()!=receipt.get('sha256'):raise ValueError('checkpoint checksum mismatch')
    with gzip.open(path,'rb') as stream:payload=torch.load(stream,map_location='cpu',weights_only=False)
    if payload.get('schema')!=1 or payload.get('phase')!=receipt['phase'] or canonical(payload.get('contract'))!=canonical(expected_contract):raise ValueError('checkpoint payload contract mismatch')
    if payload.get('progress')!=receipt['progress'] or len(payload['batch'])!=receipt['pending_decisions']:raise ValueError('checkpoint progress receipt mismatch')
    _validate_training_progress(payload['progress'],expected_contract,payload['batch'])
    expected=model.state_dict()
    if set(expected)!=set(payload['model']) or any(expected[key].shape!=payload['model'][key].shape or not torch.isfinite(payload['model'][key]).all() for key in expected):raise ValueError('invalid checkpoint model parameters')
    model.load_state_dict(payload['model'],strict=True);optimizer.load_state_dict(payload['optimizer'])
    random.setstate(payload['python_rng']);np.random.set_state(payload['numpy_rng']);torch.set_rng_state(payload['torch_rng'])
    return payload


from .serving import FixtureBackend

class TrainingBackend(FixtureBackend):
    """Attach request identity outside the actor's private context contract."""
    name='MAPPO'
    def __init__(self,policy,delay=0.):
        super().__init__(policy.decide,delay=delay);self.policy=policy;self.request_ids=set()
    def submit(self,context,request_id):
        if request_id in self.request_ids:raise AssertionError('duplicate training request identity')
        self.request_ids.add(request_id);before=len(self.policy.records)
        future=super().submit(context,request_id)
        for row in self.policy.records[before:]:row['request_id']=request_id
        if len(self.policy.records)-before>1:raise AssertionError('multiple actor decisions for one request')
        return future


def mark_training_eligibility(records,request_log):
    """Exclude unexecuted terminal-only responses, not genuine action failures."""
    collected={}
    for item in request_log:collected.setdefault(item['request_id'],[]).append(item)
    seen=set()
    for row in records:
        rid=row.get('request_id')
        if not rid or rid in seen or rid not in collected:raise ValueError('training record/request correspondence is incomplete')
        seen.add(rid);responses=collected[rid]
        normal=any(item.get('ready_time') is not None and not item.get('terminal_or_inactive_agent') for item in responses)
        terminal=any(item.get('terminal_or_inactive_agent') and item.get('executed') is False for item in responses)
        if not normal and not terminal:raise ValueError('request outcome has no training eligibility classification')
        row['actor_training_eligible']=bool(normal)
        row['actor_mask_reason']=None if normal else 'terminal_or_inactive_only_not_admitted_or_attempted'
    return records
