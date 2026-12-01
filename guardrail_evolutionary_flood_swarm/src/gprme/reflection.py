"""Bounded untrusted local reflections; citations confer no sensing authority."""
import json
import re

# A small plain-text alphabet avoids JSON escaping expansion. Generation-time
# length bounds are omitted after measuring expensive decoder masks. A 64-byte summary cannot exceed64 Qwen byte-BPE
# tokens; citations and the plan still share the complete192-token output cap.
SUMMARY_PATTERN = r'^[A-Za-z0-9 ,.?!;:()/_=+%\-]{0,64}$'
# Length masks are deliberately generation-only omitted; compiler keeps64.
GENERATION_SUMMARY_PATTERN = r'^[A-Za-z0-9 ,.?!;:()/_=+%\-]*$'
MAX_CITATIONS = 2


def compile_reflection(raw, context=None):
    value=json.loads(raw) if isinstance(raw,str) else json.loads(json.dumps(raw,allow_nan=False))
    if not isinstance(value,dict) or set(value)!={'summary','evidence_ids','task_ids'}:
        raise ValueError('reflection fields')
    if not isinstance(value['summary'],str) or re.fullmatch(SUMMARY_PATTERN,value['summary']) is None:
        raise ValueError('reflection summary exceeds64 allowed ASCII characters')
    for key,store in [('evidence_ids','observations'),('task_ids','tasks')]:
        ids=value[key]
        if (not isinstance(ids,list) or len(ids)>MAX_CITATIONS or
                any(not isinstance(i,str) or not 1<=len(i)<=128 for i in ids) or len(set(ids))!=len(ids)):
            raise ValueError('reflection references must be unique bounded IDs')
        if context is not None:
            known={item['id'] for item in context.get(store,[])}
            if any(i not in known for i in ids):raise ValueError('reflection cites absent submitted-context record')
    return value


def reflection_schema(context):
    def references(store):
        known=sorted({item['id'] for item in context.get(store,[])})
        return {'type':'array','maxItems':min(MAX_CITATIONS,len(known)),
                'items':{'type':'string','enum':known} if known else {'type':'string'}}
    return {'type':'object','additionalProperties':False,
        'required':['summary','evidence_ids','task_ids'],
        'properties':{'summary':{'type':'string','pattern':GENERATION_SUMMARY_PATTERN},
                      'evidence_ids':references('observations'),'task_ids':references('tasks')}}
