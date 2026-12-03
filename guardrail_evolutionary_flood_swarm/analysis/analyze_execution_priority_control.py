#!/usr/bin/env python3
"""Audit the predeclared descriptive priority control after main-stage closure."""
import argparse,importlib.util,json,sys,hashlib
from pathlib import Path
from statistics import mean
ROOT=Path(__file__).resolve().parents[1]

def read(p):return json.loads(Path(p).read_text())
def sha(p):return hashlib.sha256(Path(p).read_bytes()).hexdigest()
def main(bundle,control,out):
    cfg=read(bundle/'configuration.json');assert (Path(cfg['run_root'])/'study_complete.json').is_file()
    base=read(Path(cfg['run_root'])/'analysis/results.json');assert base['status']=='all_declared_rows_independently_audited'
    spec=importlib.util.spec_from_file_location('frozen_execution_audit',bundle/'analysis/analyze_execution_evidence_v1.py');audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
    sys.path.insert(0,str(bundle/'source'))
    from gprme.jobs import JobSpec
    from gprme.schema import digest
    from gprme.aggregate import checked
    registry=read(control/'freeze.json');declaration=checked(registry['declaration']);checked(registry['main_bundle']);checked(registry['protocol'])
    closure=read(control/'complete.json');assert closure['status']=='all_priority_controls_closed' and len(registry['rows'])==64
    records=[]
    for row in registry['rows']:
        job=JobSpec(**dict(row['job'],protocol_hash=digest(declaration)));p=control/'jobs'/job.key
        result=read(p/'result.json');assert read(p/'complete.json')['result_sha256']==sha(p/'result.json')
        r=audit.audit_row(cfg,row,result,control)
        events=audit.helper.rows(Path(r['directory'])/'events.jsonl.gz')
        receipts=[e['receipt'] for e in events if e['kind']=='resilience_selection'];viewids=receipts[0]['final_ids']
        wires=[e for e in events if e['kind']=='resilience_wire' and e['time']>=12 and e['receiver']=='g0' and e['payload']['kind']=='evidence']
        actual=[o['id'] for e in wires for o in e['payload']['observations']]
        assert len(actual)==len(set(actual)) and set(actual)==set(viewids),'priority control must transmit every selected record exactly once'
        if r['minimal_ids']:
            assert [o['id'] for o in wires[0]['payload']['observations']]==r['minimal_ids'],'complete certificate was not first'
        assert r['costs']['requests']==0
        records.append(r)
    scope=checked(cfg['protocol']);summary={}
    for phase in ('primary','generous'):
        a={str(r['world_seed']):r['completion'] for r in records if r['phase']==phase}
        comparisons={}
        for i,(variant,controller) in enumerate([('complete_compact','conventional'),('certificate_compact','conventional'),('certificate_compact','generative')]):
            b=audit.means(base['records'],phase,variant,controller)
            comparisons[variant+'|'+controller]=audit.paired(a,b,scope,100+i+(phase=='generous')*10)
        summary[phase]={'priority_service':mean(a.values()),'worlds':len(a),'comparisons':comparisons,
            'mean_upload_bytes':mean(r['upload_bytes'] for r in records if r['phase']==phase)}
    value={'schema':'gprme.execution_priority_results.v1','status':'all_64_controls_independently_audited','scope':'Predeclared descriptive control, not a replacement hypothesis.','model_calls':0,'records':records,'summary':summary,
        'main_results_sha256':sha(Path(cfg['run_root'])/'analysis/results.json'),'declaration':registry['declaration'],
        'cpu_seconds':sum(r['costs']['cpu_seconds'] for r in records),'wall_seconds':sum(r['costs']['wall_seconds'] for r in records)}
    out.parent.mkdir(exist_ok=True)
    with out.open('x') as f:json.dump(value,f,indent=2);f.write('\n')
    print(json.dumps({k:value[k] for k in ('status','model_calls','summary')},indent=2))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--bundle',type=Path,required=True);p.add_argument('--control',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();main(a.bundle,a.control,a.out)
