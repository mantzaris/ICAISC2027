"""Append-only dispatch/completion values for causal engine forks.

A dispatch is physically issued once by its owning backend. Forks read its sealed
response and original simulation availability; they never reissue it. Resource
usage is debited once in each counterfactual state, while actual serving cost is
attributed only to the owner. Unknown work after a crash fails closed.
"""
from concurrent.futures import Future
from dataclasses import asdict
from pathlib import Path
from threading import RLock
import copy
import hashlib
import json
import math
import os
import time
from .schema import canonical, digest, InvalidPlan
from .serving import Completion, LocalPromptLimit


class UnresolvedInference(RuntimeError):
    """A durable dispatch lacks a completion seal; never silently resubmit."""


_ERRORS = {c.__name__: c for c in (OSError, TimeoutError, ConnectionError,
            AssertionError, ValueError, RuntimeError, LocalPromptLimit, InvalidPlan)}


class CompletionJournal:
    """Single-owner append-only journal, optionally fsynced and hash chained.

    Completion callbacks only append immutable serialized values. Public reads
    return copies. Recovery verifies every byte-chain and leaves unknown work
    unresolved, never reconstructing an HTTP request from a context.
    """
    def __init__(self, path=None):
        self.path = Path(path) if path is not None else None
        self._lock = RLock()
        self._dispatch = {}
        self._seals = {}
        self._collections = {}
        self._futures = {}
        self._barriers = {}
        self._sequence = 0
        self._previous = '0' * 64
        self._stream = None
        self._unavailable = False
        if self.path:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            self._stream = self.path.open('a+', encoding='utf-8')
            import fcntl
            try:
                fcntl.flock(self._stream.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                self._stream.seek(0)
                for line in self._stream:
                    record = json.loads(line)
                    payload = record['payload']
                    if (payload['sequence'] != self._sequence or
                            payload['previous_hash'] != self._previous or
                            digest(payload) != record['sha256']):
                        raise ValueError('inference journal integrity failure')
                    self._apply(payload['value'])
                    self._sequence += 1
                    self._previous = record['sha256']
                self._stream.seek(0, 2)
            except BaseException:
                self._stream.close()
                raise

    def _apply(self, value):
        event=value['event'];ticket=value['ticket']
        if event not in ('dispatch','completion','collection'):
            raise ValueError('unknown journal event')
        if event!='dispatch' and ticket not in self._dispatch:
            raise ValueError('inference record without dispatch')
        if event=='collection':
            if ticket not in self._seals:raise ValueError('collection without completion seal')
            if not isinstance(value['observer'],str) or not value['observer']:
                raise ValueError('collection observer identifier required')
            target=self._collections;key=(ticket,value['observer'])
        else:
            target=self._dispatch if event=='dispatch' else self._seals;key=ticket
        if key in target:raise ValueError('duplicate immutable inference record')
        target[key]=canonical(value)

    def _append(self, value):
        if self._unavailable:
            raise OSError("inference journal uncertain; recovery inspection required")
        # Serialize before persistence; clients can never mutate recorded values.
        value = json.loads(canonical(value))
        payload = {'sequence': self._sequence, 'previous_hash': self._previous,
                   'value': value}
        sha = digest(payload)
        if self._stream:
            try:
                self._stream.write(canonical({'payload': payload, 'sha256': sha})+'\n')
                self._stream.flush()
                os.fsync(self._stream.fileno())
            except BaseException:
                self._unavailable=True
                raise
        self._apply(value)
        self._sequence += 1
        self._previous = sha

    def dispatch(self, ticket, context, request_id, owner, backend_name, generative, origin, delay=0., timing=None):
        with self._lock:
            if ticket in self._dispatch:
                raise ValueError('inference ticket already dispatched; no implicit retries')
            self._append({'event': 'dispatch', 'ticket': ticket, 'request_id': request_id,
                          'owner': owner, 'backend': backend_name, 'generative': generative,
                          'context': context, 'context_sha256': digest(context),
                          'submitted_sim_time': context['time'], 'wall_origin': origin,
                          'minimum_ready_sim_time': context['time']+delay,
                          'timing':copy.deepcopy(timing)})

    def attach(self, ticket, future):
        barrier=Future()
        with self._lock:
            self._futures[ticket] = future
            self._barriers[ticket] = barrier
        def completed(f):
            try:
                try:
                    response = f.result()
                    value = {'response': copy.deepcopy(vars(response)), 'error': None}
                    finished = response.completed_monotonic
                except Exception as error:
                    category=next((kind.__name__ for kind in
                        (InvalidPlan,LocalPromptLimit,AssertionError,TimeoutError,ConnectionError,OSError,ValueError,RuntimeError)
                        if isinstance(error,kind)), 'RuntimeError')
                    value = {'response': None, 'error': {'type': type(error).__name__,
                             'category':category,'message': str(error)}}
                    finished = time.monotonic()
                with self._lock:
                    dispatch = self.dispatch_record(ticket)
                    origin = dispatch['wall_origin']
                    available = dispatch['minimum_ready_sim_time']
                    replay_available=getattr(f,'available_sim_time',None)
                    if replay_available is not None:available=max(available,replay_available)
                    timing=dispatch.get('timing')
                    if timing is not None:
                        # Virtual availability is assigned before physical dispatch.
                        # Actual completion wall time remains in the raw response.
                        available=timing['available_sim_time']
                    elif dispatch['generative'] and origin is not None:
                        available = max(available, (finished if finished is not None else time.monotonic())-origin)
                    self._append({'event': 'completion', 'ticket': ticket,
                                  'available_sim_time': available,'physical_completed_monotonic':finished, **value})
            except BaseException as error:
                barrier.set_exception(error)
            else:
                barrier.set_result(None)
        future.add_done_callback(completed)

    def dispatch_record(self, ticket):
        with self._lock:
            return json.loads(self._dispatch[ticket])

    def completion_record(self, ticket):
        with self._lock:
            return json.loads(self._seals[ticket]) if ticket in self._seals else None

    def collection_record(self,ticket,observer=None):
        with self._lock:
            if observer is None:observer=self.dispatch_record(ticket)['owner']
            value=self._collections.get((ticket,observer))
            return None if value is None else json.loads(value)

    def record_collection(self,ticket,observer,now,tick,dt,phase,actor_alive):
        if (phase not in ('ordinary_controller_collection','terminal_drain') or
                type(tick) is not int or tick<0 or not math.isfinite(now) or
                not math.isfinite(dt) or dt<=0 or abs(tick*dt-now)>1e-7):
            raise ValueError('invalid engine collection boundary')
        with self._lock:
            seal=self.completion_record(ticket)
            if seal is None:raise UnresolvedInference('collection lacks durable completion seal')
            if phase=='ordinary_controller_collection' and now+1e-8<seal['available_sim_time']:
                raise ValueError('collection before causal availability')
            eligibility=(now if phase=='ordinary_controller_collection' else
                         max(seal['available_sim_time'],round(now+dt,8)))
            record={'event':'collection','ticket':ticket,'observer':observer,'phase':phase,
                    'time':now,'tick':tick,'dt':dt,'actor_alive':bool(actor_alive),
                    'observational_replay_available_sim_time':eligibility,
                    'causal_available_sim_time':seal['available_sim_time'],
                    'scope':'observer receipt only; never replaces causal counterfactual availability'}
            previous=self.collection_record(ticket,observer)
            if previous is not None:
                if previous!=record:raise ValueError('immutable observer collection receipt changed')
                return
            self._append(record)

    def ticket_hash(self, ticket):
        return digest(self.dispatch_record(ticket))

    def wait(self, ticket):
        with self._lock:
            barrier = self._barriers.get(ticket)
            if ticket in self._seals:
                return
        if barrier is None:
            raise UnresolvedInference('unsealed durable dispatch: '+ticket)
        barrier.result()  # Wait for durable seal, not merely HTTP Future.done().
        if self.completion_record(ticket) is None:
            raise UnresolvedInference('completion seal was not persisted: '+ticket)

    def reference(self, ticket):
        return {'ticket': ticket, 'dispatch_sha256': self.ticket_hash(ticket)}

    def view(self, reference,*,observer=None,clock="causal_availability"):
        ticket = reference['ticket']
        with self._lock:
            if ticket not in self._dispatch:
                raise ValueError('pending inference dispatch is absent from supplied journal')
            if self.ticket_hash(ticket) != reference['dispatch_sha256']:
                raise ValueError('pending inference dispatch hash mismatch')
            if ticket not in self._seals and ticket not in self._barriers:
                raise UnresolvedInference('unsealed durable dispatch after restart: '+ticket)
        if clock not in ('causal_availability','owner_observation'):
            raise ValueError('unknown inherited inference clock')
        if clock=='owner_observation':
            owner_receipt=self.collection_record(ticket)
            if owner_receipt is None:raise UnresolvedInference('owner observation receipt is absent; finish original parent first')
            pinned=reference.get('owner_collection_sha256')
            if pinned is not None and pinned!=digest(owner_receipt):raise ValueError('owner collection receipt hash mismatch')
        return JournalFuture(self,ticket,observer=observer,clock=clock)

    def evidence(self, tickets=None):
        tickets = list(self._dispatch) if tickets is None else list(tickets)
        return {ticket: {'dispatch_sha256': self.ticket_hash(ticket),
                         'completion_sha256': digest(self.completion_record(ticket))
                         if self.completion_record(ticket) is not None else None,
                         'owner_collection_sha256':digest(self.collection_record(ticket))
                         if self.collection_record(ticket) is not None else None}
                for ticket in tickets}

    def close(self):
        # The owner closes this only after all backends and branches finish.
        with self._lock:
            if self._stream:
                self._stream.close()
                self._stream = None


class JournalFuture:
    def __init__(self,journal,ticket,*,observer=None,clock='causal_availability'):
        self.journal,self.ticket=journal,ticket
        self.observer=observer or journal.dispatch_record(ticket)['owner']
        self.clock=clock
    def done(self):
        return (self.journal.completion_record(self.ticket) is not None and
                (self.clock!='owner_observation' or self.journal.collection_record(self.ticket) is not None))
    @property
    def available_sim_time(self):
        if self.clock=='owner_observation':
            record=self.journal.collection_record(self.ticket)
            return None if record is None else record['observational_replay_available_sim_time']
        record=self.journal.completion_record(self.ticket)
        return None if record is None else record['available_sim_time']
    @property
    def logical_available_sim_time(self):
        if self.clock=='owner_observation':return self.available_sim_time
        timing=self.journal.dispatch_record(self.ticket).get('timing')
        return timing['available_sim_time'] if timing else (self.available_sim_time if not self.journal.dispatch_record(self.ticket)['generative'] else None)
    def result(self):
        self.journal.wait(self.ticket)
        if self.clock=='owner_observation' and self.journal.collection_record(self.ticket) is None:
            raise UnresolvedInference('owner observation receipt is absent')
        record=self.journal.completion_record(self.ticket)
        if record['error']:
            error=record['error']
            raise _ERRORS.get(error.get('category',error['type']),RuntimeError)(error['message'])
        response=Completion.__new__(Completion)
        response.__dict__.update(copy.deepcopy(record['response']))
        return response
    def record_collection(self,now,tick,dt,phase,actor_alive):
        return self.journal.record_collection(self.ticket,self.observer,now,tick,dt,phase,actor_alive)
    def snapshot_reference(self):
        reference=self.journal.reference(self.ticket)
        reference['availability_clock']=self.clock
        if self.clock=='owner_observation':reference['owner_collection_sha256']=digest(self.journal.collection_record(self.ticket))
        return reference


class JournaledBackend:
    """Independent backend owner plus immutable inherited-request views.

    Supply a fresh underlying backend per branch. Closing a branch waits its own
    requests and its inherited seals but never closes another branch or journal.
    """
    def __init__(self, backend, journal, branch_id,*,inherited_clock='causal_availability'):
        if not isinstance(branch_id, str) or not branch_id:
            raise ValueError('nonempty inference branch identifier required')
        if inherited_clock not in ('causal_availability','owner_observation'):
            raise ValueError('unknown inherited inference clock')
        self.inherited_clock=inherited_clock
        self.backend, self.journal, self.branch_id = backend, journal, branch_id
        self.name, self.generative = backend.name, backend.generative
        self.delay = getattr(backend, 'delay', 0.)
        self.enforces_request_budget=getattr(backend,'enforces_request_budget',False)
        for key in ('timing_mode','latency_kernel_sha256','latency_kernel_measured','latency_calibrated',
                    'timing_fixture','context_token_counter','diagnostic_timing_capability'):
            if hasattr(backend,key):setattr(self,key,getattr(backend,key))
        if hasattr(backend, 'genome'):
            self.genome = backend.genome
        self._engine = None
        self._owned = []
        self._inherited = []
    @property
    def raw_records(self):
        return getattr(self.backend, 'raw_records', [])
    @property
    def lifecycle_records(self):
        return getattr(self.backend, 'lifecycle_records', [])
    def attach_engine(self, engine):
        if self._engine is not None and self._engine is not engine:
            raise ValueError('backend cannot be shared by engines')
        self._engine = engine
        if callable(getattr(self.backend,'attach_engine',None)):self.backend.attach_engine(engine)
    def submit(self, context, request_id):
        ticket = self.branch_id+':'+request_id
        origin = None if self._engine is None else self._engine.wall_start
        if self.generative and origin is None and not hasattr(self,'timing_mode'):
            raise ValueError('live journal dispatch requires established engine wall origin')
        timing=(self.backend.prepare_submission(context,request_id)
                if callable(getattr(self.backend,'prepare_submission',None)) else None)
        self.journal.dispatch(ticket, context, request_id, self.branch_id,
                              self.name, self.generative, origin, self.delay,timing)
        self._owned.append(ticket)
        try:
            future = self.backend.submit(context, request_id)
        except Exception as error:
            future = Future(); future.set_exception(error)
        self.journal.attach(ticket, future)
        return self.journal.view(self.journal.reference(ticket),observer=self.branch_id)
    def inherit(self, reference):
        if reference.get('availability_clock')=='owner_observation' and self.inherited_clock!='owner_observation':
            raise ValueError('cannot silently change inherited observational clock')
        future = self.journal.view(reference,observer=self.branch_id,clock=self.inherited_clock)
        self._inherited.append(future.ticket)
        return future
    def close(self):
        self.backend.close()
        for ticket in self._owned+self._inherited:
            self.journal.wait(ticket)
    def snapshot_contract(self):
        from .snapshot import backend_contract
        return {'adapter':'immutable_inference_journal_v2','backend':backend_contract(self.backend),
                'inherited_clock':self.inherited_clock}
    def snapshot_state(self):
        method=getattr(self.backend,'snapshot_state',None)
        return method() if callable(method) else None
    def restore_state(self,state):
        method=getattr(self.backend,'restore_state',None)
        if not callable(method): raise ValueError('underlying backend lacks restore_state')
        return method(state)
    def accounting(self):
        return self.backend.accounting()
    def fork_evidence(self):
        return {'branch_id': self.branch_id,'inherited_clock':self.inherited_clock,
                'clock_scope':('observational replay only; owner terminal receipts may suppress active counterfactual actors'
                    if self.inherited_clock=='owner_observation' else 'causal physical availability or assigned virtual due; not exact wall-clock observation replay'),
                'journal_path':str(self.journal.path) if self.journal.path else None, 'owned': self.journal.evidence(self._owned),
                'inherited': self.journal.evidence(self._inherited),
                'physical_cost_rule': 'charge only owner; inherited requests are never resubmitted',
                'counterfactual_resource_rule': 'meter pending result once in each branch state'}
