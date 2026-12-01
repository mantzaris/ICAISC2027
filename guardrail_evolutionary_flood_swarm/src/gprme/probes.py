"""Registered task/cut interventions and fixed-denominator recovery scoring.

Ordinary tasks, faults, traffic, budgets and private state continue. New probe
records enter actor memory only through ordinary announcements/transport. Cuts
apply at transmission: already in-flight packets retain pre-cut delivery fate.
"""
from dataclasses import dataclass, asdict
import math
from .schema import Task, digest
from .snapshot import restore


@dataclass(frozen=True)
class ProbeSpec:
    id: str
    snapshot_time: float
    tasks: tuple[Task, ...]
    cut_x: float
    horizon: float = 30.

    def __post_init__(self):
        if not isinstance(self.id,str) or not self.id:
            raise ValueError('probe identifier required')
        if type(self.tasks) is not tuple or not self.tasks or any(type(t) is not Task for t in self.tasks):
            raise ValueError('nonempty immutable tuple of probe Tasks required')
        if len({t.id for t in self.tasks})!=len(self.tasks):
            raise ValueError('duplicate probe task identifier')
        if not all(math.isfinite(v) for v in (self.snapshot_time,self.horizon,self.cut_x)):
            raise ValueError('finite probe boundaries required')
        if self.snapshot_time<0 or self.horizon!=30 or not 0<self.cut_x<40:
            raise ValueError('probe requires thirty-second horizon and interior x cut')
        for t in self.tasks:
            if (not t.id or not all(math.isfinite(v) for v in
                    (t.release,t.deadline,t.x,t.y,t.weight,t.max_age)) or
                    not self.snapshot_time<=t.release<t.deadline<=self.snapshot_time+self.horizon or
                    not 0<=t.x<=40 or not 0<=t.y<=40 or t.weight<=0 or t.max_age<=0 or
                    type(t.sources) is not int or t.sources<1):
                raise ValueError('invalid fixed probe task')

    def record(self):
        return {'id':self.id,'snapshot_time':self.snapshot_time,'horizon':self.horizon,
                'tasks':[asdict(t) for t in self.tasks],
                'cut':{'start':self.snapshot_time,'end':self.snapshot_time+self.horizon,
                       'x':self.cut_x,'rule':'transmission_only; preserve pre-cut in-flight fate'}}

    @property
    def sha256(self): return digest(self.record())


def fork_probe(snapshot, backend, specification, *, journal=None,
               expected_genome=None, context_token_counter=None, record_paths=None):
    """Restore one of the four genuine forks from the exact parent bytes.

    Caller freezes ProbeSpec independently of candidate outcomes. This adapter
    validates the registered horizon/task support, not selection provenance; the
    evaluator must retain the prospective task/cut bank that chose these specs.
    """
    if getattr(backend,'inherited_clock',None)=='owner_observation':
        raise ValueError('recovery probes require causal availability, not owner-observation replay')
    if not isinstance(specification,ProbeSpec): raise TypeError('ProbeSpec required')
    doc=snapshot.validate()
    from .snapshot import decode
    parent=decode(doc['state'])
    if abs(parent['engine']['now']-specification.snapshot_time)>1e-8:
        raise ValueError('probe selector does not match captured boundary')
    existing={t.id for t in parent['world'].tasks}
    if existing.intersection(t.id for t in specification.tasks):
        raise ValueError('probe IDs collide with ordinary tasks')
    if any(t.gateway not in parent['world'].gateways for t in specification.tasks):
        raise ValueError('probe gateway absent from physical world')
    engine=restore(snapshot,backend,journal=journal,expected_genome=expected_genome,
                   context_token_counter=context_token_counter,record_paths=record_paths)
    engine._ordinary_task_ids=tuple(t.id for t in engine.world.tasks)
    engine._probe_spec=specification.record()
    engine._probe_initial_counters={k:getattr(engine,k) for k in
        ('requests','prompt_tokens','completion_tokens','inference_energy','charged_integral','live_seconds','role_changes')}
    engine.world.tasks.extend(specification.tasks)
    engine.world.additional_cuts.append((specification.snapshot_time,
                                        specification.snapshot_time+specification.horizon,specification.cut_x))
    engine.world.horizon=specification.snapshot_time+specification.horizon
    engine.emit('probe_intervention',probe=specification.id,parent_snapshot_sha256=snapshot.sha256,
                specification_sha256=specification.sha256,probe_ids=[t.id for t in specification.tasks],
                cut=specification.record()['cut'])
    return engine


def probe_score(engine):
    if not hasattr(engine,'_probe_spec'): raise ValueError('engine is not a probe branch')
    spec=engine._probe_spec
    if abs(engine.now-(spec['snapshot_time']+spec['horizon']))>1e-8:
        raise ValueError('probe continuation must reach full registered horizon')
    tasks=spec['tasks']; completed=[t['id'] for t in tasks if t['id'] in engine.completed]
    denominator=sum(t['weight'] for t in tasks)
    numerator=sum(t['weight'] for t in tasks if t['id'] in engine.completed)
    return {'probe_id':spec['id'],'completion':numerator/denominator,
            'weighted_numerator':numerator,'probe_weight':denominator,
            'probe_task_ids':[t['id'] for t in tasks],'completed_probe_ids':completed,
            'valid_probe_tasks':len(completed),'issued_probe_tasks':len(tasks),
            'ordinary_tasks_preserved':list(engine._ordinary_task_ids),
            'ordinary_completed_ids':[tid for tid in engine._ordinary_task_ids if tid in engine.completed],
            'parent_snapshot_sha256':engine._snapshot_lineage['snapshot_sha256'],
            'specification_sha256':digest(spec),'task_bank_sha256':digest(tasks),
            'cut_sha256':digest(spec['cut']),'snapshot_time':spec['snapshot_time'],
            'horizon':spec['horizon'],'inherited_counters':dict(engine._probe_initial_counters),
            'counter_deltas':{k:getattr(engine,k)-v for k,v in engine._probe_initial_counters.items()},
            'pending_inference':engine.backend.fork_evidence() if hasattr(engine.backend,'fork_evidence') else None,
            'status':engine.metrics()['status'],
            'scoring_rule':'only fixed probe IDs; unreachable/unannounced/expired/budget-exhausted tasks remain in denominator'}
