"""Production-format deterministic composition with honest diagnostic timing.

No model is called. Local interface-token counts and measured CPU composition
cost are separate from model tokens, GPU allocation and modeled inference energy.
"""
from concurrent.futures import Future
from dataclasses import asdict
import copy,math,time
from .baselines import ClassicalConfig,TemplateInterpreter
from .schema import canonical,digest,compile_genome,compile_plan_v4_for_context,VALIDITY_SECONDS,InvalidPlan
from .serving import Completion

MODES=('deterministic_actual_latency','deterministic_matched_latency')

class ProductionTemplateComposer:
    def __init__(self,config=None):
        self.config=config or ClassicalConfig()
        if self.config.plan_ttl>90:raise ValueError('production replacement TTL exceeds90seconds')
        self.interpreter=TemplateInterpreter(self.config)
    def compose(self,context):
        internal=self.interpreter.decide(context);ttl=internal['expires']-context['time']
        validity=next((name for name,seconds in VALIDITY_SECONDS.items() if ttl<=seconds),None)
        if validity is None:raise InvalidPlan('template duration outside production choices')
        steps=copy.deepcopy(internal['steps'])
        for step in steps:
            if step['op']=='move':
                coordinates=[]
                for value in step['args']:
                    rounded=round(float(value),2)
                    coordinates.append('0' if rounded==0 else format(rounded,'.2f').rstrip('0').rstrip('.'))
                step['args']=coordinates
        return {'validity':validity,'requires':list(internal['requires']),'steps':steps,'fallback':internal['fallback']}

class CompositionFuture(Future):
    def __init__(self,due):
        super().__init__();self.available_sim_time=due;self.logical_available_sim_time=due

class DeterministicReplacementBackend:
    generative=False
    enforces_request_budget=True
    delay=0.
    name='DETERMINISTIC_GENERATION_REPLACEMENT_V1'
    diagnostic_timing_capability='deterministic_composition_v1'
    def __init__(self,genome,*,mode,context_token_counter,output_token_counter,output_counter_contract_id,tokenizer_revision,
                 config=None,kernel=None,expected_kernel_sha256=None,serving_contract=None,seed=0,dt=.1,diagnostic_fixture=False):
        if mode not in MODES:raise ValueError('explicit deterministic diagnostic timing required')
        if not getattr(context_token_counter,'contract_id',None) or not callable(output_token_counter) or not isinstance(output_counter_contract_id,str) or not output_counter_contract_id.strip() or not tokenizer_revision:raise ValueError('pinned exact interface counters required')
        if not math.isfinite(dt) or dt<=0 or type(seed) is not int:raise ValueError('invalid diagnostic clock')
        self.genome=compile_genome(genome);self.timing_mode=mode;self.context_token_counter=context_token_counter
        self.output_token_counter=output_token_counter;self.output_counter_contract_id=output_counter_contract_id;self.tokenizer_revision=tokenizer_revision;self.composer=ProductionTemplateComposer(config)
        self.kernel=kernel;self.seed=seed;self.dt=dt;self.diagnostic_fixture=diagnostic_fixture;self.timing_fixture=bool(diagnostic_fixture)
        self.latency_kernel_sha256=kernel.sha256 if kernel else None;self.serving_contract=copy.deepcopy(serving_contract)
        if mode=='deterministic_matched_latency':
            if kernel is None or expected_kernel_sha256!=kernel.sha256:raise ValueError('explicit frozen matched-latency kernel required')
            document=kernel.validate()
            if document.get('serving_contract')!=serving_contract:raise ValueError('matched serving contract differs')
            expected='synthetic_test_fixture' if diagnostic_fixture else 'measured_pilot_fit_unvalidated'
            if document['evidence_class']!=expected:raise ValueError('diagnostic kernel evidence class differs')
        elif kernel is not None:raise ValueError('actual CPU timing must not silently use matched kernel')
        self.server_release=[0.,0.];self.submitted=set();self.raw_records=[];self.lifecycle_records=[];self.inherited_history=[]
    def attach_engine(self,engine):
        if engine.world.dt!=self.dt or engine.context_counter_id!=self.context_token_counter.contract_id:raise ValueError('diagnostic engine/counter contract differs')
    def submit(self,context,request_id):
        if request_id in self.submitted:raise ValueError('deterministic request cannot be reissued')
        self.submitted.add(request_id);started=time.monotonic();cpu=time.process_time();now=context['time']
        if isinstance(now,bool) or not isinstance(now,(int,float)) or not math.isfinite(now) or now<0:raise ValueError('invalid causal submission time')
        record={'request_id':request_id,'context':copy.deepcopy(context),'context_sha256':digest(context),
                'mode':self.timing_mode,'server_request':False,'generated':False,'submitted_sim_time':now,
                'started_monotonic':started,'model_prompt_tokens':0,'model_completion_tokens':0,'gpu_work':False}
        error=None;response=None;timing={};due=None
        try:
            prompt_tokens=self.context_token_counter(context);record['local_interface_prompt_tokens']=prompt_tokens
            if type(prompt_tokens) is not int or not 0<=prompt_tokens<=3904:raise InvalidPlan('deterministic prompt exceeds production cap')
            if self.timing_mode=='deterministic_matched_latency':
                service,bucket,index=self.kernel.draw(prompt_tokens,self.seed,request_id)
                server=min(range(2),key=lambda i:(self.server_release[i],i));start=max(now,self.server_release[server]);finish=start+service;self.server_release[server]=finish
                due=round(math.ceil((finish-1e-10)/self.dt)*self.dt,8)
                timing={'kernel_sha256':self.kernel.sha256,'prompt_bucket':bucket,'sample_index':index,'virtual_server':server,'virtual_queue_seconds':start-now,'sampled_service_seconds':service}
            proposal=self.composer.compose(context);raw=canonical(proposal);record['raw']=raw
            output_tokens=self.output_token_counter(raw);record['local_interface_output_tokens']=output_tokens
            if type(output_tokens) is not int or not 0<=output_tokens<=192:raise InvalidPlan('deterministic output exceeds production cap')
            compile_plan_v4_for_context(raw,context,self.genome)
            record.update(local_interface_prompt_tokens=prompt_tokens,local_interface_output_tokens=output_tokens)
            contract={'revision':'private_plan_v4','context':copy.deepcopy(context),'context_sha256':digest(context),
                      'genome_sha256':digest(self.genome),'min_validity':30,'max_validity':90,'duration_choices':VALIDITY_SECONDS.copy()}
            response=Completion(raw,prompt_tokens=0,completion_tokens=0,generated=False,request_contract=contract)
        except Exception as caught:error=caught
        finished=time.monotonic();elapsed=finished-started
        if due is None:due=round(math.ceil((now+elapsed-1e-10)/self.dt)*self.dt,8)
        record.update(completed_monotonic=finished,composition_wall_seconds=elapsed,composition_cpu_seconds=time.process_time()-cpu,
                      available_sim_time=due,timing=timing,status='failed' if error else 'completed',
                      physical_cost_scope='actual local CPU work; electrical energy unmeasured; no model/GPU cost',
                      error={'type':type(error).__name__,'message':str(error)} if error else None)
        self.raw_records.append(copy.deepcopy(record));self.lifecycle_records.append({'event':'deterministic_composition_completed','request_id':request_id,'available_sim_time':due,'context_sha256':record['context_sha256']})
        future=CompositionFuture(due)
        if error:future.set_exception(error)
        else:
            response.completed_monotonic=finished;response.latency_seconds=elapsed;future.set_result(response)
        return future
    def close(self):pass
    def snapshot_contract(self):
        return {'backend':self.name,'generative':False,'enforces_request_budget':True,'diagnostic_timing_capability':self.diagnostic_timing_capability,
                'mode':self.timing_mode,'genome_sha256':digest(self.genome),'template':asdict(self.composer.config),
                'counter_contract_id':self.context_token_counter.contract_id,'output_counter_contract_id':self.output_counter_contract_id,'tokenizer_revision':self.tokenizer_revision,
                'kernel_sha256':self.latency_kernel_sha256,'serving_contract':self.serving_contract,'seed':self.seed,'dt':self.dt,
                'diagnostic_fixture':self.diagnostic_fixture,'composition_rule':'production-v4: smallest allowed duration covering template TTL; coordinates rounded to2decimaldigits'}
    def snapshot_state(self):
        return {'server_release':list(self.server_release),'submitted':sorted(self.submitted),
                'history':self.inherited_history+[digest(record) for record in self.raw_records]}
    def restore_state(self,state):
        if self.submitted or self.raw_records:raise ValueError('restore requires fresh diagnostic backend')
        self.server_release=list(state['server_release']);self.submitted=set(state['submitted']);self.inherited_history=list(state['history'])
    def accounting(self):
        return {'physical_compositions_owned':len(self.raw_records),'inherited_composition_receipts':len(self.inherited_history),
                'composition_cpu_seconds':sum(r['composition_cpu_seconds'] for r in self.raw_records),
                'composition_wall_seconds':sum(r['composition_wall_seconds'] for r in self.raw_records),
                'local_interface_prompt_tokens':sum(r.get('local_interface_prompt_tokens',0) for r in self.raw_records),
                'local_interface_output_tokens':sum(r.get('local_interface_output_tokens',0) for r in self.raw_records),
                'model_requests':0,'model_tokens':0,'gpu_work':False,'electrical_energy_joules':None}
