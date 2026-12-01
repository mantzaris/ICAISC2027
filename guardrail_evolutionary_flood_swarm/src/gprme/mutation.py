"""Real, bounded model mutation transport; no test-fixture fallback."""
from __future__ import annotations

import json
import math
import time
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .schema import DEFAULT_GENOME, canonical
from .search import canonical_hash


GENOME_SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'required': list(DEFAULT_GENOME),
    'properties': {
        'version': {'type': 'integer', 'enum': [1]},
        **{key: {'type': 'array', 'minItems': 1, 'maxItems': limit,
                 'items': {'type': 'string', 'maxLength': 500}}
           for key, limit in [('roles', 4), ('triggers', 8), ('memory', 8), ('message_priorities', 8)]},
        **{key: {'type': 'string', 'maxLength': 2000} for key in ('delegation', 'replication', 'plan')}
    }
}


class ModelMutation:
    """Callable matching Search.run(propose=...).

    tokenizer is the installed, pinned tokenizer used by serving. cost_allocator
    receives a retained request record and must return allocated GPU rental
    seconds plus an allocation_basis string. Queue-inclusive wall latency is
    recorded separately and is never relabeled as GPU-active time. Installation
    revision attestation remains a freeze prerequisite outside this adapter.
    """
    def __init__(self, endpoint, model, model_revision, tokenizer, tokenizer_revision,
                 cost_allocator, *, run_id, seed=0, installation_manifest_sha256=None):
        if urlparse(endpoint).hostname not in ('localhost', '127.0.0.1', '::1'):
            raise ValueError('use a local Pod endpoint or SSH tunnel')
        if not all((model, model_revision, tokenizer_revision, run_id)):
            raise ValueError('model/tokenizer revision and run identity required')
        self.endpoint, self.model = endpoint.rstrip('/'), model
        self.model_revision, self.tokenizer_revision = model_revision, tokenizer_revision
        self.tokenizer, self.cost_allocator = tokenizer, cost_allocator
        self.run_id, self.seed = run_id, seed
        self.installation_manifest_sha256 = installation_manifest_sha256
        self.raw_records = []

    def __call__(self, parent, index, rng):
        parent = parent if parent is not None else DEFAULT_GENOME
        request_id = f'{self.run_id}-mutation-{index}'
        messages = [
            {'role': 'system', 'content': 'Mutate this typed civilian sensing coordination protocol. Return one complete JSON genome. Preserve immutable tool permissions and physical-body/sensor counts. Only software-agent instructions can change. Use local evidence and delivered messages; never invent observations. At most four roles, eight triggers, eight memory clauses and four executable runtime plan steps. Your output is a genome, not a runtime plan.'},
            {'role': 'user', 'content': canonical({'parent': parent, 'proposal_index': index})}
        ]
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, enable_thinking=False)
        if len(prompt) > 3072:
            # Consumes a candidate proposal but not an unmade server request.
            record = {'request_id': request_id, 'kind': 'mutation', 'status': 'local_prompt_limit',
                      'prompt_tokens': len(prompt), 'completion_tokens': 0, 'server_request': False}
            self.raw_records.append(record)
            return {'raw': {'invalid_mutation': 'prompt exceeds 3072 tokens'}, 'gpu_seconds': 0,
                    'request_id': request_id, 'metadata': record}
        payload = {'model': self.model, 'messages': messages, 'max_tokens': 1024,
                   'temperature': .7, 'top_p': .8, 'top_k': 20, 'seed': self.seed + index,
                   'chat_template_kwargs': {'enable_thinking': False},
                   'response_format': {'type': 'json_schema', 'json_schema': {'name': 'protocol_genome', 'schema': GENOME_SCHEMA}}}
        record = {'request_id': request_id, 'kind': 'mutation', 'request': payload,
                  'parent_hash': canonical_hash(parent), 'server_request': True,
                  'model_revision_requested': self.model_revision,
                  'tokenizer_revision_requested': self.tokenizer_revision,
                  'installation_manifest_sha256': self.installation_manifest_sha256,
                  'revision_verified_by_adapter': False}
        started = time.monotonic()
        record.update(origin='vllm', start_wall=started)
        try:
            request = Request(self.endpoint + '/v1/chat/completions', data=canonical(payload).encode(), headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=180) as response:
                output = json.load(response)
            record['response'] = output
            record['status'] = 'completed'
        except Exception as error:
            record.update(status='infrastructure_failure', error=str(error), end_wall=time.monotonic())
            record['wall_seconds'] = record['end_wall'] - started
            self.raw_records.append(record)
            raise
        record['end_wall'] = time.monotonic()
        record['wall_seconds'] = record['end_wall'] - started
        # Retain malformed server envelopes and failed metering as well.
        self.raw_records.append(record)
        choice, usage = output['choices'][0], output['usage']
        raw = choice['message']['content']
        record.update(prompt_tokens=usage['prompt_tokens'], completion_tokens=usage['completion_tokens'],
                      finish_reason=choice['finish_reason'], raw_completion=raw)
        accounting = self.cost_allocator(record)
        gpu_seconds = accounting['gpu_seconds']
        if not math.isfinite(gpu_seconds) or gpu_seconds < 0 or not accounting.get('allocation_basis'):
            record['status'] = 'accounting_error'
            raise ValueError('measured GPU cost allocation required')
        record['accounting'] = accounting
        invalid = choice['finish_reason'] != 'stop' or usage['prompt_tokens'] > 3072 or usage['completion_tokens'] > 1024
        if invalid:
            raw = {'invalid_mutation': 'truncated or token-budget violation', 'request_id': request_id}
        return {'raw': raw, 'gpu_seconds': gpu_seconds, 'request_id': request_id, 'metadata': record}
