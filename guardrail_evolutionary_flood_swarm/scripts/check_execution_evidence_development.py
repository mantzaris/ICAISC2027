#!/usr/bin/env python3
"""CPU development only: exact selector/support and packet-cost dose response."""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.execution_evidence import *
from gprme.evidence_resilience import world_from_scenario,forwarding_plan
from gprme.serving import FixtureBackend,Completion
from gprme.process_backend import AvailableFuture

class DelayedFixture(FixtureBackend):
    def __init__(self,seconds):super().__init__(forwarding_plan);self.seconds=seconds
    def submit(self,context,request_id):
        f=AvailableFuture(context['time']+self.seconds);f.set_result(Completion(canonical(forwarding_plan(context))));return f

def run(out):
    settings={'prefix_loss':.03,'x':{'deadline':40.,'bytes_per_second':2048.,'loss':.03}}
    records=[]
    for seed in range(9140000,9140004):
      for rate in (32,48,64,96,128,256,2048):
       for latency in (0.,2.,4.,6.):
        for selector in ('evidence_sets','minimal_certificate'):
         settings['x']['bytes_per_second']=rate
         w=study_scenario(seed,'host_failure',4,'x',settings)
         e=ExecutionEvidenceEngine(world_from_scenario(w),DelayedFixture(latency),scenario_record=w,selector=selector,genome=study_genome(4))
         m=e.run();e.close()
         r=next(x['receipt'] for x in e.events if x['kind']=='resilience_selection')
         wires={x['message']:x for x in e.events if x['kind']=='resilience_wire' and x['time']>=12 and x['receiver']=='g0'}
         packets=[x for x in e.network.events if x['kind']=='message_queued' and x['message'] in wires]
         records.append({'seed':seed,'rate':rate,'latency':latency,'selector':selector,'completion':m['completion'],
             'joint_ids':r['joint_ids'],'selected_ids':r['final_ids'],'joint_objective':r['joint_objective'],
             'selected_objective':r['selected_objective'],'packets':packets,'completed':e.completed})
    result={'scope':'Synthetic fixed-latency CPU development; zero model calls; not held-out results.',
            'development_seeds':list(range(9140000,9140004)),'records':records}
    Path(out).write_text(json.dumps(result,indent=2)+'\n')
    from statistics import mean
    for rate in (32,48,64,96,128,256,2048):
      print(json.dumps({'rate':rate,**{s:mean(r['completion'] for r in records if r['rate']==rate and r['selector']==s) for s in ('evidence_sets','minimal_certificate')}}))
    print(json.dumps({'records':len(records),'example':records[0:2],'model_calls':0}))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();run(a.out)
