#!/usr/bin/env python3
"""Separately predeclared descriptive complete-first conventional control.

Uses the main evaluation's captured package, world bytes, private views and
physical service. No model calls; no new primary endpoint or tuned parameter.
"""
import argparse,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main(bundle,out):
    sys.path.insert(0,str(bundle/'source'))
    from gprme.aggregate import reference,checked,sha
    from gprme.schema import digest,plan
    from gprme.fixed_llm_tuning import write_new
    from gprme.execution_study import ExecutionWorker
    from gprme.execution_evidence import minimal_certificate
    from gprme.native_evaluation import ConventionalBackend
    from gprme.execution_serving import ExecutionPromptCounter
    from gprme.jobs import JobSpec,JobStore
    from transformers import AutoTokenizer
    cfg=checked(reference(bundle/'configuration.json'));matrix=checked(reference(bundle/'matrix.json'))
    protocol=ROOT/'configs/execution_priority_control_v1.json'
    frozen=ROOT/'data/manifests/execution_priority_control_freeze_v1.json';freeze=checked(reference(frozen))
    assert sha(protocol)==freeze['protocol_sha256'] and sha(__file__)==freeze['runner_sha256']
    assert not out.exists();out.mkdir(parents=True)
    class Worker(ExecutionWorker):
        def _backend(self,policy,spec):
            tokenizer=AutoTokenizer.from_pretrained(self.model_path,local_files_only=True,revision=self.execution['tokenizer_revision'])
            counter=ExecutionPromptCounter(tokenizer,policy['genome'],self.execution['tokenizer_revision'],policy['encoding'])
            def decide(context):
                gateway=next((n['id'] for n in context['neighbors'] if n['id'] in context['map']['gateways']),None)
                records=context['observations'];core=minimal_certificate(records,context['tasks'],context['time']);ids=[o['id'] for o in core]
                rest=[o['id'] for o in records if o['id'] not in ids]
                steps=[]
                if gateway and ids:steps.append(('transmit',[gateway,*ids]))
                if gateway and rest:steps.append(('transmit',[gateway,*rest]))
                return plan(context['time'],*(steps or [('wait',[])]),ttl=30)
            return ConventionalBackend(decide,'CLASSICAL',counter,policy['genome'])
    rows=[]
    for row in matrix['rows']:
        if row['controller']=='conventional' and row['variant']=='complete_compact' and row['phase'] in ('primary','generous'):
            row=json.loads(json.dumps(row));row.update(variant='complete_first',controller='conventional_priority')
            row['job']['block']+='|complete_first_priority';rows.append(row)
    write_new(out/'freeze.json',{'schema':'gprme.execution_priority_matrix.v1','protocol':reference(protocol),'declaration':reference(frozen),
        'main_bundle':reference(bundle/'bundle.json'),'rows':rows,'model_calls':0,'created_ns':time.time_ns(),'readout':'Only after the main frozen stage closes.'})
    worker=Worker(cfg,cfg['worker_contract']['model_path'],ROOT);store=JobStore(out/'jobs');results=[]
    for row in rows:
        spec=JobSpec(**dict(row['job'],protocol_hash=digest(freeze)));attempt=store.begin(spec)
        payload,costs=worker.execute_resilience(row,spec,attempt,out/'episodes'/spec.key/attempt,cfg['policies'][row['policy_key']],cfg['world_registry']['worlds'][row['world_id']])
        assert costs['requests']==0;store.finish(spec,attempt,payload,costs);results.append(reference(store.root/spec.key/'result.json'))
        print(json.dumps({'status':'priority_control_closed','closed':len(results),'total':len(rows),'model_calls':0}),flush=True)
    write_new(out/'complete.json',{'status':'all_priority_controls_closed','results':results,'model_calls':0})
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.bundle.resolve(),a.out.resolve())
