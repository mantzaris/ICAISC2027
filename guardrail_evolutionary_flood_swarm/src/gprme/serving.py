"""Measured asynchronous vLLM transport. No silent fake-model fallback."""
from concurrent.futures import ThreadPoolExecutor, Future
from dataclasses import dataclass
import json
import time
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from .schema import canonical, PLAN_SCHEMA, DEFAULT_GENOME, compile_genome, compile_plan, InvalidPlan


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
            messages=[{'role':'system','content': 'You control one civilian sensing software agent. Use only supplied local records. Return compact JSON under 192 output tokens. All args are flat arrays of strings: move ["x","y"]; sample []; inspect ["observation_id"]; request ["peer","task_id"]; transmit ["peer","observation_id",...]; role ["name"]; spawn ["host","role","inherited_observation_id",...]; retire []; wait []. Expires is absolute simulation time; choose sufficient future validity for inference queue and motion. Requires lists locally held observation IDs. Fallback is wait. Protocol: '+canonical(self.genome)},
                      {'role':'user','content':canonical(context)}]
            prompt=self.tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False)
            record['local_prompt_tokens']=len(prompt)
            if len(prompt)>3904:
                raise LocalPromptLimit('prompt exceeds 3904 tokens; no hidden truncation')
            payload={'model':self.model,'messages':messages,'max_tokens':192,'temperature':.7,
                     'top_p':.8,'top_k':20,'seed':self.seed+int(request_id.rsplit('-',1)[-1]),
                     'chat_template_kwargs':{'enable_thinking':False},
                     'response_format':{'type':'json_schema','json_schema':{'name':'local_plan','schema':PLAN_SCHEMA}}}
            record.update(request=payload,server_request=True)
            self.lifecycle_records.append({'event':'dispatch_intent','request_id':request_id,
                'monotonic':time.monotonic(),'endpoint':self.endpoint,'request':payload})
            req=Request(self.endpoint+'/v1/chat/completions',data=canonical(payload).encode(),headers={'Content-Type':'application/json'})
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
