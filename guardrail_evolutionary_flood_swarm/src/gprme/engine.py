"""Causal asynchronous CPU reference episode, gated out of confirmatory research.

Only actor_context crosses the model boundary. Truth/scoring and future faults
stay here. Live generation requires wall-clock pacing or an explicitly pinned
virtual inference clock; the latter is a simulation model. Fixture runs are explicitly
non-generative correctness evidence. Ledger is a trusted centralized reference,
not a validated decentralized credit transport implementation.
"""
from __future__ import annotations
from dataclasses import dataclass, field, asdict
import copy
import math
import time
from .schema import Observation, compile_plan, compile_genome, DEFAULT_GENOME, PLAN_SAMPLE_HANDLE, canonical, digest, InvalidPlan
from .runtime_policy import RuntimePolicy
from .serving import LocalPromptLimit
from .ledger import Ledger, LedgerError
from .network import Network
from .world import keyed_rng
from .mechanisms import MechanismSpec,MechanismState,InterventionInvalid,wire_bytes


@dataclass
class Agent:
    id: str
    host: str
    operation: str
    role: str = 'sampler'
    observations: dict = field(default_factory=dict)
    tasks: dict = field(default_factory=dict)
    assertions: list = field(default_factory=list)
    sent: dict = field(default_factory=dict)
    plan: dict | None = None
    pending: object = None
    ready: float = 0.
    request_id: str | None = None
    completion_clock_set: bool = False
    pending_context: dict | None = None
    last_projection_receipt_hash: str | None = None
    last_request: float = -2.
    role_since: float = 0.
    alive: bool = True
    last_context_signature: str = ''
    parent: str | None = None
    plan_generation: int = 0
    plan_sample: dict | None = None
    pending_triggers: dict = field(default_factory=lambda: {'startup': 0.})
    observed_task_ids: set = field(default_factory=set)
    observed_evidence_ids: set = field(default_factory=set)
    observed_contacts: tuple | None = None
    observed_assertions: int = 0
    observed_low_energy: bool = False
    last_trigger_suppression: tuple | None = None


class Engine:
    def __init__(self,world,backend,*,wall_clock=False,fixed_total=False,journal=None,genome=None,inference_energy_per_token=.0001,context_token_counter=None,timing_mode=None,mechanism=None):
        mode=timing_mode or ('wall_clock' if wall_clock else 'reference')
        diagnostic=mode in ('deterministic_actual_latency','deterministic_matched_latency')
        virtual=diagnostic or mode in ('calibrated','zero_latency_diagnostic')
        if mode not in ('wall_clock','reference','calibrated','zero_latency_diagnostic','deterministic_actual_latency','deterministic_matched_latency'):
            raise ValueError('unknown inference timing mode')
        if wall_clock!=(mode=='wall_clock'):
            raise ValueError('wall_clock flag differs from explicit timing mode')
        if diagnostic:
            if backend.generative or getattr(backend,'diagnostic_timing_capability',None)!='deterministic_composition_v1':
                raise ValueError('deterministic timing requires explicit non-generative capability')
        if virtual and ((not backend.generative and not diagnostic) or getattr(backend,'timing_mode',None)!=mode):
            raise ValueError('virtual timing requires matching explicit backend adapter')
        if getattr(backend,'timing_mode',None) is not None and not virtual:
            raise ValueError('virtual backend cannot be silently used as wall/reference timing')
        if mode=='calibrated' and (not getattr(backend,'latency_kernel_sha256',None) or
                not (getattr(backend,'latency_kernel_measured',False) or getattr(backend,'timing_fixture',False))):
            raise ValueError('calibrated timing requires pinned measured kernel')
        if backend.generative and mode=='reference':
            raise ValueError('live inference requires wall-clock or explicit virtual timing mode')
        self.timing_mode=mode
        spec=mechanism if isinstance(mechanism,MechanismSpec) else MechanismSpec(**(mechanism or {}))
        self.mechanisms=MechanismState(spec)
        if diagnostic and spec.arm!=mode:raise ValueError('deterministic timing must name its mechanism arm')
        if spec.arm.startswith('deterministic_') and (not diagnostic or spec.arm!=mode):
            raise ValueError('replacement arm requires matching non-generative timing adapter')
        if spec.arm=='zero_modeled_latency' and mode!='zero_latency_diagnostic':
            raise ValueError('zero-latency mechanism requires actual-model explicit zero clock')
        if not world.tasks or len({t.id for t in world.tasks}) != len(world.tasks):
            raise ValueError('episode requires nonempty uniquely identified tasks')
        if not math.isfinite(inference_energy_per_token) or inference_energy_per_token<0:
            raise ValueError('inference energy coefficient must be finite and nonnegative')
        self.context_token_counter=context_token_counter
        self.context_counter_id=getattr(context_token_counter,"contract_id",None)
        self._token_counter_start={k:getattr(context_token_counter,k,None) for k in ("calls","tokens_counted","cpu_wall_seconds")}
        if context_token_counter is not None and not self.context_counter_id:
            raise ValueError("context token counter requires immutable contract_id")
        self.inference_energy_per_token=inference_energy_per_token
        self.inference_energy=0.
        self.world=world; self.backend=backend; self.wall_clock=wall_clock
        self.genome=compile_genome(genome or getattr(backend,'genome',None) or DEFAULT_GENOME)
        if genome is not None and getattr(backend,'genome',None) is not None and compile_genome(backend.genome)!=self.genome:
            raise ValueError('backend prompt genome differs from executable engine genome')
        self.runtime_policy=RuntimePolicy(self.genome)
        self.now=0.; self.tick_index=0
        self.hosts={b.id:b for b in world.bodies}
        initial=min(8,len(self.hosts)) if fixed_total else len(self.hosts)
        self.ledger=Ledger(16 if fixed_total else 2*len(self.hosts),journal=journal)
        self.request_cap=96 if fixed_total else 12*len(self.hosts)
        self.host_requests={h:0 for h in self.hosts}
        self.requests=0; self.prompt_tokens=0; self.completion_tokens=0
        self.agents={}; self.observation_registry={}; self.gateway_observations={g:{} for g in world.gateways}
        self.completed={}; self.network=Network(world); self.events=[]; self.requests_log=[]; self.trajectory=[]
        self.spawns={}; self.local_starts=[]; self.released=set(); self.announced_at={}
        self.actuator_owners={}; self.role_changes=0; self.live_seconds=0.; self.charged_integral=0.
        self.rejections=0; self.late_plans=0; self.infrastructure_errors=[]; self.policy_errors=[]; self.execution_errors=[]; self.structural_violations=0
        self.wall_start=None; self.closed=False
        self._allocation_start=None
        if hasattr(backend,"attach_engine"): backend.attach_engine(self)
        for i,h in enumerate(self.hosts):
            if i>=initial: break
            aid=f'a{i}'; op=f'initial:{aid}'
            self.ledger.reserve(op,h,aid); self.ledger.launch(op); self.ledger.acknowledge(op)
            self.agents[aid]=Agent(aid,h,op,role=self.genome["roles"][0])
        self.emit('initialize',bodies=len(self.hosts),agents=initial,credits=self.ledger.credits,
                  backend=backend.name,engine=getattr(world,'native_engine','cpu_reference_v1'),wall_clock=wall_clock,
                  mechanism=self.mechanisms.spec.contract(),mechanism_sha256=self.mechanisms.spec.sha256)
        if virtual:
            self.emit('virtual_clock_initialized',timing_mode=mode,
                      kernel_sha256=getattr(backend,'latency_kernel_sha256',None),
                      scope=('simulated composition availability; actual local CPU work retained; no model calls' if diagnostic else
                             'simulated inference availability; actual model work and wall cost retained'),
                      validation=('non-generative diagnostic; matched kernel fit is not timing validation' if diagnostic else
                                  'independent 12-world calibrated-versus-wall validation required'))

    def emit(self,kind,**values):
        self.events.append(copy.deepcopy({'time':self.now,'kind':kind,**values}))

    def positions(self):
        return {**self.world.gateways,**{h:(b.x,b.y) for h,b in self.hosts.items() if b.alive and b.energy>0}}

    def actor_context(self,agent,*,apply_budget=True):
        b=self.hosts[agent.host]; positions=self.positions()
        neighbors=[{'id':h,'position':list(pos)} for h,pos in sorted(positions.items())
                   if h!=agent.host and self.world.linked((b.x,b.y),pos,self.now)]
        # The same compiled private-store interface applies to every backend.
        retrieval_agent=self.mechanisms.retrieval_agent(agent)
        memory=self.runtime_policy.select(retrieval_agent,(b.x,b.y),self.now)
        view={'time':self.now,'agent':{'id':agent.id,'role':agent.role,'parent':agent.parent},
              'host':{'id':b.id,'position':[b.x,b.y],'heading':b.heading,'energy':b.energy,
                      'requests_remaining':max(0,12-self.host_requests[b.id]),
                      'charged_local_slots':self.ledger.host_charged(b.id)},
              'map':{'size':[40,40],'obstacles':self.world.obstacles,'gateways':self.world.gateways},
              'neighbors':neighbors,**memory,
              # Shared receipt projection is explicit and bounded. Raw private
              # history is retained; this is not hidden tokenizer truncation.
              'sent':[k for k,t in sorted(retrieval_agent.sent.items(),key=lambda item:(-item[1],item[0]))
                      if 0<=self.now-t<5][:32]}
        view=__import__('json').loads(canonical(view))
        if apply_budget and self.context_token_counter is not None:
            view,receipt=self.runtime_policy.project_context(view,self.context_token_counter,prompt_cap=3904)
            receipt_hash=digest(receipt)
            if receipt_hash!=agent.last_projection_receipt_hash:
                self.emit('context_projected',agent=agent.id,receipt=receipt,contract_id=self.context_counter_id)
                agent.last_projection_receipt_hash=receipt_hash
        return view

    def _receive(self,packet):
        if self.mechanisms.suppress_receive(packet,self.hosts):
            self.emit('mechanism_peer_delivery_suppressed',message=packet.message,sender=packet.sender,receiver=packet.receiver,
                      original_wire=wire_bytes(packet.sender,packet.receiver,packet.payload).decode('utf-8'),cost_retained=True)
            return
        payload=packet.payload; target=packet.receiver
        if payload['kind']=='spawn':
            # Remote launch pays the same one-second startup after its request
            # has actually arrived, in addition to modeled network transport.
            self.local_starts.append((self.now+1,target,copy.deepcopy(payload)))
            return
        if payload['kind']=='spawn_ack':
            self.ledger.acknowledge(payload['operation'])
            self.spawns.pop(payload['operation'],None)
            self.emit('spawn_acknowledged',operation=payload['operation'])
            return
        recipients=[a for a in self.agents.values() if a.host==target and a.alive]
        if payload['kind']=='tasks':
            # Payload comprises trusted task records possessed by sender, never
            # reconstructed from evaluator state using a model-invented task ID.
            for a in recipients:
                for t in payload['tasks']:
                    a.tasks[t.id]=t
        elif payload['kind']=='evidence':
            for o in payload['observations']:
                if self.observation_registry.get(o.id)!=o:
                    raise AssertionError('network altered trusted evidence')
                for a in recipients:
                    a.observations[o.id]=o;self.mechanisms.note_observation(a,o)
                if target in self.gateway_observations:
                    self.gateway_observations[target][o.id]=o
            if target in self.gateway_observations: self._score(target)
        elif payload['kind']=='request':
            for a in recipients:
                t=payload['task']; a.tasks[t.id]=t
                a.assertions.append({'type':'peer_assertion','sender':packet.sender,'time':self.now,'task':t.id,'content':'corroboration requested'})
                self.mechanisms.note_assertion(a,a.assertions[-1])

    def _queue(self,sender,receiver,payload,expiry,*,actor=None):
        suppressed=self.mechanisms.suppress_send(sender,receiver,payload,self.hosts)
        if suppressed is not None:
            self.emit('mechanism_peer_send_suppressed',sender=sender,receiver=receiver,**suppressed)
            return suppressed['message']
        try:payload,alteration=self.mechanisms.shuffle(sender,receiver,payload,actor,self.observation_registry,self.hosts,now=self.now)
        except InterventionInvalid as error:
            self.emit('mechanism_shuffle',**error.record);raise
        # Network serialization needs primitive dictionaries for byte accounting,
        # while delivered dataclasses are immutable values. Convert only for size
        # using network's JSON default? Explicit wire record wrapper below.
        message=self.network.send(sender,receiver,payload,self.now,expiry,
                                  priority=self.runtime_policy.message_priority(payload['kind']))
        if alteration is not None:self.emit('mechanism_shuffle',message=message,**alteration)
        return message

    def _score(self,gateway):
        for task in self.world.tasks:
            if task.id in self.completed or task.gateway!=gateway or not task.release<=self.now<=task.deadline+1e-9:
                continue
            valid=[o for o in self.gateway_observations[gateway].values()
                   if task.release<=o.acquired<=self.now and self.now-o.acquired<=task.max_age+1e-9
                   and o.modality==task.modality and math.dist((o.x,o.y),(task.x,task.y))<=2
                   and abs(o.value-self.world.truth(o.x,o.y,o.acquired))<=.06]
            if len({o.sensor for o in valid})>=task.sources:
                self.completed[task.id]={'time':self.now,'observations':[o.id for o in valid],
                                         'age':max(self.now-o.acquired for o in valid)}
                self.emit('valid_task',task=task.id,gateway=gateway,observations=[o.id for o in valid])

    def _announcements(self):
        positions=self.positions()
        for task in self.world.tasks:
            if task.release<=self.now<=task.deadline and self.now-self.announced_at.get(task.id,-10)>=5:
                self.announced_at[task.id]=self.now; self.released.add(task.id)
                for h,b in self.hosts.items():
                    if b.alive and self.world.linked(positions[task.gateway],(b.x,b.y),self.now):
                        self._queue(task.gateway,h,{'kind':'tasks','tasks':[task]},min(task.deadline,self.now+5))

    def _start(self,payload,host):
        op=payload['operation']; aid=payload['agent']
        if aid in self.agents: return  # idempotent physical process registry
        if host not in self.hosts or not self.hosts[host].alive or self.hosts[host].energy<=0: return
        try: self.ledger.launch(op)
        except LedgerError as error:
            self.emit('spawn_rejected',operation=op,reason=str(error)); return
        child=Agent(aid,host,op,role=payload['role'],observations={o.id:o for o in payload['observations']},
                    tasks={t.id:t for t in payload['tasks']},role_since=self.now,parent=payload['parent'],
                    pending_triggers={'startup':self.now})
        self.agents[aid]=child
        self.mechanisms.note_child(child)
        self.emit('child_started',agent=aid,host=host,parent=payload['parent'],operation=op)
        if host==payload['origin']:
            self.ledger.acknowledge(op); self.spawns.pop(op,None)
        else:
            self._queue(host,payload['origin'],{'kind':'spawn_ack','operation':op},self.now+5)

    def _reject(self,agent,reason):
        self.rejections+=1; self.emit('plan_rejected',agent=agent.id,reason=reason)
        agent.plan=None; agent.plan_sample=None
        self._trigger(agent,'plan_expired' if 'expired' in reason or reason=='late plan' else 'plan_rejected')
        if self.actuator_owners.get(agent.host)==agent.id:
            self.hosts[agent.host].target=None; self.actuator_owners.pop(agent.host,None)

    def _trigger(self,agent,trigger):
        enabled=self.runtime_policy.enabled(trigger)
        self.emit('trigger_detected',agent=agent.id,trigger=trigger,enabled=enabled)
        if enabled:
            agent.pending_triggers.setdefault(trigger,self.now)
        else:
            self.emit('trigger_suppressed',agent=agent.id,triggers=[trigger],reason='disabled_by_genome')

    def _observe_triggers(self,agent,context):
        # Trigger detection sees the actor's actual private records rather than
        # the selected prompt. Retrieval limits cannot hide an input event.
        tasks=set(agent.tasks); evidence=set(agent.observations)
        if tasks-agent.observed_task_ids: self._trigger(agent,'new_task')
        if evidence-agent.observed_evidence_ids: self._trigger(agent,'new_evidence')
        contacts=tuple(p['id'] for p in context['neighbors'])
        if agent.observed_contacts is not None and contacts!=agent.observed_contacts:
            self._trigger(agent,'contact_change')
        if len(agent.assertions)>agent.observed_assertions: self._trigger(agent,'new_assertion')
        low=self.hosts[agent.host].energy<=20
        if low and not agent.observed_low_energy: self._trigger(agent,'low_energy')
        agent.observed_task_ids=tasks; agent.observed_evidence_ids=evidence
        agent.observed_contacts=contacts; agent.observed_assertions=len(agent.assertions)
        agent.observed_low_energy=low

    def _trigger_ready(self,agent):
        if not agent.pending_triggers: return False
        reason=None
        if agent.pending is not None: reason='request_pending'
        elif self.now-agent.last_request<2-1e-9: reason='two_second_debounce'
        elif (self.backend.generative or getattr(self.backend,'enforces_request_budget',False)) and (self.requests>=self.request_cap or self.host_requests[agent.host]>=12):
            reason='request_budget_exhausted'
        if reason:
            signature=(tuple(sorted(agent.pending_triggers)),reason)
            # Audit once per changed suppression state, not on every physics tick.
            if signature!=agent.last_trigger_suppression:
                self.emit('trigger_suppressed',agent=agent.id,triggers=sorted(agent.pending_triggers),reason=reason)
                agent.last_trigger_suppression=signature
            return False
        agent.last_trigger_suppression=None
        return True

    def _inference_error(self,agent,error,phase,*,defer_fatal=False):
        """Retain failure evidence; only transport/OS faults are infrastructure.

        Terminal drain defers fatal errors until every other issued response has
        been collected. Local prompt policy failures never become retryable
        infrastructure, and arbitrary ValueError/AssertionError is not swallowed.
        """
        if isinstance(error,LocalPromptLimit): classification='policy_failed'
        elif isinstance(error,(OSError,TimeoutError,ConnectionError)): classification='infrastructure_failed'
        elif isinstance(error,AssertionError): classification='correctness_failed'
        else: classification='execution_failed'
        record={'request':agent.request_id if agent else None,'type':type(error).__name__,
                'message':str(error),'phase':phase,'classification':classification}
        self.requests_log.append({'request_id':record['request'],'ready_time':self.now,
                                  'executed':False,'failure':record})
        self.emit('inference_failed',agent=agent.id if agent else None,**record)
        if classification=='policy_failed': self.policy_errors.append(record)
        elif classification=='infrastructure_failed': self.infrastructure_errors.append(record)
        else:
            self.execution_errors.append(record)
            if not defer_fatal: raise error
            return error
        return None

    def _resolve_sample_references(self,a,references):
        if PLAN_SAMPLE_HANDLE not in references: return list(references)
        binding=a.plan_sample
        if (a.plan is None or binding is None or binding['agent']!=a.id
                or binding['generation']!=a.plan_generation):
            raise InvalidPlan('unresolved or foreign plan-local sample handle')
        observation=a.observations.get(binding['observation'])
        if (observation is None or self.observation_registry.get(observation.id)!=observation
                or observation.host!=a.host):
            raise InvalidPlan('plan-local sample is not trusted local physical evidence')
        self.emit('plan_reference_resolved',agent=a.id,generation=a.plan_generation,
                  handle=PLAN_SAMPLE_HANDLE,observation=observation.id,sensor=observation.sensor)
        return [observation.id if reference==PLAN_SAMPLE_HANDLE else reference for reference in references]

    def _primitive(self,a,step):
        b=self.hosts[a.host]; op=step['op']; args=list(step['args'])
        if op=='inspect': args=self._resolve_sample_references(a,args)
        elif op=='transmit': args=args[:1]+self._resolve_sample_references(a,args[1:])
        elif op=='spawn': args=args[:2]+self._resolve_sample_references(a,args[2:])
        if b.energy<=0 and op not in ('retire','wait'):
            raise InvalidPlan('host energy exhausted')
        if op=='move':
            target=tuple(map(float,args))
            if not self.world.free(*target): raise InvalidPlan('waypoint not traversable')
            owner=self.actuator_owners.get(a.host)
            if owner not in (None,a.id): raise InvalidPlan('actuator owned by another agent')
            if math.dist((b.x,b.y),target)<.25:
                b.target=None; self.actuator_owners.pop(a.host,None); return True
            b.target=target; self.actuator_owners[a.host]=a.id; return False
        if op=='sample':
            if self.now-b.last_sample<1-1e-9: raise InvalidPlan('physical sensor period shared by descendants')
            b.last_sample=self.now
            if callable(getattr(self.world,'measurement_available',None)) and not self.world.measurement_available(b.x,b.y,self.now):
                self.emit('sample_unavailable',agent=a.id,host=a.host)
                return True
            sid='s'+a.host[1:]; opportunity=round(self.now,8)
            rng=keyed_rng(self.world.seed,'sensor',sid,opportunity)
            bias=0.; fault=self.world.bias.get(sid)
            if fault and fault[0]<=self.now<fault[1]: bias=fault[2]
            value=self.world.truth(b.x,b.y,self.now)+rng.gauss(0,.02)+bias
            oid='o'+digest([self.world.seed,sid,opportunity])[:16]
            o=Observation(oid,sid,a.host,self.now,b.x,b.y,value)
            self.observation_registry[oid]=o; a.observations[oid]=o
            self.mechanisms.note_observation(a,o)
            if a.plan is not None and a.plan_generation>0:
                a.plan_sample={'agent':a.id,'generation':a.plan_generation,'observation':oid}
            b.energy=max(0.,b.energy-.01)
            metadata=(self.world.measurement_metadata(b.x,b.y,self.now)
                      if callable(getattr(self.world,'measurement_metadata',None)) else None)
            self.emit('observation',agent=a.id,**asdict(o),measurement_metadata=metadata)
            if a.plan is not None and a.plan_generation>0:
                self.emit('plan_sample_bound',agent=a.id,generation=a.plan_generation,
                          handle=PLAN_SAMPLE_HANDLE,observation=oid,sensor=o.sensor)
            return True
        if op=='inspect':
            if any(i not in a.observations for i in args): raise InvalidPlan('unknown evidence')
            self.emit('inspection',agent=a.id,observations=args); return True
        if op=='transmit':
            peer,*ids=args
            if peer not in self.positions() or any(i not in a.observations for i in ids): raise InvalidPlan('unavailable recipient/evidence')
            if not self.world.linked((b.x,b.y),self.positions()[peer],self.now): raise InvalidPlan('recipient not currently reachable')
            mid=self._queue(a.host,peer,{'kind':'evidence','observations':[a.observations[i] for i in ids]},a.plan['expires'],actor=a)
            if mid is None: raise InvalidPlan('radio queue full')
            for i in ids:
                key=f'{peer}:{i}';a.sent[key]=self.now;self.mechanisms.note_sent(a,key)
            return True
        if op=='request':
            peer,tid=args
            if tid not in a.tasks or peer not in self.positions(): raise InvalidPlan('unknown task/peer')
            if not self.world.linked((b.x,b.y),self.positions()[peer],self.now): raise InvalidPlan('peer not reachable')
            self._queue(a.host,peer,{'kind':'request','task':a.tasks[tid]},a.plan['expires']); return True
        if op=='role':
            allowed=(self.genome or {}).get('roles',['sampler','verifier','relay','analyst'])
            if args[0] not in allowed: raise InvalidPlan('role outside frozen genome')
            if args[0]==a.role: return True
            if self.mechanisms.spec.arm=='no_role_changes':
                self.mechanisms.count('role_change_disabled')
                self.emit('mechanism_role_change_disabled',agent=a.id,requested_role=args[0])
                raise InvalidPlan('role change disabled by prospective mechanism')
            if self.now-a.role_since<10-1e-9: raise InvalidPlan('minimum live role hold')
            old=a.role; a.role=args[0]; a.role_since=self.now; self.role_changes+=1
            self.emit('role_changed',agent=a.id,previous=old,role=a.role); return True
        if op=='spawn':
            host,role,*ids=args
            if self.mechanisms.deny_spawn(a.host,host):
                self.mechanisms.count('spawn_disabled')
                self.emit('mechanism_spawn_disabled',agent=a.id,host=host,arm=self.mechanisms.spec.arm)
                raise InvalidPlan('spawn disabled by prospective mechanism')
            if role not in (self.genome or {}).get('roles',['sampler','verifier','relay','analyst']): raise InvalidPlan('unknown child role')
            if host not in self.hosts or not self.hosts[host].alive or self.hosts[host].energy<=0 or any(i not in a.observations for i in ids): raise InvalidPlan('invalid child host/memory')
            if host!=a.host and not self.world.linked((b.x,b.y),self.positions()[host],self.now): raise InvalidPlan('remote host unavailable')
            aid=f'a{len(self.agents)}-birth{len(self.ledger.snapshot()["operations"])}'
            operation='birth:'+aid
            self.ledger.reserve(operation,host,aid,parent_id=a.id)
            payload={'kind':'spawn','operation':operation,'agent':aid,'origin':a.host,'parent':a.id,
                     'role':role,'observations':[a.observations[i] for i in ids],'tasks':list(a.tasks.values())}
            self.spawns[operation]=self.now
            if host==a.host: self.local_starts.append((self.now+1,host,payload))
            else: self._queue(a.host,host,payload,self.now+5)
            self.emit('child_reserved',agent=aid,host=host,parent=a.id,operation=operation); return True
        if op=='retire':
            a.alive=False; a.plan_sample=None; self.ledger.terminate(a.operation,acknowledged=True)
            if self.actuator_owners.get(a.host)==a.id:
                b.target=None; self.actuator_owners.pop(a.host,None)
            self.emit('agent_retired',agent=a.id); return True
        if op=='wait': return True
        raise InvalidPlan('unsupported operation')

    def step(self):
        if self.closed or getattr(self,'_backend_drained',False):
            raise ValueError('cannot step a closed or drained engine')
        if getattr(self,'_stepping',False): raise ValueError('reentrant engine step')
        self._stepping=True
        try: return self._step()
        finally: self._stepping=False

    def _step(self):
        self.tick_index+=1; self.now=round(self.tick_index*self.world.dt,8)
        if self.world.host_failure and self.now>=self.world.host_failure[0]:
            h=self.world.host_failure[1]; b=self.hosts[h]
            if b.alive:
                b.alive=False; b.target=None
                for a in self.agents.values():
                    if a.host==h and a.alive:
                        a.alive=False; a.plan_sample=None; self.ledger.quarantine(a.operation)
                self.emit('host_failed',host=h)
        for event in self.world.physics(): self.emit(**event)
        self._announcements()
        for packet in self.network.tick(self.now,self.positions()): self._receive(packet)
        for at,host,payload in list(self.local_starts):
            if at<=self.now:
                self._start(payload,host); self.local_starts.remove((at,host,payload))
        for op,at in list(self.spawns.items()):
            if self.now-at>5:
                self.ledger.quarantine(op); self.spawns.pop(op)
                self.emit('spawn_quarantined',operation=op)
        zero_submissions=[]
        # Stable ID arbitration; completed generation never gets evaluator data.
        for a in sorted(list(self.agents.values()),key=lambda a:a.id):
            if not a.alive: continue
            self._await_virtual_due(a)
            self._collect_pending(a)
            self._execute_plan(a)
            if not a.alive or self.hosts[a.host].energy<=0: continue
            context=self.actor_context(a,apply_budget=False)
            self._observe_triggers(a,context)
            if self._trigger_ready(a):
                context=self.actor_context(a)
                causes=dict(a.pending_triggers); a.pending_triggers.clear()
                self.requests+=1; self.host_requests[a.host]+=1
                rid=f'r-{self.requests}'; a.request_id=rid; a.last_request=self.now
                a.completion_clock_set=False
                a.pending_context=copy.deepcopy(context)
                a.last_context_signature=digest(context); a.ready=self.now+getattr(self.backend,'delay',0.)
                self.emit('request_attempted',agent=a.id,request_id=rid,context_hash=digest(context),triggers=causes)
                self.mechanisms.submitted(a)
                try:
                    a.pending=self.backend.submit(context,rid)
                except Exception as error:
                    self.emit('request_submission_failed',agent=a.id,request_id=rid,error=type(error).__name__)
                    self._inference_error(a,error,'submission')
                    self._trigger(a,'plan_rejected')
                else:
                    self.emit('request_submitted',agent=a.id,request_id=rid,context_hash=digest(context),triggers=causes)
                    if self.timing_mode=='zero_latency_diagnostic':zero_submissions.append(a)
        # Zero generation delay retains the same once-per-tick actuator phase.
        # New plans may replace an old plan here, but execute next normal tick.
        for a in zero_submissions:
            self._await_virtual_due(a)
            self._collect_pending(a)
        # Resource meters and invariants cover all attempted execution.
        self.ledger.assert_invariants()
        assert len([a for a in self.agents.values() if a.alive])<=self.ledger.credits
        self.live_seconds+=sum(a.alive for a in self.agents.values())*self.world.dt
        self.charged_integral+=(self.ledger.credits-self.ledger.counts()['F'])*self.world.dt
        for h,b in self.hosts.items():
            b.energy=max(0.,b.energy-.00001*(self.network.bytes_by_sender[h]-getattr(b,'_last_bytes',0)))
            b._last_bytes=self.network.bytes_by_sender[h]
        if self.tick_index%10==0:
            self.trajectory.append({'time':self.now,'bodies':{h:[b.x,b.y,b.heading,b.energy,b.alive] for h,b in self.hosts.items()},'credits':self.ledger.counts()})

    def _await_virtual_due(self,a):
        if self.timing_mode not in ('calibrated','zero_latency_diagnostic','deterministic_actual_latency','deterministic_matched_latency') or a.pending is None:
            return
        due=getattr(a.pending,'logical_available_sim_time',None)
        if due is None:raise ValueError('virtual pending request lacks immutable due time')
        if self.now+1e-9<due:return
        # A discrete-event barrier: physics has reached its registered boundary.
        # Physical waiting changes allocation cost, never logical availability.
        if not a.pending.done():
            started=time.monotonic()
            try:a.pending.result()
            except Exception as error:
                # A completed transport error is classified by ordinary collection.
                # A failed durable seal has no completed JournalFuture to collect.
                if not a.pending.done():
                    a.pending=None
                    self._inference_error(a,error,'virtual_completion_seal')
                    self._reject(a,'inference completion seal failure: '+type(error).__name__)
            finally:
                self.backend.lifecycle_records.append({'event':'virtual_compute_barrier',
                    'request_id':a.request_id,'sim_time':self.now,'available_sim_time':due,
                    'started_monotonic':started,'finished_monotonic':time.monotonic(),
                    'scope':'physical computation wait; not simulated inference delay'})

    def _note_pending_collection(self,a,phase):
        if callable(getattr(a.pending,'record_collection',None)):
            a.pending.record_collection(self.now,self.tick_index,self.world.dt,phase,a.alive)
            if getattr(self.backend,'inherited_clock',None)=='owner_observation':
                # Replay-only bookkeeping: once consumed, ready means the observed
                # tick in parent and child. Physical eligibility remains in journal.
                a.ready=self.now;a.completion_clock_set=True

    def _pending_result(self,a,phase):
        try:return a.pending.result()
        except Exception:
            try:self._note_pending_collection(a,phase)
            except Exception as receipt_error:
                fatal=self._inference_error(a,receipt_error,'collection_receipt',defer_fatal=True)
                if fatal is not None:raise receipt_error
            raise

    def _collect_pending(self,a):
        # Poll completion once. A False -> True transition between repeated
        # polls must not skip the availability-clock setup and enter collection.
        if a.pending is None or not a.pending.done():
            return
        if hasattr(a.pending,'available_sim_time') and not a.completion_clock_set:
            # Immutable journal/replay availability uses simulation time,
            # independent of physical execution speed or new branch origin.
            a.ready=max(a.ready,a.pending.available_sim_time)
            a.completion_clock_set=True
        if self.wall_clock and not a.completion_clock_set:
            # After a CPU/host stall, done() alone must not inject a response
            # into simulation time before its measured wall-clock completion.
            try:
                completed=a.pending.result().completed_monotonic
            except Exception:
                completed=None
            completed=time.monotonic() if completed is None else completed
            if self.wall_start is not None and not hasattr(a.pending,"available_sim_time"):
                a.ready=max(a.ready,completed-self.wall_start)
            a.completion_clock_set=True
        if self.now>=a.ready:
            try:
                response=self._pending_result(a,'ordinary_controller_collection')
                self._meter_response(a,response)
                self.requests_log.append({'request_id':a.request_id,'ready_time':self.now,'raw':response.raw,
                                          'prompt_tokens':response.prompt_tokens,'completion_tokens':response.completion_tokens,
                                          'wall_seconds':response.latency_seconds,'generated':response.generated})
                self._note_pending_collection(a,'ordinary_controller_collection')
                if response.prompt_tokens>3904 or response.completion_tokens>getattr(self,'runtime_output_cap',192):
                    raise InvalidPlan('model token cap exceeded; attempted usage retained')
                if response.finish_reason!='stop': raise InvalidPlan('truncated/nonstop model output')
                if getattr(response,'request_contract',None) is not None:
                    from .schema import compile_plan_for_context,compile_plan_v4_for_context,VALIDITY_SECONDS
                    contract=response.request_contract
                    if (contract.get('revision') not in ('private_plan_v3','private_plan_v4') or
                            contract.get('context_sha256')!=digest(a.pending_context) or
                            contract.get('context')!=a.pending_context or
                            contract.get('genome_sha256')!=digest(self.genome) or
                            contract.get('min_validity')!=30 or contract.get('max_validity')!=90):
                        raise InvalidPlan('completion request contract mismatch')
                    if contract['revision']=='private_plan_v4':
                        if contract.get('duration_choices')!=VALIDITY_SECONDS:
                            raise InvalidPlan('completion duration mapping contract mismatch')
                        p=compile_plan_v4_for_context(response.raw,a.pending_context,self.genome)
                    else:
                        p=compile_plan_for_context(response.raw,a.pending_context,self.genome)
                else:
                    p=compile_plan(response.raw)
                if p['expires']<self.now:
                    self.late_plans+=1; raise InvalidPlan('late plan')
                if any(i not in a.observations for i in p['requires']): raise InvalidPlan('unavailable precondition')
                # A completed proposal atomically replaces this agent's old
                # actuator command; wait/sample/role must not leave stale motion.
                if self.actuator_owners.get(a.host)==a.id:
                    self.hosts[a.host].target=None
                    self.actuator_owners.pop(a.host,None)
                reflection=p.get('reflection')
                if reflection is not None:
                    updated=bool(reflection['summary'])
                    if updated:
                        a.assertions.append({'type':'model_reflection','trusted':False,
                            'actor':a.id,'request':a.request_id,'time':self.now,
                            'content':reflection['summary'],
                            'evidence_ids':list(reflection['evidence_ids']),
                            'task_ids':list(reflection['task_ids'])})
                    self.emit('model_reflection',agent=a.id,request_id=a.request_id,
                              reflection=reflection,memory_updated=updated,trusted=False)
                a.plan_generation+=1; a.plan_sample=None
                a.plan=p; self.emit('plan_admitted',agent=a.id,request_id=a.request_id,generation=a.plan_generation,plan=p)
            except InvalidPlan as error: self._reject(a,str(error))
            except Exception as error:
                # This completed future is now accounted as a failure. Clear
                # it before propagation so cleanup cannot collect it twice.
                a.pending=None
                self._inference_error(a,error,'completion')
                self._reject(a,'inference request failure: '+type(error).__name__)
            a.pending=None

    def _execute_plan(self,a):
        if a.plan:
            if a.plan['expires']<self.now: self._reject(a,'plan expired during execution')
            elif a.plan['steps']:
                step=a.plan['steps'][0]
                try:
                    done=self._primitive(a,step)
                    if done:
                        a.plan['steps'].pop(0); self.emit('primitive_executed',agent=a.id,op=step['op'],args=step['args'])
                except (InvalidPlan,LedgerError) as error: self._reject(a,str(error))
            if a.plan and not a.plan['steps']:
                a.plan=None; a.plan_sample=None; self._trigger(a,'plan_done')

    def advance_until(self, target):
        """Advance through an exact completed-tick boundary without draining.

        Wall pacing keeps the original origin across ordinary partial advances.
        Restored branches start a fresh wall allocation at inherited sim time.
        """
        if not math.isfinite(target) or target<self.now-1e-8 or target>self.world.horizon+1e-8:
            raise ValueError('invalid continuation boundary')
        tick=round(target/self.world.dt)
        if abs(tick*self.world.dt-target)>1e-7:
            raise ValueError('continuation boundary must align with physics tick')
        if self.closed or getattr(self,'_backend_drained',False):
            raise ValueError('cannot continue closed/drained engine')
        if self.wall_start is None:
            current=time.monotonic(); self.wall_start=current-self.now
            self._allocation_start=current
        while self.tick_index<tick:
            if self.wall_clock:
                remaining=self.wall_start+(self.tick_index+1)*self.world.dt-time.monotonic()
                if remaining>0: time.sleep(remaining)
            self.step()
        return self

    def snapshot(self):
        from .snapshot import capture
        return capture(self)

    @classmethod
    def restore(cls,snapshot,backend,**kwargs):
        from .snapshot import restore
        return restore(snapshot,backend,**kwargs)

    def run(self):
        self.advance_until(self.world.horizon)
        # All physically issued work is metered through terminal drain; none of
        # these post-horizon results execute in the simulation.
        self._drain_terminal_requests()
        return self.metrics(time.monotonic()-self._allocation_start)

    def metrics(self,wall_seconds=None):
        weight=sum(t.weight for t in self.world.tasks)
        numerator=sum(t.weight for t in self.world.tasks if t.id in self.completed)
        latencies=sorted(self.completed[t.id]['time']-t.release for t in self.world.tasks if t.id in self.completed)
        status=('correctness_failed' if any(e['classification']=='correctness_failed' for e in self.execution_errors)
                else 'execution_failed' if self.execution_errors
                else 'infrastructure_failed' if self.infrastructure_errors
                else 'policy_failed' if self.policy_errors else 'completed')
        return {'status':status,
                'mechanism':self.mechanisms.spec.contract(),'mechanism_sha256':self.mechanisms.spec.sha256,
                'mechanism_counts':copy.deepcopy(self.mechanisms.counters),
                'deterministic_composition_accounting':(self.backend.accounting() if getattr(self.backend,'diagnostic_timing_capability',None)=='deterministic_composition_v1' else None),
                'evidence_class':('synthetic_timing_test_fixture' if getattr(self.backend,'timing_fixture',False) else
                                  'live_development' if self.backend.generative else 'non_generative_development'),
                'engine':getattr(self.world,'native_engine','cpu_reference_v1'),'method':self.backend.name,'world_seed':self.world.seed,
                'bodies':len(self.hosts),'weighted_numerator':numerator,'weighted_denominator':weight,
                'completion':numerator/weight,'valid_tasks':len(self.completed),'issued_tasks':len(self.world.tasks),
                'raw_per_100':100*len(self.completed)/len(self.world.tasks),
                'p95_valid_latency_seconds':latencies[min(len(latencies)-1,math.ceil(.95*len(latencies))-1)] if latencies else None,
                'radio_bytes':self.network.bytes_sent,'radio_kib_per_valid_task':self.network.bytes_sent/1024/len(self.completed) if self.completed else None,
                'decision_requests':self.requests,'model_requests':(sum(bool(r.get('server_request')) for r in self.backend.raw_records) if hasattr(self.backend,'raw_records') else self.requests) if self.backend.generative else 0,
                'prompt_tokens':self.prompt_tokens,'completion_tokens':self.completion_tokens,
                'inherited_decision_requests':getattr(self,'_inherited_decision_requests',0),
                'inherited_pending_clock':getattr(self.backend,'inherited_clock',None),
                'model_requests_scope':'physical calls owned by this backend; inherited dispatches excluded',
                'charged_fraction':self.charged_integral/(max(self.now,1e-9)*self.ledger.credits),
                'role_switch_descriptor':10*self.role_changes/self.live_seconds if self.live_seconds else 0,
                'plan_rejections':self.rejections,'late_plans':self.late_plans,'structural_violations':self.structural_violations,
                'infrastructure_errors':self.infrastructure_errors,'policy_errors':self.policy_errors,
                'execution_errors':self.execution_errors,'wall_seconds':wall_seconds,
                'unfinished_requests':sum(a.pending is not None for a in self.agents.values()),
                'requests_pending_at_horizon':getattr(self,'terminal_pending_requests',None),
                'unannounced_tasks':sum(t.id not in {k for a in self.agents.values() for k in a.tasks} for t in self.world.tasks),
                'credits':self.ledger.counts(),'physics_steps':self.tick_index,
                'gpu_seconds':None,'rental_usd':None,'latency_calibrated':False,
                'timing_mode':self.timing_mode,
                'latency_kernel_sha256':getattr(self.backend,'latency_kernel_sha256',None),
                'latency_kernel_fitted':getattr(self.backend,'latency_kernel_measured',False),
                'timing_scope':('virtual availability model; actual query wall costs retained; independent validation pending'
                    if self.timing_mode=='calibrated' else 'zero generation delay diagnostic; actuation ticks retained'
                    if self.timing_mode=='zero_latency_diagnostic' else 'measured local CPU composition duration mapped to simulated availability; no model work'
                    if self.timing_mode=='deterministic_actual_latency' else 'imposed empirical virtual latency for non-generative composition; actual local CPU cost separate; validation pending'
                    if self.timing_mode=='deterministic_matched_latency' else 'measured wall availability'
                    if self.wall_clock else 'non-generative reference timing'),
                'inference_energy_normalized':self.inference_energy,
                'inference_energy_per_token':self.inference_energy_per_token,
                'energy_calibrated':False,
                'shared_projection_tokenization':{
                    'scope':'CPU tokenization wall time since engine creation/restore; not model/GPU work',
                    'contract_id':self.context_counter_id,
                    **{k:(getattr(self.context_token_counter,k)-v if v is not None else None)
                       for k,v in self._token_counter_start.items()}}}

    def _meter_response(self,agent,response):
        self.prompt_tokens+=response.prompt_tokens
        self.completion_tokens+=response.completion_tokens
        charge=self.inference_energy_per_token*(response.prompt_tokens+response.completion_tokens)
        self.inference_energy+=charge
        host=self.hosts[agent.host]
        host.energy=max(0.,host.energy-charge)

    def _drain_terminal_requests(self):
        if getattr(self,'_backend_drained',False): return
        self._backend_drained=True
        self.terminal_pending_requests=sum(a.pending is not None for a in self.agents.values())
        fatal=[]
        try: self.backend.close()
        except Exception as error:
            recorded=self._inference_error(None,error,'backend_close',defer_fatal=True)
            if recorded is not None: fatal.append(recorded)
        for a in self.agents.values():
            if a.pending is None: continue
            # Backend.close must settle every submitted future. Test doubles that
            # do not settle are reported explicitly rather than silently erased.
            if not a.pending.done():
                self.infrastructure_errors.append({'request':a.request_id,'type':'UnsettledFuture',
                                                   'message':'backend closed with a pending request'})
                continue
            try:
                response=self._pending_result(a,'terminal_drain')
                self._meter_response(a,response)
                self.requests_log.append({'request_id':a.request_id,'ready_time':None,
                    'terminal_collection_time':self.now,'raw':response.raw,
                    'prompt_tokens':response.prompt_tokens,'completion_tokens':response.completion_tokens,
                    'wall_seconds':response.latency_seconds,'generated':response.generated,
                    'executed':False,'terminal_or_inactive_agent':True})
                self._note_pending_collection(a,'terminal_drain')
            except Exception as error:
                recorded=self._inference_error(a,error,'terminal_collection',defer_fatal=True)
                if recorded is not None: fatal.append(recorded)
            finally:
                a.pending=None
        if fatal:
            # A correctness failure dominates an incidental programming failure.
            raise next((error for error in fatal if isinstance(error,AssertionError)),fatal[0])

    def close(self):
        if not self.closed:
            try: self._drain_terminal_requests()
            finally:
                for agent in self.agents.values(): agent.plan_sample=None
                self.ledger.close()
                for sink in getattr(self,"_owned_snapshot_sinks",[]): sink.close()
                self.closed=True
