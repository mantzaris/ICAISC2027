"""Controlled physical evidence-gathering and relay-recovery experiment.

The common acquisition/gossip prefix is explicitly conventional. Only the relay
upload decision uses the selected backend. Authentic samples, packet transport,
faults, private stores and gateway scoring use the existing trusted engine.
No complete evidence set is injected into an agent's memory.
"""
from copy import deepcopy
from dataclasses import asdict
from itertools import combinations
import math
import random
import time

from .engine import Engine
from .evidence_memory import candidate_pool, objective, select_records, support
from .schema import DEFAULT_GENOME, Task, InvalidPlan, digest, plan, canonical
from .world import World, Body

ARMS = ('current', 'observations_only', 'no_observations', 'no_retrieval',
        'greedy_coverage', 'exact_fractional', 'evidence_sets')
REGIMES = ('healthy', 'host_failure', 'partition')
DECISION_TIME = 12.0


def policy_genome(record_cap=2):
    value = deepcopy(DEFAULT_GENOME)
    value['roles'] = ['source', 'relay']
    value['memory'] = [dict(store='observations', order='recent', limit=record_cap),
                       dict(store='tasks', order='deadline', limit=8),
                       dict(store='assertions', order='recent', limit=4)]
    value['plan'] = ('You are a relay with one upload decision. Source robots already sampled. '
                     'Immediately upload useful fresh observations in your current view to the '
                     'reachable gateway. Include ALL useful viewed observation IDs together in '
                     'one transmit step within the public record budget. Different physical '
                     'sensor IDs are complementary, even at the same site with similar values; '
                     'do not discard a second sensor as redundant. Use actual immutable IDs. '
                     'When useful records are present, upload them now without travel or new '
                     'sampling. When none are present, wait or choose feasible sensing. '
                     'Return a minimal plan with one step and OMIT the optional reflection.')
    return value


def scenario(seed, family='complementary', regime='host_failure', record_cap=2,
             sharing=True, loss=.03):
    if family not in ('complementary', 'broad') or regime not in REGIMES:
        raise ValueError('unknown scenario family/regime')
    rng = random.Random(seed)
    centers = [(21.0+rng.uniform(-.35,.35), 16.0+rng.uniform(-.35,.35)),
               (24.0+rng.uniform(-.35,.35), 20.0+rng.uniform(-.35,.35)),
               (21.0+rng.uniform(-.35,.35), 24.0+rng.uniform(-.35,.35))]
    if family == 'complementary':
        large = rng.choice((4,5,6))
        weights = [large, large//2+1, rng.choice((1,2,3))]
        sources = [2,1,2]
    else:
        weights = [rng.randint(1,6) for _ in centers]
        sources = [rng.choice((1,2)) for _ in centers]
    # Permute task/site roles prospectively; labels and positions do not reveal
    # which task has complementary value to the learned controller.
    specifications = list(zip(weights,sources));rng.shuffle(specifications)
    tasks = [Task('t'+str(i),0.,40.,x,y,sources=k,weight=w,max_age=32.)
             for i,((x,y),(w,k)) in enumerate(zip(centers,specifications))]
    bodies=[]
    for i,(x,y) in enumerate(centers):
        bodies += [Body('h'+str(2*i),x,y-.4), Body('h'+str(2*i+1),x,y+.4)]
    bodies += [Body('h6',15.8,20.),Body('h7',14.8,20.)]
    world=World(seed,bodies,tasks,horizon=40.,gateways={'g0':(5.,20.)},
                obstacles=(),loss=loss,delay=(.1,.6),
                host_failure=(10.,'h6') if regime=='host_failure' else None,
                partition=(10.,40.,15.3) if regime=='partition' else None)
    return {'id':f'evidence-{family}-{seed}-{regime}-b{record_cap}-s{int(sharing)}',
            'world':asdict(world),'family':family,'regime':regime,
            'record_cap':record_cap,'sharing':sharing,
            'description':'Six fixed sensor sources, primary and standby relays; common real acquisition/gossip prefix, one private upload decision.'}


def world_from_scenario(record):
    values=deepcopy(record['world']);values['bodies']=[Body(**v) for v in values['bodies']]
    values['tasks']=[Task(**v) for v in values['tasks']]
    return World(**values)


def fractional_exact(pool,tasks,now,limit):
    best=None;chosen=[]
    for n in range(min(limit,len(pool))+1):
        for subset in combinations(pool,n):
            _,partial=objective(subset,tasks,now)
            key=(-partial,n,tuple(sorted(o['id'] for o in subset)))
            if best is None or key<best:best=key;chosen=list(subset)
    return sorted(chosen,key=lambda o:o['id'])


def select_view(base,available,arm,limit):
    if arm not in ARMS:raise ValueError('unknown selector arm')
    value=deepcopy(base)
    tasks=[t for t in value['tasks'] if t['release']<=value['time']<=t['deadline']]
    pool,info=candidate_pool(available,tasks,value['time'],12)
    if arm in ('observations_only','no_retrieval'):
        value.update(assertions=[],sent=[])
    if arm in ('no_observations','no_retrieval'):
        value['observations']=[]
    elif arm=='exact_fractional':
        value['observations']=fractional_exact(pool,tasks,value['time'],limit)
    elif arm in ('greedy_coverage','evidence_sets'):
        value['observations']=select_records(pool,tasks,value['time'],arm,limit)
    known={o['id']:o for o in available}
    if len(value['observations'])>limit or any(known.get(o['id'])!=o for o in value['observations']):
        raise AssertionError('private evidence or record-cap violation')
    greedy=select_records(pool,tasks,value['time'],'greedy_coverage',limit)
    fractional=fractional_exact(pool,tasks,value['time'],limit)
    joint=select_records(pool,tasks,value['time'],'evidence_sets',limit)
    receipt={'schema':'gprme.evidence_resilience_selection.v1','arm':arm,'limit':limit,
             'time':value['time'],'available_observations':deepcopy(available),'tasks':deepcopy(tasks),
             'base_view':deepcopy(base),'candidate_ids':[o['id'] for o in pool],
             'selected_ids':[o['id'] for o in value['observations']],
             'candidate_support':support(pool,tasks,value['time']),
             'selected_support':support(value['observations'],tasks,value['time']),
             'objective_comparisons':{name:objective(records,tasks,value['time'])
                 for name,records in [('greedy',greedy),('fractional',fractional),('joint',joint)]},**info}
    return value,receipt


def forwarding_plan(context):
    """Transparent conventional comparator, using only the submitted view."""
    gateway=next((n['id'] for n in context['neighbors'] if n['id'] in context['map']['gateways']),None)
    ids=[o['id'] for o in context['observations']]
    if not gateway or not ids:return plan(context['time'],('wait',[]),ttl=30)
    return plan(context['time'],('transmit',[gateway,*ids]),ttl=30)


class EvidenceResilienceEngine(Engine):
    def __init__(self,world,backend,*,scenario_record,memory_arm,accelerate_settled=True,**kwargs):
        self.scenario_record=deepcopy(scenario_record)
        self.memory_arm=memory_arm
        self.record_cap=scenario_record['record_cap']
        self.sharing=scenario_record['sharing']
        self.accelerate_settled=accelerate_settled
        self.decision_open=False
        self.decision_closed=False
        self.uploaded_ids=set()
        self._in_prefix=False
        super().__init__(world,backend,**kwargs)
        if self.runtime_policy.memory['observations']['limit']!=self.record_cap:
            raise ValueError('context cap differs from scenario')
        self.request_cap=1
        for aid in ('a6','a7'):self.agents[aid].role='relay'
        self.emit('resilience_contract',scenario_sha256=digest(scenario_record),
                  memory_arm=memory_arm,record_cap=self.record_cap,
                  common_prefix='physical_sample_and_private_packet_gossip',
                  decision_time=DECISION_TIME,maximum_decisions=1,
                  timing='measured wall inference; accelerate only prefix and irrevocably settled tail')

    def _queue(self,sender,receiver,payload,expiry,*,actor=None):
        mid=super()._queue(sender,receiver,payload,expiry,actor=actor)
        def plain(v):
            if hasattr(v,'__dataclass_fields__'):return asdict(v)
            if isinstance(v,list):return [plain(x) for x in v]
            if isinstance(v,dict):return {k:plain(x) for k,x in v.items()}
            return v
        self.emit('resilience_wire',message=mid,sender=sender,receiver=receiver,
                  expiry=expiry,payload=plain(payload),prefix=self._in_prefix)
        return mid

    def _prefix_primitive(self,aid,op,args):
        a=self.agents[aid]
        if not a.alive:return
        self._in_prefix=True
        a.plan=plan(self.now,(op,args),ttl=30)
        self.emit('prefix_primitive',agent=aid,op=op,args=args)
        try:
            done=super()._primitive(a,{'op':op,'args':args})
            if not done:raise AssertionError('prefix primitive must complete immediately')
            self.emit('primitive_executed',agent=aid,op=op,args=args)
        finally:a.plan=None;self._in_prefix=False

    def _step(self):
        super()._step()
        if self.now==2.:
            # Only trusted task records already received by the relay travel.
            a=self.agents['a6'];self._in_prefix=True
            try:
                for i in range(6):
                    if a.tasks and self.world.linked(self.positions()['h6'],self.positions()['h'+str(i)],self.now):
                        self._queue('h6','h'+str(i),{'kind':'tasks','tasks':list(a.tasks.values())},9.,actor=a)
            finally:self._in_prefix=False
        if self.now==4.:
            for i in range(6):self._prefix_primitive('a'+str(i),'sample',[])
        if self.now==5. and self.sharing:
            for i in range(6):
                a=self.agents['a'+str(i)];ids=sorted(a.observations)
                for relay in ('h6','h7'):
                    if ids:self._prefix_primitive(a.id,'transmit',[relay,*ids])
        if self.now==7.:
            for i in range(6):
                a=self.agents['a'+str(i)];tid='t'+str(i//2)
                if tid in a.tasks:
                    for relay in ('h6','h7'):self._prefix_primitive(a.id,'request',[relay,tid])
        if self.now==8. and self.sharing:
            for aid,peer in (('a6','h7'),('a7','h6')):
                ids=sorted(self.agents[aid].observations)
                if ids:self._prefix_primitive(aid,'transmit',[peer,*ids])

    def _trigger_ready(self,agent):
        if self.now<DECISION_TIME or self.requests>=1 or agent.host not in ('h6','h7'):
            return False
        # Fixed local failover is common to every arm; no future fault flag.
        base=Engine.actor_context(self,agent,apply_budget=False)
        neighbors={n['id'] for n in base['neighbors']}
        if 'g0' not in neighbors:return False
        if agent.host=='h7' and 'h6' in neighbors:return False
        return super()._trigger_ready(agent)

    def actor_context(self,agent,*,apply_budget=True):
        base=super().actor_context(agent,apply_budget=False)
        base['upload_opportunity']={'record_budget':self.record_cap,
                                    'remaining_records':self.record_cap-len(self.uploaded_ids),
                                    'remaining_decisions':max(0,1-self.requests)}
        if not apply_budget:return base
        started=time.perf_counter()
        available=[asdict(o) for _,o in sorted(agent.observations.items())]
        value,receipt=select_view(base,available,self.memory_arm,self.record_cap)
        if self.context_token_counter is not None:
            value,projection=self.runtime_policy.project_context(value,self.context_token_counter,3904)
            receipt['projection']=projection
        receipt['final_ids']=[o['id'] for o in value['observations']]
        receipt['final_support']=support(value['observations'],receipt['tasks'],self.now)
        receipt['output_context_sha256']=digest(value)
        receipt['selector_wall_seconds']=time.perf_counter()-started
        self.emit('resilience_selection',agent=agent.id,receipt=receipt)
        return value

    def _primitive(self,a,step):
        ids=None
        if not self._in_prefix and self.now>=DECISION_TIME and step['op']=='transmit' and step['args'][0] in self.world.gateways:
            ids=self._resolve_sample_references(a,list(step['args'][1:]))
            if len(self.uploaded_ids|set(ids))>self.record_cap:
                raise InvalidPlan('common uplink record budget exceeded')
        result=super()._primitive(a,step)
        if ids is not None and result:
            self.uploaded_ids.update(ids)
            self.emit('uplink_budget_used',agent=a.id,observation_ids=sorted(self.uploaded_ids),limit=self.record_cap)
        return result

    def advance_until(self,target):
        if target<self.now or target>self.world.horizon:raise ValueError('invalid continuation')
        tick=round(target/self.world.dt)
        if abs(tick*self.world.dt-target)>1e-7:raise ValueError('unaligned continuation')
        if self._allocation_start is None:self._allocation_start=time.monotonic()
        while self.tick_index<tick:
            next_time=round((self.tick_index+1)*self.world.dt,8)
            if next_time>=DECISION_TIME and not self.decision_open:
                self.decision_open=True;self.wall_start=time.monotonic()-self.now
                self.emit('decision_clock_opened',wall_origin=self.wall_start)
            pending=any(a.pending is not None for a in self.agents.values())
            if self.requests>=1 and not pending and not self.decision_closed:
                self.decision_closed=True
                self.emit('decision_dispatch_permanently_closed',requests=self.requests,
                          pending_requests=0,accelerated_tail=self.accelerate_settled)
            pace=self.wall_clock and self.decision_open and (not self.decision_closed or not self.accelerate_settled)
            if pace:
                remaining=self.wall_start+next_time-time.monotonic()
                if remaining>0:time.sleep(remaining)
            self.step()
        return self
