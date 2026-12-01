#!/usr/bin/env python3
"""Explicitly launched, fixed24-call prospective mutation diversity pilot."""
import argparse,collections,hashlib,importlib.util,json,os,random,shutil,subprocess,sys,time
from datetime import datetime,timezone
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text())
def write(p,value):
    with p.open('x') as stream:json.dump(value,stream,indent=2,allow_nan=False);stream.write('\n');stream.flush();os.fsync(stream.fileno())
def main():
    parser=argparse.ArgumentParser();parser.add_argument('--execute',action='store_true');args=parser.parse_args()
    if not args.execute:raise SystemExit('This issues24 actual model calls. Root must explicitly launch --execute after committing the prospective config.')
    config_path=ROOT/'configs/mutation_target_v5_development.json';config=read(config_path)
    if config['proposal_count']!=24 or config['families']!=['typed','text'] or config['concurrency']!=1:raise ValueError('registered24-call serial schedule required')
    stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ');launch_root=ROOT/'work/mutation_target_v5';launch_root.mkdir(parents=True,exist_ok=True)
    claim=launch_root/(sha(config_path)+'.launch.json')
    # Exclusive file creation prevents restart from silently issuing a second24 calls.
    write(claim,{'configuration_sha256':sha(config_path),'attempt':stamp,'rule':'One launch per registered configuration. Inspect prior dispatch evidence; a repair/retry requires a new prospective declaration.'})
    out=launch_root/stamp;out.mkdir(exist_ok=False)
    helper_spec=importlib.util.spec_from_file_location('_capture',ROOT/'src/gprme/source_bundle.py');helper=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(helper)
    copied=helper.capture_source(ROOT,out/'source');sys.path.insert(0,str(out/'source'))
    from gprme.schema import compile_runtime_genome
    from gprme.mutation_policy import TrainingFeedbackStore,digest,assess_edit,family_for
    from gprme.mutation_emitter import apply_target_delta,target_for,emitter_contract
    from gprme.mutation_emitter import REVISION
    from gprme.mutation import ModelMutation,audit_mutation_journal
    from gprme.installation import verify_installation
    from gprme.evidence import DurableRecords
    from gprme.telemetry import GPUTelemetry
    if config['target_emitter']!=emitter_contract(config['target_emitter']['seed']) or config['emitter_targets']!=[target_for(i,config['target_emitter']['seed']) for i in range(24)]:raise ValueError('declared emitter differs')
    if config['operator_revision']!=REVISION:raise ValueError('operator revision differs from configuration')
    source={'src/gprme/'+name:value for name,value in copied.items()};source['scripts/run_mutation_target.py']=sha(Path(__file__));source[str(config_path.relative_to(ROOT))]=sha(config_path)
    shutil.copyfile(__file__,out/'run_mutation_target.py');shutil.copyfile(config_path,out/'configuration.json')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    manifest={'schema':1,'status':'started','confirmatory':False,'source_commit':commit,'source_sha256':source,'source_digest':digest(source),'configuration':config,'directory':str(out),'launch_claim_sha256':sha(claim)}
    mutation=None;meter=None;sink=None;error=None;cleanup=[];proposals=[];summary=None;verification=None
    try:
        preflight_path=ROOT/'data/manifests/mutation_target_v5_preflight.json';preflight=read(preflight_path)
        if preflight['status']!='mutation_target_v5_cpu_preflight_passed':raise ValueError('CPU preflight missing')
        for name,expected in preflight['source_sha256'].items():
            if sha(ROOT/name)!=expected:raise ValueError('source changed since mutation preflight: '+name)
            if name.startswith('src/gprme/') and source.get(name)!=expected:raise ValueError('captured source differs from preflight: '+name)
            if name in ('scripts/run_mutation_target.py',str(config_path.relative_to(ROOT))) and sha(out/('run_mutation_target.py' if name.startswith('scripts/') else 'configuration.json'))!=expected:raise ValueError('captured launch file differs from preflight: '+name)
        manifest['preflight_sha256']=sha(preflight_path)
        serving=read(ROOT/'configs/serving_local_development.json');model=read(ROOT/'data/manifests/local_model.json');installation=ROOT/'data/manifests/local_installation.json'
        verification=verify_installation(installation,serving['server_endpoint'],config['model'],config['model_revision'],config['tokenizer_revision'],model['local_path'])
        if serving['gpu_uuid']!=verification['installation']['gpu_uuid']:raise ValueError('telemetry GPU differs from verified model installation')
        manifest['installation_verification']=verification;shutil.copyfile(installation,out/'installation.json')
        from transformers import AutoTokenizer
        tokenizer=AutoTokenizer.from_pretrained(model['local_path'],local_files_only=True,revision=config['tokenizer_revision'])
        count=lambda text:len(tokenizer.encode(text,add_special_tokens=False))
        parent=compile_runtime_genome(read(ROOT/config['parent_file']),count)
        store=TrainingFeedbackStore(config['runtime_contract_revision'],historical_contracts=config['allowed_historical_contracts'])
        store.register(ROOT/config['feedback_candidate_directory'],ROOT/config['feedback_job_directory']);feedback=store.for_parent(parent)
        if digest(feedback)!=preflight['feedback_sha256']:raise ValueError('TRAIN feedback changed since preflight')
        write(out/'parent.json',parent);write(out/'training_feedback.json',feedback)
        manifest.update(parent_sha256=digest(parent),training_feedback_sha256=digest(feedback));write(out/'manifest.json',manifest)
        sink=DurableRecords(out/'proposals.jsonl')
        mutation=ModelMutation(serving['server_endpoint'],config['model'],config['model_revision'],tokenizer,config['tokenizer_revision'],
            lambda r:{'gpu_seconds':r['end_wall']-r['start_wall'],'allocation_basis':'serial exclusive request wall interval; whole-stage telemetry retains overhead'},
            run_id=stamp,journal_dir=out/'mutation_journal',seed=config['seed_start'],installation_manifest_sha256=sha(installation),operator_revision=REVISION,feedback_provider=store,runtime_contract_revision=config['runtime_contract_revision'],emitter_seed=config['target_emitter']['seed'])
        if mutation.snapshot_contract()['sampling']!={k:config[k] for k in ('temperature','top_p','top_k')}:raise ValueError('declared exploration sampling mismatch')
        write(out/'operator_snapshot_contract.json',mutation.snapshot_contract())
        meter=GPUTelemetry(serving['gpu_uuid'],out/'telemetry.jsonl');meter.start()
        for index in range(config['proposal_count']):
            proposal=mutation(parent,index,random.Random(config['seed_start']+index))
            try:child=apply_target_delta(proposal['raw'],parent,index,config['target_emitter']['seed'],count);disposition=assess_edit(parent,child,family_for(index))
            except (ValueError,TypeError) as caught:disposition={'status':'invalid_delta','family':family_for(index),'error':str(caught)}
            row={'index':index,'emitter_target':target_for(index,config['target_emitter']['seed']),'proposal':proposal,'disposition':disposition};sink.append(row);proposals.append(row)
            print(json.dumps({'proposal':index,'family':family_for(index),'status':disposition['status'],'request':proposal['request_id']}),flush=True)
    except BaseException as caught:error=caught
    finally:
        for name,resource in [('mutation',mutation),('proposals',sink)]:
            if resource is not None:
                try:resource.close()
                except BaseException as caught:cleanup.append({'phase':name,'type':type(caught).__name__,'message':str(caught)})
        if meter is not None:
            try:meter.stop();summary=meter.summary();write(out/'telemetry_summary.json',summary)
            except BaseException as caught:cleanup.append({'phase':'telemetry','type':type(caught).__name__,'message':str(caught)})
    if not (out/'manifest.json').exists():manifest['status']='setup_failed';write(out/'manifest.json',manifest)
    records=list(mutation.raw_records) if mutation is not None else []
    journal=audit_mutation_journal(out/'mutation_journal') if mutation is not None else None
    if journal and journal['status']!='settled':cleanup.append({'phase':'journal','type':'UnknownWork','message':'unsettled/unknown dispatched work requires inspection; no retry'})
    families={}
    for family in ('typed','text'):
        subset=[r for r in proposals if r['disposition']['family']==family];eligible=[r for r in subset if r['disposition']['status']=='eligible'];unique={r['disposition']['child_sha256'] for r in eligible};typed_unique={r['disposition']['executable_typed_sha256'] for r in eligible} if family=='typed' else set()
        families[family]={'attempts':len(subset),'dispositions':dict(collections.Counter(r['disposition']['status'] for r in subset)),'eligible_nonidentity':len(eligible),'unique_eligible_genomes':len(unique),'genome_sha256':sorted(unique),'unique_typed_execution_signatures':len(typed_unique) if family=='typed' else None,
            'gate_passed':len(subset)==12 and len(eligible)>=config['gate']['minimum_valid_nonidentity_per_family'] and len(unique)>=config['gate']['minimum_unique_valid_children_per_family'] and (family!='typed' or len(typed_unique)>=config['gate']['minimum_unique_typed_execution_signatures'])}
    coverage={}
    for target in config['target_emitter']['targets']:
        subset=[r for r in proposals if r['emitter_target']==target];eligible=[r for r in subset if r['disposition']['status']=='eligible']
        coverage[target]={'emitter_assigned_attempts':len(subset),'eligible_nonidentity':len(eligible),'unique_eligible_replacements':len({digest(json.loads(r['proposal']['raw']) if isinstance(r['proposal']['raw'],str) else r['proposal']['raw']) for r in eligible}),'raw_serializations':len({digest(r['proposal']['raw']) for r in eligible}),'unique_eligible_children':len({r['disposition']['child_sha256'] for r in eligible})}
    result={'emitter_controlled_target_coverage':coverage,'schema':1,'status':'completed_mutation_diversity_pilot' if error is None and not cleanup and len(proposals)==24 else 'requires_inspection','operator_revision':REVISION,'confirmatory':False,'families':families,
        'diversity_gate_passed':error is None and not cleanup and all(r['gate_passed'] for r in families.values()),'proposal_count':len(proposals),'http_dispatch_intents':sum(bool(r.get('server_request')) for r in records),
        'model_completion_envelopes':sum('response' in r for r in records),'input_tokens_observed':sum(r.get('prompt_tokens',0) for r in records if r.get('server_request')),'output_tokens_observed':sum(r.get('completion_tokens',0) for r in records if r.get('server_request')),
        'allocated_gpu_seconds':summary['allocated_gpu_seconds'] if summary else None,'gpu_energy_joules':summary['gpu_energy_joules'] if summary else None,'summed_request_allocation_seconds':sum(r.get('accounting',{}).get('gpu_seconds',0) for r in records),
        'journal_audit':journal,'error':None if error is None else {'type':type(error).__name__,'message':str(error)},'cleanup_errors':cleanup,'directory':str(out),'source_digest':manifest['source_digest'],'manifest_sha256':sha(out/'manifest.json'),
        'artifact_sha256':{str(p.relative_to(out)):sha(p) for p in out.rglob('*') if p.is_file() and 'source' not in p.relative_to(out).parts},
        'limitations':['Operator admissibility/diversity only; no candidate runtime evaluation or service improvement measured.','Historical v3 TRAIN feedback explicitly labelled; no held-out or probe outcomes enter prompts.','Allocated GPU wall time, not kernel-active compute.','No identities repaired or unbudgeted replacement calls.']}
    write(out/'result.json',result);compact=dict(result,result_sha256=sha(out/'result.json'));write(ROOT/'data/manifests'/('mutation_target_v5_'+stamp+'.json'),compact)
    print(json.dumps({'status':result['status'],'families':families,'directory':str(out)}),flush=True)
    if error is not None:raise error
    if cleanup:raise RuntimeError('pilot cleanup/settlement failed; retained evidence')
if __name__=='__main__':main()
