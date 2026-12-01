#!/usr/bin/env python3
"""CPU-only preparation of explicit worlds, fixed-budget baselines and source.

Search winners are not known or selected here. No held-out gauge stream is
opened and no policy episode/model/native physics job is executed.
"""
import argparse,copy,json,os,shutil,subprocess,sys
from dataclasses import asdict
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import sha,reference,checked
from gprme.compact_scope import protocol,require
from gprme.orchestration import once,read
from gprme.schema import DEFAULT_GENOME,digest,compile_runtime_genome
from gprme.world import development_world
from gprme.source_bundle import capture_source
from gprme.native_evaluation import validate_capabilities,verify_native_files


def world_registry(scope):
    worlds={};order={phase:[] for phase in ('validation','test','mechanism','scaling','native','transfer')}
    registry=read(ROOT/'data/manifests/validation_realizations_v1/registry.json')
    for wid in scope['validation']['blocks']:
        realization=registry['blocks'][wid]['realizations']['0'];w=copy.deepcopy(realization['world'])
        require(digest(w)==realization['scenario_sha256'],'validation realization world changed')
        worlds[wid]={'id':wid,'world':w,'world_sha256':digest(w),'provenance':'existing_registered_validation_realization0'};order['validation'].append(wid)
    for phase in ('test','mechanism','scaling','native'):
        s=scope[phase];sizes=s.get('body_counts',[s.get('bodies',8)])
        for n in sizes:
            for seed,regime in zip(s['world_seeds'],s['regimes']):
                wid=phase+'-n'+str(n)+'-'+str(seed);w=asdict(development_world(seed,n,regime,180.))
                worlds[wid]={'id':wid,'world':w,'world_sha256':digest(w),'regime':regime,'source':'unchanged_development_world_generator'};order[phase].append(wid)
    usgs=read(ROOT/'data/manifests/usgs_data_manifest.json');events=[r for r in usgs['events'] if r['split']=='heldout_external'][:4]
    require(len(events)==4 and len({r['basin_huc8'] for r in events})==4,'first four reserved transfer identities differ')
    availability=checked(reference(ROOT/'configs/compact_transfer_availability_v1.json'))
    require([r['id'] for r in events]==availability['event_order'],'transfer subset changed')
    require({r['id']:r['coverage_status']=='available' for r in events}==availability['availability'],'prospective transfer coverage changed')
    for i,event in enumerate(events):
        wid='transfer-'+event['id'];w=asdict(development_world(81400+i,8,'healthy',180.))
        worlds[wid]={'id':wid,'world':w,'world_sha256':digest(w),'regime':'healthy','event_id':event['id'],'data_available':availability['availability'][event['id']],'coverage_status':event['coverage_status'],'basin_huc8':event['basin_huc8'],'scope':'uniform causal gauge temporal forcing with synthetic geometry/tasks'};order['transfer'].append(wid)
    return {'schema':'gprme.compact_world_registry.v1','status':'constructed_before_policy_outcomes','worlds':worlds,'phase_order':order,
        'validation_registry':reference(ROOT/'data/manifests/validation_realizations_v1/registry.json'),'usgs_manifest':reference(ROOT/'data/manifests/usgs_data_manifest.json'),
        'transfer_geometry_rule':'seeds81400..81403 in first-four reserved manifest order; N8, healthy communications,180seconds; no heldout series read during construction.'}


def baseline_policies(scope,count):
    out={};genome=compile_runtime_genome(DEFAULT_GENOME,count)
    out['FIXED_LLM:0']={'method':'FIXED_LLM','policy_seed':0,'genome':genome,'genome_sha256':digest(genome),'training_kind':'untuned_original_default_genome'}
    tuning=checked(scope['training']['CLASSICAL']['selection']);manifest=read(Path(tuning['directory'])/'manifest.json')
    require(sha(Path(tuning['directory'])/'manifest.json')==tuning['manifest_sha256'],'classical training manifest changed')
    for name in ('baselines.py','prompting.py','runtime_policy.py'):
        require(sha(ROOT/'src/gprme'/name)==manifest['source_hashes']['src/gprme/'+name],'classical runtime representation changed')
    genome=compile_runtime_genome(manifest['genome'],count)
    out['CLASSICAL:0']={'method':'CLASSICAL','policy_seed':0,'genome':genome,'genome_sha256':digest(genome),'classical_config':tuning['selected']['config'],'training_selection':scope['training']['CLASSICAL']['selection'],'training_kind':'existing_completed_training_only_classical_tuning'}
    intent=checked(scope['training']['MAPPO']['selection_intent']);bundle=ROOT/'work/mappo_full_bundles/20261201T120329351154Z';b=read(bundle/'bundle.json');genome=read(bundle/'genome.json')
    require(sha(ROOT/'src/gprme/mappo.py')==b['source_sha256']['mappo.py'],'MAPPO actor source changed')
    for seed in scope['training']['MAPPO']['policy_seeds']:
        chosen=next(r for r in intent['verified_checkpoints'] if r['seed']==seed);path=ROOT/chosen['checkpoint'];meta=read(Path(str(path)+'.json'))
        require(sha(path)==chosen['sha256']==meta['sha256'],'budget-chosen checkpoint changed')
        require(meta['progress']['episodes']==200 and meta['progress']['joint_transitions']==360000 and meta['pending_decisions']==0,'compact checkpoint budget/update boundary differs')
        require(meta['contract']['common_bundle_manifest_sha256']==sha(bundle/'bundle.json') and meta['contract']['genome_sha256']==sha(bundle/'genome.json'),'training checkpoint lineage differs')
        out['MAPPO:'+str(seed)]={'method':'MAPPO','policy_seed':seed,'genome':genome,'genome_sha256':digest(genome),'checkpoint':reference(path),'checkpoint_metadata':reference(Path(str(path)+'.json')),
            'training_contract':meta['contract'],'training_bundle':reference(bundle/'bundle.json'),'training_genome':reference(bundle/'genome.json'),
            'deployment_mappo_sha256':sha(ROOT/'src/gprme/mappo.py'),'training_kind':'lightly_trained_fixed_budget_360000_transitions','adequate_baseline_claim':False}
    return out


def prepare(out,search_queue):
    out=Path(out).resolve();require(ROOT/'work' in out.parents and not out.exists(),'new project-local compact evaluation bundle required');out.mkdir(parents=True)
    scope_ref=reference(ROOT/'configs/compact_study_v1.json');scope=protocol(scope_ref);queue=read(search_queue)
    require(queue['compact_protocol']==scope_ref and queue['total_attempts']==36,'compact search queue differs')
    once(out/'preparation_intent.json',{'compact_protocol':scope_ref,'search_queue':reference(search_queue),'actual_model_requests':0,'heldout_streams_opened':False})
    require(shutil.disk_usage(out).free>=36*1024**3,'initial whole-study storage admission failed')
    from transformers import AutoTokenizer
    model=read(ROOT/'data/manifests/local_model.json');tokenizer=AutoTokenizer.from_pretrained(model['local_path'],local_files_only=True,revision=model['tokenizer_revision']);count=lambda text:len(tokenizer.encode(text,add_special_tokens=False))
    worlds=world_registry(scope);baselines=baseline_policies(scope,count)
    native=read(ROOT/'configs/selected_native_fidelity_v2.json');native_check={'schema':'selected_native_fidelity_v2','backend_identities':native['backend_identities'],'host_removal_capability':reference(ROOT/'data/manifests/compact_native_capability_v1.json')}
    validate_capabilities(native_check,{'worlds':[worlds['worlds'][x] for x in worlds['phase_order']['native']]},ROOT)
    dependencies={'status':'frozen_native_dependencies','inventories':[]}
    for name in ('cache/fidelity_packages/vmas','cache/gazebo/root'):
        base=ROOT/name;require(base.is_dir(),'native dependency directory missing')
        files={str(p.relative_to(base)):sha(p) for p in sorted(base.rglob('*')) if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc'}
        require(files,'empty native dependency inventory');dependencies['inventories'].append({'root':name,'file_sha256':files})
    once(out/'native_dependencies.json',dependencies)
    workers={}
    for name in ('gazebo_world_worker_v3.py','gazebo_world_worker_v4.py','run_gazebo_primitives.py'):
        target=out/'workers'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'scripts'/name,target);require(sha(target)==sha(ROOT/'scripts'/name),'worker copy changed');workers[name]=reference(target)
    analyses={}
    for name in ('analyze_compact_study_v1.py','render_compact_figures_v1.py'):
        target=out/'analysis'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'analysis'/name,target)
        require(sha(target)==sha(ROOT/'analysis'/name),'analysis copy changed');analyses[name]=reference(target)
    sources=capture_source(ROOT,out/'source');runner=out/'run_compact_evaluation.py';shutil.copyfile(ROOT/'scripts/run_compact_evaluation.py',runner)
    cfg={'schema':'gprme.compact_evaluation_configuration.v1','status':'prepared_before_validation_and_test_outcomes','compact_protocol':scope_ref,
        'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),'search_queue':reference(search_queue),
        'run_root':str(out/'measurements'),'analysis_sources':analyses,'figure_output':str(ROOT/'figures/compact_study_v1'),'published_results':str(ROOT/'data/manifests/compact_study_results_v1.json'),'world_registry':worlds,'baseline_policies':baselines,'workers':workers,
        'native_engines':scope['native']['engines'],'native_backend_identities':native['backend_identities'],'native_capability_check':native_check,
        'native_dependencies':reference(out/'native_dependencies.json'),'transfer_availability':reference(ROOT/'configs/compact_transfer_availability_v1.json'),'usgs_manifest':reference(ROOT/'data/manifests/usgs_data_manifest.json'),
        'installation':reference(ROOT/'data/manifests/local_installation.json'),'local_model':reference(ROOT/'data/manifests/local_model.json'),
        'worker_contract':{'schema':'gprme.compact_worker.v1','execution':native['execution'],'source_sha256':sources,'model_path':model['local_path'],'inputs_root':str(ROOT),'gpu_uuid':read(ROOT/'configs/serving_local_development.json')['gpu_uuid']},
        'runner':reference(runner),'actual_model_requests_during_preparation':0,'heldout_streams_opened_during_preparation':False}
    once(out/'configuration.json',cfg)
    once(out/'bundle.json',{'schema':'gprme.compact_evaluation_bundle.v1','configuration':reference(out/'configuration.json'),'runner':reference(runner),'source_sha256':sources,'source_commit':cfg['source_commit'],'preparer':reference(__file__),'actual_model_requests':0})
    return reference(out/'bundle.json')

if __name__=='__main__':
    os.chdir(ROOT);p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--search-queue',required=True);a=p.parse_args();print(json.dumps(prepare(a.out,Path(a.search_queue).resolve()),indent=2))
