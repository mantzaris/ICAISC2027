"""Strict actor-facing records and executable bounded plans (no evaluator truth)."""
from __future__ import annotations
from dataclasses import dataclass, asdict
import hashlib
import json
import math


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


OPS = ('move', 'sample', 'inspect', 'request', 'transmit', 'role', 'spawn', 'retire', 'wait')
# Compact grammar must be measured against the actual 192-token cap in pilot.
PLAN_SCHEMA = {
    'type': 'object', 'additionalProperties': False,
    'required': ['expires', 'requires', 'steps', 'fallback'],
    'properties': {
        'expires': {'type': 'number'},
        'requires': {'type': 'array', 'maxItems': 8, 'items': {'type': 'string'}},
        'fallback': {'type': 'string', 'enum': ['wait']},
        'steps': {'type': 'array', 'minItems': 1, 'maxItems': 4,
                  'items': {'type': 'object', 'additionalProperties': False,
                            'required': ['op', 'args'],
                            'properties': {'op': {'type': 'string', 'enum': list(OPS)},
                                           'args': {'type': 'array', 'maxItems': 8,
                                                    'items': {'type': 'string'}}}}}}}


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
        if any(not isinstance(x, str) for x in p['requires']):
            raise InvalidPlan('preconditions must be observation IDs')
        if not isinstance(p['steps'], list) or not 1 <= len(p['steps']) <= 4:
            raise InvalidPlan('plan step limit')
        lengths = {'move': (2, 2), 'sample': (0, 0), 'inspect': (1, 8),
                   'request': (2, 2), 'transmit': (2, 8), 'role': (1, 1),
                   'spawn': (2, 8), 'retire': (0, 0), 'wait': (0, 0)}
        for s in p['steps']:
            if set(s) != {'op', 'args'} or s['op'] not in OPS:
                raise InvalidPlan('operation not allowlisted')
            if not isinstance(s['args'], list) or any(not isinstance(x, str) or len(x) > 128 for x in s['args']):
                raise InvalidPlan('invalid primitive arguments')
            lo, hi = lengths[s['op']]
            if not lo <= len(s['args']) <= hi:
                raise InvalidPlan('argument count')
            if s['op'] == 'move' and any(not math.isfinite(float(x)) or not 0 <= float(x) <= 40 for x in s['args']):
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


DEFAULT_GENOME = {
    'version': 1,
    'roles': ['sampler', 'verifier', 'relay', 'analyst'],
    'triggers': ['new_task', 'new_evidence', 'contact_change', 'plan_done', 'plan_expired'],
    'memory': ['Keep original observation IDs, acquisition times, and source sensor identities.'],
    'message_priorities': ['fresh_evidence', 'corroboration', 'task'],
    'delegation': 'Request another physical sensor for two-source tasks.',
    'replication': 'Spawn only for useful concurrent local analysis; a child adds no sensor.',
    'plan': 'Choose executable steps for timely evidence delivery. Sample near known tasks, transmit immutable observation IDs through reachable peers, and move toward sensing sites or gateways. Inspect local readings before reporting; never invent IDs.'
}


def compile_genome(value, token_count=None):
    g = json.loads(value) if isinstance(value, str) else json.loads(canonical(value))
    if set(g) != set(DEFAULT_GENOME) or g['version'] != 1:
        raise ValueError('unsupported genome fields/version')
    for key, limit in [('roles', 4), ('triggers', 8), ('memory', 8), ('message_priorities', 8)]:
        if not isinstance(g[key], list) or not 1 <= len(g[key]) <= limit:
            raise ValueError('bounded genome list violated: ' + key)
        if any(not isinstance(x, str) or not 0 < len(x) <= 500 for x in g[key]):
            raise ValueError('invalid genome instruction')
    for key in ['delegation', 'replication', 'plan']:
        if not isinstance(g[key], str) or len(g[key]) > 2000:
            raise ValueError('invalid instruction')
    if token_count is not None and token_count(canonical(g)) > 1024:
        raise ValueError('genome exceeds actual tokenizer cap')
    if len(canonical(g).encode()) > 8192:
        raise ValueError('genome byte safety cap')
    return g
