"""Measured empirical service kernels and explicit virtual inference clocks.

Logical availability is a model, never a claim that real inference took zero or
sampled wall seconds. Every underlying query remains real, bounded and metered.
"""
from dataclasses import dataclass
import copy
import gzip
import hashlib
import json
import math
from pathlib import Path
import threading
from .schema import canonical,digest
from .world import keyed_rng


class LatencyCoverageError(ValueError):
    pass


def service_contract(backend):
    """Only known serving conditions; candidate genome/output are not a key."""
    if getattr(backend,'timing_fixture',False):return backend.snapshot_contract()
    base=backend.snapshot_contract()
    required=('model','model_revision','tokenizer_revision','revision','context_tokens',
              'output_cap','temperature','top_p','top_k','enable_thinking','endpoint_policy')
    if any(key not in base for key in required):
        raise ValueError('calibrated transport requires pinned direct serving contract')
    result={key:base[key] for key in required}
    result['concurrency']=2
    if base.get('concurrency')!=2:raise ValueError('latency model requires two actual serving workers')
    package=Path(__file__).resolve().parent
    result['prompting_sha256']=hashlib.sha256((package/'prompting.py').read_bytes()).hexdigest()
    result['schema_sha256']=hashlib.sha256((package/'schema.py').read_bytes()).hexdigest()
    return result


@dataclass(frozen=True)
class EmpiricalLatencyKernel:
    payload: str
    def document(self):return json.loads(self.payload)
    @property
    def sha256(self):return hashlib.sha256(self.payload.encode()).hexdigest()
    def validate(self):
        d=self.document()
        if d['schema']!='empirical_runtime_service_v1' or d['servers']!=2:
            raise ValueError('unsupported latency kernel')
        if d['evidence_class'] not in ('measured_pilot_fit_unvalidated','synthetic_test_fixture'):
            raise ValueError('unknown latency evidence class')
        if canonical(d)!=self.payload:raise ValueError('kernel must be canonical immutable JSON')
        previous=0
        ids=set()
        for bucket in d['buckets']:
            if (type(bucket['lower']) is not int or type(bucket['upper']) is not int or
                    bucket['lower']<previous or not bucket['lower']<bucket['upper']<=3905 or
                    not bucket['service_seconds'] or any(type(v) not in (int,float) or not math.isfinite(v) or v<=0 for v in bucket['service_seconds'])):
                raise ValueError('invalid empirical prompt bucket/service samples')
            if bucket['id'] in ids:raise ValueError('duplicate prompt bucket ID')
            ids.add(bucket['id']);previous=bucket['upper']
        if not d['buckets']:raise ValueError('empty latency kernel')
        if d['evidence_class']=='measured_pilot_fit_unvalidated' and not d.get('sources'):
            raise ValueError('measured kernel requires hashed source artifacts')
        return d
    @classmethod
    def read(cls,path,expected_sha256):
        value=cls(Path(path).read_text().strip())
        if value.sha256!=expected_sha256:raise ValueError('latency kernel checksum mismatch')
        value.validate();return value
    def write(self,path):
        self.validate();path=Path(path);path.parent.mkdir(parents=True,exist_ok=True)
        try:
            with path.open('x') as stream:stream.write(self.payload+'\n')
        except FileExistsError:
            if path.read_text().strip()!=self.payload:raise ValueError('immutable kernel path collision')
    def draw(self,prompt_tokens,seed,request_id):
        if type(prompt_tokens) is not int or not 0<=prompt_tokens<=3904:
            raise LatencyCoverageError('invalid known runtime prompt size')
        for bucket in self.document()['buckets']:
            if bucket['lower']<=prompt_tokens<bucket['upper']:
                index=keyed_rng('LATENCY_KERNEL_V1',self.sha256,seed,request_id,bucket['id']).randrange(len(bucket['service_seconds']))
                return bucket['service_seconds'][index],bucket['id'],index
        raise LatencyCoverageError('prompt bucket has no compatible measured coverage')


def fit_kernel(run_directories,contract,*,namespace='DEVELOPMENT_CALIBRATION',
               bucket_edges=(0,1024,2048,3072,3905),minimum_per_bucket=20,synthetic_fixture=False):
    """Fit only verified compatible CLI pilot records, preserving exclusions.

    Worker service is end_wall-dispatch_wall, including worker tokenization/schema
    and HTTP/server latency. Observed worker queue dispatch-start is retained but
    never added to the service sample, avoiding double counting the modeled queue.
    Every completed HTTP response contributes regardless of plan validity/output
    length. No future output field conditions a submission-time draw.
    """
    if minimum_per_bucket<1 or tuple(sorted(set(bucket_edges)))!=tuple(bucket_edges) or bucket_edges[0]!=0 or bucket_edges[-1]!=3905:
        raise ValueError('invalid prospectively fixed bucket specification')
    buckets=[{'id':f'prompt_{lo}_{hi-1}','lower':lo,'upper':hi,'service_seconds':[],
              'observed_worker_queue_seconds':[],'context_classes':[],'record_refs':[]} for lo,hi in zip(bucket_edges,bucket_edges[1:])]
    sources=[];excluded=[]
    for directory in map(Path,run_directories):
        manifest_path=directory/'manifest.json';manifest=json.loads(manifest_path.read_text())
        if manifest.get('status')!='completed' or not manifest.get('model_revision_verified') or manifest.get('confirmatory') is not False:
            raise ValueError('calibration requires terminal verified local-model pilot')
        if bool(manifest.get('synthetic_fixture'))!=synthetic_fixture:
            raise ValueError('synthetic/real calibration evidence classes cannot be mixed')
        args=manifest['arguments'];source=manifest['source_file_sha256']
        for key in ('model','model_revision','tokenizer_revision'):
            if args.get(key)!=contract[key]:raise ValueError('calibration serving revision mismatch: '+key)
        for key in ('prompting','schema'):
            if source.get(key+'.py')!=contract[key+'_sha256']:raise ValueError('calibration compiler/prompt source mismatch')
        raw_path=next((directory/name for name in ('model_raw.stream.jsonl','model_raw.jsonl','model_raw.jsonl.gz') if (directory/name).exists()),None)
        if raw_path is None:raise ValueError('calibration raw request artifact absent')
        raw_sha=hashlib.sha256(raw_path.read_bytes()).hexdigest()
        if manifest['artifact_sha256'].get(raw_path.name)!=raw_sha:raise ValueError('calibration artifact checksum mismatch')
        src={'directory':str(directory.resolve()),'manifest_sha256':hashlib.sha256(manifest_path.read_bytes()).hexdigest(),
             'raw_path':str(raw_path.resolve()),'raw_sha256':raw_sha,'namespace':manifest.get('namespace'),
             'installation_sha256':manifest.get('installation_sha256'),
             'calibration_workload':manifest.get('calibration_workload'),
             'genome_sha256':manifest.get('genome_sha256')}
        if not src['installation_sha256']:raise ValueError('calibration installation pin absent')
        if sources and src['installation_sha256']!=sources[0]['installation_sha256']:
            raise ValueError('calibration hardware/serving installation changed')
        sources.append(src)
        opener=gzip.open if raw_path.suffix=='.gz' else open
        with opener(raw_path,'rt') as stream:
            records=[json.loads(line) for line in stream if line.strip()]
        seen=set()
        for index,record in enumerate(records):
            rid=record['request_id']
            if rid in seen:raise ValueError('duplicate calibration request ID')
            seen.add(rid)
            context_class=record.get('calibration_context_class','recorded_private')
            if context_class not in ('recorded_private','synthetic_saturation'):
                raise ValueError('unknown calibration context class')
            if context_class=='synthetic_saturation' and not manifest.get('calibration_workload'):
                raise ValueError('synthetic saturation lacks supplementary provenance')
            ref={'source':len(sources)-1,'line':index+1,'request_id':rid,'context_class':context_class}
            if record.get('status')!='completed' or not record.get('server_request'):
                excluded.append({**ref,'reason':'no completed HTTP response','status':record.get('status')});continue
            request=record['request'];request_contract=record.get('request_contract',{})
            if not synthetic_fixture:
                body=record.get('request_body','').encode()
                if (hashlib.sha256(body).hexdigest()!=record.get('request_body_sha256') or
                        json.loads(body)!=request):raise ValueError('calibration exact HTTP request body mismatch')
            if request_contract.get('revision')!=contract['revision']:
                raise ValueError('runtime wire contract mismatch in calibration response')
            for key,expected in (('max_tokens',contract['output_cap']),('temperature',contract['temperature']),
                                 ('top_p',contract['top_p']),('top_k',contract['top_k']),('model',contract['model'])):
                if request.get(key)!=expected:raise ValueError('calibration request parameters changed')
            if request.get('chat_template_kwargs',{}).get('enable_thinking')!=contract['enable_thinking']:
                raise ValueError('calibration thinking mode changed')
            service=record['end_wall']-record['dispatch_wall'];queue=record['dispatch_wall']-record['start_wall']
            tokens=record['local_prompt_tokens']
            if type(tokens) is not int:raise ValueError('invalid measured prompt token count')
            if not math.isfinite(service) or service<=0 or not math.isfinite(queue) or queue<0:
                raise ValueError('invalid measured service/queue chronology')
            bucket=next((b for b in buckets if b['lower']<=tokens<b['upper']),None)
            if bucket is None:raise ValueError('calibration prompt exceeds registered cap')
            bucket['service_seconds'].append(service);bucket['observed_worker_queue_seconds'].append(queue);bucket['record_refs'].append(ref)
            bucket['context_classes'].append(context_class)
    retained=[]
    for bucket in buckets:
        if len(bucket['service_seconds'])>=minimum_per_bucket:retained.append(bucket)
        else:excluded.append({'bucket':bucket['id'],'reason':'insufficient coverage','count':len(bucket['service_seconds'])})
    document={'schema':'empirical_runtime_service_v1','evidence_class':('synthetic_test_fixture' if synthetic_fixture else 'measured_pilot_fit_unvalidated'),
        'namespace':namespace,'servers':2,'serving_contract':contract,'buckets':retained,'sources':sources,
        'exclusions':excluded,'minimum_per_bucket':minimum_per_bucket,
        'selection':'all completed compatible runtime HTTP responses, including invalid/truncated plans',
        'conditioning':'known prompt-token bucket only; no future output, tasks, faults or outcomes',
        'service_definition':'worker dispatch to completed response; observed worker queue excluded',
        'validation':'independent12-world calibrated-versus-wall validation still required'}
    kernel=EmpiricalLatencyKernel(canonical(document));kernel.validate();return kernel


class ScheduledFuture:
    def __init__(self,future,timing):self.future=future;self.timing=copy.deepcopy(timing)
    @property
    def available_sim_time(self):return self.timing['available_sim_time']
    @property
    def logical_available_sim_time(self):return self.available_sim_time
    def done(self):return self.future.done()
    def result(self):return self.future.result()
    def add_done_callback(self,callback):return self.future.add_done_callback(lambda _:callback(self))


class CalibratedBackend:
    """Explicit virtual scheduler around an actual pinned backend; no fake output."""
    delay=0.
    enforces_request_budget=True
    def __init__(self,backend,*,mode,kernel=None,seed=0,prompt_token_counter=None,dt=.1,verified_installation=None):
        if mode not in ('calibrated','zero_latency_diagnostic'):
            raise ValueError('explicit virtual timing mode required')
        if not math.isfinite(dt) or dt<=0:raise ValueError('positive simulation timestep required')
        if not backend.generative:raise ValueError('virtual live timing requires actual generative backend')
        self.backend=backend;self.name=backend.name;self.generative=True;self.timing_mode=mode
        if hasattr(backend,'genome'):self.genome=backend.genome
        if type(seed) is not int:raise ValueError('integer scheduler seed required')
        self.seed=seed;self.dt=dt;self.timing_fixture=getattr(backend,'timing_fixture',False)
        self.serving_contract=service_contract(backend)
        self.installation_sha256=None
        if not self.timing_fixture:
            if (not isinstance(verified_installation,dict) or
                    verified_installation.get('status')!='verified_local_process_and_file_provenance'):
                raise ValueError('virtual live timing requires fresh verified installation receipt')
            original=Path(verified_installation['installation_path']).read_bytes()
            self.installation_sha256=hashlib.sha256(original).hexdigest()
            if (self.installation_sha256!=verified_installation.get('installation_sha256') or
                    json.loads(original)!=verified_installation.get('installation')):
                raise ValueError('verified installation receipt/file mismatch')
            installation=verified_installation['installation']
            for key in ('model','model_revision','tokenizer_revision','concurrency','context_tokens'):
                if key in self.serving_contract and installation.get(key)!=self.serving_contract[key]:
                    raise ValueError('verified installation/transport serving configuration mismatch')
        self.counter=prompt_token_counter or getattr(backend,'context_token_counter',None)
        if not self.timing_fixture and (not getattr(self.counter,'contract_id',None) or
                getattr(self.counter,'contract_id',None)!=getattr(getattr(backend,'context_token_counter',None),'contract_id',None)):
            raise ValueError('known prompt counter differs from actual transport prompt contract')
        self.context_token_counter=self.counter
        self.kernel=kernel;self.latency_kernel_sha256=kernel.sha256 if kernel else None
        self.latency_kernel_measured=False
        self.latency_calibrated=False  # A fit alone never passes the 12-world validation gate.
        if mode=='calibrated':
            if kernel is None or self.counter is None:raise ValueError('measured kernel and known prompt counter required')
            document=kernel.validate()
            if document['serving_contract']!=self.serving_contract:raise ValueError('latency kernel/transport contract mismatch')
            if document['evidence_class']=='synthetic_test_fixture' and not getattr(backend,'timing_fixture',False):
                raise ValueError('synthetic latency fixture cannot drive a live model')
            self.latency_kernel_measured=document['evidence_class']=='measured_pilot_fit_unvalidated'
            if self.latency_kernel_measured and (self.installation_sha256 is None or
                    {source.get('installation_sha256') for source in document['sources']}!={self.installation_sha256}):
                raise ValueError('measured kernel installation differs from verified live installation')
        elif kernel is not None:raise ValueError('zero diagnostic must not masquerade as calibrated kernel')
        self.server_release=[0.,0.];self.prepared={};self.submitted=set();self._lock=threading.RLock()
        self.timing_records=[]
    @property
    def raw_records(self):return self.backend.raw_records
    @property
    def lifecycle_records(self):return self.backend.lifecycle_records
    def attach_engine(self,engine):
        if engine.world.dt!=self.dt:raise ValueError('timing scheduler timestep differs from engine')
        if not self.timing_fixture and engine.context_counter_id!=self.counter.contract_id:
            raise ValueError('virtual engine must use the same shared private-context token budget')
        if callable(getattr(self.backend,'attach_engine',None)):self.backend.attach_engine(engine)
    def prepare_submission(self,context,request_id):
        with self._lock:
            if request_id in self.submitted:raise ValueError('virtual request cannot be reissued')
            if request_id in self.prepared:
                if self.prepared[request_id]['context_sha256']!=digest(context):raise ValueError('prepared request context changed')
                return copy.deepcopy(self.prepared[request_id])
            now=context['time'];tokens=bucket=index=None
            if isinstance(now,bool) or not isinstance(now,(int,float)) or not math.isfinite(now) or now<0:
                raise ValueError('finite causal submission time required')
            if self.timing_mode=='calibrated':
                tokens=self.counter(context);service,bucket,index=self.kernel.draw(tokens,self.seed,request_id)
                server=min(range(2),key=lambda i:(self.server_release[i],i));start=max(now,self.server_release[server])
                raw_finish=start+service;self.server_release[server]=raw_finish
                due=round(math.ceil((raw_finish-1e-10)/self.dt)*self.dt,8)
            else:server=None;start=raw_finish=due=now;service=0.
            value={'timing_mode':self.timing_mode,'kernel_sha256':self.latency_kernel_sha256,
                'request_id':request_id,'context_sha256':digest(context),'submitted_sim_time':now,
                'known_prompt_tokens':tokens,'prompt_bucket':bucket,'sample_index':index,'virtual_server':server,
                'virtual_queue_seconds':start-now,'sampled_service_seconds':service,'raw_completion_sim_time':raw_finish,
                'available_sim_time':due,'server_release_after':list(self.server_release),
                'clock_rule':'raw server release; ceil-to-physics-tick admission; actual future awaited computationally'}
            self.prepared[request_id]=value;self.timing_records.append(copy.deepcopy(value))
            self.lifecycle_records.append({'event':'virtual_inference_scheduled',**value})
            return copy.deepcopy(value)
    def submit(self,context,request_id):
        timing=self.prepare_submission(context,request_id)
        with self._lock:
            if request_id in self.submitted:raise ValueError('virtual request cannot be reissued')
            self.submitted.add(request_id)
        return ScheduledFuture(self.backend.submit(context,request_id),timing)
    def close(self):return self.backend.close()
    def snapshot_contract(self):
        return {'adapter':'virtual_inference_v1','timing_mode':self.timing_mode,
            'kernel_sha256':self.latency_kernel_sha256,'seed':self.seed,'dt':self.dt,
            'installation_sha256':self.installation_sha256,
            'transport':self.backend.snapshot_contract()}
    def snapshot_state(self):
        return {'server_release':list(self.server_release),'prepared':copy.deepcopy(self.prepared),
            'submitted':sorted(self.submitted),'timing_records':copy.deepcopy(self.timing_records),
            'transport':self.backend.snapshot_state() if callable(getattr(self.backend,'snapshot_state',None)) else None}
    def restore_state(self,state):
        self.server_release=list(state['server_release']);self.prepared=copy.deepcopy(state['prepared'])
        self.submitted=set(state['submitted']);self.timing_records=copy.deepcopy(state['timing_records'])
        if state['transport'] is not None:self.backend.restore_state(state['transport'])
