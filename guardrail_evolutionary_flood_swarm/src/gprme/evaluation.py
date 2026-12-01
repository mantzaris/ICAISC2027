"""Real four-world/four-fork evaluator with source-bound evidence and costs.

No scores are synthesized. Completed candidate results are checksum-verified by
JobStore. An interrupted candidate stays unresolved; this adapter never reruns
unknown inference or quietly replaces a failed episode.
"""
from dataclasses import asdict
import hashlib
import json
import os
from pathlib import Path
import time
from .engine import Engine
from .evidence import DurableRecords
from .inference_journal import CompletionJournal, JournaledBackend
from .jobs import JobSpec,JobStore
from .probes import ProbeSpec,fork_probe,probe_score
from .schema import Task,digest
from .search import Evaluation,EpisodeScore,ProbeScore
from .telemetry import GPUTelemetry
from .world import development_world
from .mutation_policy import policy_error_count
from .record_io import FORMATS,layout,stream_path


def write_new(path,value):
    with Path(path).open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())

def checksum(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()

def capture_files(directory):
    return {str(p.relative_to(directory)):{'sha256':checksum(p),'bytes':p.stat().st_size}
            for p in sorted(Path(directory).rglob('*')) if p.is_file()}


class PanelEvaluator:
    def __init__(self,root,configuration,backend_factory,*,method,policy_seed,source_commit,gpu_uuid=None,job_suite="TRAIN",timing_mode=None):
        self.root=Path(root);self.root.mkdir(parents=True,exist_ok=True)
        self.config=configuration;self.backend_factory=backend_factory
        self.record_format=configuration.get("record_format","jsonl");layout(self.record_format)
        self.recorder=FORMATS[self.record_format][1]
        self.method,self.policy_seed,self.source_commit=method,policy_seed,source_commit
        if job_suite not in ("TRAIN","PILOT"):raise ValueError("evaluation suite must be TRAIN or PILOT")
        self.job_suite=job_suite
        self.timing_mode=timing_mode or ("measured_wall_clock" if gpu_uuid else "non_generative_fixture")
        if self.timing_mode not in ("measured_wall_clock","non_generative_fixture","calibrated"):raise ValueError("unsupported panel timing mode")
        self.gpu_uuid=gpu_uuid;self.index=0;self.calls=[]
        self.store=JobStore(self.root/'jobs')
        if set(configuration['panel'])!={'healthy','partition','fault','mixed'}:
            raise ValueError('registered four-world panel required')
        worlds=configuration['worlds']
        if len(set(configuration['panel'].values()))!=4 or set(worlds)!=set(configuration['panel'].values()):
            raise ValueError('exact four-world definitions required')
        for role,expected in [('healthy','healthy'),('partition','partition'),('fault','host'),('mixed','mixed')]:
            if worlds[configuration['panel'][role]]['regime']!=expected:
                raise ValueError('panel role/fault mapping differs from declared mapping')
        self.probes={}
        for role,at in (('partition',60),('mixed',120)):
            entries=configuration['probes'][role]
            if len(entries)!=2:raise ValueError('exactly two fixed cuts per selected snapshot')
            self.probes[role]=tuple(ProbeSpec(x['id'],at,tuple(Task(**t) for t in x['tasks']),x['cut_x']) for x in entries)

    def _record_backend(self,raw,directory):
        write_new(directory/'record_manifest.json',layout(self.record_format))
        sinks=[]
        try:
            for field,name in (('raw_records','model_raw.jsonl'),('lifecycle_records','model_lifecycle.jsonl')):
                if hasattr(raw,field):
                    if getattr(raw,field):raise ValueError('fresh unshared backend required')
                    owner=raw
                    while isinstance(getattr(type(owner),field,None),property) and getattr(type(owner),field).fset is None:
                        if not hasattr(owner,'backend'):raise ValueError('read-only record view has no transport owner')
                        owner=owner.backend
                    sink=self.recorder(stream_path(directory,name[:-6]));sinks.append(sink);setattr(owner,field,sink)
                    if getattr(raw,field) is not sink:raise ValueError('backend record view does not reach transport sink')
        except BaseException:
            for sink in sinks:sink.close()
            raise
        return sinks

    def _record_engine(self,engine,directory):
        sinks=[]
        try:
            for attr in ('events','requests_log','trajectory'):
                sink=self.recorder(stream_path(directory,attr),getattr(engine,attr));setattr(engine,attr,sink);sinks.append(sink)
            sink=self.recorder(stream_path(directory,'network_events'),engine.network.events);engine.network.events=sink;sinks.append(sink)
        except BaseException:
            for sink in sinks:sink.close()
            raise
        return sinks

    def _validate_backend(self,backend,genome,seed):
        """Bind the actual scheduler/transport to configuration before dispatch."""
        expected=self.config.get('execution_contract')
        if expected is None:
            if self.timing_mode=='calibrated' and not getattr(backend,'timing_fixture',False):
                raise ValueError('live calibrated panel requires execution contract in configuration')
            return
        if expected['timing_mode']!=self.timing_mode:raise ValueError('configured panel timing differs')
        if expected.get('gpu_uuid')!=self.gpu_uuid:raise ValueError('telemetry GPU differs from execution contract')
        actual=backend.snapshot_contract()
        if self.timing_mode=='calibrated':
            if (actual.get('adapter')!='virtual_inference_v1' or actual.get('timing_mode')!='calibrated'
                    or actual.get('kernel_sha256')!=expected['kernel_sha256']
                    or actual.get('installation_sha256')!=expected['installation_sha256']
                    or actual.get('seed')!=seed or actual.get('dt')!=.1):
                raise ValueError('actual calibrated scheduler differs from declared execution contract')
            transport=actual['transport']
        else:transport=actual
        required={'revision','model','model_revision','tokenizer_revision','endpoint','concurrency','context_tokens','output_cap','temperature','top_p','top_k','enable_thinking'}
        if not required<=set(expected['transport']):raise ValueError('incomplete declared transport contract')
        if any(transport.get(key)!=value for key,value in expected['transport'].items()):
            raise ValueError('actual model transport differs from declared execution contract')
        if transport.get('seed')!=seed or transport.get('genome_sha256')!=digest(genome):
            raise ValueError('actual backend differs from candidate or declared generation seed')

    def _engine_timing(self,backend):
        """Explicit timing lane; virtual adapters never fall back to wall clock."""
        mode=getattr(backend,"timing_mode",None)
        if self.timing_mode=="calibrated":
            if mode!="calibrated" or not backend.generative:raise ValueError("calibrated panel requires matching backend")
            return {"wall_clock":False,"timing_mode":"calibrated"}
        if mode is not None:raise ValueError("virtual backend requires explicit calibrated panel timing")
        if self.timing_mode=="measured_wall_clock":
            if not backend.generative:raise ValueError("wall-clock model panel requires generative backend")
            return {"wall_clock":True,"timing_mode":"wall_clock"}
        if backend.generative:raise ValueError("generative backend cannot use non-generative fixture timing")
        return {"wall_clock":False,"timing_mode":"reference"}

    def _measure(self,engine,directory,snapshot_at=None):
        telemetry=None;snapshot=None;start=time.monotonic();cpu=time.process_time();error=None;cleanup=[]
        summary=None;metrics=None;probe=None
        try:
            if engine.backend.generative:
                if not self.gpu_uuid:raise ValueError('real model evaluator requires selected UUID telemetry')
                telemetry=GPUTelemetry(self.gpu_uuid,stream_path(directory,'telemetry'),extra_sample=lambda:{'sim_time':engine.now,'sim_steps':engine.tick_index},record_factory=self.recorder)
                telemetry.start()
            if snapshot_at is not None:
                engine.advance_until(snapshot_at);snapshot=engine.snapshot();snapshot.write(directory/'snapshot.json')
            metrics=engine.run()
            probe=probe_score(engine) if hasattr(engine,'_probe_spec') else None
        except BaseException as caught:
            error=caught
        finally:
            try:engine.close()
            except BaseException as caught:
                cleanup.append({'phase':'engine_close','type':type(caught).__name__,'message':str(caught)})
                if error is None:error=caught
            if telemetry:
                try:telemetry.stop();summary=telemetry.summary()
                except BaseException as caught:
                    cleanup.append({'phase':'telemetry_settlement','type':type(caught).__name__,'message':str(caught)})
                    if error is None:error=caught
            end=time.monotonic()
            rows=list(getattr(engine.backend,'raw_records',[]))
            costs={'gpu_seconds':(summary['allocated_gpu_seconds'] if summary else end-start) if engine.backend.generative else 0.,
                   'requests':sum(bool(r.get('server_request')) for r in rows),
                   'input_tokens':sum(r.get('prompt_tokens',0) for r in rows),
                   'output_tokens':sum(r.get('completion_tokens',0) for r in rows),
                   'cpu_seconds':time.process_time()-cpu,'wall_seconds':end-start}
            unknown=[r.get('request_id') for r in rows if r.get('server_request') and
                     ('prompt_tokens' not in r or 'completion_tokens' not in r)]
            value={'costs':costs,'telemetry':summary,
                   'allocation_basis':'collector interval' if summary else 'exclusive stage monotonic interval; telemetry unavailable' if engine.backend.generative else 'CPU only',
                   'pending_inference':engine.backend.fork_evidence(),'unknown_usage_request_ids':unknown,
                   'error':None if error is None else {'type':type(error).__name__,'message':str(error)},'cleanup_errors':cleanup}
            write_new(directory/'settlement.json',value)
            self._charged.append(costs)
        if error is not None:raise error
        if metrics['status'] in ('correctness_failed','execution_failed','infrastructure_failed'):
            raise RuntimeError('evaluation failed; retained '+metrics['status'])
        write_new(directory/'metrics.json',{'ordinary_metrics':metrics,'probe_metrics':probe})
        return metrics,probe,costs,snapshot

    def specification(self,genome,index):
        """Exact historical TRAIN key; PILOT is an explicit disjoint namespace."""
        if type(index) is not int or index<0:raise ValueError('nonnegative evaluation index required')
        return JobSpec(self.method,self.job_suite,f'candidate-{index}',0,self.policy_seed,self.policy_seed,
            'cpu_reference_v1',self.timing_mode,digest(genome),
            digest(self.config),self.config['model_revision'],self.config['tokenizer_revision'],self.source_commit)

    def __call__(self,genome,panel):
        if panel!=self.config['panel']:raise ValueError('search/evaluator panel mismatch')
        index=self.index;self.index+=1
        spec=self.specification(genome,index)
        attempt=self.store.begin(spec)
        if attempt is None:
            saved=self.store.result(spec)['metrics']
            return Evaluation(tuple(EpisodeScore(**x) for x in saved['episodes']),tuple(ProbeScore(**x) for x in saved['probes']))
        out=self.root/f'candidate-{index}-{spec.key[:12]}';out.mkdir()
        write_new(out/'candidate.json',{'genome':genome,'configuration':self.config,'job':asdict(spec),'attempt':attempt})
        episodes=[];probes=[];evidence=[];policy_failures=[];self._charged=[]
        try:
            for role in ('healthy','partition','fault','mixed'):
                world_id=panel[role];scenario=self.config['worlds'][world_id]
                d=out/role;d.mkdir();journal=CompletionJournal(d/'inference_journal.jsonl')
                raw=None;engine=None;sinks=[]
                try:
                    raw=self.backend_factory(genome,scenario['generation_seed'])
                    self._validate_backend(raw,genome,scenario['generation_seed'])
                    sinks=self._record_backend(raw,d)
                    wrapped=JournaledBackend(raw,journal,role,inherited_clock='causal_availability')
                    counter=getattr(raw,'context_token_counter',None)
                    engine=Engine(development_world(scenario['seed'],8,scenario['regime']),wrapped,
                        genome=genome,**self._engine_timing(raw),journal=d/'ledger.jsonl',context_token_counter=counter)
                    sinks.extend(self._record_engine(engine,d))
                    metrics,_,costs,snapshot=self._measure(engine,d,60 if role=='partition' else 120 if role=='mixed' else None)
                    if metrics['status']=='policy_failed':policy_failures.append({'world':world_id,'kind':'ordinary','policy_errors':policy_error_count(metrics)})
                    episodes.append(EpisodeScore(world_id,metrics['completion'],engine.charged_integral,
                        engine.ledger.credits,180,engine.role_changes,engine.live_seconds,costs['gpu_seconds']))
                    evidence.append({'kind':'ordinary','world':world_id,'directory':str(d),
                                     'snapshot_sha256':snapshot.sha256 if snapshot else None})
                    if snapshot:
                        for cut_id,probe_spec in enumerate(self.probes[role]):
                            bd=d/f'probe-{cut_id}';bd.mkdir()
                            braw=None;branch=None;bsinks=[]
                            try:
                                braw=self.backend_factory(genome,scenario['generation_seed'])
                                self._validate_backend(braw,genome,scenario['generation_seed'])
                                bsinks=self._record_backend(braw,bd)
                                self._engine_timing(braw)
                                branch_backend=JournaledBackend(braw,journal,f'{role}:probe-{cut_id}',inherited_clock='causal_availability')
                                branch=fork_probe(snapshot,branch_backend,probe_spec,journal=bd/'ledger.jsonl',expected_genome=genome,
                                    context_token_counter=getattr(braw,'context_token_counter',None),
                                    record_paths=None)
                                # Preserve the exact restored prefix plus probe intervention
                                # before attaching an explicitly selected lossless writer.
                                bsinks.extend(self._record_engine(branch,bd))
                                bm,bp,bc,_=self._measure(branch,bd)
                                if bm['status']=='policy_failed':policy_failures.append({'world':world_id,'kind':'probe','cut_id':cut_id,'policy_errors':policy_error_count(bm)})
                                probes.append(ProbeScore(world_id,int(probe_spec.snapshot_time),cut_id,bp['completion'],
                                    bp['probe_weight'],snapshot.sha256,bc['gpu_seconds']))
                                evidence.append({'kind':'probe','world':world_id,'cut_id':cut_id,'directory':str(bd),
                                    'snapshot_sha256':snapshot.sha256,'specification_sha256':probe_spec.sha256,
                                    'completed_probe_ids':bp['completed_probe_ids'],'probe_weight':bp['probe_weight']})
                            finally:
                                try:
                                    if branch is not None and not branch.closed:branch.close()
                                    elif branch is None and braw is not None:braw.close()
                                finally:
                                    for sink in bsinks:sink.close()
                finally:
                    try:
                        if engine is not None and not engine.closed:engine.close()
                        elif engine is None and raw is not None:raw.close()
                    finally:
                        for sink in sinks:sink.close()
                        journal.close()
            result=Evaluation(tuple(episodes),tuple(probes));descriptors=result.descriptors(panel)
            totals={key:sum(c[key] for c in self._charged) for key in ('gpu_seconds','requests','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
            payload={'episodes':[asdict(e) for e in episodes],'probes':[asdict(p) for p in probes],
                     'descriptors':descriptors,'evidence':evidence,'artifacts':capture_files(out)}
            write_new(out/'evaluation.json',payload)
            self.store.finish(spec,attempt,payload,totals,policy_failure={'stages':policy_failures} if policy_failures else None)
            self.calls.append({'job_key':spec.key,'directory':str(out),'costs':totals,'evaluation_sha256':checksum(out/'evaluation.json')})
            return result
        except BaseException as error:
            totals={key:sum(c[key] for c in self._charged) for key in ('gpu_seconds','requests','input_tokens','output_tokens','cpu_seconds','wall_seconds')}
            write_new(out/'failure.json',{'type':type(error).__name__,'error':str(error),'costs':totals,'attempt':attempt})
            # Never translate programming/correctness errors into retryable infra.
            if isinstance(error,(OSError,TimeoutError,ConnectionError)):
                self.store.infrastructure_failure(spec,attempt,str(error),totals)
            raise
