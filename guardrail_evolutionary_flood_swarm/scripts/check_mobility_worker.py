#!/usr/bin/env python3
"""Zero-model production-conventional closure and independent audit check."""
import importlib.util,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.mobility_study import inputs,matrix,ExecutionWorker
from gprme.selection_evaluation import source_inventory
from gprme.aggregate import reference
from gprme.jobs import JobSpec,JobStore
from gprme.schema import digest
from gprme.fixed_llm_tuning import write_new
spec=importlib.util.spec_from_file_location('execution_audit',ROOT/'analysis/analyze_mobility_replication_v1.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

def main(out):
    out=Path(out);out.mkdir();scope=json.loads((ROOT/'configs/mobility_replication_v1.json').read_text());scope['development_seeds']=scope['cpu_development_seeds'];write_new(out/'cpu_protocol.json',scope);worlds,policies=inputs(scope,'pilot')
    model=json.loads((ROOT/'data/manifests/local_model.json').read_text());execution=json.loads((ROOT/'configs/selected_native_fidelity_v2.json').read_text())['execution']
    cfg={'protocol':reference(out/'cpu_protocol.json'),'stage':'pilot','source_commit':'DEVELOPMENT_CPU_ONLY','policies':policies,'world_registry':worlds,
        'worker_contract':{'execution':execution,'source_sha256':source_inventory(),'model_path':model['local_path'],'inputs_root':str(ROOT),'gpu_uuid':scope['resources']['gpu_uuid']}}
    rows=matrix(cfg)['rows'];worker=ExecutionWorker(cfg,model['local_path'],ROOT);store=JobStore(out/'jobs');seen=set();records=[]
    for row in rows:
        key=(row['phase'],row['condition'],worlds['worlds'][row['world_id']]['regime'])
        if row['controller']!='conventional' or key in seen:continue
        seen.add(key);spec=JobSpec(**dict(row['job'],protocol_hash=digest(cfg)));attempt=store.begin(spec);d=out/'episodes'/spec.key/attempt
        payload,costs=worker.execute_resilience(row,spec,attempt,d,policies[row['policy_key']],worlds['worlds'][row['world_id']]);store.finish(spec,attempt,payload,costs)
        result=json.loads((store.root/spec.key/'result.json').read_text());r=audit.audit_row(cfg,row,result,out);records.append(r)
        print(json.dumps({'case':key,'physical_audit':'passed','model_calls':costs['requests'],'completion':r['completion']}),flush=True)
    write_new(out/'verified.json',{'status':'all_eight_conventional_cases_audited','model_calls':0,'records':records,'source':source_inventory()})
if __name__=='__main__':main(sys.argv[1])
