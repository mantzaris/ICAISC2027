#!/usr/bin/env python3
"""Recorded same-input process replay or one explicitly scheduled live gate run."""
import argparse
from datetime import datetime,timezone
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import time

PROJECT=Path(__file__).resolve().parents[1]
SOURCE_ROOT=Path(os.environ.get('GPRME_FROZEN_SOURCE',str(PROJECT/'src'))).resolve()
if 'GPRME_FROZEN_SOURCE' in os.environ:
    capture=json.loads((SOURCE_ROOT/'capture.json').read_text())
    actual={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted((SOURCE_ROOT/'gprme').glob('*.py'))}
    if capture['status']!='verified_immutable_source' or actual!=capture['sha256']:
        raise RuntimeError('process gate requires an intact verified immutable source bundle')
sys.path.insert(0,str(SOURCE_ROOT))
from gprme.engine import Engine
from gprme.evidence import DurableRecords
from gprme.inference_journal import CompletionJournal,JournaledBackend
from gprme.installation import verify_installation
from gprme.process_backend import ProcessBackend,RecordedBackend,execution_fingerprint
from gprme.prompting import RuntimePromptCounter
from gprme.schema import canonical,digest,compile_genome
from gprme.serving import VLLMBackend
from gprme.snapshot import source_hashes
from gprme.telemetry import GPUTelemetry
from gprme.world import development_world


def write(path,value):
    temp=path.with_suffix(path.suffix+'.tmp');temp.write_text(json.dumps(value,indent=2,sort_keys=True,allow_nan=False)+'\n');temp.replace(path)


def counter_for(configuration,genome):
    from transformers import AutoTokenizer
    tokenizer=AutoTokenizer.from_pretrained(configuration['tokenizer_path'],revision=configuration['tokenizer_revision'],local_files_only=True)
    return RuntimePromptCounter(tokenizer,genome,configuration['tokenizer_revision'])


def run_one(output,base,genome,world_spec,counter,gpu_uuid=None):
    output.mkdir(parents=True,exist_ok=False);sinks=[];telemetry=None;measured=None;engine=None;failure=None;metrics=None
    journal=CompletionJournal(output/'inference.jsonl')
    owned=JournaledBackend(base,journal,output.name)
    started=time.monotonic()
    try:
        for attr in ('raw_records','lifecycle_records'):
            sink=DurableRecords(output/(attr+'.jsonl'));setattr(base,attr,sink);sinks.append(sink)
        engine=Engine(development_world(**world_spec),owned,wall_clock=base.generative,
                      genome=genome,journal=output/'ledger.jsonl',context_token_counter=counter)
        for owner,attr,name in ((engine,'events','events'),(engine,'requests_log','completions'),
                (engine,'trajectory','trajectories'),(engine.network,'events','network')):
            sink=DurableRecords(output/(name+'.jsonl'),getattr(owner,attr));setattr(owner,attr,sink);sinks.append(sink)
        if gpu_uuid:telemetry=GPUTelemetry(gpu_uuid,raw_path=output/'telemetry.jsonl',extra_sample=lambda:{'sim_steps':engine.tick_index}).start()
        metrics=engine.run()
    except Exception as error:
        failure={'type':type(error).__name__,'message':str(error)}
    finally:
        try:
            if engine:engine.close()
            else:owned.close()
        except Exception as error:
            failure=failure or {'type':type(error).__name__,'message':str(error),'phase':'cleanup'}
        if telemetry:
            telemetry.stop();measured=telemetry.summary();write(output/'telemetry_summary.json',measured)
        if engine and metrics is None:metrics=engine.metrics()
        if metrics:
            if failure:metrics['status']='failed'
            write(output/'metrics.json',metrics)
        bank={}
        for ticket in journal.evidence():
            dispatch=journal.dispatch_record(ticket);seal=journal.completion_record(ticket)
            if seal is not None:
                bank[dispatch['request_id']]={'context_sha256':dispatch['context_sha256'],
                    'available_sim_time':seal['available_sim_time'],'completion':seal['response'],'error':seal['error']}
        for sink in sinks:sink.close()
        journal.close()
    result={'status':'failed' if failure else metrics['status'],'failure':failure,'metrics':metrics,'telemetry':measured,
            'wall_seconds_including_adapter_setup':time.monotonic()-started,
            'state_sha256':execution_fingerprint(engine) if engine and not failure else None,
            'model_calls':sum(bool(r.get('server_request')) for r in base.raw_records),
            'peak_dispatch_active':getattr(base,'peak_active',None),
            'unknown_server_work':getattr(base,'unknown_work',{}),
            'cost_completeness':'unknown remaining server work' if getattr(base,'unknown_work',{}) else 'measured allocation interval only',
            'journal_sha256':hashlib.sha256((output/'inference.jsonl').read_bytes()).hexdigest()}
    write(output/'result.json',result)
    return result,bank


def main(argv=None):
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--mode',choices=['replay','live-direct','live-process'],required=True)
    parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--genome',type=Path,required=True)
    parser.add_argument('--bank',type=Path)
    parser.add_argument('--serving-config',type=Path)
    parser.add_argument('--installation-manifest',type=Path)
    parser.add_argument('--paired-direct',type=Path)
    parser.add_argument('--replay-audit',type=Path)
    parser.add_argument('--derived-bank',type=Path)
    parser.add_argument('--replay-repair-declaration',type=Path)
    parser.add_argument('--bodies',type=int,choices=[4,8],required=True)
    parser.add_argument('--seed',type=int,required=True)
    args=parser.parse_args(argv)
    genome=compile_genome(json.loads(args.genome.read_text()))
    world={'seed':args.seed,'bodies':args.bodies,'regime':'healthy','horizon':180.}
    args.output.mkdir(parents=True,exist_ok=False)
    snapshot=args.output/'source_snapshot';snapshot.mkdir()
    for source in source_hashes():shutil.copy2(source,snapshot/Path(source).name)
    shutil.copy2(__file__,args.output/'runner.py')
    declaration=PROJECT/'configs/process_fidelity_gate.json'
    shutil.copy2(declaration,args.output/'gate.json')
    manifest={'schema':1,'status':'running','mode':args.mode,'confirmatory':False,
        'started_utc':datetime.now(timezone.utc).isoformat(),'world':world,'genome_sha256':digest(genome),
        'source_sha256':source_hashes(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'immutable_source_bundle':str(SOURCE_ROOT) if 'GPRME_FROZEN_SOURCE' in os.environ else None,'gate_sha256':hashlib.sha256(declaration.read_bytes()).hexdigest(),
        'cost_scope':'measured run windows include worker startup/IPC/drain; exclude prior environment and parent tokenizer setup'}
    write(args.output/'manifest.json',manifest)
    write(args.output/'genome.json',genome)
    try:
        repair=None;deriver=None
        if args.replay_repair_declaration is not None:
            import importlib.util
            repair=json.loads(args.replay_repair_declaration.read_text())
            if (repair['schema']!='observational_replay_repair_v1' or repair['world']!=world or
                    repair['repaired_runner_sha256']!=manifest['runner_sha256'] or
                    repair['frozen_source_sha256']!={Path(k).name:v for k,v in manifest['source_sha256'].items()}):
                raise ValueError('declared replay repair differs from unchanged frozen runtime')
            helper=PROJECT/'scripts/derive_observational_bank.py'
            if hashlib.sha256(helper.read_bytes()).hexdigest()!=repair['deriver_sha256']:
                raise ValueError('replay derivation source differs from declaration')
            module_spec=importlib.util.spec_from_file_location('observational_bank_deriver',helper)
            deriver=importlib.util.module_from_spec(module_spec);module_spec.loader.exec_module(deriver)
            shutil.copy2(args.replay_repair_declaration,args.output/'replay_repair_declaration.json')
            shutil.copy2(helper,args.output/'derive_observational_bank.py')
            manifest['replay_repair_declaration_sha256']=hashlib.sha256(args.replay_repair_declaration.read_bytes()).hexdigest()
        if args.mode=='replay':
            if args.bank is None:raise ValueError('immutable completion bank required')
            document=json.loads(args.bank.read_text())
            if document.get('schema')=='recorded_process_bank_v2_observed':
                if repair is None or document!=deriver.derive(repair['original_direct_directory'],repair):
                    raise ValueError('derived replay bank does not recompute from original physical/collection evidence')
                manifest['source_bank_lineage']=document['derivation']
                shutil.copy2(args.bank,args.output/'validated_completion_bank.json')
            elif repair is not None:raise ValueError('repair declaration requires explicitly derived observed bank')
            if document['world']!=world or document['genome_sha256']!=digest(genome):
                raise ValueError('replay bank world/genome mismatch')
            configuration=document.get('serving_configuration')
            counter=counter_for(configuration,genome) if configuration else None
            direct,_=run_one(args.output/'direct',RecordedBackend(document['requests']),genome,world,counter)
            separate,_=run_one(args.output/'process',ProcessBackend(mode='recorded',bank=document['requests'],
                              configuration={'genome':genome}),genome,world,counter)
            equal=direct['state_sha256'] is not None and direct['state_sha256']==separate['state_sha256']
            manifest.update(status='passed' if equal else 'failed',terminal_state_equal=equal,
                source_bank_sha256=hashlib.sha256(args.bank.read_bytes()).hexdigest(),
                model_calls=direct['model_calls']+separate['model_calls'],results={'direct':direct,'process':separate})
        else:
            gate=json.loads(declaration.read_text())
            if args.seed!=gate['world_seed_by_bodies'][str(args.bodies)]:
                raise ValueError('live gate requires its prospectively declared world seed')
            if args.serving_config is None or args.installation_manifest is None:
                raise ValueError('live gate requires pinned serving config and installation verification')
            configuration=json.loads(args.serving_config.read_text());configuration.update(genome=genome,seed=args.seed)
            configuration.pop('concurrency',None)
            if args.mode=='live-process':
                if args.paired_direct is None or args.replay_audit is None:
                    raise ValueError('fresh process gate requires completed paired direct run and passed recorded replay')
                paired=json.loads((args.paired_direct/'manifest.json').read_text())
                replay=json.loads((args.replay_audit/'manifest.json').read_text())
                bank_path=args.paired_direct/'completion_bank.json'
                bank_sha=hashlib.sha256(bank_path.read_bytes()).hexdigest()
                bank_doc=json.loads(bank_path.read_text())
                replay_bank_sha=bank_sha
                runner_match=(paired.get('runner_sha256')==manifest['runner_sha256'] and replay.get('runner_sha256')==manifest['runner_sha256'])
                if args.derived_bank is not None:
                    if repair is None:raise ValueError('derived bank requires explicit repair declaration')
                    derived=json.loads(args.derived_bank.read_text())
                    if (derived!=deriver.derive(args.paired_direct,repair) or
                            repair['original_direct_manifest_sha256']!=hashlib.sha256((args.paired_direct/'manifest.json').read_bytes()).hexdigest() or
                            derived['derivation']['original_bank_sha256']!=bank_sha or
                            replay.get('replay_repair_declaration_sha256')!=manifest.get('replay_repair_declaration_sha256')):
                        raise ValueError('derived bank/original paired run/repair receipt mismatch')
                    replay_bank_sha=hashlib.sha256(args.derived_bank.read_bytes()).hexdigest()
                    runner_match=(paired.get('runner_sha256')==repair['original_runner_sha256'] and
                                  replay.get('runner_sha256')==manifest['runner_sha256'])
                    manifest['source_bank_lineage']=derived['derivation']
                    manifest['validated_derived_bank_sha256']=replay_bank_sha
                    shutil.copy2(args.derived_bank,args.output/'validated_completion_bank.json')
                elif repair is not None:raise ValueError('live repaired gate requires explicit derived bank')
                sources=lambda value:{Path(k).name:v for k,v in value.items()}
                if (paired['mode']!='live-direct' or paired['status']!='completed' or paired['world']!=world or
                    paired['genome_sha256']!=digest(genome) or paired['artifact_sha256']['completion_bank.json']!=bank_sha or
                    bank_doc['serving_configuration']!=configuration or
                    sources(paired['source_sha256'])!=sources(manifest['source_sha256']) or
                    sources(replay['source_sha256'])!=sources(manifest['source_sha256']) or
                    not runner_match or
                    replay['mode']!='replay' or replay['status']!='passed' or replay.get('model_calls')!=0 or
                    not replay.get('terminal_state_equal') or replay['source_bank_sha256']!=replay_bank_sha):
                    raise ValueError('paired direct/replay evidence or frozen-source configuration mismatch')
                manifest['paired_direct_manifest_sha256']=hashlib.sha256((args.paired_direct/'manifest.json').read_bytes()).hexdigest()
                manifest['replay_manifest_sha256']=hashlib.sha256((args.replay_audit/'manifest.json').read_bytes()).hexdigest()
            verification=verify_installation(args.installation_manifest,configuration['endpoint'],configuration['model'],
                configuration['model_revision'],configuration['tokenizer_revision'],configuration['tokenizer_path'])
            write(args.output/'installation_verification.json',verification)
            shutil.copy2(args.installation_manifest,args.output/'installation.json')
            counter=counter_for(configuration,genome)
            base=(VLLMBackend(**configuration,concurrency=2) if args.mode=='live-direct' else
                  ProcessBackend(mode='live',configuration=configuration))
            result,requests=run_one(args.output/'episode',base,genome,world,counter,
                                   verification['installation']['gpu_uuid'])
            write(args.output/'completion_bank.json',{'schema':'recorded_process_bank_v1',
                'source_mode':args.mode,'world':world,'genome_sha256':digest(genome),
                'serving_configuration':configuration,'source_journal_sha256':result['journal_sha256'],
                'requests':requests})
            manifest.update(status=result['status'],results=result,model_calls=result['model_calls'])
    except Exception as error:
        manifest.update(status='failed',failure={'type':type(error).__name__,'message':str(error)},retry_eligible=False)
        raise
    finally:
        current=source_hashes()
        if current!=manifest['source_sha256']:
            manifest.update(status='failed',source_drift_detected=True)
        manifest['finished_utc']=datetime.now(timezone.utc).isoformat()
        manifest['artifact_sha256']={str(path.relative_to(args.output)):hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(args.output.rglob('*')) if path.is_file() and path!=args.output/'manifest.json'}
        write(args.output/'manifest.json',manifest)
    print(json.dumps({'status':manifest['status'],'model_calls':manifest.get('model_calls'),
                      'terminal_state_equal':manifest.get('terminal_state_equal')}))
    return 0 if manifest['status'] in ('completed','passed') else 2


if __name__=='__main__':raise SystemExit(main())
