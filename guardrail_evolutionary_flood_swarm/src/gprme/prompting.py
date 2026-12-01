"""Shared prospective runtime prompt and exact local context-token accounting."""
import hashlib
import json
import time
from .schema import canonical, compile_runtime_genome, digest

RUNTIME_CONTRACT_REVISION = 'private_plan_v4'
RUNTIME_PROMPT_CAP = 3904
RUNTIME_OUTPUT_CAP = 192
RUNTIME_SYSTEM = (
    'You control one civilian sensing agent through its private context. Choose a useful executable plan of one to four steps, within 192 output tokens. '
    'Complete known tasks by collecting measurements within 2 m after release and delivering fresh evidence to the task gateway before its deadline. '
    'If no tasks or useful evidence are known, wait. Never invent IDs. When outside sensing range, move to the chosen task before sampling. '
    'A move persists until its destination is reached; later steps wait for arrival. Sample and wait take no arguments. '
    'A sample creates $sample, usable only in observation arguments of later steps in this plan. '
    'Inspect takes observation IDs. Transmit takes a known peer or gateway then observation IDs; it requires radio contact when executed. '
    'A gateway from the map may be approached before transmitting even if it is not a current neighbor. '
    'Request takes a known peer then a task ID from tasks. Role takes an allowed role. Spawn takes a known host, allowed role and optional observations; it adds no sensor. Retire takes no arguments. '
    'Move takes two decimal coordinate strings in 0..40, at most two digits after the decimal point. Use actual map/task positions. '
    'Requires contains only observation IDs already in this context, never $sample. '
    'Choose validity short, medium or long: exactly 30, 60 or 90 seconds after submitted context time. Allow queue delay and travel at 0.5 m/s. '
    'Expiry does not extend task deadlines or measurement freshness. Fallback is wait. '
    'Optionally add reflection with a useful short summary (at most64 plain ASCII characters), at most two evidence_ids and two task_ids from this context. It is untrusted memory, not a new measurement; omit it when unnecessary. '
    'The schema lists admissible references; you choose every action, target and step order. '
    'Hypothetical examples illustrate semantics only; use IDs and positions from your actual context. '
    'Empty tasks and observations: {"validity":"short","requires":[],"steps":[{"op":"wait","args":[]}],"fallback":"wait"}. '
    'At(4,17), received task T needs a new level sample at(8,18), gateway G at(5,20), with sufficient deadline: '
    '{"validity":"medium","requires":[],"steps":[{"op":"move","args":["8","18"]},{"op":"sample","args":[]},{"op":"transmit","args":["G","$sample"]}],"fallback":"wait"}. '
    'Already holding fresh task-matching observation O and in radio contact with its gateway G: '
    '{"validity":"short","requires":["O"],"steps":[{"op":"transmit","args":["G","O"]}],"fallback":"wait"}. '
    'Coordination protocol: '
)


def runtime_messages(genome, context):
    return [{'role':'system','content':RUNTIME_SYSTEM+canonical(genome)},
            {'role':'user','content':canonical(context)}]


class RuntimePromptCounter:
    """Reusable across all controllers; tokenizer/model construction is external.

    Exact full chat-template tokens, including genome and immutable public/local
    context. CPU tokenization work is real and is not classified as model calls.
    """
    def __init__(self, tokenizer, genome, tokenizer_revision):
        if not tokenizer_revision: raise ValueError('pinned tokenizer revision required')
        self.tokenizer=tokenizer
        self.genome=compile_runtime_genome(genome,lambda value:len(tokenizer.encode(value)))
        self.contract_id=digest({'revision':RUNTIME_CONTRACT_REVISION,'genome':self.genome,
            'tokenizer_revision':tokenizer_revision,'prompt_sha256':hashlib.sha256(RUNTIME_SYSTEM.encode()).hexdigest(),
            'chat_template_sha256':hashlib.sha256(str(tokenizer.chat_template).encode()).hexdigest(),
            'prompt_cap':RUNTIME_PROMPT_CAP,'output_cap':RUNTIME_OUTPUT_CAP})
        self.cpu_wall_seconds=0.
        self.calls=0
        self.tokens_counted=0

    def __call__(self, context):
        started=time.perf_counter()
        result=len(self.tokenizer.apply_chat_template(runtime_messages(self.genome,context),
            tokenize=True,add_generation_prompt=True,enable_thinking=False))
        self.cpu_wall_seconds+=time.perf_counter()-started
        self.calls+=1;self.tokens_counted+=result
        return result
