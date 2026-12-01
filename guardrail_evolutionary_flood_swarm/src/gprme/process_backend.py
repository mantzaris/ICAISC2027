"""Spawned private policy workers with bounded real local-model dispatch.

The parent is the trusted simulator/enforcer. Each worker receives only its own
actor projections, never an Engine/World handle. Recorded mode is deterministic
correctness replay, not live inference or a throughput measurement.
"""
from concurrent.futures import Future, ThreadPoolExecutor
import copy
import json
import multiprocessing as mp
import threading
import time
from .schema import canonical, digest, compile_genome, DEFAULT_GENOME
from .serving import Completion, VLLMBackend, LocalPromptLimit
from .evidence import DurableRecords


class UncertainDispatchCapacity(OSError):
    """Unknown server work retains its global request slot until fenced."""


class ActorProcessFailure(OSError):
    """An actor failed; explicit lifecycle authorization is needed to restart."""


class AvailableFuture(Future):
    def __init__(self, available_sim_time):
        super().__init__(); self.available_sim_time=available_sim_time


def _recorded_response(record):
    if record.get('error'):
        error=record['error']
        kinds={'LocalPromptLimit':LocalPromptLimit,'TimeoutError':TimeoutError,
               'ConnectionError':ConnectionError,'OSError':OSError,'AssertionError':AssertionError,
               'ValueError':ValueError,'RuntimeError':RuntimeError}
        raise kinds.get(error.get('category',error.get('type')),RuntimeError)(error['message'])
    return _response(record['completion'])


def _response(value):
    response=Completion.__new__(Completion)
    response.__dict__.update(json.loads(canonical(value)))
    return response


class _ForwardRecords(list):
    """ACK only after parent sink persistence; dispatch WAL precedes HTTP."""
    def __init__(self,pipe,actor,generation,stream):
        super().__init__();self.pipe=pipe;self.actor=actor;self.generation=generation;self.stream=stream
    def append(self,record):
        value=json.loads(canonical(record))
        self.pipe.send(canonical({'event':'worker_record','actor':self.actor,
            'generation':self.generation,'stream':self.stream,'record':value}))
        acknowledgement=json.loads(self.pipe.recv())
        if acknowledgement!={'event':'record_persisted','sha256':digest(value)}:
            raise AssertionError('process evidence acknowledgement mismatch')
        super().append(value)


def _worker(pipe, actor_id, generation, mode, configuration, history):
    """Spawn target: arguments are a pipe and copied local/configuration values."""
    service=None
    try:
        if mode=='live':
            service=VLLMBackend(**configuration,concurrency=1)
            service.raw_records=_ForwardRecords(pipe,actor_id,generation,'raw')
            service.lifecycle_records=_ForwardRecords(pipe,actor_id,generation,'lifecycle')
        private_history=json.loads(canonical(history))
        pipe.send(canonical({'event':'ready','actor':actor_id,'generation':generation,
                             'history_count':len(private_history)}))
        while True:
            message=pipe.recv()
            if message is None:break
            request=json.loads(message);context=request['context']
            if context['agent']['id']!=actor_id:
                raise ValueError('cross-actor context rejected at process boundary')
            private_history.append(context)
            try:
                if mode=='live':
                    before_raw=len(service.raw_records);before_life=len(service.lifecycle_records)
                    result=service.submit(context,request['request_id']).result()
                    raw=list(service.raw_records[before_raw:]);life=list(service.lifecycle_records[before_life:])
                else:
                    record=request['record']
                    if record['context_sha256']!=digest(context):
                        raise ValueError('recorded request context mismatch')
                    result=_recorded_response(record);raw=[];life=[]
                pipe.send(canonical({'event':'completion','actor':actor_id,'generation':generation,
                    'request_id':request['request_id'],'context_sha256':digest(context),
                    'completion':vars(result),'raw_records':raw,'lifecycle_records':life,'records_streamed':mode=='live',
                    'history_count':len(private_history),
                    'history_sha256':digest(private_history)}))
            except Exception as error:
                raw=list(service.raw_records[before_raw:]) if mode=='live' else []
                life=list(service.lifecycle_records[before_life:]) if mode=='live' else []
                category=('policy' if isinstance(error,LocalPromptLimit) else
                          'infrastructure' if isinstance(error,(OSError,TimeoutError,ConnectionError)) else
                          'correctness' if isinstance(error,AssertionError) else 'execution')
                pipe.send(canonical({'event':'failure','actor':actor_id,'generation':generation,
                    'request_id':request['request_id'],'context_sha256':digest(context),
                    'error_type':type(error).__name__,'error':str(error),'category':category,
                    'raw_records':raw,'lifecycle_records':life,'records_streamed':mode=='live','history_count':len(private_history),
                    'history_sha256':digest(private_history)}))
    except BaseException as error:
        try:pipe.send(canonical({'event':'worker_failed','actor':actor_id,'generation':generation,
                                'error_type':type(error).__name__,'error':str(error)}))
        except (BrokenPipeError,EOFError,OSError):pass
    finally:
        if service is not None:service.close()
        pipe.close()


class RecordedBackend:
    """Same immutable completion bank as process replay, without IPC."""
    name='RECORDED_COMPLETION_REPLAY'
    generative=False
    enforces_request_budget=True
    delay=0.
    def __init__(self, bank):
        self.bank=json.loads(canonical(bank));self.raw_records=[];self.lifecycle_records=[]
    def submit(self,context,request_id):
        record=self.bank[request_id]
        if record['context_sha256']!=digest(context):raise ValueError('recorded request context mismatch')
        future=AvailableFuture(record['available_sim_time'])
        try:future.set_result(_recorded_response(record))
        except Exception as error:future.set_exception(error)
        return future
    def close(self):pass
    def snapshot_contract(self):return {'mode':'recorded','bank_sha256':digest(self.bank)}


class ProcessBackend:
    """One spawned policy process per actor, at most two global active requests.

    Supply a loopback VLLMBackend configuration for live mode. Recorded mode
    requires exact contexts, completions and source simulation availability. It
    waits for IPC within submit so CPU scheduling cannot perturb replay state;
    live mode is fully asynchronous and meters queue/startup/IPC latency.
    """
    delay=0.
    def __init__(self, *, mode, configuration=None, bank=None, concurrency=2, timeout=240.):
        if mode not in ('live','recorded') or concurrency!=2 or timeout<=0:
            raise ValueError('declared process mode, global concurrency2 and positive timeout required')
        self.mode=mode;self.generative=mode=='live';self.enforces_request_budget=True
        self.name='FIXED_LLM_SEPARATE_PROCESSES' if self.generative else RecordedBackend.name
        self.configuration=json.loads(canonical(configuration or {}))
        self.configuration.pop('concurrency',None)
        self.bank=json.loads(canonical(bank or {}))
        if self.generative:
            required={'endpoint','model','model_revision','tokenizer_path','tokenizer_revision'}
            if not required<=self.configuration.keys():raise ValueError('complete pinned local serving configuration required')
            from urllib.parse import urlparse
            if urlparse(self.configuration['endpoint']).hostname not in ('localhost','127.0.0.1','::1'):
                raise ValueError('process live endpoint must be loopback')
        self.genome=compile_genome(self.configuration.get('genome',DEFAULT_GENOME))
        self.timeout=timeout;self.pool=ThreadPoolExecutor(max_workers=concurrency,thread_name_prefix='actor-dispatch')
        self.context=mp.get_context('spawn');self.workers={};self.history={};self.generations={}
        self.failed=set();self.outstanding=set();self.active=0;self.peak_active=0;self.unknown_work={};self.request_ids=set()
        self.raw_records=[];self.lifecycle_records=[];self._lock=threading.RLock();self.closed=False
        self._engine=None

    def attach_engine(self,engine):
        if self._engine is not None and self._engine is not engine:
            raise ValueError('process backend cannot be shared by engines')
        self._engine=engine

    def _emit(self,event,**values):
        self.lifecycle_records.append({'event':event,'monotonic':time.monotonic(),**values})

    def _ensure(self, actor, *, prior_history):
        with self._lock:
            if actor in self.failed:raise ActorProcessFailure('actor requires explicit restart: '+actor)
            if actor in self.workers:
                process,pipe=self.workers[actor]
                if not process.is_alive():
                    self.failed.add(actor)
                    raise ActorProcessFailure('actor exited without completion: '+actor)
                return process,pipe
            parent,child=self.context.Pipe()
            generation=self.generations.get(actor,0)
            process=self.context.Process(target=_worker,args=(child,actor,generation,self.mode,
                self.configuration,json.loads(canonical(prior_history))),name='policy-'+actor)
            process.start();child.close();self.workers[actor]=(process,parent)
            self._emit('actor_started',actor=actor,pid=process.pid,generation=generation)
        if not parent.poll(self.timeout):raise ActorProcessFailure('actor initialization timeout: '+actor)
        ready=json.loads(parent.recv())
        if ready.get('event')!='ready':raise ActorProcessFailure('actor initialization failed: '+canonical(ready))
        self._emit('actor_ready',actor=actor,pid=process.pid,generation=generation,
                   private_history_count=ready['history_count'])
        return process,parent

    def submit(self, context, request_id):
        if self.generative and not all(isinstance(s,DurableRecords) for s in (self.raw_records,self.lifecycle_records)):
            raise ValueError('live process backend requires durable raw and lifecycle sinks before dispatch')
        context=json.loads(canonical(context));actor=context['agent']['id'];submitted=time.monotonic()
        if self.mode=='recorded' and self.bank[request_id]['context_sha256']!=digest(context):
            # Replay input corruption is a synchronous contract failure in both
            # adapters. The child independently repeats this check after IPC.
            raise ValueError('recorded request context mismatch')
        with self._lock:
            if self.closed:raise RuntimeError('closed process backend')
            if actor in self.failed:raise ActorProcessFailure('explicit restart required: '+actor)
            if actor in self.outstanding:raise ValueError('one unresolved request per actor required')
            if request_id in self.request_ids:raise ValueError('duplicate request ID cannot be reissued')
            self.request_ids.add(request_id)
            self.outstanding.add(actor)
            prior=copy.deepcopy(self.history.setdefault(actor,[]));self.history[actor].append(context)
            self._emit('submitted',request_id=request_id,actor=actor,context=context,
                       context_sha256=digest(context),mode=self.mode)
        future=self.pool.submit(self._dispatch,context,request_id,submitted,prior)
        if self.mode=='recorded':
            # This explicitly non-live mode gates on recorded simulation time,
            # not nondeterministic parent CPU progress while child IPC runs.
            available=self.bank[request_id]['available_sim_time']
            wrapped=AvailableFuture(available)
            try:wrapped.set_result(future.result())
            except Exception as error:wrapped.set_exception(error)
            return wrapped
        return future

    def _dispatch(self, context, request_id, submitted, prior):
        actor=context['agent']['id'];started=time.monotonic();dispatch_seen=False;terminal_seen=False
        charged=False;recorded_failure=False
        try:
            with self._lock:
                if self.active+len(self.unknown_work)>=2:
                    raise UncertainDispatchCapacity('unknown server work retains dispatcher capacity')
                self.active+=1;charged=True;self.peak_active=max(self.peak_active,self.active+len(self.unknown_work))
            process,pipe=self._ensure(actor,prior_history=prior)
            request={'context':context,'request_id':request_id}
            if self.mode=='recorded':request['record']=self.bank[request_id]
            self._emit('ipc_dispatch',request_id=request_id,actor=actor,pid=process.pid,
                       worker_queue_seconds=started-submitted)
            pipe.send(canonical(request))
            deadline=time.monotonic()+self.timeout
            while True:
                if not pipe.poll(max(0,deadline-time.monotonic())):
                    raise ActorProcessFailure('actor response timeout: '+actor)
                reply=json.loads(pipe.recv());received=time.monotonic()
                if reply.get('event')!='worker_record':break
                if reply.get('actor')!=actor or reply.get('generation')!=self.generations.get(actor,0):
                    raise AssertionError('cross-actor evidence stream')
                value=reply['record']
                enriched={**value,'process_actor':actor,'process_pid':process.pid,
                          'process_generation':self.generations.get(actor,0),
                          'parent_submit_monotonic':submitted,'parent_received_monotonic':received,
                          'parent_end_to_end_seconds':received-submitted,
                          'worker_queue_seconds':started-submitted}
                if reply['stream']=='raw':
                    self.raw_records.append(enriched);terminal_seen=True
                elif reply['stream']=='lifecycle':
                    self.lifecycle_records.append(enriched)
                    if value.get('event')=='dispatch_intent':dispatch_seen=True
                else:raise AssertionError('unknown process evidence stream')
                pipe.send(canonical({'event':'record_persisted','sha256':digest(value)}))
            if reply.get('event') not in ('completion','failure'):
                raise ActorProcessFailure('actor failed: '+canonical(reply))
            if reply.get('request_id')!=request_id or reply.get('context_sha256')!=digest(context):
                raise AssertionError('actor response/request identity mismatch')
            for record in ([] if reply.get('records_streamed') else reply['raw_records']):
                self.raw_records.append({**record,'process_actor':actor,'process_pid':process.pid,
                    'process_generation':self.generations.get(actor,0),
                    'parent_submit_monotonic':submitted,'parent_received_monotonic':received,
                    'parent_end_to_end_seconds':received-submitted,'worker_queue_seconds':started-submitted})
            for record in ([] if reply.get('records_streamed') else reply['lifecycle_records']):
                self.lifecycle_records.append({**record,'process_actor':actor,'process_pid':process.pid})
            self._emit('ipc_completed',request_id=request_id,actor=actor,pid=process.pid,
                       private_history_count=reply['history_count'],private_history_sha256=reply['history_sha256'],
                       end_to_end_seconds=received-submitted,worker_queue_seconds=started-submitted)
            if reply['event']=='failure':
                if self.mode=='recorded':
                    recorded_failure=True
                    kinds={'LocalPromptLimit':LocalPromptLimit,'TimeoutError':TimeoutError,
                           'ConnectionError':ConnectionError,'OSError':OSError,'AssertionError':AssertionError,
                           'ValueError':ValueError,'RuntimeError':RuntimeError}
                    raise kinds.get(reply['error_type'],RuntimeError)(reply['error'])
                errors={'policy':LocalPromptLimit,'infrastructure':OSError,'correctness':AssertionError,'execution':RuntimeError}
                raise errors[reply['category']](reply['error'])
            response=_response(reply['completion'])
            if self.generative:
                self._emit('worker_completion_clock',request_id=request_id,actor=actor,
                           worker_completed_monotonic=response.completed_monotonic,
                           parent_available_monotonic=received)
                response.completed_monotonic=received
                response.latency_seconds=received-submitted
            return response
        except (ConnectionError,EOFError,ActorProcessFailure) as error:
            if recorded_failure:raise  # A recorded model error is not a fresh actor-process crash.
            with self._lock:self.failed.add(actor)
            if self.generative and dispatch_seen and not terminal_seen:
                with self._lock:self.unknown_work[request_id]={'actor':actor,'reason':str(error),'dispatch_intent_persisted':True}
            if self.generative and not terminal_seen:
                self.raw_records.append({'request_id':request_id,'kind':'runtime','origin':'process_worker',
                    'context':context,'status':'completion_unknown' if dispatch_seen else 'worker_failed_before_dispatch',
                    'server_request':dispatch_seen,'actual_server_receipt_unknown':dispatch_seen,
                    'prompt_tokens':None,'completion_tokens':None,'error':str(error),
                    'process_actor':actor,'parent_submit_monotonic':submitted,
                    'end_wall':time.monotonic()})
            self._emit('actor_failed',actor=actor,request_id=request_id,error_type=type(error).__name__,
                       error=str(error),unknown_request_work=self.generative)
            raise ActorProcessFailure(str(error)) from error
        finally:
            with self._lock:
                if charged:self.active-=1
                self.outstanding.discard(actor)

    @staticmethod
    def _terminate_owned(process):
        process.terminate();process.join(1.)
        if process.is_alive():process.kill();process.join(2.)

    def stop_actor(self, actor, *, reason):
        """Explicit owned-worker fault injection; never silently restarted."""
        if not reason:raise ValueError('explicit process-stop reason required')
        with self._lock:
            process,pipe=self.workers[actor];self.failed.add(actor)
            self._emit('actor_stop_authorized',actor=actor,pid=process.pid,reason=reason)
            self._terminate_owned(process)

    def restart_actor(self, actor, *, reason):
        """Explicit restart restores only this actor's submitted private history.

        A failed/unknown request is never resubmitted. A subsequent new request
        must receive its own request ID and ordinary budget debit.
        """
        if not reason:raise ValueError('explicit restart reason required')
        with self._lock:
            if actor in self.outstanding:raise ValueError('settle failed request before restart')
            if self._engine is not None and self._engine.agents[actor].pending is not None:
                raise ValueError('engine must collect failed request before process restart')
            if actor not in self.failed:raise ValueError('actor has no declared failure')
            process,pipe=self.workers.pop(actor)
            if process.is_alive():self._terminate_owned(process)
            pipe.close();self.generations[actor]=self.generations.get(actor,0)+1;self.failed.remove(actor)
            self._emit('actor_restart_authorized',actor=actor,reason=reason,generation=self.generations[actor])
        self._ensure(actor,prior_history=self.history.get(actor,[]))
        if self._engine is not None:
            agent=self._engine.agents[actor];agent.role_since=self._engine.now
            agent.pending_triggers.setdefault('startup',self._engine.now)
            self._engine.emit('policy_process_restarted',agent=actor,reason=reason,
                              role_hold_reset=self._engine.now,credits_and_budgets_preserved=True)

    def resolve_unknown_work(self,request_id,*,fencing_evidence):
        """Caller attests completion or server fencing; restart alone is insufficient."""
        if not isinstance(fencing_evidence,dict) or not fencing_evidence:
            raise ValueError('explicit immutable completion/fencing evidence required')
        evidence=json.loads(canonical(fencing_evidence))
        with self._lock:
            if request_id not in self.unknown_work:raise ValueError('no unknown request to resolve')
            self._emit('unknown_work_resolved',request_id=request_id,fencing_evidence=evidence)
            del self.unknown_work[request_id]

    def snapshot_contract(self):
        return {'revision':'spawned_actor_backend_v1','mode':self.mode,'configuration':self.configuration,
                'global_concurrency':2,'timeout_seconds':self.timeout,'bank_sha256':digest(self.bank),
                'causal_live_availability':'parent_receives_worker_response'}
    def snapshot_state(self):
        with self._lock:return {'private_histories':copy.deepcopy(self.history),'generations':dict(self.generations),'unknown_work':copy.deepcopy(self.unknown_work),'request_ids':sorted(self.request_ids)}
    def restore_state(self,state):
        if self.workers or self.outstanding:raise ValueError('restore process state before starting workers')
        self.history=copy.deepcopy(state['private_histories']);self.generations=dict(state['generations']);self.unknown_work=copy.deepcopy(state.get('unknown_work',{}));self.request_ids=set(state.get('request_ids',[]))
    def close(self):
        if self.closed:return
        self.closed=True;self.pool.shutdown(wait=True,cancel_futures=False)
        for process,pipe in self.workers.values():
            if process.is_alive():
                try:pipe.send(None)
                except (BrokenPipeError,EOFError,OSError):pass
        for actor,(process,pipe) in self.workers.items():
            process.join(self.timeout)
            if process.is_alive():
                self._terminate_owned(process)
                self._emit('actor_forced_stop',actor=actor,pid=process.pid)
            self._emit('actor_closed',actor=actor,pid=process.pid,exitcode=process.exitcode)
            pipe.close()


def execution_fingerprint(engine):
    """Exact terminal trusted-domain state, excluding transport/CPU wall meters."""
    from .snapshot import encode,_EXCLUDE
    if any(a.pending is not None for a in engine.agents.values()):
        raise ValueError('fingerprint requires all requests settled')
    state={'engine':{k:v for k,v in vars(engine).items() if k not in _EXCLUDE},
           'agents':{aid:vars(agent) for aid,agent in engine.agents.items()},
           'world':engine.world,'network':{k:v for k,v in vars(engine.network).items() if k!='world'},
           'ledger':{'credits':engine.ledger.credits,'host_capacity':engine.ledger.host_capacity,
                     'data':engine.ledger.snapshot()}}
    return digest(encode(state))
