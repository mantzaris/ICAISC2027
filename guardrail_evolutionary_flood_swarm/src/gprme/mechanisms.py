"""Prospective executor interventions, separate from selected genome content."""
from dataclasses import dataclass,field,asdict,is_dataclass
import copy,hashlib
from types import SimpleNamespace
from .schema import canonical,digest,InvalidPlan

ARMS=frozenset({'full','no_episodic_retrieval','no_private_memory','no_role_changes','no_replication','no_peer_coordination',
                'no_peer_coordination_cost_retained','evidence_content_shuffle',
                'zero_modeled_latency','deterministic_actual_latency','deterministic_matched_latency'})

def wire_value(value):
    if is_dataclass(value):return asdict(value)
    if isinstance(value,dict):return {k:wire_value(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)):return [wire_value(v) for v in value]
    return value

def wire_bytes(sender,receiver,payload):
    return canonical({'sender':sender,'receiver':receiver,'payload':wire_value(payload)}).encode('utf-8')

@dataclass(frozen=True)
class MechanismSpec:
    arm: str = 'full'
    seed: int = 0
    schema: str = 'gprme.mechanism.v1'
    def __post_init__(self):
        if self.arm not in ARMS or type(self.seed) is not int or self.schema!='gprme.mechanism.v1':raise ValueError('invalid registered mechanism')
    def contract(self):return asdict(self)
    @property
    def sha256(self):return digest(self.contract())
    @property
    def no_peer(self):return self.arm in ('no_peer_coordination','no_peer_coordination_cost_retained')

@dataclass
class MechanismState:
    spec: MechanismSpec = field(default_factory=MechanismSpec)
    sequence: int = 0
    epochs: dict = field(default_factory=dict)
    observation_receipts: dict = field(default_factory=dict)
    assertion_receipts: dict = field(default_factory=dict)
    sent_receipts: dict = field(default_factory=dict)
    suppressed_sequence: int = 0
    counters: dict = field(default_factory=dict)

    def count(self,key,value=1):self.counters[key]=self.counters.get(key,0)+value
    def _note(self,store,agent,identifier):
        if self.spec.arm!='no_episodic_retrieval':return
        self.sequence+=1;store.setdefault(agent.id,{})[identifier]=self.sequence
    def note_observation(self,agent,observation):self._note(self.observation_receipts,agent,observation.id)
    def note_assertion(self,agent,assertion):self._note(self.assertion_receipts,agent,len(agent.assertions)-1)
    def note_sent(self,agent,key):self._note(self.sent_receipts,agent,key)
    def note_child(self,agent):
        for observation in agent.observations.values():self.note_observation(agent,observation)
    def submitted(self,agent):
        if self.spec.arm=='no_episodic_retrieval':self.epochs[agent.id]=self.sequence
    def retrieval_agent(self,agent):
        if self.spec.arm=='no_private_memory':
            # Only the policy's retrieval view is removed. Raw authentic evidence
            # remains available for audit/execution; live task queue is retained.
            values=vars(agent).copy()
            values.update(observations={},assertions=[],sent={})
            self.count('private_memory_views_removed')
            return SimpleNamespace(**values)
        if self.spec.arm!='no_episodic_retrieval':return agent
        epoch=self.epochs.get(agent.id,-1);observed=self.observation_receipts.get(agent.id,{})
        assertions=self.assertion_receipts.get(agent.id,{});sent=self.sent_receipts.get(agent.id,{})
        values=vars(agent).copy()
        values['observations']={key:value for key,value in agent.observations.items() if observed.get(key,-1)>epoch}
        values['assertions']=[a for index,a in enumerate(agent.assertions) if a.get('type')!='model_reflection' and assertions.get(index,-1)>epoch]
        values['sent']={key:value for key,value in agent.sent.items() if sent.get(key,-1)>epoch}
        # The live task work queue, current plan and trusted raw evidence remain.
        return SimpleNamespace(**values)
    def deny_spawn(self,source,target):
        return self.spec.arm=='no_replication' or (self.spec.no_peer and source!=target)
    def peer_message(self,sender,receiver,hosts):return sender in hosts and receiver in hosts and sender!=receiver
    def suppress_send(self,sender,receiver,payload,hosts):
        if self.spec.arm!='no_peer_coordination' or not self.peer_message(sender,receiver,hosts):return None
        raw=wire_bytes(sender,receiver,payload);count=(len(raw)+479)//480;nominal=len(raw)+32*count
        self.suppressed_sequence+=1;self.count('peer_send_suppressed');self.count('suppressed_nominal_radio_bytes',nominal)
        return {'message':f'mechanism-suppressed-{self.suppressed_sequence}','original_wire':raw.decode('utf-8'),
                'original_wire_sha256':hashlib.sha256(raw).hexdigest(),'nominal_radio_bytes':nominal,'actual_radio_bytes':0}
    def suppress_receive(self,packet,hosts):
        if self.spec.arm=='no_peer_coordination_cost_retained' and self.peer_message(packet.sender,packet.receiver,hosts):
            self.count('peer_delivery_suppressed');return True
        return False
    def shuffle(self,sender,receiver,payload,agent,registry,hosts,*,now):
        if self.spec.arm!='evidence_content_shuffle' or payload.get('kind')!='evidence' or not self.peer_message(sender,receiver,hosts):return payload,None
        original=wire_bytes(sender,receiver,payload);self.count('shuffle_messages')
        record={'original_wire':original.decode('utf-8'),'original_wire_sha256':hashlib.sha256(original).hexdigest(),
                'sender':sender,'receiver':receiver,'source_actor':agent.id if agent else None,'mapping':{},'eligible_records':0,'altered_records':0}
        try:
            if agent is None or agent.host!=sender:raise InvalidPlan('shuffle requires actual sending actor')
            groups={}
            for oid,o in agent.observations.items():
                if oid!=o.id or registry.get(oid)!=o:raise InvalidPlan('shuffle pool contains unauthentic evidence')
                if o.acquired>now:continue
                key=(o.sensor,o.host,o.modality,len(canonical(asdict(o)).encode('utf-8')))
                groups.setdefault(key,[]).append(o)
            mapping={}
            for key,values in groups.items():
                ordered=sorted(values,key=lambda o:(digest({'seed':self.spec.seed,'actor':agent.id,'bucket':key,'id':o.id}),o.id))
                if len(ordered)>1:
                    for index,o in enumerate(ordered):mapping[o.id]=ordered[(index+1)%len(ordered)]
            replacement=copy.deepcopy(payload);replacement['observations']=[]
            for o in payload['observations']:
                if agent.observations.get(o.id)!=o or registry.get(o.id)!=o:raise InvalidPlan('selected evidence lacks authentic sender possession')
                if o.acquired>now:raise InvalidPlan('selected evidence was acquired in the future')
                alternative=mapping.get(o.id,o);replacement['observations'].append(alternative)
                record['mapping'][o.id]=alternative.id;record['eligible_records']+=o.id in mapping;record['altered_records']+=alternative.id!=o.id
            altered=wire_bytes(sender,receiver,replacement)
            if len(altered)!=len(original):raise InvalidPlan('shuffle changed exact canonical byte count')
            record.update(intervened_wire=altered.decode('utf-8'),intervened_wire_sha256=hashlib.sha256(altered).hexdigest(),
                          wire_bytes=len(original),status='altered' if record['altered_records'] else 'no_equal_length_same_source_alternative',
                          eligible_pool={str(key):sorted(o.id for o in values) for key,values in groups.items()})
            self.count('shuffle_eligible_records',record['eligible_records']);self.count('shuffle_altered_records',record['altered_records'])
            self.count('shuffle_changed_messages',int(record['altered_records']>0));return replacement,record
        except (ValueError,TypeError,KeyError,AttributeError) as error:
            self.count('shuffle_invalid');record.update(status='invalid_intervention',error=str(error));raise InterventionInvalid(str(error),record) from error

class InterventionInvalid(InvalidPlan):
    def __init__(self,message,record):super().__init__(message);self.record=record

from .snapshot import register_snapshot_type
register_snapshot_type('MechanismSpec',MechanismSpec)
register_snapshot_type('MechanismState',MechanismState)
