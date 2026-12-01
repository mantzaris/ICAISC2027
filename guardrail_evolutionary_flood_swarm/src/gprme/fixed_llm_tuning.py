"""Ordinary-only fixed-LLM development tuning; no held-out-world access.

A fixed complete grid is ranked only after every sealed episode is verified.
Unknown attempts are never resubmitted, policy failures remain numeric outcomes,
and production execution always uses the real measured-wall transport.
"""
from dataclasses import asdict
from pathlib import Path
import copy,hashlib,json,math,os,shutil,time
from .banks import ScenarioBank
from .jobs import JobSpec,JobStore
from .schema import digest,compile_genome
from .engine import Engine
from .inference_journal import CompletionJournal,JournaledBackend
from .compressed_evidence import CompressedDurableRecords
from .telemetry import GPUTelemetry
from .request_evidence import reconcile_request_evidence


def require(value,message):
    if not value:raise ValueError(message)

def checksum(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def write_new(path,value):
    path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,sort_keys=True,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
    fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)

def artifacts(directory):
    return {str(p.relative_to(directory)):{'sha256':checksum(p),'bytes':p.stat().st_size}
            for p in sorted(Path(directory).rglob('*')) if p.is_file()}

def verify_artifacts(directory,expected):
    directory=Path(directory).resolve()
    for name,record in expected.items():
        path=(directory/name).resolve()
        require(directory in path.parents and path.is_file(),'missing or escaped tuning artifact')
        require(path.stat().st_size==record['bytes'] and checksum(path)==record['sha256'],'tuning artifact checksum mismatch: '+name)


def validate_design(config,bank,*,fixture=False):
    require(config['schema']=='fixed_llm_tuning_v1','unknown tuning schema')
    require(config['method']=='FIXED_LLM','fixed LLM method required')
    require(config['suite']=='DEVELOPMENT_TUNING','tuning suite must be DEVELOPMENT_TUNING')
    require(config['validation_world_access'] is False and config['confirmatory'] is False,'no held-out access in tuning')
    require(config['automatic_infrastructure_retry'] is False,'no automatic tuning retry')
    require(config['execution']['timing_mode']=='measured_wall_clock','fixed tuning uses measured wall timing')
    fixed={'engine':'cpu_reference_v1','runtime_contract_revision':'private_plan_v4','concurrency':2,'context_tokens':4096,'runtime_prompt_cap':3904,'runtime_output_cap':192,'temperature':.7,'top_p':.8,'top_k':20,'enable_thinking':False}
    require(all(config['execution'].get(k)==v for k,v in fixed.items()),'registered common runtime caps/settings differ')
    require(checksum(bank.path)==config['bank_file_sha256'],'tuning bank checksum mismatch')
    worlds=config['world_ids'];seeds=config['generation_seeds'];candidates=config['candidates']
    require(worlds and len(set(worlds))==len(worlds),'distinct tuning worlds required')
    require(seeds and len(set(seeds))==len(seeds) and all(type(s) is int for s in seeds),'distinct generation seeds required')
    for identifier in worlds:
        require(identifier in bank.scenarios and bank.scenarios[identifier][0]=='DEVELOPMENT_TUNING','non-tuning world prohibited')
    require(config['realization_ids']==[0],'this grid has one physical realization per world')
    require(len({c['id'] for c in candidates})==len(candidates) and len({c['genome_sha256'] for c in candidates})==len(candidates),'distinct candidate identities required')
    for c in candidates:
        require(digest(compile_genome(c['genome']))==c['genome_sha256'],'candidate genome checksum mismatch')
    if fixture:
        require(config['evidence_class']=='synthetic_test_fixture','fixture label required')
    else:
        require(config['evidence_class']=='actual_model_development','actual-model evidence required')
        require(len(worlds)==12 and len(seeds)==2 and len(candidates)==6,'complete six-by-twelve-by-two grid required')
        require(worlds==[r['id'] for r in bank.document['suites']['DEVELOPMENT_TUNING']],'exact complete tuning bank required')
        require(all(bank.scenarios[w][1].get('bodies',8)==8 and bank.scenarios[w][1].get('horizon',180)==180 for w in worlds),'registered N8/180s worlds required')
        anchor=config['anchor_genome'];require(digest(anchor)==config['anchor_genome_sha256'],'anchor genome checksum mismatch')
        require(config['plan_texts'][0]==anchor['plan'] and len(set(config['plan_texts']))==3,'three distinct fixed plan texts required')
        expected=[]
        for limits in ((8,8,4),(24,24,8)):
            for plan_index,text in enumerate(config['plan_texts']):
                genome=copy.deepcopy(anchor);genome['plan']=text
                require([r['store'] for r in genome['memory']]==['observations','tasks','assertions'],'fixed memory clause order required')
                for clause,limit in zip(genome['memory'],limits):clause['limit']=limit
                expected.append((list(limits),plan_index,genome))
        require([(c['memory_limits'],c['plan_index'],c['genome']) for c in candidates]==expected,'candidate grid changed fields beyond plan/memory factorial')
        require(candidates[0]['genome']==anchor,'unchanged current v4 seed required')
    rows=grid(config)
    require(config['episode_count']==len(rows),'episode count mismatch')
    require(config['maximum_runtime_calls']==sum(12*bank.scenarios[r['world_id']][1].get('bodies',8) for r in rows),'runtime call ceiling mismatch')
    return rows


def grid(config):
    candidates=config['candidates'];rows=[]
    for wi,world in enumerate(config['world_ids']):
        for si,seed in enumerate(config['generation_seeds']):
            shift=(wi+si)%len(candidates)
            for candidate in candidates[shift:]+candidates[:shift]:
                rows.append({'world_id':world,'generation_seed':seed,'candidate_id':candidate['id'],'genome_sha256':candidate['genome_sha256'],'realization':0})
    return rows


def require_allocation(config):
    allocation=config.get('request_reserve_allocation')
    require(isinstance(allocation,dict) and allocation.get('source')=='existing_request_reserve' and allocation.get('id'),'explicit existing request reserve allocation required')
    require(type(allocation.get('requests')) is int and allocation['requests']>=config['maximum_runtime_calls'],'reserve must cover entire fixed-grid call ceiling')
    cap=config.get('gpu_admission_budget_seconds');reservation=config.get('episode_reservation_seconds')
    require(isinstance(cap,(int,float)) and math.isfinite(cap) and cap>0,'finite GPU admission budget required')
    require(isinstance(reservation,(int,float)) and math.isfinite(reservation) and reservation>=180,'episode reservation must cover horizon')
    require(type(config['minimum_free_bytes']) is int and config['minimum_free_bytes']>=20*1024**3,'at least20GiB disk reserve required')


class OrdinaryTuningRunner:
    def __init__(self,root,config,bank,backend_factory,*,source_commit,gpu_uuid=None,
                 telemetry_factory=GPUTelemetry,fixture=False,world_factory=None,source_bundle_sha256=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.config=copy.deepcopy(config);self.bank=bank;self.fixture=fixture
        self.rows=validate_design(config,bank,fixture=fixture);self.backend_factory=backend_factory
        self.source_commit=source_commit;self.source_bundle_sha256=source_bundle_sha256 or 'synthetic_fixture';self.gpu_uuid=gpu_uuid;self.telemetry_factory=telemetry_factory
        self.world_factory=world_factory or bank.world;self.store=JobStore(self.root/'jobs')
        self.candidates={c['id']:c for c in config['candidates']};self.stop_requested=False
        if not fixture:
            require_allocation(config);require(gpu_uuid,'selected GPU UUID required')
            require(isinstance(source_bundle_sha256,str) and len(source_bundle_sha256)==64,'frozen source bundle SHA256 required')
            require(world_factory is None,'production world factory must use registered ScenarioBank')

    def specification(self,row):
        c=self.config['execution']
        return JobSpec('FIXED_LLM','FIXTURE' if self.fixture else 'DEVELOPMENT_TUNING',row['world_id'],0,0,row['generation_seed'],
                       c['engine'],'synthetic_test_fixture' if self.fixture else c['timing_mode'],row['genome_sha256'],digest({'configuration':self.config,'source_bundle_sha256':self.source_bundle_sha256}),
                       c['model_revision'],c['tokenizer_revision'],self.source_commit)

    def _validate_backend(self,raw,candidate,seed):
        if self.fixture:
            require(not raw.generative,'synthetic fixture must be nongenerative');return
        require(raw.generative and type(raw).__name__=='VLLMBackend','actual VLLMBackend required')
        require(getattr(raw,'timing_mode',None) is None,'virtual timing prohibited in fixed wall tuning')
        contract=raw.snapshot_contract();expected=self.config['execution']
        mapping={'revision':'runtime_contract_revision','output_cap':'runtime_output_cap'}
        for key in ('revision','endpoint','model','model_revision','tokenizer_revision','concurrency','context_tokens','output_cap','temperature','top_p','top_k','enable_thinking'):
            require(contract.get(key)==expected[mapping.get(key,key)],'actual transport differs: '+key)
        require(contract['seed']==seed and contract['genome_sha256']==candidate['genome_sha256'],'actual candidate/seed differs')
        require(contract.get('context_counter_id')==getattr(raw.context_token_counter,'contract_id',None),'shared context projection contract differs')

    def _completed(self,spec):
        result=self.store.result(spec);payload=result['metrics']
        directory=self.root/'episodes'/spec.key/result['attempt']
        require(result['outcome'] in ('completed','policy_failure'),'non-policy failure cannot select')
        require(json.loads((self.store.root/spec.key/'spec.json').read_text())==asdict(spec),'sealed JobStore specification differs')
        require(payload['job']==asdict(spec) and payload['candidate_sha256']==spec.genome_hash,'sealed tuning identity mismatch')
        verify_artifacts(directory,payload['artifacts'])
        require(payload['metrics']['status'] in ('completed','policy_failed'),'sealed unsuccessful infrastructure cannot select')
        status=payload['metrics']['status'];policy_failed=status=='policy_failed'
        require((result['outcome']=='policy_failure')==policy_failed and (result['policy_failure'] is not None)==policy_failed,'sealed policy failure classification differs')
        require(json.loads((directory/'metrics.json').read_text())==payload['metrics'],'sealed metrics differ from retained metrics.json')
        require(json.loads((directory/'settlement.json').read_text())['costs']==result['costs'],'sealed costs differ from retained settlement.json')
        return result

    def _run_episode(self,row,spec,attempt):
        directory=self.root/'episodes'/spec.key/attempt;directory.mkdir(parents=True)
        candidate=self.candidates[row['candidate_id']]
        write_new(directory/'declaration.json',{'job':asdict(spec),'row':row,'candidate':candidate,'attempt':attempt})
        raw=engine=journal=telemetry=None;sinks=[];summary=None;metrics=None;error=None;cleanup=[]
        start=time.monotonic();cpu=time.process_time();allocation_start=None;allocation_end=None
        try:
            raw=self.backend_factory(candidate['genome'],row['generation_seed']);self._validate_backend(raw,candidate,row['generation_seed'])
            for field in ('raw_records','lifecycle_records'):
                if not hasattr(raw,field):setattr(raw,field,[])
                require(not getattr(raw,field),'fresh unshared transport required')
                sink=CompressedDurableRecords(directory/(field+'.jsonl.gz'));sinks.append(sink);setattr(raw,field,sink)
            journal=CompletionJournal(directory/'inference_journal.jsonl');wrapped=JournaledBackend(raw,journal,'ordinary')
            engine=Engine(self.world_factory(row['world_id']),wrapped,genome=candidate['genome'],wall_clock=not self.fixture,
                          journal=directory/'ledger.jsonl',context_token_counter=getattr(raw,'context_token_counter',None))
            for field in ('events','requests_log','trajectory'):
                sink=CompressedDurableRecords(directory/(field+'.jsonl.gz'),getattr(engine,field));sinks.append(sink);setattr(engine,field,sink)
            sink=CompressedDurableRecords(directory/'network_events.jsonl.gz',engine.network.events);sinks.append(sink);engine.network.events=sink
            if not self.fixture:
                telemetry=self.telemetry_factory(self.gpu_uuid,directory/'telemetry.jsonl.gz',record_factory=CompressedDurableRecords,
                    extra_sample=lambda:{'sim_time':engine.now,'sim_steps':engine.tick_index})
                allocation_start=time.monotonic();telemetry.start()
            metrics=engine.run()
        except BaseException as caught:error=caught
        finally:
            try:
                if engine is not None:engine.close()
                elif raw is not None:raw.close()
            except BaseException as caught:
                cleanup.append({'stage':'engine_close','type':type(caught).__name__,'message':str(caught)});error=error or caught
            if telemetry is not None:
                try:telemetry.stop();summary=telemetry.summary()
                except BaseException as caught:
                    cleanup.append({'stage':'telemetry_stop','type':type(caught).__name__,'message':str(caught)});error=error or caught
                allocation_end=time.monotonic()
            physical=list(getattr(raw,'raw_records',[]));usage=reconcile_request_evidence(physical,list(getattr(raw,'lifecycle_records',[])));unknown=usage['unresolved_request_ids']
            costs={'gpu_seconds':summary['allocated_gpu_seconds'] if summary else (allocation_end-allocation_start if allocation_start is not None and allocation_end is not None else 0.),
                   'requests':usage['requests'],'input_tokens':usage['input_tokens'],'output_tokens':usage['output_tokens'],
                   'cpu_seconds':time.process_time()-cpu,'wall_seconds':time.monotonic()-start}
            if not usage['complete'] and error is None:error=AssertionError('request WAL integrity mismatch') if usage['anomalies'] else RuntimeError('unknown dispatched usage; requires inspection')
            for sink in reversed(sinks):
                try:sink.close()
                except BaseException as caught:cleanup.append({'stage':'sink_close','type':type(caught).__name__,'message':str(caught)});error=error or caught
            if journal is not None:
                try:journal.close()
                except BaseException as caught:cleanup.append({'stage':'journal_close','type':type(caught).__name__,'message':str(caught)});error=error or caught
            settlement={'costs':costs,'telemetry':summary,'allocation_basis':'collector interval' if summary else 'exclusive measured request-stage wall interval; telemetry unavailable' if allocation_start is not None else 'no request-stage allocation began',
                        'unknown_usage_request_ids':unknown,'request_evidence_reconciliation':usage,'cleanup_errors':cleanup,'error':None if error is None else {'type':type(error).__name__,'message':str(error)},
                        'no_model_calls':self.fixture,'cpu_energy_joules':None,'server_idle_and_setup_gpu_cost':'not included in per-episode interval; retain separate batch/server counters'}
            write_new(directory/'settlement.json',settlement)
        if metrics is not None:write_new(directory/'metrics.json',metrics)
        classification=metrics['status'] if metrics is not None and metrics['status'] in ('correctness_failed','execution_failed','infrastructure_failed') else None
        if error is None and classification:error=RuntimeError('episode '+classification)
        if error is not None:
            classification=classification or ('correctness_failed' if isinstance(error,AssertionError) else 'infrastructure_failed' if isinstance(error,(OSError,TimeoutError,ConnectionError)) or unknown else 'execution_failed')
            reason=type(error).__name__+': '+str(error)
            write_new(directory/'failure.json',{'classification':classification,'reason':reason,'automatic_retry':False,'costs':costs})
            if classification=='infrastructure_failed':self.store.infrastructure_failure(spec,attempt,reason,costs)
            else:self.store.execution_failure(spec,attempt,reason,costs,classification=classification)
            raise RuntimeError('tuning attempt retained; no automatic retry: '+str(directory)) from error
        payload={'job':asdict(spec),'row':row,'candidate_sha256':candidate['genome_sha256'],'metrics':metrics,'artifacts':artifacts(directory),'scope':'synthetic correctness fixture' if self.fixture else 'ordinary DEVELOPMENT_TUNING; no probes or validation'}
        self.store.finish(spec,attempt,payload,costs,policy_failure={'policy_errors':metrics['policy_errors']} if metrics['status']=='policy_failed' else None)
        return self._completed(spec)

    def run(self,*,resume_sealed=False):
        declaration=self.root/'configuration.json';identity={'configuration':self.config,'source_bundle_sha256':self.source_bundle_sha256}
        if declaration.exists():
            require(resume_sealed,'existing tuning run requires explicit sealed-only resume')
            require(json.loads(declaration.read_text())==identity,'tuning configuration changed')
        else:write_new(declaration,identity)
        completed=[]
        for row in self.rows:
            spec=self.specification(row);job=self.store.root/spec.key
            # Sealed evidence is checked before deciding whether resource limits
            # allow another actual episode; no request is replayed to resume.
            if (job/'complete.json').exists():
                require(resume_sealed,'completed job requires explicit sealed-only resume')
                completed.append(self._completed(spec));continue
            if (job/'result.json').exists():
                raise RuntimeError('unsealed result requires explicit reconciliation; sealed-only resume cannot publish a seal')
            if (job/'attempts.jsonl').exists():
                raise RuntimeError('unresolved/failed tuning attempt requires inspection; no automatic retry')
            cost=sum(r['costs']['gpu_seconds'] for r in completed)
            if self.stop_requested or (not self.fixture and (shutil.disk_usage(self.root).free<self.config['minimum_free_bytes'] or cost+self.config['episode_reservation_seconds']>self.config['gpu_admission_budget_seconds'])):
                return {'status':'stopped_at_episode_boundary','completed_episodes':len(completed),'selection':None,'reason':'controlled stop or declared disk/GPU admission guard'}
            attempt=self.store.begin(spec);require(attempt is not None,'unexpected completed job');completed.append(self._run_episode(row,spec,attempt))
        return self.select(completed)

    def select(self,completed):
        expected={self.specification(row).key for row in self.rows}
        require(len(completed)==len(expected) and {r['job_key'] for r in completed}==expected,'complete fixed grid required before selection')
        # Re-read seals/artifacts; callers cannot replace a measured score in RAM.
        verified=[self._completed(self.specification(row)) for row in self.rows]
        summaries=[]
        for candidate in self.config['candidates']:
            rows=[r for r in verified if r['metrics']['candidate_sha256']==candidate['genome_sha256']]
            score=sum(r['metrics']['metrics']['completion'] for r in rows)/len(rows)
            summaries.append({'candidate_id':candidate['id'],'genome_sha256':candidate['genome_sha256'],'completion':score,'episodes':len(rows),
                              'costs':{key:sum(r['costs'][key] for r in rows) for key in rows[0]['costs']},'job_keys':[r['job_key'] for r in rows]})
        best=min(summaries,key=lambda r:(-r['completion'],r['costs']['gpu_seconds'],r['genome_sha256']))
        result={'schema':1,'status':'complete_development_tuning','scope':'six fixed protocols, not independent training seeds or headline comparator selection','suite':'DEVELOPMENT_TUNING',
                'evidence_class':self.config['evidence_class'],'configuration_sha256':digest(self.config),'completed_episodes':len(verified),'candidates':summaries,
                'selected_candidate':best['candidate_id'],'selected_genome_sha256':best['genome_sha256'],'validation_accessed':False,'actual_model_requests':sum(r['costs']['requests'] for r in verified)}
        path=self.root/'selection.json'
        if path.exists():require(json.loads(path.read_text())==result,'immutable tuning selection changed')
        else:write_new(path,result)
        return result
