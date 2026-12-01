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
        target = self._dispatch if value['event'] == 'dispatch' else self._seals
        ticket = value['ticket']
        if ticket in target:
            raise ValueError('duplicate immutable inference record')
        if value['event'] == 'completion' and ticket not in self._dispatch:
            raise ValueError('completion without dispatch')
        if value['event'] not in ('dispatch', 'completion'):
            raise ValueError('unknown journal event')
        target[ticket] = canonical(value)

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
                                  'available_sim_time': available, **value})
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

    def view(self, reference):
        ticket = reference['ticket']
        with self._lock:
            if ticket not in self._dispatch:
                raise ValueError('pending inference dispatch is absent from supplied journal')
            if self.ticket_hash(ticket) != reference['dispatch_sha256']:
                raise ValueError('pending inference dispatch hash mismatch')
            if ticket not in self._seals and ticket not in self._barriers:
                raise UnresolvedInference('unsealed durable dispatch after restart: '+ticket)
        return JournalFuture(self, ticket)

    def evidence(self, tickets=None):
        tickets = list(self._dispatch) if tickets is None else list(tickets)
        return {ticket: {'dispatch_sha256': self.ticket_hash(ticket),
                         'completion_sha256': digest(self.completion_record(ticket))
                         if self.completion_record(ticket) is not None else None}
                for ticket in tickets}

    def close(self):
        # The owner closes this only after all backends and branches finish.
        with self._lock:
            if self._stream:
                self._stream.close()
                self._stream = None


class JournalFuture:
    def __init__(self, journal, ticket):
        self.journal, self.ticket = journal, ticket
    def done(self):
        return self.journal.completion_record(self.ticket) is not None
    @property
    def available_sim_time(self):
        record = self.journal.completion_record(self.ticket)
        return None if record is None else record['available_sim_time']
    @property
    def logical_available_sim_time(self):
        timing=self.journal.dispatch_record(self.ticket).get('timing')
        return timing['available_sim_time'] if timing else None
    def result(self):
        self.journal.wait(self.ticket)
        record = self.journal.completion_record(self.ticket)
        if record['error']:
            error = record['error']
            raise _ERRORS.get(error.get('category',error['type']), RuntimeError)(error['message'])
        # Return a fresh response; no branch can change the stored completion.
        response = Completion.__new__(Completion)
        response.__dict__.update(copy.deepcopy(record['response']))
        return response
    def snapshot_reference(self):
        return self.journal.reference(self.ticket)


class JournaledBackend:
    """Independent backend owner plus immutable inherited-request views.

    Supply a fresh underlying backend per branch. Closing a branch waits its own
    requests and its inherited seals but never closes another branch or journal.
    """
    def __init__(self, backend, journal, branch_id):
        if not isinstance(branch_id, str) or not branch_id:
            raise ValueError('nonempty inference branch identifier required')
        self.backend, self.journal, self.branch_id = backend, journal, branch_id
        self.name, self.generative = backend.name, backend.generative
        self.delay = getattr(backend, 'delay', 0.)
        self.enforces_request_budget=getattr(backend,'enforces_request_budget',False)
        for key in ('timing_mode','latency_kernel_sha256','latency_kernel_measured','latency_calibrated',
                    'timing_fixture','context_token_counter'):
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
        return self.journal.view(self.journal.reference(ticket))
    def inherit(self, reference):
        future = self.journal.view(reference)
        self._inherited.append(future.ticket)
        return future
    def close(self):
        self.backend.close()
        for ticket in self._owned+self._inherited:
            self.journal.wait(ticket)
    def snapshot_contract(self):
        from .snapshot import backend_contract
        return {'adapter':'immutable_inference_journal_v1','backend':backend_contract(self.backend)}
    def snapshot_state(self):
        method=getattr(self.backend,'snapshot_state',None)
        return method() if callable(method) else None
    def restore_state(self,state):
        method=getattr(self.backend,'restore_state',None)
        if not callable(method): raise ValueError('underlying backend lacks restore_state')
        return method(state)
    def fork_evidence(self):
        return {'branch_id': self.branch_id, 'journal_path':str(self.journal.path) if self.journal.path else None, 'owned': self.journal.evidence(self._owned),
                'inherited': self.journal.evidence(self._inherited),
                'physical_cost_rule': 'charge only owner; inherited requests are never resubmitted',
                'counterfactual_resource_rule': 'meter pending result once in each branch state'}
