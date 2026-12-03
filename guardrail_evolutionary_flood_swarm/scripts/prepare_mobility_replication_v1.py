#!/usr/bin/env python3
"""Capture a fresh development or held-out stage before any stage model call."""
import argparse,json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import reference,checked
from gprme.schema import digest
from gprme.fixed_llm_tuning import write_new
from gprme.source_bundle import capture_source
from gprme.mobility_study import inputs,matrix,require
from gprme.native_evaluation import seed_inventory


def prepare(out,stage,installation,pilot=None):
 out=Path(out).resolve();require(ROOT/'work' in out.parents and not out.exists(),'new local work directory required')
 scope_ref=reference(ROOT/'configs/mobility_replication_v1.json');scope=checked(scope_ref)
 require(shutil.disk_usage(ROOT).free>sum(scope['resources'][k] for k in ('minimum_free_bytes','primary_allowance_bytes','backup_allowance_bytes')),'storage admission failed')
 pilot_ref=None
 if stage=='evaluation':
  require(pilot is not None,'audited development pilot required');pilot_ref=reference(pilot);prior=checked(pilot_ref)
  require(prior['stage']=='pilot' and prior['status']=='all_declared_rows_independently_audited' and prior['pilot_gate']['passed'],'development feasibility gate failed')
 development=set(scope['development_seeds']+scope['cpu_development_seeds']);evaluation=set(scope['evaluation_seeds'])
 require(not development.intersection(evaluation),'development/evaluation seed overlap')
 excluded=set();exclusions=[]
 for path in ['configs/development_banks.json','configs/descriptor_pilot_v1_bank.json','data/manifests/compact_selected_inputs_v1/world_registry.json','data/manifests/validation_realizations_v1/registry.json','configs/memory_study_v1.json','configs/evidence_resilience_v1.json','configs/execution_evidence_v1.json']:
  ref=reference(ROOT/path);exclusions.append(ref);previous=checked(ref);excluded|=seed_inventory(previous)
  for k in ('development_seeds','previous_development_seeds','primary_seeds','broad_seeds','cpu_development_seeds','evaluation_seeds'):excluded.update(previous.get(k,[]))
 require(not excluded.intersection(development|evaluation),'new worlds overlap old banks')
 for ref in scope.get('completed_development_pilots',[]):
  prior=checked(ref);require(prior['stage']=='pilot' and prior['status']=='all_declared_rows_independently_audited','prior pilot accounting incomplete')
 out.mkdir(parents=True);worlds,policies=inputs(scope,stage);analyses={}
 for name in ['analyze_mobility_replication_v1.py','audit_evidence_resilience_v1.py','analyze_compact_study_v2.py']:
  target=out/'analysis'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'analysis'/name,target);analyses[name]=reference(target)
 # Copy the protocol and installation too: later starts or declarations cannot
 # invalidate an earlier frozen stage's reference by overwriting a live file.
 for origin,name in [(scope_ref['path'],'protocol.json'),(installation,'installation.json')]:shutil.copyfile(origin,out/name)
 sources=capture_source(ROOT,out/'source')
 if stage=='evaluation':
  pilot_bundle=Path(pilot).resolve().parents[2];pilot_manifest=checked(reference(pilot_bundle/'bundle.json'));pilot_cfg=checked(pilot_manifest['configuration'])
  require(sources==pilot_cfg['worker_contract']['source_sha256'],'runtime source changed after passed pilot; new feasibility pilot required')
  require(policies['generative-b4-compact-192']['genome_sha256']==pilot_cfg['policies']['generative-b4-compact-192']['genome_sha256'],'policy changed after passed pilot')
 runner=out/'run_mobility_replication_v1.py';shutil.copyfile(ROOT/'scripts/run_mobility_replication_v1.py',runner)
 execution=json.loads((ROOT/'configs/selected_native_fidelity_v2.json').read_text())['execution'];model_ref=reference(ROOT/'data/manifests/local_model.json');model=checked(model_ref)
 config={'schema':'gprme.execution_configuration.v1','stage':stage,'source_commit':subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),
  'protocol':reference(out/'protocol.json'),'original_protocol':scope_ref,'pilot_results':pilot_ref,'previous_pilots':scope.get('completed_development_pilots',[]),'policies':policies,'world_registry':worlds,'excluded_world_sources':exclusions,
  'run_root':str(out/'measurements'),'analysis_sources':analyses,'runner':reference(runner),'installation':reference(out/'installation.json'),'local_model':model_ref,
  'worker_contract':{'schema':'gprme.execution_worker.v1','execution':execution,'source_sha256':sources,'model_path':model['local_path'],'inputs_root':str(ROOT),'gpu_uuid':scope['resources']['gpu_uuid']}}
 rows=matrix(config);expected=scope['pilot']['episodes'] if stage=='pilot' else scope['evaluation']['total_episodes'];require(len(rows['rows'])==expected,'matrix size differs')
 write_new(out/'configuration.json',config);write_new(out/'matrix.json',rows)
 frozen={'schema':'gprme.execution_freeze.v1','status':'FROZEN','stage':stage,'original_confirmatory':False,'configuration_sha256':digest(config),'matrix_sha256':digest(rows),'protocol':config['protocol'],'source_commit':config['source_commit'],'stage_model_calls_before_freeze':0,'stage_outcomes_inspected':False}
 frozen['protocol_hash']=digest(frozen);write_new(out/'freeze.json',frozen)
 write_new(out/'bundle.json',{'schema':'gprme.execution_bundle.v1','configuration':reference(out/'configuration.json'),'matrix':reference(out/'matrix.json'),'freeze':reference(out/'freeze.json'),'runner':reference(runner),'source_sha256':sources})
 print(json.dumps({'bundle':reference(out/'bundle.json'),'stage':stage,'rows':expected,'actual_stage_calls':0},indent=2))
if __name__=='__main__':
 os.chdir(ROOT);p=argparse.ArgumentParser();p.add_argument('--out',required=True);p.add_argument('--stage',choices=['pilot','evaluation'],required=True);p.add_argument('--installation',required=True);p.add_argument('--pilot');a=p.parse_args();prepare(a.out,a.stage,a.installation,a.pilot)
