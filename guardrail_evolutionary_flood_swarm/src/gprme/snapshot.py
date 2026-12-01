"""Versioned, allowlisted full engine state; no pickle, locks, pools or futures.

Snapshots are taken between completed ticks. The immutable core references
pending dispatch tickets; separate append-only completion seals may arrive later.
Each restored engine owns its backend and ledger. Ordinary exogenous events and
private memories are preserved, never added to the actor prompt.
"""
from collections import defaultdict, deque
from concurrent.futures import Future
from dataclasses import dataclass
import hashlib
import importlib
import json
from pathlib import Path
from .schema import Task, Observation, canonical, digest, compile_genome
from .world import World, Body
from .network import Network, Packet
from .ledger import Ledger
from .runtime_policy import RuntimePolicy
from .serving import Completion, FixtureBackend
from .evidence import DurableRecords

FORMAT = 'gprme.engine.snapshot.v1'
_TYPES = {'World': World, 'Body': Body, 'Task': Task, 'Observation': Observation,
          'Packet': Packet, 'Completion': Completion}
_EXCLUDE = {'world', 'hosts', 'backend', 'runtime_policy', 'network', 'ledger',
            'agents', 'wall_start', 'closed', '_snapshot_lineage', '_inherited_decision_requests',
            '_stepping', '_allocation_start', 'context_token_counter',
            '_snapshot_log_offsets', '_owned_snapshot_sinks', '_token_counter_start'}


def register_snapshot_type(name, cls):
    """Explicit trusted plugin registration; call before decoding that type."""
    module=importlib.import_module(cls.__module__)
    path=Path(module.__file__).resolve()
    if path.parent!=Path(__file__).resolve().parent:
        raise ValueError('snapshot plugins must be trusted project package modules')
    if name in _TYPES and _TYPES[name] is not cls:
        raise ValueError('conflicting snapshot type')
    _TYPES[name] = cls


def backend_contract(backend):
    """Pin fresh transport configuration; arbitrary stateful policies opt in."""
    method=getattr(backend,'snapshot_contract',None)
    if callable(method):
        return json.loads(canonical(method()))
    if type(backend) is FixtureBackend:
        decide=backend.decide
        if getattr(decide,'__closure__',None) or getattr(decide,'__self__',None) is not None:
            raise ValueError('stateful fixture requires declared backend snapshot contract/state')
        code=getattr(decide,'__code__',None)
        if code is None: raise ValueError('fixture callable requires declared snapshot contract')
        return {'type':'stateless_non_generative_test_fixture', 'name':backend.name,
                'delay':backend.delay,'function_module':decide.__module__,
                'function_code_sha256':hashlib.sha256(__import__('marshal').dumps(code)).hexdigest(),
                'scope':'caller declares no mutable global policy state; correctness fixture only'}
    raise ValueError('backend requires explicit snapshot_contract; stochastic state cannot be guessed')


def source_hashes():
    # Fixed project module inventory, independent of which safe plugins happened
    # to be imported before capture. Restore never imports a type named by data.
    package=Path(__file__).resolve().parent
    return {str(path):hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(package.glob('*.py'))}


def encode(value):
    if value is None or type(value) in (str, int, float, bool):
        return value
    if isinstance(value,DurableRecords):
        with value.lock: return [encode(v) for v in value]
    if type(value) is list:
        return [encode(v) for v in value]
    if type(value) is tuple:
        return {'$type': 'tuple', 'items': [encode(v) for v in value]}
    if isinstance(value, set):
        return {'$type': 'set', 'items': sorted((encode(v) for v in value), key=canonical)}
    if isinstance(value, deque):
        return {'$type': 'deque', 'items': [encode(v) for v in value]}
    if isinstance(value, defaultdict):
        factories = {int: 'int', float: 'float', deque: 'deque'}
        if value.default_factory not in factories:
            raise ValueError('unsupported default dictionary factory')
        return {'$type': 'defaultdict', 'factory': factories[value.default_factory],
                'items': [[encode(k), encode(v)] for k, v in value.items()]}
    if type(value) is dict:
        # Explicit pairs preserve insertion order and non-string keys. Domain
        # values cannot collide with codec tags because every dict is tagged.
        return {'$type': 'dict', 'items': [[encode(k), encode(v)] for k, v in value.items()]}
    for name, cls in _TYPES.items():
        if type(value) is cls:
            return {'$type': name, 'state': encode(vars(value))}
    raise TypeError('unsupported snapshot value: '+type(value).__name__)


def decode(value):
    if isinstance(value, list): return [decode(v) for v in value]
    if not isinstance(value, dict): return value
    kind = value['$type']
    if kind == 'tuple': return tuple(decode(v) for v in value['items'])
    if kind == 'set': return set(decode(v) for v in value['items'])
    if kind == 'deque': return deque(decode(v) for v in value['items'])
    if kind in ('dict', 'defaultdict'):
        result = ({} if kind == 'dict' else defaultdict(
            {'int': int, 'float': float, 'deque': deque}[value['factory']]))
        result.update((decode(k), decode(v)) for k, v in value['items'])
        return result
    if kind not in _TYPES:
        raise ValueError('unregistered snapshot type: '+kind)
    obj = _TYPES[kind].__new__(_TYPES[kind])
    for key, item in decode(value['state']).items(): object.__setattr__(obj, key, item)
    return obj


def _pending(agent):
    future = agent.pending
    if future is None: return None
    if hasattr(future, 'snapshot_reference'):
        return {'kind': 'journal', 'reference': future.snapshot_reference()}
    if not future.done():
        raise ValueError('unresolved inference requires JournaledBackend before dispatch')
    try:
        response = future.result()
    except Exception as error:
        raise ValueError('failed pending inference requires immutable journal') from error
    if response.generated:
        raise ValueError('live pending inference requires immutable journal')
    result={'kind':'completed_fixture','response':encode(response)}
    for name in ('available_sim_time','logical_available_sim_time'):
        if hasattr(future,name):result[name]=getattr(future,name)
    return result


@dataclass(frozen=True)
class EngineSnapshot:
    payload: bytes
    @property
    def sha256(self): return hashlib.sha256(self.payload).hexdigest()
    def document(self): return json.loads(self.payload)
    def write(self, path):
        path = Path(path); path.parent.mkdir(parents=True, exist_ok=True)
        # Exclusive immutable artifact. A retry can only verify the same bytes.
        try:
            with path.open('xb') as stream:
                stream.write(self.payload); stream.flush()
                __import__('os').fsync(stream.fileno())
        except FileExistsError:
            if path.read_bytes() != self.payload: raise ValueError('snapshot path collision')
    @classmethod
    def read(cls, path, expected_sha256):
        snapshot = cls(Path(path).read_bytes())
        if snapshot.sha256 != expected_sha256: raise ValueError('snapshot checksum mismatch')
        snapshot.validate()
        return snapshot
    def validate(self):
        doc = self.document()
        if doc.get('format') != FORMAT or digest(doc['state']) != doc['state_sha256']:
            raise ValueError('snapshot format/state integrity failure')
        if doc['source_sha256'] != source_hashes():
            raise ValueError('snapshot source mismatch; migration requires a new declared codec')
        if canonical(doc).encode() != self.payload: raise ValueError('noncanonical snapshot bytes')
        return doc


def capture(engine):
    if engine.closed or getattr(engine, '_backend_drained', False):
        raise ValueError('snapshot requires live undrained engine boundary')
    if getattr(engine, '_stepping', False): raise ValueError('snapshot only between completed ticks')
    if abs(engine.now-engine.tick_index*engine.world.dt) > 1e-7:
        raise ValueError('snapshot is not on physics tick boundary')
    agents = {}
    for aid, agent in engine.agents.items():
        values = {k: v for k, v in vars(agent).items() if k != 'pending'}
        agents[aid] = {'state': values, 'pending': _pending(agent)}
    state = encode({'engine': {k: v for k, v in vars(engine).items() if k not in _EXCLUDE},
                    'world': engine.world, 'agents': agents,
                    'network': {k: v for k, v in vars(engine.network).items() if k != 'world'},
                    'ledger': engine.ledger.export_state(),
                    'backend_state':engine.backend.snapshot_state() if callable(getattr(engine.backend,'snapshot_state',None)) else None})
    doc = {'format': FORMAT, 'tick_phase': 'after_complete_tick_before_next_physics',
           'state': state, 'state_sha256': digest(state),
           'source_sha256': source_hashes(), 'genome_sha256': digest(engine.genome),
           'backend': {'name': engine.backend.name, 'generative': engine.backend.generative},
           'backend_contract':backend_contract(engine.backend),
           'mechanism_contract':engine.mechanisms.spec.contract(),
           'world_backend_contract':(engine.world.backend_identity()
               if callable(getattr(engine.world,'backend_identity',None)) else None),
           'pending_rule': 'immutable dispatch reference; pinned backend causal or owner-observation inheritance clock; no resubmission',
           'parent': getattr(engine, '_snapshot_lineage', None),
           'log_offsets':{key:len(getattr(engine,key)) for key in ('events','requests_log','trajectory')} |
                         {'network_events':len(engine.network.events)}}
    return EngineSnapshot(canonical(doc).encode())


def restore(snapshot, backend, *, journal=None, expected_genome=None, context_token_counter=None, record_paths=None, expected_mechanism=None):
    from .engine import Engine, Agent
    if not isinstance(snapshot, EngineSnapshot): raise TypeError('EngineSnapshot required')
    doc = snapshot.validate(); state = decode(doc['state'])
    if doc['backend'] != {'name': backend.name, 'generative': backend.generative}:
        raise ValueError('snapshot backend contract mismatch')
    if doc['backend_contract']!=backend_contract(backend):
        raise ValueError('snapshot backend configuration mismatch')
    from .mechanisms import MechanismSpec
    restored_mechanism=state['engine']['mechanisms'].spec
    if restored_mechanism.contract()!=doc['mechanism_contract']:
        raise ValueError('snapshot mechanism contract mismatch')
    if expected_mechanism is not None:
        expected=expected_mechanism if isinstance(expected_mechanism,MechanismSpec) else MechanismSpec(**expected_mechanism)
        if restored_mechanism!=expected:raise ValueError('restore requested a different mechanism')
    if state['backend_state'] is not None:
        if not callable(getattr(backend,'restore_state',None)):
            raise ValueError('stateful backend requires restore_state')
        backend.restore_state(state['backend_state'])
    genome = state['engine']['genome']
    if digest(genome) != doc['genome_sha256']:
        raise ValueError('snapshot genome integrity failure')
    if expected_genome is not None and compile_genome(expected_genome) != genome:
        raise ValueError('restore requested a different genome')
    if getattr(backend, 'genome', genome) != genome:
        raise ValueError('branch backend genome differs from snapshot')
    world_contract=(state['world'].backend_identity()
        if callable(getattr(state['world'],'backend_identity',None)) else None)
    if world_contract!=doc['world_backend_contract']:
        raise ValueError('snapshot native world backend contract mismatch')
    engine = Engine.__new__(Engine)
    engine.__dict__.update(state['engine'])
    if getattr(context_token_counter,'contract_id',None)!=engine.context_counter_id:
        raise ValueError('restore context-token-counter contract mismatch')
    engine.context_token_counter=context_token_counter
    engine._token_counter_start={k:getattr(context_token_counter,k,None) for k in ("calls","tokens_counted","cpu_wall_seconds")}
    engine.world = state['world']; engine.hosts = {b.id: b for b in engine.world.bodies}
    engine.backend = backend; engine.runtime_policy = RuntimePolicy(genome)
    engine.network = Network(engine.world); engine.network.__dict__.update(state['network'])
    engine.agents = {}
    for aid, value in state['agents'].items():
        agent = Agent.__new__(Agent); agent.__dict__.update(value['state']); agent.pending = None
        pending = value['pending']
        if pending:
            if pending['kind'] == 'journal':
                if not hasattr(backend, 'inherit'):
                    raise ValueError('pending journal ticket requires JournaledBackend')
                agent.pending = backend.inherit(pending['reference'])
            elif pending['kind'] == 'completed_fixture':
                agent.pending = Future(); agent.pending.set_result(decode(pending['response']))
                for name in ('available_sim_time','logical_available_sim_time'):
                    if name in pending:setattr(agent.pending,name,pending[name])
            else: raise ValueError('unknown pending inference codec')
        engine.agents[aid] = agent
    engine.ledger = Ledger.branch_from(state['ledger'], journal, snapshot.sha256)
    engine.wall_start = None; engine.closed = False; engine._allocation_start = None
    engine._snapshot_lineage = {'snapshot_sha256': snapshot.sha256,
                                'fork_time': engine.now, 'fork_tick': engine.tick_index}
    # The snapshot's simulated resource counters are inherited. Physical new
    # calls belong to this branch backend and are exposed separately by journal.
    engine._inherited_decision_requests = engine.requests
    engine._snapshot_log_offsets=dict(doc['log_offsets'])
    engine._owned_snapshot_sinks=[]
    paths=record_paths or {}
    if set(paths)-{'events','requests_log','trajectory','network_events'}:
        engine.ledger.close()
        raise ValueError('unknown restored evidence stream')
    try:
        for key,path in paths.items():
            owner=engine.network if key=='network_events' else engine
            attr='events' if key=='network_events' else key
            Path(path).parent.mkdir(parents=True,exist_ok=True)
            sink=DurableRecords(path,getattr(owner,attr))
            engine._owned_snapshot_sinks.append(sink)
            setattr(owner,attr,sink)
        if hasattr(backend, 'attach_engine'): backend.attach_engine(engine)
    except BaseException:
        for sink in engine._owned_snapshot_sinks:sink.close()
        engine.ledger.close()
        raise
    return engine


def behavioral_digest(engine):
    """Replay comparison excludes physical journal ancestry and wall origins."""
    doc = capture(engine).document(); state = decode(doc['state'])
    state['ledger'] = {k: state['ledger'][k] for k in ('credits', 'host_capacity', 'data')}
    return digest(encode(state))
