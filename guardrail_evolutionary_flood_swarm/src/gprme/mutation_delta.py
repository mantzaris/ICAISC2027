"""One declared, model-selected genome replacement; no repair or action policy."""
import json
from .schema import (canonical,compile_runtime_genome,generation_schema,TRIGGERS,
                     MEMORY_ORDERS,MESSAGE_PRIORITIES)
from .mutation_policy import validate_feedback,digest,family_for
REVISION='training_feedback_delta_v3'
TEXT_FIELDS=('delegation','replication','plan')
def _unique_object(items):
    result={}
    for key,value in items:
        if key in result:raise ValueError('duplicate delta key')
        result[key]=value
    return result

def apply_delta(raw,parent,family,token_count=None):
    """Decode exactly one edit against the selected immutable parent.

    A memory edit replaces one complete named retrieval clause. Other edits
    replace one complete list or instruction. Values are never clamped,
    normalized, complemented or substituted; identity is classified separately.
    """
    child=compile_runtime_genome(parent,token_count)
    delta=json.loads(raw,object_pairs_hook=_unique_object) if isinstance(raw,str) else json.loads(canonical(raw))
    if not isinstance(delta,dict):raise ValueError('delta must be an object')
    field=delta.get('field')
    if family=='text':
        if set(delta)!={'field','value'} or field not in TEXT_FIELDS:raise ValueError('text delta field')
        if not isinstance(delta['value'],str) or len(delta['value'])>512:raise ValueError('delta instruction exceeds512 characters')
        child[field]=delta['value']
    elif family=='typed':
        if field=='memory':
            if set(delta)!={'field','store','order','limit'}:raise ValueError('memory delta fields')
            if delta['store'] not in MEMORY_ORDERS:raise ValueError('unknown private memory store')
            for index,clause in enumerate(child['memory']):
                if clause['store']==delta['store']:
                    child['memory'][index]={key:delta[key] for key in ('store','order','limit')};break
        elif field in ('triggers','message_priorities'):
            if set(delta)!={'field','value'}:raise ValueError('list delta fields')
            child[field]=delta['value']
        else:raise ValueError('typed delta field')
    else:raise ValueError('unknown delta family')
    return compile_runtime_genome(child,token_count)

def delta_schema(family):
    def obj(properties):return {'type':'object','additionalProperties':False,'required':list(properties),'properties':properties}
    def enum(values):return {'type':'string','enum':list(values)}
    if family=='text':schema=obj({'field':enum(TEXT_FIELDS),'value':{'type':'string','maxLength':512}})
    elif family=='typed':
        choices=[obj({'field':enum(['triggers']),'value':{'type':'array','minItems':1,'maxItems':8,'items':enum(TRIGGERS),'uniqueItems':True}}),
                 obj({'field':enum(['message_priorities']),'value':{'type':'array','minItems':3,'maxItems':3,'items':enum(MESSAGE_PRIORITIES),'uniqueItems':True}})]
        for store,orders in MEMORY_ORDERS.items():
            choices.append(obj({'field':enum(['memory']),'store':enum([store]),'order':enum(orders),'limit':{'type':'integer','minimum':0,'maximum':8 if store=='assertions' else 24}}))
        schema={'anyOf':choices}
    else:raise ValueError('unknown delta family')
    return generation_schema(schema)

def delta_messages(parent,index,feedback,contract_revision):
    validate_feedback(feedback,digest(parent),contract_revision);family=family_for(index)
    system=('Propose one bounded edit to this civilian sensing coordination genome. Return only the JSON edit, not the whole genome or runtime actions. '
        'The proposal family is '+family+'. You choose the target and its new value. Identical, cosmetic or invalid edits are charged and rejected. '
        'For typed edits choose one form: field=triggers with value as the complete new trigger list; field=message_priorities with value as its complete new permutation; '
        'or field=memory with store, order and limit replacing exactly one named retrieval clause. Observation/task limits0..24; assertion limit0..8. '
        'For text edits choose field=delegation, replication or plan and value as the complete replacement instruction, at most512 characters. '
        'Only the assigned family is allowed. All other genome fields, role vocabulary, version, tools, permissions and physical sensors stay fixed. '
        'Do not add code, arbitrary paths or fabricated measurements. Merely reordering triggers or memory clauses changes no executable setting. '
        'Use the ordinary TRAIN feedback; explicitly historical outcomes are not current-policy measurements. The applied complete genome must fit1024 tokenizer tokens. '
        'The schema lists legal forms; it does not choose the target or value for you.')
    compact={'status':feedback['status'],'target_contract_revision':feedback['target_contract_revision'],'records':feedback['records']}
    return [{'role':'system','content':system},{'role':'user','content':canonical({'parent':parent,'proposal_index':index,'family':family,'training_feedback':compact,'feedback_sha256':digest(feedback)})}]
