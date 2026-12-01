#!/usr/bin/env python3
"""Prepare all six prospective small searches with immutable source captures.

This CPU-only command makes no model requests. Launch is a separate explicit
operation, gated by closure/audit of the complete original descriptor batch.
"""
import argparse,copy,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from gprme.orchestration import read,once,reference,checksum,canonical_hash,require,validate_readiness,validate_panel_bank
from gprme.compact_scope import protocol
from gprme.panel_assignment import assignment_for
from gprme.compact_scope import validate_search_identity
from gprme.mutation_emitter import emitter_contract
from gprme.source_bundle import capture_source


def prepare(out):
    out=Path(out).resolve();require(ROOT/'work' in out.parents,'compact capture stays in project work')
    require(not out.exists(),'immutable compact preparation already exists')
    scope_ref=reference(ROOT/'configs/compact_study_v1.json');scope=protocol(scope_ref)
    old=read(ROOT/'data/manifests/descriptor_pilot_v1/execution.json')
    base_panel=read(old['panel_configuration']['path'])
    bank_ref=reference(ROOT/'configs/development_banks.json');bank=read(bank_ref['path'])
    bank_worlds={r['id']:r for r in bank['suites']['TRAIN']}
    hashes={str(p.relative_to(ROOT)):checksum(p) for p in sorted((ROOT/'src/gprme').glob('*.py'))}
    hashes['scripts/run_descriptor_search.py']=checksum(ROOT/'scripts/run_descriptor_search.py')
    commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
    mutation_cfg=read(ROOT/'configs/mutation_target_v5_development.json')
    audit=read(old['mutation_audit']['path'])
    operator_template=read(Path(audit['directory'])/'operator_snapshot_contract.json')
    seed_ref=reference(ROOT/mutation_cfg['parent_file']);seed=read(seed_ref['path'])
    edges={'schema':'gprme.compact_fixed_edges.v1','status':'prospectively_fixed_not_empirical','evidence_class':'prospective_user_authorized_compact_design','compact_protocol':scope_ref,'edges':scope['search']['edges']}
    once(out/'fixed_edges.json',edges)
    resources=dict(scope['resources'],schema='gprme.compact_resources.v1',status='prospective_compact_admission',
        batch_required_free_bytes=sum(scope['resources'][k] for k in ('minimum_free_bytes','new_study_primary_allowance_bytes','new_study_backup_allowance_bytes')),
        maximum_new_runtime_requests=scope['resources']['future_model_request_reserve'])
    resources['storage_launch_admissible']=shutil.disk_usage(ROOT).free>=resources['batch_required_free_bytes']
    require(resources['storage_launch_admissible'],'whole compact storage admission failed')
    # Per-search admission does not claim the global reserve is independently
    # available six times; the queue enforces the summed study cap.
    resources['gpu_budget_seconds']=6*scope['resources']['candidate_reservation_seconds']
    resources['minimum_free_bytes']+=256*1024**2
    once(out/'resources.json',resources)
    items=[]
    for panel_id,policy_seed in zip(scope['search']['panel_ids'],scope['search']['policy_seeds']):
        for method in scope['search']['methods']:
            a=assignment_for(scope['search']['panel_assignment'],method,policy_seed,bank_ref)
            require(a['panel_draw_id']==panel_id,'subset order differs')
            directory=out/(panel_id+'-'+method);directory.mkdir()
            panel=copy.deepcopy(base_panel);panel['status']='prospective_compact_train_panel'
            panel['panel']=a['panel'];panel['worlds']={w:{'seed':bank_worlds[w]['seed'],'regime':bank_worlds[w]['regime'],'generation_seed':g} for w,g in a['runtime_generation_seeds'].items()}
            validate_panel_bank(panel,bank_ref,suite='TRAIN',policy_seed=policy_seed,registered_panel=a['panel'])
            once(directory/'panel.json',panel)
            operator=copy.deepcopy(operator_template);operator['seed']=a['mutation_seed'];operator['target_emitter']=emitter_contract(a['emitter_seed'])
            ready=read(old['readiness']['path']);ready['source_sha256']=hashes;ready['bank_sha256']=bank_ref['sha256']
            ready['scope']='User-authorized compact exploratory search; fixed bins,6attempts,2cohorts. Not original full-study readiness.'
            ready['checks']={k:v for k,v in ready['checks'].items() if k in ('runtime','timing','mutation')}
            ready['checks']['resources']={'receipt':reference(out/'resources.json'),'requirements':[{'path':['storage_launch_admissible'],'equals':True}]}
            ready['checks']['compact_scope']={'receipt':scope_ref,'requirements':[{'path':['confirmatory'],'equals':False},{'path':['search','total_proposal_attempts'],'equals':36}]}
            once(directory/'readiness.json',ready)
            cfg={k:copy.deepcopy(old[k]) for k in ('schema','status','automatic_launch','automatic_retry','operator_revision','runtime_contract_revision','timing_mode','execution_contract','local_model','installation','serving_configuration','mutation_audit','budget_semantics','calibrated_fallback','automatic_edge_expansion')}
            cfg.update(run_kind='search',confirmatory=False,compact_protocol=scope_ref,protocol=scope_ref,method=method,policy_seed=policy_seed,
                source_sha256=hashes,source_commit=commit,bank=bank_ref,bank_sha256=bank_ref['sha256'],common_bank=bank_ref,
                panel_configuration=reference(directory/'panel.json'),panel_configuration_sha256=canonical_hash(panel),
                run_directory=str(directory),resources=reference(out/'resources.json'),request_reserve=scope_ref,
                maximum_new_runtime_requests=resources['maximum_new_runtime_requests'],gpu_budget_seconds=resources['gpu_budget_seconds'],
                candidate_reservation_seconds=resources['candidate_reservation_seconds'],minimum_free_bytes=resources['minimum_free_bytes'],
                readiness=reference(directory/'readiness.json'),empirical_edges=reference(out/'fixed_edges.json'),
                panel_assignment=scope['search']['panel_assignment'],panel_draw_id=panel_id,parent_selection_seed=a['parent_selection_seed'],
                proposal_limit=6,operator_contract=operator,archive_revision=scope['search']['archive_revision'],
                scalar_lambda=.5,population_size=4,seed_genome=seed_ref,seed_genome_sha256=canonical_hash(seed),
                allowed_historical_contracts=mutation_cfg['allowed_historical_contracts'],allow_missing_seed=False,
                seed_feedback=[{'candidate_directory':str(ROOT/mutation_cfg['feedback_candidate_directory']),'job_directory':str(ROOT/mutation_cfg['feedback_job_directory'])}])
            validate_search_identity(cfg,panel,operator);validate_readiness(cfg,hashes)
            once(directory/'configuration.json',cfg);once(directory/'source_manifest.json',hashes)
            copied=capture_source(ROOT,directory/'source');require({'src/gprme/'+k:v for k,v in copied.items()}=={k:v for k,v in hashes.items() if k.startswith('src/gprme/')},'frozen source inventory differs')
            shutil.copyfile(ROOT/'scripts/run_descriptor_search.py',directory/'run_descriptor_search.py')
            items.append({'id':directory.name,'directory':str(directory),'configuration':reference(directory/'configuration.json'),'captured_launcher':reference(directory/'run_descriptor_search.py')})
    result={'schema':'gprme.compact_search_queue.v1','status':'prepared_not_launched','compact_protocol':scope_ref,'source_commit':commit,'source_sha256':hashes,'items':items,'total_attempts':36,'actual_model_requests':0,'original_descriptor_run':old['run_directory'],'original_descriptor_audit':str(ROOT/'data/manifests/descriptor_pilot_v1/independent_audit.json'),'resources':reference(out/'resources.json')}
    once(out/'queue.json',result);return reference(out/'queue.json')

if __name__=='__main__':
    os.chdir(ROOT);ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);args=ap.parse_args();print(json.dumps(prepare(args.out),indent=2))
