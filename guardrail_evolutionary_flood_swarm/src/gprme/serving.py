"""Measured asynchronous vLLM transport. No silent fake-model fallback."""
from concurrent.futures import ThreadPoolExecutor, Future
from dataclasses import dataclass
import json
import hashlib
import time
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from .schema import canonical, PLAN_SCHEMA, DEFAULT_GENOME, compile_genome, compile_plan, InvalidPlan, plan_schema_for_context


class LocalPromptLimit(ValueError):
    """A locally rejected request, not a model/server infrastructure failure."""
    pass


@dataclass
class Completion:
    raw: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    latency_seconds: float = 0.
    finish_reason: str = 'stop'
    generated: bool = False
    completed_monotonic: float | None = None


class FixtureBackend:
    """Deterministic action fixture for correctness only; never LLM evidence."""
    name = 'SCRIPTED_TEST_FIXTURE'
    generative = False
    def __init__(self, decide, delay=0.):
        self.decide, self.delay = decide, delay
    def submit(self, context, request_id):
        f=Future()
        try:
            f.set_result(Completion(canonical(self.decide(context))))
        except Exception as e:
            f.set_exception(e)
        return f
    def close(self):
        pass


class VLLMBackend:
    name = 'FIXED_LLM'
    generative = True
    delay = 0.
    def __init__(self, endpoint, model, model_revision, tokenizer_path, tokenizer_revision,
                 genome=None, concurrency=2, seed=0):
        if not model_revision or not tokenizer_revision:
            raise ValueError('pin model and tokenizer revisions before live requests')
        parsed=urlparse(endpoint)
        if parsed.hostname not in ('localhost','127.0.0.1','::1'):
            raise ValueError('use a loopback local model endpoint; no public unauthenticated endpoint')
        from transformers import AutoTokenizer
        self.tokenizer=AutoTokenizer.from_pretrained(tokenizer_path,revision=tokenizer_revision,local_files_only=True)
        self.genome=compile_genome(genome or DEFAULT_GENOME, lambda s:len(self.tokenizer.encode(s)))
        self.endpoint=endpoint.rstrip('/')
        self.model=model
        self.model_revision=model_revision
        self.tokenizer_revision=tokenizer_revision
        self.seed=seed
        self.pool=ThreadPoolExecutor(max_workers=concurrency,thread_name_prefix='private-inference')
        self.raw_records=[]
        self.lifecycle_records=[]

    def submit(self, context, request_id):
        # JSON serialization copies exactly the actor projection; workers never
        # receive an Engine/World/Agent reference.
        context=json.loads(canonical(context))
        submitted=time.monotonic()
        self.lifecycle_records.append({'event':'submitted','request_id':request_id,
            'monotonic':submitted,'context':context,'model':self.model,
            'model_revision':self.model_revision,'tokenizer_revision':self.tokenizer_revision})
        return self.pool.submit(self._generate,context,request_id,submitted)

    def _generate(self, context, request_id, submitted):
        record={'request_id':request_id,'kind':'runtime','origin':'vllm','context':context,
                'start_wall':submitted,'dispatch_wall':time.monotonic(),'server_request':False}
        try:
            messages=[{'role':'system','content': 'You control one civilian monitoring software agent using only its private records below. Produce one short executable plan, at most four steps and 192 output tokens. The goal is fresh evidence delivered to the requested gateway before each known task deadline. If tasks is empty, choose wait; never invent tasks. Choose task IDs only from tasks. When farther than 2 m from a chosen task, move there before sampling. Samples must follow its release; corroboration needs distinct physical sensors. Tools are not evidence IDs. Move takes exactly two numeric coordinate strings copied or computed from local map/task positions, never host or gateway names. Sample and wait take no arguments. Inspect takes existing observation IDs. Request takes a reachable peer ID then a known task ID. Transmit takes a reachable peer ID followed by existing observation IDs. Role takes one allowed role. Spawn takes a host ID, role, and optional existing observation IDs; children add no physical sensor. Retire takes no arguments. Sample binds the trusted plan-local observation handle $sample. Later observation arguments in this same plan may use $sample, only after sample executes; never put it in requires or carry it from an earlier plan. Other observation references must be existing local IDs. The requires list is empty unless citing existing local observation IDs. Choose absolute expiry between current time plus 30 and current time plus 90 seconds, allowing about 17 seconds for inference and queueing plus travel at 0.5 m/s. Plan expiry never extends task deadlines or evidence freshness. Fallback is wait. Use actual values from the records, never symbolic placeholders. When nothing useful can be done, wait. Coordination protocol: '+canonical(self.genome)},
                      {'role':'user','content':canonical(context)}]
            prompt=self.tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False)
            record['local_prompt_tokens']=len(prompt)
            if len(prompt)>3904:
                raise LocalPromptLimit('prompt exceeds 3904 tokens; no hidden truncation')
            payload={'model':self.model,'messages':messages,'max_tokens':192,'temperature':.7,
                     'top_p':.8,'top_k':20,'seed':self.seed+int(request_id.rsplit('-',1)[-1]),
                     'chat_template_kwargs':{'enable_thinking':False},
                     'response_format':{'type':'json_schema','json_schema':{'name':'local_plan','schema':plan_schema_for_context(context['time'])}}}
            body=json.dumps(payload,separators=(',',':'),allow_nan=False).encode()
            record.update(request=payload,server_request=True,request_body_sha256=hashlib.sha256(body).hexdigest(),request_serialization='compact JSON preserving schema insertion order',request_body=body.decode())
            self.lifecycle_records.append({'event':'dispatch_intent','request_id':request_id,
                'monotonic':time.monotonic(),'endpoint':self.endpoint,'request':payload,'request_body':body.decode()})
            req=Request(self.endpoint+'/v1/chat/completions',data=body,headers={'Content-Type':'application/json'})
            with urlopen(req,timeout=180) as response:
                result=json.load(response)
            record['response']=result
            choice=result['choices'][0]; usage=result['usage']
            raw=choice['message']['content']
            malformed=False
            try: compile_plan(raw)
            except InvalidPlan: malformed=True
            completed=time.monotonic(); elapsed=completed-submitted
            record.update(status='completed',end_wall=completed,queue_inclusive_seconds=elapsed,
                          prompt_tokens=usage['prompt_tokens'],completion_tokens=usage['completion_tokens'],
                          malformed=malformed,truncated=choice['finish_reason']!='stop')
            self.raw_records.append(record)
            return Completion(raw,usage['prompt_tokens'],usage['completion_tokens'],elapsed,choice['finish_reason'],True,completed)
        except Exception as error:
            record.update(status='request_failed',end_wall=time.monotonic(),
                          failure_type=type(error).__name__,error=str(error))
            self.raw_records.append(record)
            raise

    def close(self):
        # All submitted requests remain metered, including late episode results.
        self.pool.shutdown(wait=True,cancel_futures=False)
