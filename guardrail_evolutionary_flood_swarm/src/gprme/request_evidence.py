"""Shared conservative request-WAL settlement; never hide unknown work."""

def reconcile_request_evidence(raw,lifecycle):
    """Never infer zero actual work from a missing durable completion record.

    For unresolved failures, charged requests conservatively include dispatch
    intents and unaccounted submissions; these are not claimed as known HTTP
    completions. Such an attempt cannot receive a successful result seal.
    """
    records={};submitted=set();dispatched=set();anomalies=[]
    for row in lifecycle:
        rid=row.get('request_id');event=row.get('event')
        if not isinstance(rid,str) or event not in ('submitted','dispatch_intent'):
            anomalies.append('invalid lifecycle row');continue
        target=submitted if event=='submitted' else dispatched
        if rid in target:anomalies.append('duplicate '+event+': '+rid)
        target.add(rid)
    for row in raw:
        rid=row.get('request_id')
        if not isinstance(rid,str):anomalies.append('raw response lacks request identity');continue
        if rid in records:anomalies.append('duplicate raw request: '+rid)
        else:records[rid]=row
    server={rid for rid,row in records.items() if row.get('server_request')}
    unresolved=(submitted-set(records)) | (dispatched-server) | (server-dispatched) | (set(records)-submitted)
    input_tokens=output_tokens=0
    for rid in server:
        row=records[rid]
        for key in ('prompt_tokens','completion_tokens'):
            if type(row.get(key)) is not int or row[key]<0:unresolved.add(rid)
        if type(row.get('prompt_tokens')) is int and row['prompt_tokens']>=0:input_tokens+=row['prompt_tokens']
        if type(row.get('completion_tokens')) is int and row['completion_tokens']>=0:output_tokens+=row['completion_tokens']
    charged=server|dispatched|(submitted-set(records))
    return {'requests':len(charged),'input_tokens':input_tokens,'output_tokens':output_tokens,
        'raw_server_attempt_ids':sorted(server),'dispatch_intent_ids':sorted(dispatched),
        'unresolved_request_ids':sorted(unresolved),'anomalies':anomalies,
        'complete':not unresolved and not anomalies,
        'count_basis':'Known raw server-attempt flags; unresolved failures additionally charge durable intents/unaccounted submissions conservatively. Unknown token totals are partial, never successful settlement.'}


