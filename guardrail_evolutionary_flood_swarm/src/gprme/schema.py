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



STRICT_PLAN_CONTRACT = 'private_plan_v3'


def context_references(context, genome):
    """Only submitted private records/public map contribute reference IDs."""
    compile_runtime_genome(genome)
    def valid(values):
        result=set(values)
        if any(not isinstance(v,str) or not 1<=len(v)<=128 for v in result):
            raise InvalidPlan('context contains an unrepresentable reference ID')
        return result
    observations=valid(o['id'] for o in context.get('observations',[]))
    tasks=valid(t['id'] for t in context.get('tasks',[]))
    gateways=valid(context.get('map',{}).get('gateways',{}))
    hosts=valid([context['host']['id']]+[n['id'] for n in context.get('neighbors',[]) if n['id'] not in gateways]
                +[o['host'] for o in context.get('observations',[])])
    # Delivered assertion senders and private send receipts are causal knowledge
    # of an ID, not evidence that a peer is currently reachable.
    remembered=[a['sender'] for a in context.get('assertions',[]) if isinstance(a,dict) and isinstance(a.get('sender'),str)]
    remembered += [r.split(':',1)[0] for r in context.get('sent',[]) if isinstance(r,str) and ':' in r]
    hosts |= valid(p for p in remembered if p not in gateways)
    if PLAN_SAMPLE_HANDLE in observations: raise InvalidPlan('reserved observation handle in context')
    peers=(hosts|gateways)-{context['host']['id']}
    roles=valid(genome['roles'])
    return {'observations':sorted(observations),'tasks':sorted(tasks),'gateways':sorted(gateways),
            'hosts':sorted(hosts),'peers':sorted(peers),'roles':sorted(roles)}


def expiry_choices(context, min_validity=30, max_validity=90):
    now=context['time']
    if (type(now) not in (int,float) or not math.isfinite(now) or now<0
            or type(min_validity) not in (int,float) or type(max_validity) not in (int,float)
            or not math.isfinite(min_validity) or not math.isfinite(max_validity)
            or not 0<min_validity<=max_validity<=90):
        raise InvalidPlan('invalid request-time expiry contract')
    choices=list(range(math.ceil(now+min_validity),math.floor(now+max_validity)+1))
    if not choices:raise InvalidPlan('empty expiry contract')
    return choices


def compile_private_plan(raw):
    """New-contract syntax including an optional untrusted reflection."""
    try:
        value=json.loads(raw) if isinstance(raw,str) else json.loads(canonical(raw))
        present=isinstance(value,dict) and 'reflection' in value
        reflection=value.pop('reflection') if present else None
        result=compile_plan(value)
        if present:
            from .reflection import compile_reflection
            result['reflection']=compile_reflection(reflection)
        return result
    except (ValueError,TypeError,KeyError) as error:
        if isinstance(error,InvalidPlan):raise
        raise InvalidPlan(str(error)) from error


def compile_plan_for_context(raw, context, genome, min_validity=30, max_validity=90):
    """Independently check model-selected values; never repair or choose a step.

    This is request-time admissibility. Actual reachability, task/evidence time,
    physical sensing and response-arrival expiry remain executor checks.
    """
    value=compile_private_plan(raw);refs=context_references(context,genome)
    if 'reflection' in value:
        from .reflection import compile_reflection
        try:compile_reflection(value['reflection'],context)
        except ValueError as error:raise InvalidPlan(str(error)) from error
    if value['expires'] != int(value['expires']) or value['expires'] not in expiry_choices(context,min_validity,max_validity):
        raise InvalidPlan('expiry outside integer request-relative validity contract')
    return _validate_private_references(value,context,genome)


def _validate_private_references(value,context,genome):
    refs=context_references(context,genome)
    if any(i not in refs['observations'] for i in value['requires']):
        raise InvalidPlan('precondition absent from submitted private observations')
    sampled=False
    def observations(ids):
        if any(i not in refs['observations'] and not (i==PLAN_SAMPLE_HANDLE and sampled) for i in ids):
            raise InvalidPlan('observation absent from context or unresolved plan-local sample')
    for step in value['steps']:
        op,args=step['op'],step['args']
        if op=='sample':sampled=True
        elif op=='inspect':observations(args)
        elif op=='transmit':
            if args[0] not in refs['peers']:raise InvalidPlan('unknown peer/gateway reference')
            observations(args[1:])
        elif op=='request':
            if args[0] not in refs['peers'] or args[1] not in refs['tasks']:
                raise InvalidPlan('request reference absent from submitted context')
        elif op=='spawn':
            if args[0] not in refs['hosts'] or args[1] not in refs['roles']:
                raise InvalidPlan('unknown spawn host/role reference')
            observations(args[2:])
        elif op=='role' and args[0] not in refs['roles']:raise InvalidPlan('unknown role reference')
    return value


def private_plan_schema(context, genome, min_validity=30, max_validity=90):
    """Finite context references and integer expiry; chronological sample handle.

    Covers every 1..4-step plan satisfying the reference contract. The union is
    indexed by the first sample position (or no sample), not a chosen policy.
    Gateway IDs remain eligible outside current neighbors for move-then-send.
    """
    refs=context_references(context,genome)
    def enum(values):return {'type':'string','enum':values}
    def steps(sampled,allow_sample=True):
        observations=refs['observations']+([PLAN_SAMPLE_HANDLE] if sampled else [])
        result=[]
        for op in OPS:
            if op=='sample' and not allow_sample:continue
            if op=='inspect' and not observations:continue
            if op=='transmit' and (not observations or not refs['peers']):continue
            if op=='request' and (not refs['tasks'] or not refs['peers']):continue
            row=_step_schema(op);args=row['properties']['args']
            if op=='inspect':args['items']=enum(observations)
            elif op=='transmit':args.update(prefixItems=[enum(refs['peers'])],items=enum(observations))
            elif op=='request':args.update(prefixItems=[enum(refs['peers']),enum(refs['tasks'])],items=False)
            elif op=='role':args['items']=enum(refs['roles'])
            elif op=='spawn':
                args.update(prefixItems=[enum(refs['hosts']),enum(refs['roles'])],items=enum(observations) if observations else False)
                if not observations:args['maxItems']=2
            result.append(row)
        return {'anyOf':result}
    before=steps(False,False);after=steps(True)
    sample=_step_schema('sample')
    choices=[{'type':'array','minItems':1,'maxItems':4,'items':before}]
    for first in range(4):
        choices.append({'type':'array','minItems':first+1,'maxItems':4,
                        'prefixItems':[before]*first+[sample],'items':after})
    result=json.loads(json.dumps(PLAN_SCHEMA))
    result['properties']['expires']={'type':'integer','enum':expiry_choices(context,min_validity,max_validity)}
    result['properties']['requires']={'type':'array','maxItems':8 if refs['observations'] else 0,
        'items':enum(refs['observations']) if refs['observations'] else {'type':'string'}}
    result['properties']['steps']={'anyOf':choices}
    from .reflection import reflection_schema
    result['properties']['reflection']=reflection_schema(context)
    return generation_schema(result)


VALIDITY_SECONDS={'short':30,'medium':60,'long':90}
COORDINATE_V4_PATTERN=r'^([0-9](\.[0-9]{1,2})?|[1-3][0-9](\.[0-9]{1,2})?|40(\.0{1,2})?)$'


def compile_private_plan_v4(raw,context):
    """Typed wire decoding; a model-selected label has a fixed declared meaning.

    This does not repair a proposed numeric deadline. Legacy expires fields,
    unknown labels and excessive coordinate precision are independently rejected.
    The caller retains the exact raw proposal alongside this executable value.
    """
    try:
        value=json.loads(raw) if isinstance(raw,str) else json.loads(canonical(raw))
        if not isinstance(value,dict) or 'expires' in value:
            raise InvalidPlan('v4 requires symbolic validity, not an expires field')
        label=value.pop('validity',None)
        if not isinstance(label,str) or label not in VALIDITY_SECONDS:
            raise InvalidPlan('unknown or missing symbolic validity')
        expiry_choices(context)  # Independently require finite nonnegative submitted time.
        value['expires']=context['time']+VALIDITY_SECONDS[label]
        result=compile_private_plan(value)
        for step in result['steps']:
            if step['op']=='move' and any(re.fullmatch(COORDINATE_V4_PATTERN,x) is None for x in step['args']):
                raise InvalidPlan('v4 coordinates require 0..40 and at most two fractional digits')
        return result
    except (ValueError,TypeError,KeyError) as error:
        if isinstance(error,InvalidPlan):raise
        raise InvalidPlan(str(error)) from error


def compile_plan_v4_for_context(raw,context,genome):
    value=compile_private_plan_v4(raw,context)
    if 'reflection' in value:
        from .reflection import compile_reflection
        try:compile_reflection(value['reflection'],context)
        except ValueError as error:raise InvalidPlan(str(error)) from error
    return _validate_private_references(value,context,genome)


def private_plan_v4_schema(context,genome):
    """Same causal action language with three labels and bounded coordinates."""
    result=private_plan_schema(context,genome)
    result['required']=['validity' if name=='expires' else name for name in result['required']]
    result['properties']={('validity' if name=='expires' else name):
        ({'type':'string','enum':list(VALIDITY_SECONDS)} if name=='expires' else value)
        for name,value in result['properties'].items()}
    def coordinate_bounds(node):
        if isinstance(node,dict):
            properties=node.get('properties',{})
            if properties.get('op',{}).get('enum')==['move']:
                properties['args']['items']['pattern']=COORDINATE_V4_PATTERN
            for value in node.values():coordinate_bounds(value)
        elif isinstance(node,list):
            for value in node:coordinate_bounds(value)
    coordinate_bounds(result)
    return result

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


def compile_runtime_genome(value, token_count=None):
    """Prospective serving compatibility atop historical genome-v2 structure.

    A role must fit the existing128-character primitive argument envelope.
    This is a pre-evaluation feasibility rejection, not a silent genome edit.
    """
    genome=compile_genome(value,token_count)
    if any(len(role)>128 for role in genome['roles']):
        raise ValueError('runtime role exceeds128-character primitive argument limit')
    return genome
