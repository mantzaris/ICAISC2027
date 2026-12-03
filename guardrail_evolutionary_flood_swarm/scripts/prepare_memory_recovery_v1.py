#!/usr/bin/env python3
"""Capture an inspected whole-block recovery before reading any study scores."""
import json,os,shutil,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import reference,checked
from gprme.fixed_llm_tuning import write_new
from gprme.schema import digest
from gprme.source_bundle import capture_source
from gprme.jobs import JobSpec
from gprme.memory_recovery import validate_recovery
oldroot=ROOT/'work/memory_evaluation_v1/run0';out=ROOT/'work/memory_evaluation_v1/recovery0'
assert not out.exists();out.mkdir(parents=True)
oldcfg=checked(reference(oldroot/'configuration.json'));oldmatrix=checked(reference(oldroot/'matrix.json'));oldfreeze=checked(reference(oldroot/'freeze.json'));audit=checked(reference(ROOT/'data/manifests/memory_interruption_audit_v1.json'))
assert audit['status']=='timing_race_identified_usage_settled_scores_unread' and audit['closed_episodes']==67
config=json.loads(json.dumps(oldcfg));config.update(source_commit=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip(),protocol=reference(ROOT/'configs/memory_study_recovery_v1.json'),run_root=str(out/'measurements'))
assert shutil.disk_usage(ROOT).free>checked(config['protocol'])['resources']['minimum_free_bytes']+4*1024**3
config['worker_contract']['source_sha256']=capture_source(ROOT,out/'source')
config['analysis_sources']={}
for name in ('analyze_memory_recovery_v1.py','analyze_compact_study_v2.py'):
 target=out/'analysis'/name;target.parent.mkdir(exist_ok=True);shutil.copyfile(ROOT/'analysis'/name,target);config['analysis_sources'][name]=reference(target)
runner=out/'run_memory_recovery_v1.py';shutil.copyfile(ROOT/'scripts/run_memory_recovery_v1.py',runner);config['runner']=reference(runner)
recovery={'status':'prospectively_frozen_before_any_score_readout','original_bundle':reference(oldroot/'bundle.json'),'original_configuration':reference(oldroot/'configuration.json'),'original_matrix':reference(oldroot/'matrix.json'),'original_freeze':reference(oldroot/'freeze.json'),'original_protocol_hash':oldfreeze['protocol_hash'],'interruption_audit':reference(ROOT/'data/manifests/memory_interruption_audit_v1.json'),'retained_prefix_rows':64,'repeated_block':16,'retained_jobs':{},'superseded_results':[],'failed_settlement':audit['failed_attempt']['settlement']}
for i,row in enumerate(oldmatrix['rows']):
 spec=JobSpec(**dict(row['job'],protocol_hash=oldfreeze['protocol_hash']));job=Path(oldcfg['run_root'])/'jobs'/spec.key
 if i<64:
  assert (job/'complete.json').exists();target=Path(config['run_root'])/'jobs'/spec.key;target.parent.mkdir(parents=True,exist_ok=True);shutil.copytree(job,target)
  recovery['retained_jobs'][spec.key]={'row_sha256':digest(row),'result':reference(job/'result.json'),'spec':reference(job/'spec.json'),'completion':reference(job/'complete.json')}
 elif i<67:recovery['superseded_results'].append(reference(job/'result.json'))
config['recovery']=recovery
matrix=json.loads(json.dumps(oldmatrix))
for row in matrix['rows'][64:]:row['job']['source_commit']=config['source_commit']
validate_recovery(config,matrix)
freeze={'schema':'gprme.memory_freeze.v1','status':'FROZEN','confirmatory':False,'configuration_sha256':digest(config),'matrix_sha256':digest(matrix),'protocol':config['protocol'],'source_commit':config['source_commit'],'actual_model_calls_before_this_amendment':audit['actual_calls_to_stop'],'new_outcomes_inspected':False}
freeze['protocol_hash']=digest(freeze)
for name,value in (('configuration',config),('matrix',matrix),('freeze',freeze)):write_new(out/(name+'.json'),value)
write_new(out/'bundle.json',{'schema':'gprme.memory_bundle.v1','configuration':reference(out/'configuration.json'),'matrix':reference(out/'matrix.json'),'freeze':reference(out/'freeze.json'),'runner':reference(runner),'source_sha256':config['worker_contract']['source_sha256']})
print(json.dumps({'bundle':reference(out/'bundle.json'),'retained_episodes':64,'new_episodes':8,'superseded_sealed_episodes':3,'retained_failed_attempts':1,'actual_new_calls':0},indent=2))
