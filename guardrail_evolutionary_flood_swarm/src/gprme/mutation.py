"""Real, bounded model mutation transport; no test-fixture fallback."""
from __future__ import annotations

import json
import math
import time
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .schema import DEFAULT_GENOME, GENOME_SCHEMA, canonical, generation_schema
from .search import canonical_hash


class ModelMutation:
    """Callable matching Search.run(propose=...).

    tokenizer is the installed, pinned tokenizer used by serving. cost_allocator
    receives a retained request record and must return allocated GPU execution
    seconds plus an allocation_basis string. Queue-inclusive wall latency is
    recorded separately and is never relabeled as GPU-active time. Installation
    revision attestation remains a freeze prerequisite outside this adapter.
    """
    def __init__(self, endpoint, model, model_revision, tokenizer, tokenizer_revision,
                 cost_allocator, *, run_id, seed=0, installation_manifest_sha256=None):
        if urlparse(endpoint).hostname not in ('localhost', '127.0.0.1', '::1'):
            raise ValueError('use a loopback local model endpoint')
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
            {'role': 'system', 'content': 'Mutate this typed civilian sensing coordination protocol. Return one complete JSON genome. Preserve immutable tool permissions and physical-body/sensor counts. Only software-agent instructions can change. Use local evidence and delivered messages; never invent observations. At most four roles, eight triggers, three typed private-store selection clauses and four executable runtime plan steps. Trigger names and message priority classes must come from the schema. Memory limits change retrieval only, never physical evidence identities. Your output is a genome, not a runtime plan.'},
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
                   'response_format': {'type': 'json_schema', 'json_schema': {'name': 'protocol_genome', 'schema': generation_schema(GENOME_SCHEMA)}}}
        record = {'request_id': request_id, 'kind': 'mutation', 'request': payload,
                  'parent_hash': canonical_hash(parent), 'server_request': True,
                  'model_revision_requested': self.model_revision,
                  'tokenizer_revision_requested': self.tokenizer_revision,
                  'installation_manifest_sha256': self.installation_manifest_sha256,
                  'revision_verified_by_adapter': False}
        body=json.dumps(payload,separators=(',',':'),allow_nan=False).encode()
        record['request_body']=body.decode()
        started = time.monotonic()
        record.update(origin='vllm', start_wall=started)
        phase = 'transport'
        try:
            request = Request(self.endpoint + '/v1/chat/completions', data=body, headers={'Content-Type': 'application/json'})
            with urlopen(request, timeout=180) as response:
                output = json.load(response)
            record['response'] = output
            record['end_wall'] = time.monotonic()
            record['wall_seconds'] = record['end_wall'] - started
            phase = 'parse_response'
            choice, usage = output['choices'][0], output['usage']
            raw = choice['message']['content']
            record.update(prompt_tokens=usage['prompt_tokens'], completion_tokens=usage['completion_tokens'],
                          finish_reason=choice['finish_reason'], raw_completion=raw)
            phase = 'allocate_cost'
            accounting = self.cost_allocator(record)
            gpu_seconds = accounting['gpu_seconds']
            if not math.isfinite(gpu_seconds) or gpu_seconds < 0 or not accounting.get('allocation_basis'):
                record['status'] = 'accounting_error'
                raise ValueError('measured GPU cost allocation required')
            record['accounting'] = accounting
            invalid = choice['finish_reason'] != 'stop' or usage['prompt_tokens'] > 3072 or usage['completion_tokens'] > 1024
            if invalid:
                raw = {'invalid_mutation': 'truncated or token-budget violation', 'request_id': request_id}
            record['status'] = 'completed'
            return {'raw': raw, 'gpu_seconds': gpu_seconds, 'request_id': request_id, 'metadata': record}
        except Exception as error:
            classification = ('correctness_failed' if isinstance(error, AssertionError)
                              else 'infrastructure_failed' if isinstance(error, (OSError, TimeoutError, ConnectionError))
                              else 'execution_failed')
            record.update(status=record.get('status', classification.replace('_failed', '_failure')),
                          failure_classification=classification, failure_phase=phase,
                          failure_type=type(error).__name__, error=str(error))
            raise
        finally:
            # DurableRecords takes an immutable copy. Append only after all
            # available usage/accounting fields, or failure details, are known.
            # This terminal record is not a substitute for a dispatch WAL.
            record.setdefault('end_wall', time.monotonic())
            record.setdefault('wall_seconds', record['end_wall'] - started)
            record['settled_wall'] = time.monotonic()
            self.raw_records.append(record)
