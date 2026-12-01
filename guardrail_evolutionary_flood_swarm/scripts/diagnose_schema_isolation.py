#!/usr/bin/env python3
"""Predeclared ten-request serving diagnostic; never executes generated actions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import gzip,hashlib,json,os,shutil,subprocess,time
from pathlib import Path
from urllib.request import Request,urlopen
from gprme.evidence import DurableRecords
from gprme.installation import verify_installation
from gprme.schema import compile_plan_for_context,InvalidPlan
from gprme.telemetry import GPUTelemetry

ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def write(path,value):
    with path.open('x') as stream:
        json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--execute',action='store_true');p.add_argument('--out',type=Path,required=True);args=p.parse_args()
    if not args.execute:raise SystemExit('Explicit --execute required; no requests made')
    config_path=ROOT/'configs/schema_isolation_development.json';config=json.loads(config_path.read_text())
    if config['maximum_model_requests']!=10 or len(config['groups'])!=5:raise ValueError('unexpected diagnostic contract')
    out=args.out;out.mkdir(parents=True,exist_ok=False)
    sources=[]
    for source in config['source_requests']:
        directory=ROOT/source['episode'];raw=directory/'model_raw.jsonl.gz'
        if sha(raw)!=source['raw_records_sha256']:raise ValueError('source raw record checksum differs')
        row=next(json.loads(line) for line in gzip.open(raw,'rt') if json.loads(line)['request_id']==source['request_id'])
        if hashlib.sha256(row['request_body'].encode()).hexdigest()!=source['request_body_sha256']:raise ValueError('source body checksum differs')
        row['genome']=json.loads((directory/'genome.json').read_text());sources.append(row)
    model=json.loads((ROOT/'data/manifests/local_model.json').read_text())
    installation=ROOT/'data/manifests/local_installation.json';endpoint=config['fixed']['endpoint']
    verification=verify_installation(installation,endpoint,model['model'],model['model_revision'],model['tokenizer_revision'],model['local_path'])
    shutil.copyfile(installation,out/'installation.json');shutil.copyfile(config_path,out/'predeclaration.json');shutil.copyfile(__file__,out/'diagnostic_source.py')
    write(out/'manifest.json',{'status':'started','configuration_sha256':sha(config_path),'source_sha256':sha(__file__),
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
        'verification':verification,'maximum_model_requests':10,'no_engine_execution':True})
    records=DurableRecords(out/'requests.jsonl');lifecycle=DurableRecords(out/'lifecycle.jsonl')
    telemetry=GPUTelemetry(verification['installation']['gpu_uuid'],out/'telemetry.jsonl')
    failure=None;started=False
    def call(index,group,source):
        payload=json.loads(source['request_body']);schema=deepcopy(payload['response_format']['json_schema']['schema'])
        if 'unique_schema_name' in group['name']:payload['response_format']['json_schema']['name']='schema_isolation_'+str(index)
        if group['name']=='structured_outputs_json_sequential':
            payload.pop('response_format');payload['structured_outputs']={'json':schema}
        body=source['request_body'].encode() if group['change']=='none' else json.dumps(payload,separators=(',',':'),ensure_ascii=False).encode()
        record={'index':index,'group':group['name'],'source_request':source['request_id'],
            'source_context_sha256':source['request_contract']['context_sha256'],
            'request_body':body.decode(),'request_body_sha256':hashlib.sha256(body).hexdigest(),
            'schema':schema,'server_request':True,'start_monotonic':time.monotonic()}
        lifecycle.append({'event':'dispatch_intent',**record})
        try:
            with urlopen(Request(endpoint+'/v1/chat/completions',data=body,headers={'Content-Type':'application/json'}),timeout=180) as response:
                raw=response.read();record['http_status']=response.status
            record['response_bytes_utf8']=raw.decode();envelope=json.loads(raw);record['response']=envelope
            record['prompt_tokens']=envelope['usage']['prompt_tokens'];record['completion_tokens']=envelope['usage']['completion_tokens']
            text=envelope['choices'][0]['message']['content'];record['finish_reason']=envelope['choices'][0]['finish_reason']
            try:compile_plan_for_context(text,source['context'],source['genome']);record['independent_contract_valid']=True
            except InvalidPlan as error:record.update(independent_contract_valid=False,contract_error=str(error))
            from jsonschema import Draft202012Validator
            try:
                value=json.loads(text);errors=list(Draft202012Validator(schema).iter_errors(value))
                record.update(jsonschema_valid=not errors,jsonschema_errors=[{'path':list(e.absolute_path),'message':e.message} for e in errors],expires=value.get('expires'))
            except ValueError as error:record.update(jsonschema_valid=False,jsonschema_errors=[{'message':str(error)}])
            return record
        except BaseException as error:
            record.update(failure={'type':type(error).__name__,'message':str(error)},usage_unknown='response' not in record)
            raise
        finally:
            record['end_monotonic']=time.monotonic();record['wall_seconds']=record['end_monotonic']-record['start_monotonic']
            records.append(record);lifecycle.append({'event':'terminal','index':index,'record_sha256':hashlib.sha256(json.dumps(record,sort_keys=True,separators=(',',':')).encode()).hexdigest()})
            print(json.dumps({k:record.get(k) for k in ('index','group','expires','independent_contract_valid','jsonschema_valid','failure','wall_seconds')}),flush=True)
    try:
        telemetry.start();started=True
        index=0
        for group in config['groups']:
            if group['parallel']:
                with ThreadPoolExecutor(max_workers=2) as pool:
                    futures=[pool.submit(call,index+j,group,source) for j,source in enumerate(sources)]
                    errors=[]
                    for future in futures:
                        try:future.result()
                        except BaseException as error:errors.append(error)
                    if errors:raise errors[0]
            else:
                for j,source in enumerate(sources):call(index+j,group,source)
            index+=2
    except BaseException as error:
        failure=error
    finally:
        if started:telemetry.stop()
        summary={'status':'failed_requires_inspection' if failure else 'completed_schema_isolation',
            'error':None if failure is None else {'type':type(failure).__name__,'message':str(failure)},
            'model_http_attempts':len(records),'model_responses':sum('response' in r for r in records),
            'input_tokens':sum(r.get('prompt_tokens',0) for r in records),'output_tokens':sum(r.get('completion_tokens',0) for r in records),
            'independent_contract_rejections':sum(r.get('independent_contract_valid') is False for r in records),
            'schema_rejections':sum(r.get('jsonschema_valid') is False for r in records),
            'telemetry':telemetry.summary() if started else None,'automatic_retry_allowed':False}
        records.close();lifecycle.close();summary['artifact_sha256']={p.name:sha(p) for p in sorted(out.iterdir()) if p.is_file()}
        write(out/'result.json',summary);print(json.dumps(summary),flush=True)
    if failure:raise failure
if __name__=='__main__':main()
