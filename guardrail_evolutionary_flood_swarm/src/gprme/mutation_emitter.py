"""Disclosed balanced target emitter; the model selects every replacement value."""
import json
import random
from .mutation_delta import apply_delta, delta_messages, delta_schema, _unique_object
from .mutation_policy import family_for,digest
from .schema import canonical
REVISION='training_feedback_target_v5'
TARGETS=('memory:observations','memory:tasks','memory:assertions','triggers','message_priorities')

def emitter_contract(seed):
    if type(seed) is not int or not 0<=seed<2**32:raise ValueError('explicit uint32 emitter seed required')
    return {'revision':'balanced_target_cycles_v1','seed':seed,'targets':list(TARGETS),
            'rule':'typed indices only; independent seeded shuffle of each complete five-target cycle; parent values remain admissible'}

def target_for(index,seed):
    emitter_contract(seed)
    if type(index) is not int or index<0:raise ValueError('nonnegative proposal index required')
    if family_for(index)=='text':return None
    position=index//2;rng=random.Random(seed)
    for _ in range(position//len(TARGETS)+1):
        cycle=list(TARGETS);rng.shuffle(cycle)
    return cycle[position%len(TARGETS)]

def target_schema(index,seed):
    target=target_for(index,seed)
    if target is None:return delta_schema('text')
    field,_,store=target.partition(':')
    for branch in delta_schema('typed')['anyOf']:
        properties=branch['properties']
        if properties['field']['enum']==[field] and (not store or properties['store']['enum']==[store]):return branch
    raise AssertionError('declared emitter target lacks delta grammar')

def apply_target_delta(raw,parent,index,seed,token_count=None):
    target=target_for(index,seed)
    delta=json.loads(raw,object_pairs_hook=_unique_object) if isinstance(raw,str) else json.loads(canonical(raw))
    if target is not None:
        field,_,store=target.partition(':')
        if not isinstance(delta,dict) or delta.get('field')!=field or (store and delta.get('store')!=store):
            raise ValueError('model edit differs from declared emitter target')
    return apply_delta(delta,parent,family_for(index),token_count)

def public_feedback_digest(feedback):
    return digest({key:feedback[key] for key in ('schema','suite','parent_sha256','target_contract_revision','status','records')})

def target_messages(parent,index,feedback,contract_revision,seed):
    messages=delta_messages(parent,index,feedback,contract_revision);target=target_for(index,seed)
    if target is not None:
        messages[0]['content']=messages[0]['content'].replace('You choose the target and its new value.',
            'A disclosed seeded emitter assigns the target '+target+'. You choose its complete replacement value; the parent value is legal and an unchanged output is a charged identity rejection.')
        messages[0]['content']=messages[0]['content'].replace('The schema lists legal forms; it does not choose the target or value for you.',
            'The schema restricts this request to the assigned target; it never selects the replacement value.')
        payload=json.loads(messages[1]['content']);payload['emitter_target']=target;messages[1]['content']=canonical(payload)
    payload=json.loads(messages[1]['content']);payload.pop('feedback_sha256')
    payload['ordinary_feedback_sha256']=public_feedback_digest(feedback)
    messages[1]['content']=canonical(payload)
    return messages
