"""Prospective execution-aware study: preserve complete-task witnesses, trim extras.

Scope: a single upload opportunity; partial evidence may help later rounds, which
this experiment does not model. Aliases are transport references, never evidence.
"""
from copy import deepcopy
from dataclasses import asdict
from itertools import combinations
import time
from .schema import canonical,digest,InvalidPlan,compile_plan_v4_for_context
from .evidence_memory import support,objective
from .evidence_resilience import EvidenceResilienceEngine,select_view,scenario,policy_genome,DECISION_TIME


def complete_mask(records,tasks,at):
    return tuple(w['task'] for w in support(records,tasks,at) if w['complete'])


def minimal_certificate(records,tasks,at):
    """Minimum cardinality SUBSET preserving the exact completed-task mask.

    Exhaustive at <=8 records. Cardinality then canonical serialized byte count,
    then IDs break ties. No hidden accuracy, future network outcome, or task truth.
    """
    ordered=sorted(records,key=lambda o:o['id']);target=complete_mask(ordered,tasks,at)
    for n in range(len(ordered)+1):
        feasible=[list(s) for s in combinations(ordered,n) if complete_mask(s,tasks,at)==target]
        if feasible:return min(feasible,key=lambda s:(len(canonical(s).encode()),tuple(o['id'] for o in s)))
    raise AssertionError('original selection must be feasible')


def study_genome(cap):
    value=policy_genome(cap)
    value['plan']=value['plan'].replace('Use actual immutable IDs.','Use exactly the observation references shown in this request.')
    value['plan']+=' Use requires=[]; the guardrail independently validates every action reference. Do not duplicate observation references in requires.'
    return value


def study_scenario(seed,regime,cap,pressure,settings):
    row=scenario(seed,regime=regime,record_cap=cap,loss=settings['prefix_loss'])
    row['id']=f'execution-{seed}-{regime}-b{cap}-{pressure}'
    row['pressure']=pressure;row['uplink']=deepcopy(settings[pressure])
    if 'deadlines' in row['uplink']:
        choices=row['uplink'].pop('deadlines');row['uplink']['deadline']=choices[seed%len(choices)]
    for task in row['world']['tasks']:task['deadline']=row['uplink']['deadline']
    row['world_sha256']=digest(row['world'])
    return row


class ExecutionEvidenceEngine(EvidenceResilienceEngine):
    def __init__(self,*args,selector,output_cap=192,**kwargs):
        if selector not in ('evidence_sets','minimal_certificate'):raise ValueError('unknown selector')
        self.selector=selector;self.runtime_output_cap=output_cap;self.uplink_changed=False
        super().__init__(*args,memory_arm=selector,**kwargs)
        self.emit('execution_evidence_contract',selector=selector,output_cap=output_cap,
                  uplink=self.scenario_record['uplink'],switch_time=DECISION_TIME)

    def _step(self):
        # Same acquisition/gossip prefix; registered link impairment starts when
        # the one upload opportunity opens, before that tick's network service.
        if not self.uplink_changed and round((self.tick_index+1)*self.world.dt,8)>=DECISION_TIME:
            u=self.scenario_record['uplink']
            for host in ('h6','h7'):
                self.network.sender_bandwidth[host]=u['bytes_per_second']
                self.network.link_loss[(host,'g0')]=u['loss']
            self.uplink_changed=True
            self.emit('uplink_changed',effective_time=DECISION_TIME,settings=u,
                      buckets=dict(self.network.buckets))
        super()._step()

    def actor_context(self,agent,*,apply_budget=True):
        base=super().actor_context(agent,apply_budget=False)
        if not apply_budget:return base
        start=time.perf_counter();available=[asdict(o) for _,o in sorted(agent.observations.items())]
        value,r=select_view(base,available,'evidence_sets',self.record_cap)
        joint=deepcopy(value['observations']);tasks=r['tasks'];at=self.now
        if self.selector=='minimal_certificate':value['observations']=minimal_certificate(joint,tasks,at)
        r.update(arm=self.selector,joint_ids=[o['id'] for o in joint],
                 joint_complete_mask=list(complete_mask(joint,tasks,at)),
                 selected_ids=[o['id'] for o in value['observations']],
                 selected_support=support(value['observations'],tasks,at),
                 joint_objective=objective(joint,tasks,at),selected_objective=objective(value['observations'],tasks,at))
        if self.context_token_counter is not None:
            value,projection=self.runtime_policy.project_context(value,self.context_token_counter,3904)
            r['projection']=projection
        r['final_ids']=[o['id'] for o in value['observations']]
        r['final_support']=support(value['observations'],tasks,at)
        r['output_context_sha256']=digest(value);r['selector_wall_seconds']=time.perf_counter()-start
        self.emit('resilience_selection',agent=agent.id,receipt=r)
        return value


def alias_binding(context,request_id,encoding):
    if encoding not in ('literal','compact'):raise ValueError('unknown encoding')
    ids=sorted(o['id'] for o in context['observations'])
    if len(ids)!=len(set(ids)):raise InvalidPlan('duplicate visible identity')
    refs={('e'+str(i) if encoding=='compact' else oid):oid for i,oid in enumerate(ids)}
    return {'revision':'request_scoped_refs_v1','request_id':request_id,
            'context_sha256':digest(context),'encoding':encoding,'references':refs}


def encoded_context(context,binding):
    if binding['context_sha256']!=digest(context):raise InvalidPlan('stale reference context')
    mapping={v:k for k,v in binding['references'].items()}
    def replace(value):
        if isinstance(value,str):return mapping.get(value,value)
        if isinstance(value,list):return [replace(v) for v in value]
        if isinstance(value,dict):return {k:replace(v) for k,v in value.items()}
        return value
    return replace(deepcopy(context))


def decode_plan(raw,context,request_id,binding,genome):
    if binding!=alias_binding(context,request_id,binding['encoding']):raise InvalidPlan('stale or altered request binding')
    import json
    wire=encoded_context(context,binding)
    # Validate the complete semantic action space before translating references.
    compile_plan_v4_for_context(raw,wire,genome)
    value=json.loads(raw);refs=binding['references']
    def ref(v):
        if v=='$sample':return v
        if v not in refs:raise InvalidPlan('unknown request-scoped evidence reference')
        return refs[v]
    value['requires']=[ref(v) for v in value['requires']]
    for step in value['steps']:
        op=step['op'];start={'inspect':0,'transmit':1,'spawn':2}.get(op)
        if start is not None:step['args']=step['args'][:start]+[ref(v) for v in step['args'][start:]]
    if 'reflection' in value:value['reflection']['evidence_ids']=[ref(v) for v in value['reflection']['evidence_ids']]
    decoded=canonical(value);compile_plan_v4_for_context(decoded,context,genome)
    return decoded
