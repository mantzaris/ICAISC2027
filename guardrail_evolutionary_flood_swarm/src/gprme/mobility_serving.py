"""Actual local model transport with audited request-scoped evidence references."""
import hashlib,json,time
from urllib.request import Request,urlopen
from .serving import VLLMBackend,Completion,LocalPromptLimit
from .schema import canonical,digest,InvalidPlan,private_plan_v4_schema,VALIDITY_SECONDS
from .prompting import RUNTIME_SYSTEM
from .execution_evidence import alias_binding,encoded_context,decode_plan

# Both arms use the same instruction and semantic schema. Empty requires is
# legal in v4; every transmitted/inspected/spawned reference is still validated.
SYSTEM=RUNTIME_SYSTEM.replace('within 192 output tokens','within the output token limit')
SYSTEM=SYSTEM.replace('"requires":["O"]','"requires":[]')
SYSTEM+=' Use requires=[] and omit reflection. Observation references are local to this request; never reuse a reference from a different request. '

# Apply the same factual capability correction to every selector and encoding.
SYSTEM=SYSTEM.replace('Allow queue delay and travel at 0.5 m/s.',
    'Allow queue delay. Use host.mobility: speed_limit_m_s is a ceiling, not constant travel speed. Current speed zero does not mean immobile. Acceleration, turning and collisions can delay or prevent arrival.')
SYSTEM=SYSTEM.replace('Use actual map/task positions.',
    'Choose a free waypoint; avoid occupied neighbor positions and respect minimum_center_separation_m. A move completes only within move_arrival_radius_m. Sampling can occur within sensing_radius_m of a task, so reaching its exact center is unnecessary.')
SYSTEM=SYSTEM.replace('At(4,17), received task T',
    'For a mobile host with a clear route and enough travel and delivery time, at(4,17), received task T')
SYSTEM+=' Before choosing travel, compare optimistic distance/speed_limit_m_s with the task deadline minus current time; allow additional inference, turning, acceleration and radio time. A feasible move does not guarantee an on-time upload. '


def messages(genome,context,encoding):
    wire=encoded_context(context,alias_binding(context,'token-count',encoding))
    return [{'role':'system','content':SYSTEM+canonical(genome)}, {'role':'user','content':canonical(wire)}]


class ExecutionPromptCounter:
    def __init__(self,tokenizer,genome,revision,encoding):
        self.tokenizer=tokenizer;self.genome=genome;self.encoding=encoding
        self.contract_id=digest({'revision':'execution_messages_mobility_v1','tokenizer_revision':revision,
            'genome':genome,'encoding':encoding,'system':SYSTEM,'chat_template':tokenizer.chat_template})
        self.cpu_wall_seconds=0.;self.calls=0;self.tokens_counted=0
    def __call__(self,context):
        start=time.perf_counter();n=len(self.tokenizer.apply_chat_template(messages(self.genome,context,self.encoding),tokenize=True,add_generation_prompt=True,enable_thinking=False))
        self.cpu_wall_seconds+=time.perf_counter()-start;self.calls+=1;self.tokens_counted+=n
        return n


class ExecutionVLLMBackend(VLLMBackend):
    def __init__(self,*args,encoding,output_cap=192,**kwargs):
        super().__init__(*args,**kwargs)
        if output_cap not in (192,384):raise ValueError('unregistered output cap')
        self.encoding=encoding;self.output_cap=output_cap
        self.context_token_counter=ExecutionPromptCounter(self.tokenizer,self.genome,self.tokenizer_revision,encoding)
    def snapshot_contract(self):
        value=super().snapshot_contract();value.update(encoding=self.encoding,output_cap=self.output_cap,
            transport_revision='request_scoped_refs_v1',prompt_sha256=hashlib.sha256(SYSTEM.encode()).hexdigest())
        return value
    def _generate(self,context,request_id,submitted):
        binding=alias_binding(context,request_id,self.encoding);wire=encoded_context(context,binding)
        record={'request_id':request_id,'kind':'runtime','origin':'vllm','context':context,
                'wire_context':wire,'binding':binding,'start_wall':submitted,'dispatch_wall':time.monotonic(),'server_request':False}
        try:
            msg=messages(self.genome,context,self.encoding)
            prompt=self.tokenizer.apply_chat_template(msg,tokenize=True,add_generation_prompt=True,enable_thinking=False)
            record['local_prompt_tokens']=len(prompt)
            if len(prompt)>min(3904,4096-self.output_cap):raise LocalPromptLimit('prompt exceeds registered context budget')
            payload={'model':self.model,'messages':msg,'max_tokens':self.output_cap,'temperature':.7,
                'top_p':.8,'top_k':20,'seed':self.seed+int(request_id.rsplit('-',1)[-1]),
                'chat_template_kwargs':{'enable_thinking':False},
                'response_format':{'type':'json_schema','json_schema':{'name':'local_plan','schema':private_plan_v4_schema(wire,self.genome)}}}
            body=json.dumps(payload,separators=(',',':'),allow_nan=False).encode()
            record.update(request=payload,server_request=True,request_body_sha256=hashlib.sha256(body).hexdigest(),request_body=body.decode(),request_serialization='compact JSON preserving schema insertion order')
            self.lifecycle_records.append({'event':'dispatch_intent','request_id':request_id,'monotonic':time.monotonic(),'endpoint':self.endpoint,'request':payload,'request_body':body.decode()})
            req=Request(self.endpoint+'/v1/chat/completions',data=body,headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=180) as response:result=json.load(response)
            record['response']=result;choice=result['choices'][0];usage=result['usage'];raw=choice['message']['content']
            contract_error=None
            try:decoded=decode_plan(raw,context,request_id,binding,self.genome)
            except (InvalidPlan,ValueError,KeyError,TypeError) as error:
                contract_error=str(error)
                # A parse/validation failure remains a policy rejection, never
                # a transport failure or fabricated repaired model response.
                decoded='INVALID_REQUEST_SCOPED_PLAN'
            completed=time.monotonic();elapsed=completed-submitted
            contract={'revision':'private_plan_v4','context':context,'context_sha256':digest(context),
                'genome_sha256':digest(self.genome),'min_validity':30,'max_validity':90,
                'duration_choices':dict(VALIDITY_SECONDS),'transport_binding':binding,
                'wire_response_sha256':hashlib.sha256(raw.encode()).hexdigest()}
            record.update(status='completed',end_wall=completed,queue_inclusive_seconds=elapsed,
                prompt_tokens=usage['prompt_tokens'],completion_tokens=usage['completion_tokens'],
                malformed=contract_error is not None,truncated=choice['finish_reason']!='stop',decoded_raw=decoded,
                request_contract=contract,contract_valid=contract_error is None,contract_error=contract_error)
            self.raw_records.append(record)
            return Completion(decoded,usage['prompt_tokens'],usage['completion_tokens'],elapsed,choice['finish_reason'],True,completed,contract)
        except Exception as error:
            record.update(status='request_failed',end_wall=time.monotonic(),failure_type=type(error).__name__,error=str(error));self.raw_records.append(record);raise
