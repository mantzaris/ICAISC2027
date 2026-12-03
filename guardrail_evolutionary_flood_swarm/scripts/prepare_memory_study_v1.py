#!/usr/bin/env python3
"""Seal source, policy, worlds, order and analysis before new model outcomes."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import reference,checked
from gprme.schema import digest
from gprme.fixed_llm_tuning import write_new
from gprme.source_bundle import capture_source
from gprme.memory_study import registry,matrix,diagnostic_fixtures,require
from gprme.native_evaluation import seed_inventory

def prepare(out):
 out=Path(out).resolve();require(ROOT/'work' in out.parents and not out.exists(),'new local work directory required');out.mkdir(parents=True)
 scope_ref=reference(ROOT/'configs/memory_study_v1.json');scope=checked(scope_ref)
 require(shutil.disk_usage(ROOT).free>scope['resources']['minimum_free_bytes']+scope['resources']['primary_allowance_bytes']+scope['resources']['backup_allowance_bytes'],'storage admission failed')
 selected_ref=reference(ROOT/'data/manifests/compact_selected_inputs_v1/selected_policies.json');policy=checked(selected_ref)['policies']['FULL:3100']
 require(policy['genome_sha256']=='7b0e90907854e930dca72699e97136198dc08497642d73fa64567630bfdd6fd7','fixed first-cohort policy changed')
 worlds=registry(scope)
 excluded=set();exclusions=[]
 for path in ['configs/development_banks.json','configs/descriptor_pilot_v1_bank.json','data/manifests/compact_selected_inputs_v1/world_registry.json','data/manifests/validation_realizations_v1/registry.json']:
  ref=reference(ROOT/path);exclusions.append(ref);excluded|=seed_inventory(checked(ref))
 require(not excluded.intersection(scope['world_seeds']),'new worlds overlap previous banks')
 analyses={}
 for name in ['analyze_memory_study_v1.py','analyze_compact_study_v2.py']:
  target=out/'analysis'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'analysis'/name,target);analyses[name]=reference(target)
 sources=capture_source(ROOT,out/'source');runner=out/'run_memory_study_v1.py';shutil.copyfile(ROOT/'scripts/run_memory_study_v1.py',runner)
 execution=json.loads((ROOT/'configs/selected_native_fidelity_v2.json').read_text())['execution'];model=checked(reference(ROOT/'data/manifests/local_model.json'))
 config={'schema':'gprme.memory_configuration.v1','source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
   'protocol':scope_ref,'policy_selection':selected_ref,'policy':policy,'world_registry':worlds,'excluded_world_sources':exclusions,
   'run_root':str(out/'measurements'),'analysis_sources':analyses,'runner':reference(runner),
   'installation':reference(ROOT/'data/manifests/local_installation.json'),'local_model':reference(ROOT/'data/manifests/local_model.json'),
   'worker_contract':{'schema':'gprme.memory_worker.v1','execution':execution,'source_sha256':sources,'model_path':model['local_path'],'inputs_root':str(ROOT),'gpu_uuid':scope['resources']['gpu_uuid']}}
 fixtures=diagnostic_fixtures(scope['diagnostic_seed']);write_new(out/'diagnostic_fixtures.json',fixtures);config['diagnostic_fixtures']=reference(out/'diagnostic_fixtures.json')
 rows=matrix(config);write_new(out/'configuration.json',config);write_new(out/'matrix.json',rows)
 frozen={'schema':'gprme.memory_freeze.v1','status':'FROZEN','confirmatory':False,'configuration_sha256':digest(config),'matrix_sha256':digest(rows),'protocol':scope_ref,'source_commit':config['source_commit'],'actual_model_calls_before_freeze':0,'new_outcomes_inspected':False}
 frozen['protocol_hash']=digest(frozen);write_new(out/'freeze.json',frozen)
 write_new(out/'bundle.json',{'schema':'gprme.memory_bundle.v1','configuration':reference(out/'configuration.json'),'matrix':reference(out/'matrix.json'),'freeze':reference(out/'freeze.json'),'runner':reference(runner),'source_sha256':sources})
 print(json.dumps({'bundle':reference(out/'bundle.json'),'rows':72,'synthetic_diagnostics':128,'actual_model_calls':0},indent=2))
if __name__=='__main__':
 os.chdir(ROOT);p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();prepare(a.out)
