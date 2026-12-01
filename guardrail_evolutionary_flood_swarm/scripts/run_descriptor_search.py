#!/usr/bin/env python3
"""Explicit, source-frozen descriptor/Search launch; defaults to offline gates."""
import argparse,hashlib,importlib.util,json,os,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def read(path):return json.loads(Path(path).read_text())
def validate_additional_receipts(cfg):
    """Bind optional prospective documents without changing historical fixtures."""
    from gprme.orchestration import checked,require
    for name in ('protocol','serving_configuration','request_reserve'):
        if name in cfg:checked(cfg[name])
    if 'resources' not in cfg:return None
    resources=checked(cfg['resources'])
    for key in ('gpu_budget_seconds','candidate_reservation_seconds','minimum_free_bytes','maximum_new_runtime_requests'):
        require(resources[key]==cfg[key],'resource declaration differs: '+key)
    return resources

def first_dispatch_storage_check(cfg,out):
    """Retain fresh whole-batch admission evidence before any initial model call."""
    from gprme.orchestration import once,require,reference
    import shutil
    from datetime import datetime,timezone
    from uuid import uuid4
    resources=validate_additional_receipts(cfg)
    if resources is None:return
    # A resumed started candidate is already accountable work; do not pretend
    # to re-admit a complete batch. The coordinator still checks each new child.
    if any((out/'evaluation').glob('candidate-*')):return
    free=shutil.disk_usage(out).free
    receipt={'schema':1,'status':'fresh_initial_batch_storage_admission',
        'measured_utc':datetime.now(timezone.utc).isoformat(),
        'resources':cfg['resources'],'free_bytes':free,
        'required_free_bytes':resources['batch_required_free_bytes'],
        'admitted':free>=resources['batch_required_free_bytes'],
        'actual_model_requests_before_check':0,
        'limits':'Forecast admission only; already admitted work drains and may overrun.'}
    once(out/'verification_receipts'/('storage-'+uuid4().hex+'.json'),receipt)
    require(receipt['admitted'],'fresh initial batch storage requirement blocks first dispatch')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--config',type=Path,default=ROOT/'configs/descriptor_search_template.json');parser.add_argument('--stage',choices=('check','descriptor','freeze-edges','search'),default='check');parser.add_argument('--execute',action='store_true');parser.add_argument('--resume-sealed',action='store_true');args=parser.parse_args();os.chdir(ROOT)
    cfg=read(args.config)
    if cfg.get('status')!='prospectively_declared':
        print(json.dumps({'status':'blocked_before_launch','missing_prerequisites':cfg.get('missing_prerequisites',[]),'actual_model_requests':0},indent=2));return
    selected_stage=cfg['run_kind'] if args.stage=='check' else args.stage
    if selected_stage not in ('descriptor','search','freeze-edges'):raise ValueError('explicit registered run kind required')
    if args.stage not in ('check','freeze-edges') and cfg['run_kind']!=args.stage:raise ValueError('stage differs from prospective run kind')
    # Frozen source must already be declared; neither current defaults nor
    # a mere latency-kernel file can synthesize measured readiness.
    expected=cfg['source_sha256']
    for name,value in expected.items():
        selected=ROOT/name
        if os.environ.get('GPRME_FROZEN_LAUNCH') and name.startswith('src/gprme/'):
            selected=Path(os.environ['GPRME_FROZEN_LAUNCH'])/'source'/name.removeprefix('src/')
        elif name=='scripts/run_descriptor_search.py':selected=Path(__file__)
        if sha(selected)!=value:raise ValueError('declared source changed: '+name)
    if expected.get('scripts/run_descriptor_search.py')!=sha(__file__):raise ValueError('launcher not source-bound')
    sys.path.insert(0,str(Path(os.environ['GPRME_FROZEN_LAUNCH'])/'source' if os.environ.get('GPRME_FROZEN_LAUNCH') else ROOT/'src'))
    from gprme.orchestration import validate_readiness,checked,qualified_proposals,validate_panel_bank,validate_edge_artifact,freeze_edges,once,canonical_hash,require
    validate_readiness(cfg,expected);validate_additional_receipts(cfg);panel=checked(cfg['panel_configuration'])
    require(canonical_hash(panel)==cfg['panel_configuration_sha256'],'panel configuration checksum differs')
    if selected_stage=='descriptor':
        selected,_=qualified_proposals(cfg['mutation_audit'],cfg['operator_revision'])
        require([r['proposal_index'] for r in selected]==cfg['eligible_proposal_indices'],'complete ordered proposal set differs')
        validate_panel_bank(panel,cfg['bank'],suite='PILOT',policy_seed=cfg['policy_seed'],common_bank_reference=cfg['common_bank'])
    elif selected_stage=='search':
        from gprme.compact_scope import validate_search_identity
        assignment=validate_search_identity(cfg,panel,cfg['operator_contract'])
        validate_panel_bank(panel,cfg['bank'],suite='TRAIN',policy_seed=cfg['policy_seed'],registered_panel=assignment['panel']);validate_edge_artifact(checked(cfg['empirical_edges']))
    if args.stage=='check':print(json.dumps({'status':'offline_gate_checks_passed','actual_model_requests':0,'live_installation_not_yet_checked':True}));return
    if args.stage=='freeze-edges':
        if not args.execute:raise SystemExit('Use --execute to write the CPU-only empirical edge result')
        print(json.dumps(freeze_edges(cfg['descriptor_result'],Path(cfg['edge_output'])),indent=2));return
    if not args.execute:raise SystemExit('Actual inference requires explicit --execute after declaration and measured gates')
    out=Path(cfg['run_directory']).resolve();require(ROOT/'work' in out.parents,'run directory must be inside project work')
    if not out.exists():out.mkdir(parents=True)
    elif not args.resume_sealed and os.environ.get('GPRME_FROZEN_LAUNCH')!=str(out):raise ValueError('existing run requires explicit sealed-only resume')
    # No imports from mutable main survive into the actual subprocess. Capture,
    # verify, then re-exec this pinned script with the frozen module directory.
    frozen=out/'source'
    if os.environ.get('GPRME_FROZEN_LAUNCH')!=str(out):
        helper_spec=importlib.util.spec_from_file_location('_capture',ROOT/'src/gprme/source_bundle.py');helper=importlib.util.module_from_spec(helper_spec);helper_spec.loader.exec_module(helper)
        if not frozen.exists():copied=helper.capture_source(ROOT,frozen)
        else:copied={str(p.relative_to(frozen/'gprme')):sha(p) for p in (frozen/'gprme').glob('*.py')}
        actual={'src/gprme/'+key:value for key,value in copied.items()}
        require(actual=={key:value for key,value in expected.items() if key.startswith('src/gprme/')},'captured full module inventory differs')
        once(out/'configuration.json',cfg);once(out/'source_manifest.json',expected)
        launcher=out/'run_descriptor_search.py'
        if not launcher.exists():launcher.write_bytes(Path(__file__).read_bytes())
        require(sha(launcher)==expected['scripts/run_descriptor_search.py'],'captured launcher differs')
        # Root remains the project directory (explicit environment), while the
        # executed source and all gprme modules are the verified frozen copy.
        env=dict(os.environ,GPRME_FROZEN_LAUNCH=str(out),GPRME_PROJECT_ROOT=str(ROOT),PYTHONPATH=str(frozen),PYTHONDONTWRITEBYTECODE='1')
        command=[sys.executable,str(launcher),'--config',str(out/'configuration.json'),'--stage',args.stage,'--execute']
        if args.resume_sealed:command.append('--resume-sealed')
        return subprocess.run(command,env=env,check=True).returncode
    from gprme.installation import verify_installation
    from gprme.serving import VLLMBackend
    from gprme.timing import CalibratedBackend,EmpiricalLatencyKernel
    from gprme.evaluation import PanelEvaluator
    from gprme.mutation import ModelMutation
    from gprme.mutation_policy import TrainingFeedbackStore
    from gprme.schema import compile_runtime_genome
    from gprme.search import Search
    from gprme.telemetry import GPUTelemetry
    from gprme.orchestration import DescriptorPilotCoordinator,SearchCoordinator
    from transformers import AutoTokenizer
    local_model=checked(cfg['local_model']);checked(cfg['installation']);transport=cfg['execution_contract']['transport'];endpoint=transport['endpoint']
    verification=verify_installation(cfg['installation']['path'],endpoint,transport['model'],transport['model_revision'],transport['tokenizer_revision'],local_model['local_path'])
    require(verification['installation']['gpu_uuid']==cfg['execution_contract']['gpu_uuid'],'verified model GPU differs from metering')
    require(verification['installation_sha256']==cfg['execution_contract']['installation_sha256'],'verified installation differs from execution contract')
    initial=out/'installation_verification.json'
    if initial.exists():require(read(initial)['installation_sha256']==verification['installation_sha256'],'resumed installation identity differs')
    else:once(initial,verification)
    from uuid import uuid4
    once(out/'verification_receipts'/(uuid4().hex+'.json'),verification)
    first_dispatch_storage_check(cfg,out)
    tokenizer=AutoTokenizer.from_pretrained(local_model['local_path'],local_files_only=True,revision=transport['tokenizer_revision']);count=lambda text:len(tokenizer.encode(text,add_special_tokens=False))
    kernel=EmpiricalLatencyKernel.read(cfg['kernel']['path'],cfg['scoped_timing']['kernel_sha256']) if cfg['timing_mode']=='calibrated' else None
    def backend_factory(genome,seed):
        raw=VLLMBackend(endpoint,transport['model'],transport['model_revision'],local_model['local_path'],transport['tokenizer_revision'],genome,concurrency=2,seed=seed);raw.name=cfg['method']
        try:return CalibratedBackend(raw,mode='calibrated',kernel=kernel,seed=seed,verified_installation=verification) if kernel else raw
        except BaseException:raw.close();raise
    evaluator=PanelEvaluator(out/'evaluation',panel,backend_factory,method=cfg['method'],policy_seed=cfg['policy_seed'],source_commit=cfg['source_commit'],gpu_uuid=cfg['execution_contract']['gpu_uuid'],job_suite='PILOT' if args.stage=='descriptor' else 'TRAIN',timing_mode=cfg['timing_mode'])
    if args.stage=='descriptor':
        result=DescriptorPilotCoordinator(out/'pilot',cfg,evaluator,expected).run(explicit_resume=args.resume_sealed);print(json.dumps({'status':result['status'],'actual_work_retained_in':str(out)}));return
    seed_genome=compile_runtime_genome(checked(cfg['seed_genome']),count)
    feedback=TrainingFeedbackStore(cfg['runtime_contract_revision'],historical_contracts=cfg['allowed_historical_contracts'],allow_missing_seed=cfg['allow_missing_seed'],initial_seed_hashes=(canonical_hash(seed_genome),) if cfg['allow_missing_seed'] else ())
    for entry in cfg['seed_feedback']:feedback.register(entry['candidate_directory'],entry['job_directory'])
    operator=cfg['operator_contract']
    def mutation_factory(journal,store):return ModelMutation(endpoint,transport['model'],transport['model_revision'],tokenizer,transport['tokenizer_revision'],lambda row:{'gpu_seconds':row['end_wall']-row['start_wall'],'allocation_basis':'exclusive request wall interval; whole mutation stage charged separately'},run_id=out.name,journal_dir=journal,seed=operator['seed'],installation_manifest_sha256=verification['installation_sha256'],operator_revision=cfg['operator_revision'],feedback_provider=store,runtime_contract_revision=cfg['runtime_contract_revision'],emitter_seed=operator.get('target_emitter',{}).get('seed'))
    coordinator=SearchCoordinator(out/'search',cfg,evaluator,mutation_factory,lambda path:GPUTelemetry(cfg['execution_contract']['gpu_uuid'],path),lambda value:compile_runtime_genome(value,count),operator_contract=operator,source_hashes=expected)
    edges=validate_edge_artifact(checked(cfg['empirical_edges']));search=Search(cfg['method'],panel['panel'],edges,cfg['parent_selection_seed'],scalar_lambda=cfg['scalar_lambda'],population_size=cfg['population_size'],mutation_revision=cfg['operator_revision'],archive_revision=cfg.get('archive_revision','empirical_six_bins_v1'))
    search,_=coordinator.run(search,feedback,proposal_limit=cfg['proposal_limit'],seed_genome=seed_genome,explicit_resume=args.resume_sealed)
    print(json.dumps({'status':'search_stopped_at_declared_boundary','proposals':len(search.history),'pending':search.pending is not None,'physical_costs':coordinator.physical_costs()}))
if __name__=='__main__':
    if os.environ.get('GPRME_PROJECT_ROOT'):ROOT=Path(os.environ['GPRME_PROJECT_ROOT'])
    main()
