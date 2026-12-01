"""Measured asynchronous vLLM transport. No silent fake-model fallback."""
from concurrent.futures import ThreadPoolExecutor, Future
from dataclasses import dataclass
import json
import time
from urllib.request import Request, urlopen
from urllib.parse import urlparse
from .schema import canonical, PLAN_SCHEMA, DEFAULT_GENOME, compile_genome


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
                 genome=None, concurrency=8, seed=0):
        if not model_revision or not tokenizer_revision:
            raise ValueError('pin model and tokenizer revisions before live requests')
        parsed=urlparse(endpoint)
        if parsed.hostname not in ('localhost','127.0.0.1','::1'):
            raise ValueError('use a local Pod endpoint or an SSH tunnel; no public unauthenticated endpoint')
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

    def submit(self, context, request_id):
        # JSON serialization copies exactly the actor projection; workers never
        # receive an Engine/World/Agent reference.
        context=json.loads(canonical(context))
        submitted=time.monotonic()
        return self.pool.submit(self._generate,context,request_id,submitted)

    def _generate(self, context, request_id, submitted):
        messages=[{'role':'system','content': 'You control one civilian sensing software agent. Use only the supplied local records. Return the executable JSON schema. Arguments: move [x,y]; sample []; inspect [observation IDs]; request [peer,task ID]; transmit [peer,observation IDs]; role [name]; spawn [host,role,optional inherited observation IDs]; retire []; wait []. Expires is absolute simulation time. Requires lists locally held observation IDs. Fallback is wait. Protocol: '+canonical(self.genome)},
                  {'role':'user','content':canonical(context)}]
        prompt=self.tokenizer.apply_chat_template(messages,tokenize=True,add_generation_prompt=True,enable_thinking=False)
        if len(prompt)>3904:
            raise ValueError('prompt exceeds 3904 tokens; no hidden truncation')
        payload={'model':self.model,'messages':messages,'max_tokens':192,'temperature':.7,
                 'top_p':.8,'top_k':20,'seed':self.seed+int(request_id.rsplit('-',1)[-1]),
                 'chat_template_kwargs':{'enable_thinking':False},
                 'response_format':{'type':'json_schema','json_schema':{'name':'local_plan','schema':PLAN_SCHEMA}}}
        req=Request(self.endpoint+'/v1/chat/completions',data=canonical(payload).encode(),headers={'Content-Type':'application/json'})
        with urlopen(req,timeout=120) as response:
            result=json.load(response)
        elapsed=time.monotonic()-submitted
        self.raw_records.append({'request_id':request_id,'context':context,'request':payload,'response':result,'queue_inclusive_seconds':elapsed})
        choice=result['choices'][0]; usage=result['usage']
        # Return over-cap usage for honest metering; the executor rejects its plan.
        return Completion(choice['message']['content'],usage['prompt_tokens'],usage['completion_tokens'],elapsed,choice['finish_reason'],True,time.monotonic())

    def close(self):
        # All submitted requests remain metered, including late episode results.
        self.pool.shutdown(wait=True,cancel_futures=False)
