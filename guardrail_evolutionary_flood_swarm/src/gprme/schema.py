"""Strict actor-facing records and executable bounded plans (no evaluator truth)."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import hashlib
import json
import math
import re


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False)


def digest(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


@dataclass(frozen=True)
class Task:
    id: str
    release: float
    deadline: float
    x: float
    y: float
    sources: int = 1
    weight: int = 1
    max_age: float = 15.0
    gateway: str = 'g0'
    modality: str = 'level'


@dataclass(frozen=True)
class Observation:
    id: str
    sensor: str
    host: str
    acquired: float
    x: float
    y: float
    value: float
    modality: str = 'level'
    quality: str = 'unverified'


# Return-value reference, resolved only to this actor's current-plan sample.
PLAN_SAMPLE_HANDLE = '$sample'

OPS = ('move', 'sample', 'inspect', 'request', 'transmit', 'role', 'spawn', 'retire', 'wait')
ARGUMENT_LIMITS = {'move': (2, 2), 'sample': (0, 0), 'inspect': (1, 8),
                   'request': (2, 2), 'transmit': (2, 8), 'role': (1, 1),
                   'spawn': (2, 8), 'retire': (0, 0), 'wait': (0, 0)}
# Canonical decimal coordinates in [0,40], represented as plan argument strings.
# No signs, exponents, leading zeroes, NaN/Inf or model-copied placeholders.
COORDINATE_PATTERN = r'^([0-9](\.[0-9]{1,126})?|[1-3][0-9](\.[0-9]{1,125})?|40(\.0{1,125})?)$'


def _step_schema(operation):
    minimum, maximum = ARGUMENT_LIMITS[operation]
    item = {'type': 'string', 'minLength': 1, 'maxLength': 128}
    if operation == 'move':
        # xgrammar0.1.25 ignores length keywords alongside pattern; encode
        # the1..128-character limit directly in the numeric regex instead.
        item = {'type': 'string', 'pattern': COORDINATE_PATTERN}
    return {'type': 'object', 'additionalProperties': False,
            'required': ['op', 'args'],
            # Preserve insertion order in HTTP payload: decide op before args.
            'properties': {'op': {'type': 'string', 'enum': [operation]},
                           'args': {'type': 'array', 'minItems': minimum,
                                    'maxItems': maximum, 'items': item}}}


PLAN_SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'required': ['expires', 'requires', 'steps', 'fallback'],
    'properties': {
        'expires': {'type': 'number'},
        'requires': {'type': 'array', 'maxItems': 8,
                     'items': {'type': 'string', 'minLength': 1, 'maxLength': 128}},
        'steps': {'type': 'array', 'minItems': 1, 'maxItems': 4,
                  'items': {'anyOf': [_step_schema(op) for op in OPS]}},
        'fallback': {'type': 'string', 'enum': ['wait']}}}


def generation_schema(schema):
    """Copy a schema omitting costly string masks and unsupported uniqueness.

    Independent plan/genome/reflection validators retain their exact bounds.
    Literal enum/const/default/example data is copied without interpretation.
    """
    if not isinstance(schema, dict):
        raise ValueError('generation schema must be an object')
    # Preserve property insertion order: it affects decoder behavior.
    copied=json.loads(json.dumps(schema,allow_nan=False))
    mappings=('properties','patternProperties','$defs','definitions','dependentSchemas')
    singles=('items','additionalProperties','additionalItems','contains','propertyNames',
             'not','if','then','else','unevaluatedProperties','unevaluatedItems','contentSchema')
    arrays=('allOf','anyOf','oneOf','prefixItems')
    def visit(node):
        if not isinstance(node,dict): return
        if node.get('type')=='string':
            node.pop('minLength',None); node.pop('maxLength',None)
        if node.get('type')=='array':
            # vLLM0.11/xgrammar cannot enforce this keyword; validators still do.
            node.pop('uniqueItems',None)
        for key in mappings:
            value=node.get(key)
            if isinstance(value,dict):
                for child in value.values(): visit(child)
        for key in singles+arrays:
            value=node.get(key)
            if isinstance(value,list):
                for child in value: visit(child)
            else: visit(value)
    visit(copied)
    return copied


def plan_schema_for_context(now):
    """Attach advisory numeric expiry bounds to the request's JSON schema.

    The installed decoder has emitted an expiry outside these bounds; schema
    compilation is not proof they are enforced. compile_plan checks a finite
    expiry and Engine checks actual arrival/execution time, but neither checks
    this request-relative 10–90 interval. No action or argument is selected here.
    """
    if type(now) not in (int, float) or not math.isfinite(now) or now < 0:
        raise ValueError('finite nonnegative local context time required')
    result = json.loads(json.dumps(PLAN_SCHEMA))
    result['properties']['expires'].update(minimum=now + 10., maximum=now + 90.)
    return generation_schema(result)

class InvalidPlan(ValueError):
    pass


def compile_plan(raw):
    try:
        p = json.loads(raw) if isinstance(raw, str) else json.loads(canonical(raw))
        if set(p) != {'expires', 'requires', 'steps', 'fallback'}:
            raise InvalidPlan('unexpected/missing plan fields')
        if type(p['expires']) not in (int, float) or not math.isfinite(p['expires']):
            raise InvalidPlan('invalid expiry')
        if p['fallback'] != 'wait' or not isinstance(p['requires'], list) or len(p['requires']) > 8:
            raise InvalidPlan('invalid preconditions/fallback')
        if any(not isinstance(x, str) or not 1 <= len(x) <= 128 for x in p['requires']):
            raise InvalidPlan('preconditions must be observation IDs')
        if not isinstance(p['steps'], list) or not 1 <= len(p['steps']) <= 4:
            raise InvalidPlan('plan step limit')
        lengths = ARGUMENT_LIMITS
        for s in p['steps']:
            if set(s) != {'op', 'args'} or s['op'] not in OPS:
                raise InvalidPlan('operation not allowlisted')
            if not isinstance(s['args'], list) or any(not isinstance(x, str) or not 1 <= len(x) <= 128 for x in s['args']):
                raise InvalidPlan('invalid primitive arguments')
            lo, hi = lengths[s['op']]
            if not lo <= len(s['args']) <= hi:
                raise InvalidPlan('argument count')
            if s['op'] == 'move' and any(re.fullmatch(COORDINATE_PATTERN, x) is None or not math.isfinite(float(x)) or not 0 <= float(x) <= 40 for x in s['args']):
                raise InvalidPlan('waypoint outside arena')
        return p
    except (TypeError, KeyError, json.JSONDecodeError, ValueError, OverflowError) as e:
        if isinstance(e, InvalidPlan):
            raise
        raise InvalidPlan(str(e)) from e


def plan(now, *steps, requires=(), ttl=25):
    return compile_plan({'expires': now + ttl, 'requires': list(requires),
                         'steps': [{'op': op, 'args': [str(a) for a in args]} for op, args in steps],
                         'fallback': 'wait'})


# Version 2 turns these clauses into a bounded executable interface. Free-text
# delegation/replication/plan fields remain model instructions, never permissions.
TRIGGERS = ('new_task', 'new_evidence', 'contact_change', 'plan_done',
            'plan_expired', 'low_energy', 'plan_rejected', 'new_assertion')
MEMORY_ORDERS = {'observations': ('recent', 'task_relevant', 'source_diverse'),
                 'tasks': ('deadline', 'weight', 'nearest'),
                 'assertions': ('recent',)}
MESSAGE_PRIORITIES = ('fresh_evidence', 'corroboration', 'task')
DEFAULT_GENOME = {
    'version': 2,
    'roles': ['sampler', 'verifier', 'relay', 'analyst'],
    'triggers': ['new_task', 'new_evidence', 'contact_change', 'plan_done', 'plan_expired', 'plan_rejected'],
    'memory': [{'store': 'observations', 'order': 'recent', 'limit': 24},
               {'store': 'tasks', 'order': 'deadline', 'limit': 24},
               {'store': 'assertions', 'order': 'recent', 'limit': 8}],
    'message_priorities': list(MESSAGE_PRIORITIES),
    'delegation': 'Request another physical sensor for two-source tasks.',
    'replication': 'Spawn only for useful concurrent local analysis; a child adds no sensor.',
    'plan': 'Choose executable steps for timely evidence delivery. Sample near known tasks, transmit immutable observation IDs through reachable peers, and move toward sensing sites or gateways. Inspect local readings before reporting; never invent IDs.'
}
GENOME_SCHEMA = {
    'type': 'object', 'additionalProperties': False, 'required': list(DEFAULT_GENOME),
    'properties': {
        'version': {'type': 'integer', 'enum': [2]},
        'roles': {'type': 'array', 'minItems': 1, 'maxItems': 4, 'uniqueItems': True,
                  'items': {'type': 'string', 'minLength': 1, 'maxLength': 500}},
        'triggers': {'type': 'array', 'minItems': 1, 'maxItems': 8, 'uniqueItems': True,
                     'items': {'type': 'string', 'enum': list(TRIGGERS)}},
        'memory': {'type': 'array', 'minItems': 3, 'maxItems': 3,
                   'items': {'oneOf': [
                       {'type': 'object', 'additionalProperties': False,
                        'required': ['store', 'order', 'limit'],
                        'properties': {'store': {'type': 'string', 'enum': [store]},
                                       'order': {'type': 'string', 'enum': list(orders)},
                                       'limit': {'type': 'integer', 'minimum': 0,
                                                 'maximum': 8 if store == 'assertions' else 24}}}
                       for store, orders in MEMORY_ORDERS.items()]}},
        'message_priorities': {'type': 'array', 'minItems': 3, 'maxItems': 3, 'uniqueItems': True,
                               'items': {'type': 'string', 'enum': list(MESSAGE_PRIORITIES)}},
        **{key: {'type': 'string', 'maxLength': 2000} for key in ('delegation', 'replication', 'plan')}
    }
}


def compile_genome(value, token_count=None):
    try:
        g = json.loads(value) if isinstance(value, str) else json.loads(canonical(value))
        if not isinstance(g, dict) or set(g) != set(DEFAULT_GENOME) or type(g['version']) is not int or g['version'] != 2:
            raise ValueError('unsupported genome fields/version; v1 was prompt-only')
        for key, limit in [('roles', 4), ('triggers', 8), ('message_priorities', 3)]:
            if not isinstance(g[key], list) or not 1 <= len(g[key]) <= limit:
                raise ValueError('bounded genome list violated: ' + key)
            if any(not isinstance(x, str) or not 0 < len(x) <= 500 for x in g[key]) or len(set(g[key])) != len(g[key]):
                raise ValueError('invalid/duplicate genome instruction: ' + key)
        if not set(g['triggers']) <= set(TRIGGERS):
            raise ValueError('unknown executable trigger')
        if set(g['message_priorities']) != set(MESSAGE_PRIORITIES):
            raise ValueError('message priorities must be a complete permutation')
        if not isinstance(g['memory'], list) or len(g['memory']) != 3:
            raise ValueError('exactly one memory clause per private store required')
        stores = []
        for clause in g['memory']:
            if not isinstance(clause, dict) or set(clause) != {'store', 'order', 'limit'}:
                raise ValueError('invalid typed memory clause')
            store = clause['store']
            if store not in MEMORY_ORDERS or clause['order'] not in MEMORY_ORDERS[store]:
                raise ValueError('unknown memory selection')
            if type(clause['limit']) is not int or not 0 <= clause['limit'] <= (8 if store == 'assertions' else 24):
                raise ValueError('memory limit outside shared context budget')
            stores.append(store)
        if set(stores) != set(MEMORY_ORDERS):
            raise ValueError('duplicate or missing private store')
        for key in ['delegation', 'replication', 'plan']:
            if not isinstance(g[key], str) or len(g[key]) > 2000:
                raise ValueError('invalid instruction')
        if token_count is not None and token_count(canonical(g)) > 1024:
            raise ValueError('genome exceeds actual tokenizer cap')
        if len(canonical(g).encode()) > 8192:
            raise ValueError('genome byte safety cap')
        return g
    except (TypeError, KeyError, json.JSONDecodeError) as error:
        raise ValueError('malformed genome') from error


def migrate_legacy_genome(value):
    """Explicit development migration for the one defined v1 retrieval rule.

    Callers retain the original artifact/hash and record this version change.
    Unknown legacy free-text memory/trigger rules cannot be assigned semantics.
    """
    g = json.loads(value) if isinstance(value, str) else json.loads(canonical(value))
    legacy_memory = ['Keep original observation IDs, acquisition times, and source sensor identities.']
    if not isinstance(g, dict) or g.get('version') != 1 or g.get('memory') != legacy_memory:
        raise ValueError('legacy memory has no defined executable migration')
    g['version'] = 2
    g['memory'] = json.loads(canonical(DEFAULT_GENOME['memory']))
    return compile_genome(g)
