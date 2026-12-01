"""Real, bounded model mutation transport; no test-fixture fallback."""
from __future__ import annotations

import json
import hashlib
import os
from pathlib import Path
import uuid
import math
import time
from urllib.parse import urlparse
from urllib.request import Request, urlopen

from .schema import DEFAULT_GENOME, GENOME_SCHEMA, canonical, generation_schema, compile_runtime_genome
from .mutation_policy import (LEGACY_REVISION, REVISION, EXPLORATION_REVISION, sampling_for, family_for, assess_edit, mutation_messages)
from .mutation_delta import REVISION as DELTA_REVISION, apply_delta, delta_schema, delta_messages
from .mutation_emitter import REVISION as TARGET_REVISION, emitter_contract, target_for, target_schema, target_messages, apply_target_delta, public_feedback_digest
from .search import canonical_hash
from .evidence import DurableRecords, recover


class ModelMutation:
    """Callable matching Search.run(propose=...).

    tokenizer is the installed, pinned tokenizer used by serving. cost_allocator
    receives a retained request record and must return allocated GPU execution
    seconds plus an allocation_basis string. Queue-inclusive wall latency is
    recorded separately and is never relabeled as GPU-active time. Installation
    revision attestation remains a freeze prerequisite outside this adapter.
    """
    def __init__(self, endpoint, model, model_revision, tokenizer, tokenizer_revision,
                 cost_allocator, *, run_id, journal_dir, seed=0, installation_manifest_sha256=None,
                 operator_revision=LEGACY_REVISION, feedback_provider=None, runtime_contract_revision=None, emitter_seed=None):
        if urlparse(endpoint).hostname not in ('localhost', '127.0.0.1', '::1'):
            raise ValueError('use a loopback local model endpoint')
        if not all((model, model_revision, tokenizer_revision, run_id)):
            raise ValueError('model/tokenizer revision and run identity required')
        if operator_revision not in (LEGACY_REVISION, REVISION, DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION):
            raise ValueError('unsupported mutation operator revision')
        if operator_revision in (REVISION, DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION) and (feedback_provider is None or not runtime_contract_revision
                or not callable(getattr(tokenizer, 'encode', None))
                or feedback_provider.contract_revision != runtime_contract_revision):
            raise ValueError('versioned mutation requires matching TRAIN feedback provider and exact tokenizer')
        self.emitter_seed = emitter_seed
        if operator_revision == TARGET_REVISION:emitter_contract(emitter_seed)
        elif emitter_seed is not None:raise ValueError("emitter seed requires target revision")
        self.operator_revision = operator_revision
        self.sampling = sampling_for(operator_revision)
        self.feedback_provider, self.runtime_contract_revision = feedback_provider, runtime_contract_revision
        self.endpoint, self.model = endpoint.rstrip('/'), model
        self.model_revision, self.tokenizer_revision = model_revision, tokenizer_revision
        self.tokenizer, self.cost_allocator = tokenizer, cost_allocator
        self.run_id, self.seed = run_id, seed
        self.installation_manifest_sha256 = installation_manifest_sha256
        directory=Path(journal_dir)
        directory.mkdir(parents=True,exist_ok=False)
        self.journal_dir=directory
        self._owned_sinks=[]
        try:
            self.lifecycle_records=DurableRecords(directory/'lifecycle.jsonl');self._owned_sinks.append(self.lifecycle_records)
            self.raw_records=DurableRecords(directory/'terminal.jsonl');self._owned_sinks.append(self.raw_records)
            metadata={'schema':1,'run_id':run_id,'model':model,'model_revision':model_revision,
                'operator_revision':operator_revision,'runtime_contract_revision':runtime_contract_revision,
                'sampling':dict(self.sampling),'operator_snapshot_contract':self.snapshot_contract(),
                'mutation_policy_source_sha256':hashlib.sha256(Path(__file__).with_name('mutation_policy.py').read_bytes()).hexdigest(),
                'mutation_emitter_source_sha256':hashlib.sha256(Path(__file__).with_name('mutation_emitter.py').read_bytes()).hexdigest(),
                'mutation_delta_source_sha256':hashlib.sha256(Path(__file__).with_name('mutation_delta.py').read_bytes()).hexdigest(),
                'tokenizer_revision':tokenizer_revision,'seed':seed,'endpoint':self.endpoint,
                'installation_manifest_sha256':installation_manifest_sha256,
                'source_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
                'unknown_dispatch_rule':'Unsettled HTTP intent means possible model work; inspect and account before any registered retry. No automatic replay.'}
            with (directory/'manifest.json').open('x') as stream:
                json.dump(metadata,stream,sort_keys=True,indent=2);stream.write('\n');stream.flush();os.fsync(stream.fileno())
            descriptor=os.open(directory,os.O_RDONLY|os.O_DIRECTORY)
            try:os.fsync(descriptor)
            finally:os.close(descriptor)
        except BaseException:
            self.close();raise

    def snapshot_contract(self):
        if self.sampling != sampling_for(self.operator_revision):
            raise ValueError('mutation sampling differs from declared operator revision')
        return {'operator_revision':self.operator_revision,'runtime_contract_revision':self.runtime_contract_revision,
                'model':self.model,'model_revision':self.model_revision,'tokenizer_revision':self.tokenizer_revision,
                'endpoint':self.endpoint,'seed':self.seed,'prompt_token_cap':3072,'output_token_cap':1024,
                'total_context_tokens':4096,'enable_thinking':False,'sampling':dict(self.sampling),
                'installation_manifest_sha256':self.installation_manifest_sha256,
                **({'target_emitter':emitter_contract(self.emitter_seed)} if self.operator_revision==TARGET_REVISION else {})}

    def __call__(self, parent, index, rng):
        parent = parent if parent is not None else DEFAULT_GENOME
        request_id = f'{self.run_id}-mutation-{index}'
        attempt_id=uuid.uuid4().hex
        self.lifecycle_records.append({'event':'submitted','request_id':request_id,'attempt_id':attempt_id,
            'monotonic':time.monotonic(),'parent_hash':canonical_hash(parent),'proposal_index':index})
        messages = [
            {'role': 'system', 'content': 'Mutate this typed civilian sensing coordination protocol. Return one complete JSON genome. Preserve immutable tool permissions and physical-body/sensor counts. Only software-agent instructions can change. Use local evidence and delivered messages; never invent observations. At most four roles, eight triggers, three typed private-store selection clauses and four executable runtime plan steps. Trigger names and message priority classes must come from the schema. Memory limits change retrieval only, never physical evidence identities. Your output is a genome, not a runtime plan.'},
            {'role': 'user', 'content': canonical({'parent': parent, 'proposal_index': index})}
        ]
        metadata = {'operator_revision': self.operator_revision}
        if self.operator_revision in (REVISION, DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION):
            try:
                parent = compile_runtime_genome(parent, token_count=lambda value: len(self.tokenizer.encode(value, add_special_tokens=False)))
                feedback = self.feedback_provider.for_parent(parent)
                builder = delta_messages if self.operator_revision in (DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION) else mutation_messages
                messages = (target_messages(parent,index,feedback,self.runtime_contract_revision,self.emitter_seed) if self.operator_revision==TARGET_REVISION
                            else builder(parent, index, feedback, self.runtime_contract_revision))
                metadata.update(mutation_contract={'revision': self.operator_revision, 'family': family_for(index),
                    'parent_sha256': canonical_hash(parent), 'feedback_sha256': canonical_hash(feedback),
                    'runtime_contract_revision': self.runtime_contract_revision, 'sampling':dict(self.sampling),
                    'operator_snapshot_sha256':canonical_hash(self.snapshot_contract()),
                    **({'prompt_feedback_sha256':public_feedback_digest(feedback),'emitter_target':target_for(index,self.emitter_seed),'target_emitter':emitter_contract(self.emitter_seed)} if self.operator_revision==TARGET_REVISION else {})}, training_feedback=feedback,
                    operator_snapshot_contract=self.snapshot_contract())
            except Exception as error:
                record = {'request_id':request_id,'attempt_id':attempt_id,'kind':'mutation','server_request':False,
                    'status':'local_feedback_failure','failure_type':type(error).__name__,'error':str(error),**metadata}
                self.raw_records.append(record)
                self.lifecycle_records.append({'event':'terminal','request_id':request_id,'attempt_id':attempt_id,
                    'monotonic':time.monotonic(),'record':record,'record_sha256':canonical_hash(record)})
                raise
        prompt = self.tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, enable_thinking=False)
        if len(prompt) > 3072:
            # Consumes a candidate proposal but not an unmade server request.
            record = {'request_id': request_id, 'attempt_id':attempt_id, 'kind': 'mutation', 'status': 'local_prompt_limit',
                      'prompt_tokens': len(prompt), 'completion_tokens': 0, 'server_request': False, **metadata}
            self.raw_records.append(record)
            self.lifecycle_records.append({'event':'terminal','request_id':request_id,'attempt_id':attempt_id,
                'monotonic':time.monotonic(),'record':record,'record_sha256':canonical_hash(record)})
            return {'raw': {'invalid_mutation': 'prompt exceeds 3072 tokens'}, 'gpu_seconds': 0,
                    'request_id': request_id, 'metadata': record}
        payload = {'model': self.model, 'messages': messages, 'max_tokens': 1024,
                   **self.sampling, 'seed': self.seed + index,
                   'chat_template_kwargs': {'enable_thinking': False},
                   'response_format': {'type': 'json_schema', 'json_schema': {'name': 'genome_delta' if self.operator_revision in (DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION) else 'protocol_genome',
                       'schema': target_schema(index,self.emitter_seed) if self.operator_revision==TARGET_REVISION else delta_schema(family_for(index)) if self.operator_revision in (DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION) else generation_schema(GENOME_SCHEMA)}}}
        record = {'request_id': request_id, 'attempt_id':attempt_id, 'kind': 'mutation', 'request': payload,
                  'parent_hash': canonical_hash(parent), 'server_request': False,
                  'model_revision_requested': self.model_revision,
                  'tokenizer_revision_requested': self.tokenizer_revision,
                  'installation_manifest_sha256': self.installation_manifest_sha256,
                  'revision_verified_by_adapter': False, **metadata}
        body=json.dumps(payload,separators=(',',':'),allow_nan=False).encode()
        record['request_body']=body.decode()
        record['request_body_sha256']=hashlib.sha256(body).hexdigest()
        started = time.monotonic()
        record.update(origin='vllm', start_wall=started)
        phase = 'transport'
        try:
            request = Request(self.endpoint + '/v1/chat/completions', data=body, headers={'Content-Type': 'application/json'})
            self.lifecycle_records.append({'event':'dispatch_intent','request_id':request_id,'attempt_id':attempt_id,
                'monotonic':time.monotonic(),'endpoint':self.endpoint,'request_body':body.decode(),
                'request_body_sha256':record['request_body_sha256'],'model_revision':self.model_revision,
                'tokenizer_revision':self.tokenizer_revision,'installation_manifest_sha256':self.installation_manifest_sha256, **metadata})
            record['server_request']=True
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
            if self.operator_revision in (REVISION, DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION):
                try:
                    counter=lambda value: len(self.tokenizer.encode(value, add_special_tokens=False))
                    child = (apply_target_delta(raw,parent,index,self.emitter_seed,counter) if self.operator_revision==TARGET_REVISION else apply_delta(raw,parent,family_for(index),counter) if self.operator_revision in (DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION)
                             else compile_runtime_genome(raw, token_count=counter))
                    if self.operator_revision in (DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION):
                        record['compiled_genome']=child
                        record['compiled_genome_sha256']=canonical_hash(child)
                    record['proposal_disposition'] = assess_edit(parent, child, family_for(index))
                except (ValueError, TypeError) as error:
                    record['proposal_disposition'] = {'status':'invalid_delta' if self.operator_revision in (DELTA_REVISION, EXPLORATION_REVISION, TARGET_REVISION) else 'invalid_genome','family':family_for(index),'error':str(error)}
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
            # Dispatch was fsynced before urlopen; settle this exact attempt once.
            record.setdefault('end_wall', time.monotonic())
            record.setdefault('wall_seconds', record['end_wall'] - started)
            record['settled_wall'] = time.monotonic()
            self.raw_records.append(record)
            self.lifecycle_records.append({'event':'terminal','request_id':request_id,'attempt_id':attempt_id,
                'monotonic':time.monotonic(),'record':record,'record_sha256':canonical_hash(record)})


    def close(self):
        for sink in getattr(self,'_owned_sinks',[]):sink.close()


def audit_mutation_journal(directory):
    """Read-only recovery assessment; never treats an unknown attempt as free."""
    directory=Path(directory)
    lifecycle=recover(directory/'lifecycle.jsonl');terminal=recover(directory/'terminal.jsonl')
    if lifecycle['invalid_lines'] or terminal['invalid_lines']:
        return {'status':'requires_inspection','invalid_lines':lifecycle['invalid_lines']+terminal['invalid_lines'],
                'automatic_retry_allowed':False}
    submitted={};dispatch={};settled={}
    for row in lifecycle['records']:
        aid=row['attempt_id'];event=row['event']
        target={'submitted':submitted,'dispatch_intent':dispatch,'terminal':settled}[event]
        if aid in target:raise ValueError('duplicate mutation lifecycle event')
        target[aid]=row
        if event=='dispatch_intent' and hashlib.sha256(row['request_body'].encode()).hexdigest()!=row['request_body_sha256']:
            raise ValueError('mutation dispatch body checksum mismatch')
        if event=='terminal' and canonical_hash(row['record'])!=row['record_sha256']:
            raise ValueError('mutation terminal record checksum mismatch')
    if not set(dispatch)<=set(submitted) or not set(settled)<=set(submitted):raise ValueError('orphan mutation lifecycle event')
    records={row['attempt_id']:row for row in terminal['records']}
    if len(records)!=len(terminal['records']):raise ValueError('duplicate mutation terminal attempt')
    if not set(records)<=set(submitted):raise ValueError('orphan mutation terminal record')
    for aid,row in settled.items():
        if aid not in records or row['record']!=records[aid]:raise ValueError('mutation terminal copies differ')
    # A crash between terminal-file persistence and lifecycle settlement retains
    # the terminal record but still requires explicit completion reconciliation.
    pending=sorted(set(dispatch)-set(settled))
    unknown=[]
    for aid,row in records.items():
        if row.get('server_request') and ('response' not in row or
                any(key not in row for key in ('prompt_tokens','completion_tokens'))):unknown.append(aid)
    return {'status':'requires_inspection' if pending or unknown or set(submitted)!=set(settled) else 'settled',
        'submitted_attempts':len(submitted),'http_dispatch_intents':len(dispatch),'terminal_records':len(records),
        'unsettled_dispatch_attempts':pending,'upstream_work_unknown_attempts':sorted(unknown),
        'automatic_retry_allowed':False,
        'prompt_tokens_observed':sum(row.get('prompt_tokens',0) for row in records.values() if row.get('server_request')),
        'completion_tokens_observed':sum(row.get('completion_tokens',0) for row in records.values() if row.get('server_request'))}
