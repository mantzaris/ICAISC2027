#!/usr/bin/env python3
"""Prepare or execute the fixed160-request development service saturation pilot.

Preparation is CPU/read-only with respect to the model service. Generation occurs
only with --execute; every output is actual VLLM, and no Engine is instantiated.
"""
import argparse
from concurrent.futures import wait,FIRST_COMPLETED
from datetime import datetime,timezone
import hashlib,json,os,time
from pathlib import Path
from gprme.calibration import load_context_sources,build_workload
from gprme.evidence import DurableRecords
from gprme.installation import verify_installation
from gprme.schema import canonical,digest
from gprme.serving import VLLMBackend
from gprme.snapshot import source_hashes
from gprme.telemetry import GPUTelemetry
from gprme.timing import service_contract


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def atomic(path,value):
    temp=path.with_suffix('.tmp');temp.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n');os.replace(temp,path)


class TaggedRecords:
    def __init__(self,sink,entries):self.sink=sink;self.entries=entries
    def append(self,record):
        entry=self.entries[record['request_id']]
        self.sink.append({**record,'calibration_context_class':entry['context_class'],
            'calibration_bucket':entry['bucket'],'workload_entry_sha256':digest(entry)})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',action='append',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    parser.add_argument('--spec',type=Path,default=Path('configs/calibrated_inference_supplement_v1.json'))
    parser.add_argument('--installation',type=Path,default=Path('data/manifests/local_installation.json'))
    parser.add_argument('--endpoint',default='http://127.0.0.1:8000')
    parser.add_argument('--execute',action='store_true')
    parser.add_argument('--expected-workload-sha256')
    parser.add_argument('--concurrent-workloads',required=True,help='Record actual concurrent host work or explicit none; not an attestation')
    args=parser.parse_args();args.out.mkdir(parents=True,exist_ok=False)
    before=source_hashes()
    manifest={'schema':'service_latency_supplement_manifest_v1','status':'setup','confirmatory':False,
        'model_revision_verified':False,'started_utc':datetime.now(timezone.utc).isoformat(),
        'source_file_sha256':{Path(p).name:h for p,h in before.items()},'runner_sha256':sha(__file__),
        'arguments':{'execute':args.execute,'endpoint':args.endpoint,'out':str(args.out)},
        'concurrent_host_workloads_operator_report':args.concurrent_workloads,
        'allocation_scope':'telemetry startup, requests and terminal drain; tokenizer/setup/preparation outside sampled allocation',
        'artifact_sha256':{}}
    atomic(args.out/'manifest.json',manifest)
    backend=telemetry=None;sinks=[];failure=None;results=[];issued=0
    allocation_start=allocation_end=None;cleanup_errors=[];telemetry_summary=None
    def cleanup_error(phase,error):
        cleanup_errors.append({'phase':phase,'type':type(error).__name__,'message':str(error)})
    try:
        spec=json.loads(args.spec.read_text());contract_path=Path(spec['runtime']['model_contract_spec'])
        contract_spec=json.loads(contract_path.read_text());contract=contract_spec['serving_contract']
        if sha(contract_path)!=spec['runtime']['model_contract_sha256']:raise ValueError('prospective base fit spec changed')
        if sha(spec['runtime']['genome'])!=spec['runtime']['genome_sha256']:raise ValueError('prospective genome file changed')
        if sha(args.installation)!=contract_spec['installation_sha256']:raise ValueError('installation differs from fixed calibration')
        installation=json.loads(args.installation.read_text())
        manifest.update(namespace=spec['namespace'],installation_sha256=sha(args.installation),spec_sha256=sha(args.spec),
            calibration_workload={'kind':'latency_supplement_v1','spec_path':str(args.spec.resolve()),'spec_sha256':sha(args.spec)})
        manifest['arguments'].update({k:contract[k] for k in ('model','model_revision','tokenizer_revision')})
        # Retain exact runnable module/runner/spec bytes, including uncommitted
        # changes. Hashes alone would not permit later reproduction.
        bundle=args.out/'source_bundle';(bundle/'gprme').mkdir(parents=True)
        retained={}
        for original,expected in before.items():
            data=Path(original).read_bytes()
            if hashlib.sha256(data).hexdigest()!=expected:raise ValueError('source changed during capture')
            dest=bundle/'gprme'/Path(original).name;dest.write_bytes(data)
            retained[str(dest.relative_to(bundle))]=expected
        for path in (Path(__file__),args.spec,contract_path,Path(spec['runtime']['genome'])):
            dest=bundle/path.name;data=path.read_bytes();dest.write_bytes(data)
            retained[dest.name]=hashlib.sha256(data).hexdigest()
        atomic(bundle/'capture.json',{'schema':'retained_service_calibration_source_v1','files':retained})
        manifest['source_bundle_capture_sha256']=sha(bundle/'capture.json')
        atomic(args.out/'manifest.json',manifest)
        receipt=verify_installation(args.installation,args.endpoint,contract['model'],contract['model_revision'],
                                    contract['tokenizer_revision'],installation['model_path'])
        atomic(args.out/'installation_verification.json',receipt)
        manifest['model_revision_verified']=True
        genome=json.loads(Path(spec['runtime']['genome']).read_text())
        (args.out/'genome.json').write_text(json.dumps(genome,sort_keys=True,indent=2)+'\n')
        manifest['genome_sha256']=sha(args.out/'genome.json')
        backend=VLLMBackend(args.endpoint,contract['model'],contract['model_revision'],installation['model_path'],
            contract['tokenizer_revision'],genome=genome,concurrency=2,seed=spec['request_seed'])
        if service_contract(backend)!=contract:raise ValueError('actual backend differs from prospective serving contract')
        sources=load_context_sources(args.source,spec,contract_spec)
        workload=build_workload(sources,backend.context_token_counter,spec)
        workload_path=args.out/'workload.jsonl'
        with workload_path.open('x') as stream:
            for item in workload:stream.write(canonical(item)+'\n')
            stream.flush();os.fsync(stream.fileno())
        workload_hash=sha(workload_path);manifest['calibration_workload']['workload_sha256']=workload_hash
        manifest['calibration_workload']['counts']={kind:sum(e['context_class']==kind for e in workload) for kind in ('recorded_private','synthetic_saturation')}
        manifest['calibration_workload']['distinct_contexts']=len({e['context_sha256'] for e in workload})
        manifest['calibration_workload']['source_manifests']=sorted({e['source']['manifest_sha256'] for e in workload})
        if args.expected_workload_sha256 and args.expected_workload_sha256!=workload_hash:
            raise ValueError('reviewed prepared workload bytes changed')
        if args.execute:
            raw=DurableRecords(args.out/'model_raw.stream.jsonl');sinks.append(raw)
            lifecycle=DurableRecords(args.out/'model_lifecycle.stream.jsonl');sinks.append(lifecycle)
            backend.raw_records=TaggedRecords(raw,{e['request_id']:e for e in workload});backend.lifecycle_records=lifecycle
            telemetry=GPUTelemetry(installation['gpu_uuid'],raw_path=args.out/'telemetry.jsonl',interval=.25)
            allocation_start=time.monotonic();telemetry.start()
            manifest['status']='running';atomic(args.out/'manifest.json',manifest)
            active={};next_index=0
            while next_index<len(workload) or active:
                while failure is None and next_index<len(workload) and len(active)<2:
                    entry=workload[next_index];future=backend.submit(entry['context'],entry['request_id'])
                    active[future]=entry['request_id'];issued+=1;next_index+=1
                if not active:break
                completed,_=wait(active,return_when=FIRST_COMPLETED)
                for future in completed:
                    rid=active.pop(future)
                    try:response=future.result();results.append({'request_id':rid,'prompt_tokens':response.prompt_tokens,'completion_tokens':response.completion_tokens})
                    except Exception as error:
                        if failure is None:failure={'type':type(error).__name__,'message':str(error),'request_id':rid}
            manifest['status']='request_failed' if failure else 'completed'
        else:manifest['status']='prepared_not_executed'
    except BaseException as error:
        failure={'type':type(error).__name__,'message':str(error)};manifest['status']='setup_or_execution_failed'
    finally:
        if backend is not None:
            try:backend.close()
            except Exception as error:cleanup_error('backend_close',error)
        if allocation_start is not None:allocation_end=time.monotonic()
        if telemetry is not None:
            try:telemetry.stop()
            except Exception as error:cleanup_error('telemetry_stop',error)
            try:
                telemetry_summary=telemetry.summary()
                atomic(args.out/'telemetry_summary.json',telemetry_summary)
            except Exception as error:cleanup_error('telemetry_summary',error);telemetry_summary=None
        for index,sink in enumerate(sinks):
            try:sink.close()
            except Exception as error:cleanup_error('sink_close_'+str(index),error)
        try:
            if source_hashes()!=before:
                cleanup_error('source_integrity',RuntimeError('project source changed during workload'))
        except Exception as error:cleanup_error('source_integrity',error)
        if cleanup_errors:manifest['status']='cleanup_failed'
        summary={'actual_issued_requests':issued,'completed_responses':len(results),
            'known_prompt_tokens':sum(r['prompt_tokens'] for r in results),
            'known_completion_tokens':sum(r['completion_tokens'] for r in results),
            'actual_allocation_seconds':allocation_end-allocation_start if allocation_start is not None else None,
            'known_usage_scope':'completed responses only; failed/unknown work never invented as zero',
            'gpu_cost_status':'recorded_device_telemetry' if telemetry_summary is not None else 'unmeasured_or_unavailable',
            'gpu_energy_joules':None if telemetry_summary is None else telemetry_summary.get('gpu_energy_joules'),
            'gpu_energy_method':None if telemetry_summary is None else telemetry_summary.get('energy_method'),
            'engine_admission':None,'task_outcomes':None,'failure':failure,'cleanup_errors':cleanup_errors}
        atomic(args.out/'summary.json',summary)
        manifest.update(finished_utc=datetime.now(timezone.utc).isoformat(),failure=failure,cleanup_errors=cleanup_errors)
        manifest['artifact_sha256']={str(p.relative_to(args.out)):sha(p) for p in args.out.rglob('*') if p.is_file() and p!=args.out/'manifest.json'}
        atomic(args.out/'manifest.json',manifest)
    print(json.dumps({'directory':str(args.out.resolve()),'status':manifest['status'],**summary},indent=2))
    if failure or cleanup_errors:raise RuntimeError('supplement failed; preserved attempt requires inspection: '+str(failure or cleanup_errors))


if __name__=='__main__':main()
