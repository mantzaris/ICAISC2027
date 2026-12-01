"""Ordinary final-validation and fresh diagnostic execution, explicit only.

The coordinator supplies checksum-verified policies and complete world records.
This worker never chooses a finalist, action, checkpoint, seed or probe.
"""
from copy import deepcopy
from dataclasses import asdict
from pathlib import Path
import os,shutil,time
from .selection import need,ValidationAttemptError,GENERATIVE,SEARCHED
from .aggregate import sha,reference
from .schema import digest,Task
from .engine import Engine
from .inference_journal import CompletionJournal,JournaledBackend
from .compressed_evidence import CompressedDurableRecords
from .fixed_llm_tuning import write_new,artifacts
from .request_evidence import reconcile_request_evidence
from .telemetry import GPUTelemetry


def source_inventory():
    return {p.name:sha(p) for p in sorted(Path(__file__).resolve().parent.glob('*.py'))}


class ValidationWorker:
    def __init__(self,config,model_path,inputs_root,*,fixture=False,backend_factory=None,telemetry_factory=GPUTelemetry):
        self.config=deepcopy(config);self.model_path=str(model_path);self.inputs_root=Path(inputs_root).resolve()
        self.fixture=fixture;self.backend_factory=backend_factory;self.telemetry_factory=telemetry_factory
        need(fixture or backend_factory is None,'production cannot inject another policy factory')
        self.execution=config['worker_contract']['execution']
        if not fixture:
            fixed={'concurrency':2,'context_tokens':4096,'runtime_prompt_cap':3904,'runtime_output_cap':192,
                   'temperature':.7,'top_p':.8,'top_k':20,'enable_thinking':False,'runtime_contract_revision':'private_plan_v4'}
            need(all(self.execution.get(k)==v for k,v in fixed.items()),'shared measured runtime contract differs')
            need(config['worker_contract']['source_sha256']==source_inventory(),'worker must execute the full declared source inventory')
            need(config['worker_contract']['model_path']==self.model_path,'tokenizer/model local identity differs')
            need(config['worker_contract']['inputs_root']==str(self.inputs_root),'checkpoint/reference root differs')

    def snapshot_contract(self):
        value=deepcopy(self.config['worker_contract'])
        if not self.fixture:value['source_sha256']=source_inventory()
        return value

    def _backend(self,policy,spec):
        actual=deepcopy(policy);actual['generation_seed']=spec.generation_seed
        if self.fixture:return self.backend_factory(actual)
        from .native_evaluation import make_backend
        raw=make_backend(actual,self.execution,self.model_path,self.inputs_root)
        return raw

    def _validate_backend(self,raw,policy,spec):
        need(raw.name==spec.method and raw.genome==policy['genome'],'actual policy method/genome differs')
        need(getattr(raw,'context_token_counter',None) is not None,'shared exact-token context projection required')
        need(getattr(raw,'timing_mode',None) is None,'virtual timing prohibited in final validation')
        if spec.method in GENERATIVE:
            need(type(raw).__name__=='VLLMBackend' and raw.generative,'actual model transport required')
            contract=raw.snapshot_contract();mapping={'revision':'runtime_contract_revision','output_cap':'runtime_output_cap'}
            for key in ('revision','endpoint','model','model_revision','tokenizer_revision','concurrency','context_tokens','output_cap','temperature','top_p','top_k','enable_thinking'):
                need(contract[key]==self.execution[mapping.get(key,key)],'actual transport differs: '+key)
            need(contract['seed']==spec.generation_seed and contract['genome_sha256']==spec.genome_hash,'actual generation seed/candidate differs')
            need(contract['context_counter_id']==raw.context_token_counter.contract_id,'actual context counter differs')
        else:
            need(type(raw).__name__=='ConventionalBackend' and not raw.generative,'actual frozen nongenerative policy required')

    def _run(self,row,spec,attempt,directory,policy,build_engine,*,snapshot_times=()):
        directory=Path(directory);directory.mkdir(parents=True)
        write_new(directory/'declaration.json',{'job':asdict(spec),'row':row,'policy':policy,'attempt':attempt,
                  'validation_design_sha256':digest(self.config),'worker_contract':self.snapshot_contract()})
        start=time.monotonic();cpu=time.process_time();raw=engine=journal=meter=None
        sinks=[];error=None;cleanup=[];summary=None;metrics=None;probe=None;allocation_start=None;allocation_end=None
        try:
            raw=self._backend(policy,spec)
            if not self.fixture:self._validate_backend(raw,policy,spec)
            need(not self.fixture or not raw.generative,'test worker must issue zero model calls')
            for field in ('raw_records','lifecycle_records'):
                need(not getattr(raw,field,[]),'fresh backend must have no previous requests')
                sink=CompressedDurableRecords(directory/(field+'.jsonl.gz'));sinks.append(sink);setattr(raw,field,sink)
            journal_path=directory/'inference_journal.jsonl'
            # Probe builder's immutable parent-journal copy is installed before
            # opening the append-only child journal, never into the parent path.
            if 'parent_journal' in row:
                parent=Path(row['parent_journal']['path']);need(sha(parent)==row['parent_journal']['sha256'],'parent inference journal changed')
                with parent.open('rb') as source,journal_path.open('xb') as target:
                    shutil.copyfileobj(source,target);target.flush();os.fsync(target.fileno())
            journal=CompletionJournal(journal_path)
            wrapped=JournaledBackend(raw,journal,'validation:'+spec.key,inherited_clock='causal_availability')
            engine=build_engine(wrapped,raw,directory)
            for field in ('events','requests_log','trajectory'):
                sink=CompressedDurableRecords(directory/(field+'.jsonl.gz'),getattr(engine,field));sinks.append(sink);setattr(engine,field,sink)
            sink=CompressedDurableRecords(directory/'network_events.jsonl.gz',engine.network.events);sinks.append(sink);engine.network.events=sink
            if raw.generative:
                allocation_start=time.monotonic()
                meter=self.telemetry_factory(self.config['worker_contract']['gpu_uuid'],directory/'telemetry.jsonl.gz',record_factory=CompressedDurableRecords,
                    extra_sample=lambda:{'sim_time':engine.now,'sim_steps':engine.tick_index})
                meter.start()
            for at in sorted(set(snapshot_times)):
                engine.advance_until(at);engine.snapshot().write(directory/'snapshots'/('time-'+str(at)+'.json'))
            metrics=engine.run()
            if hasattr(engine,'_probe_spec'):
                from .probes import probe_score
                probe=probe_score(engine)
            metrics['valid_latencies_seconds']=sorted(engine.completed[t.id]['time']-t.release for t in engine.world.tasks if t.id in engine.completed)
        except BaseException as caught:error=caught
        finally:
            try:
                if engine is not None:engine.close()
                elif raw is not None:raw.close()
            except BaseException as caught:cleanup.append({'stage':'close','type':type(caught).__name__,'message':str(caught)});error=error or caught
            if meter is not None:
                try:meter.stop();summary=meter.summary()
                except BaseException as caught:cleanup.append({'stage':'telemetry','type':type(caught).__name__,'message':str(caught)});error=error or caught
            allocation_end=time.monotonic()
            physical=[];lifecycle=[];pending=None
            try:
                physical=list(getattr(raw,'raw_records',[]));lifecycle=list(getattr(raw,'lifecycle_records',[]))
                usage=reconcile_request_evidence(physical,lifecycle)
            except BaseException as caught:
                cleanup.append({'stage':'request_evidence','type':type(caught).__name__,'message':str(caught)});error=error or caught
                usage=unreconciled_usage(physical,lifecycle,caught)
            try:
                if engine is not None:pending=engine.backend.fork_evidence()
            except BaseException as caught:
                cleanup.append({'stage':'fork_evidence','type':type(caught).__name__,'message':str(caught)});error=error or caught
                pending={'status':'unknown_inherited_request_provenance','type':type(caught).__name__,'message':str(caught)}
            allocation={'gpu_seconds':summary['allocated_gpu_seconds'] if summary else allocation_end-allocation_start if allocation_start is not None else 0.,
                'requests':usage['requests'],'input_tokens':usage['input_tokens'],'output_tokens':usage['output_tokens'],
                'cpu_seconds':time.process_time()-cpu,'wall_seconds':time.monotonic()-start}
            if summary is not None and summary.get('gpu_energy_joules') is not None:
                allocation['gpu_energy_joules']=summary['gpu_energy_joules']
            elif allocation_start is None:allocation['gpu_energy_joules']=0.
            if not usage['complete'] and error is None:error=AssertionError('request WAL mismatch') if usage['anomalies'] else RuntimeError('unknown physical model usage')
            for sink in reversed(sinks):
                try:sink.close()
                except BaseException as caught:cleanup.append({'stage':'sink_close','type':type(caught).__name__,'message':str(caught)});error=error or caught
            if journal is not None:
                try:journal.close()
                except BaseException as caught:cleanup.append({'stage':'journal_close','type':type(caught).__name__,'message':str(caught)});error=error or caught
            settlement={'costs':allocation,'telemetry':summary,'request_evidence_reconciliation':usage,
                'unknown_usage_request_ids':usage['unresolved_request_ids'],'cleanup_errors':cleanup,
                'allocation_basis':'collector interval' if summary else 'exclusive request-stage wall interval; telemetry unavailable' if allocation_start is not None else 'no GPU request stage began',
                'cpu_energy_joules':None,'server_idle_setup_cost':'separate batch/server receipt; not included in deployment selection tie',
                'pending_inference':pending,
                'error':None if error is None else {'type':type(error).__name__,'message':str(error)}}
            write_new(directory/'settlement.json',settlement)
        classification=metrics['status'] if metrics and metrics['status'] in ('correctness_failed','execution_failed','infrastructure_failed') else None
        if classification and error is None:error=RuntimeError('measured validation '+classification)
        if error is not None:
            classification=classification or ('correctness_failed' if isinstance(error,AssertionError) else 'infrastructure_failed' if isinstance(error,(OSError,TimeoutError,ConnectionError)) else 'execution_failed')
            write_new(directory/'failure.json',{'classification':classification,'type':type(error).__name__,'message':str(error),'costs':allocation,'partial_metrics':metrics,'automatic_retry':False})
            raise ValidationAttemptError(str(error),allocation,classification,usage['unresolved_request_ids']) from error
        if metrics['model_requests']!=allocation['requests']:
            raise ValidationAttemptError('Engine and physical model-request counts differ',allocation,'correctness_failed')
        if probe is not None:metrics['fresh_probe']=probe
        return metrics,allocation

    def execute(self,row,spec,attempt,directory,policy,world_row,provenance,probe_registry):
        from .native_evaluation import world_from_record
        times=[p['snapshot_time'] for p in probe_registry['probes'] if spec.method in SEARCHED and p['source_block']==spec.block and p['realization']==spec.realization]
        def build(wrapped,raw,out):
            return Engine(world_from_record(world_row),wrapped,genome=policy['genome'],wall_clock=raw.generative,
                journal=out/'ledger.jsonl',context_token_counter=getattr(raw,'context_token_counter',None))
        metrics,allocation=self._run(row,spec,attempt,directory,policy,build,snapshot_times=times)
        metrics.update({'analysis_provenance':provenance,'validation_design_sha256':digest(self.config),'policy_sha256':digest(policy)})
        write_new(Path(directory)/'metrics.json',metrics)
        return dict(metrics,episode_directory=str(directory),validation_artifacts=artifacts(directory)),allocation

    def execute_probe(self,row,spec,attempt,directory,policy,parent_directory,parent_result):
        from .snapshot import EngineSnapshot
        from .probes import ProbeSpec,fork_probe
        p=row['probe'];parent_directory=Path(parent_directory)
        snapshot_path=parent_directory/'snapshots'/('time-'+str(p['snapshot_time'])+'.json')
        snapshot=EngineSnapshot.read(snapshot_path,sha(snapshot_path))
        record=dict(row,parent_journal=reference(parent_directory/'inference_journal.jsonl'))
        specification=ProbeSpec(p['id'],p['snapshot_time'],tuple(Task(**t) for t in p['tasks']),p['cut_x'])
        def build(wrapped,raw,out):
            return fork_probe(snapshot,wrapped,specification,journal=out/'ledger.jsonl',expected_genome=policy['genome'],
                              context_token_counter=getattr(raw,'context_token_counter',None))
        metrics,allocation=self._run(record,spec,attempt,directory,policy,build)
        write_new(Path(directory)/'metrics.json',metrics)
        payload={'kind':'fresh_validation_probe','validation_design_sha256':digest(self.config),'probe_registry':self.config['fresh_probe_registry'],
            'probe':p,'policy_key':row['policy_key'],'policy_sha256':digest(policy),'parent_result':parent_result,
            'parent_snapshot':reference(snapshot_path),'parent_journal':record['parent_journal'],
            'metrics':metrics,'directory':str(directory),'artifacts':artifacts(directory),
            'scope':'diagnostic only; newly owned physical calls metered here; inherited dispatches remain charged once to sealed parent'}
        return payload,allocation


def unreconciled_usage(raw,lifecycle,error):
    """Known lower bounds only after verifier failure; never a successful seal."""
    submitted={r.get('request_id') for r in lifecycle if isinstance(r,dict) and r.get('event')=='submitted' and isinstance(r.get('request_id'),str)}
    dispatched={r.get('request_id') for r in lifecycle if isinstance(r,dict) and r.get('event')=='dispatch_intent' and isinstance(r.get('request_id'),str)}
    records={r.get('request_id'):r for r in raw if isinstance(r,dict) and isinstance(r.get('request_id'),str)}
    server={rid for rid,row in records.items() if row.get('server_request')}
    charged=(server|dispatched|(submitted-set(records)))-{None}
    def observed(key):return sum(r[key] for r in records.values() if r.get('server_request') and type(r.get(key)) is int and r[key]>=0)
    return {'requests':len(charged),'input_tokens':observed('prompt_tokens'),'output_tokens':observed('completion_tokens'),
        'raw_server_attempt_ids':sorted(server-{None}),'dispatch_intent_ids':sorted(dispatched-{None}),
        'unresolved_request_ids':sorted(charged)+['UNRECONCILED_WAL'],
        'anomalies':['request verifier failed: '+type(error).__name__+': '+str(error)],'complete':False,'unknown_additional_request_count':True,
        'count_basis':'Observed raw/intents/submissions lower bound only; verifier failed, remaining usage unknown. No successful seal or automatic retry.'}
