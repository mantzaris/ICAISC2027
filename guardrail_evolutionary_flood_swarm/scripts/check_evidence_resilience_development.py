#!/usr/bin/env python3
"""CPU development sweep: physical fixtures only, never model results."""
import argparse,gzip,importlib.util,json,os,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'src'))
from gprme.aggregate import reference,checked
from gprme.fixed_llm_tuning import write_new
from gprme.source_bundle import capture_source
from gprme.evidence_resilience import scenario,policy_genome,world_from_scenario,EvidenceResilienceEngine,REGIMES,forwarding_plan
from gprme.serving import FixtureBackend
spec=importlib.util.spec_from_file_location('development_physical_audit',ROOT/'analysis/audit_evidence_resilience_v1.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

def main(out):
 out=Path(out).resolve();assert ROOT/'work' in out.parents and not out.exists();out.mkdir(parents=True)
 scope=checked(reference(ROOT/'configs/evidence_resilience_v1.json'));capture=capture_source(ROOT,out/'source');rows=[];start=time.monotonic()
 for seed in scope['development_seeds']:
  for regime in REGIMES:
   for arm in ('greedy_coverage','exact_fractional','evidence_sets'):
    record=scenario(seed,regime=regime,loss=scope['world']['loss']);d=out/f'{seed}-{regime}-{arm}';d.mkdir()
    e=EvidenceResilienceEngine(world_from_scenario(record),FixtureBackend(forwarding_plan),scenario_record=record,memory_arm=arm,genome=policy_genome(),journal=d/'ledger.jsonl')
    try:
     metrics=e.run();physical=audit.audit_physical(e.events,e.network.events,e.world,e.genome)
     for name,events in [('events',e.events),('network',e.network.events),('trajectory',e.trajectory)]:
      with gzip.open(d/(name+'.jsonl.gz'),'wt') as stream:
       for event in events:stream.write(json.dumps(event,separators=(',',':'))+'\n')
     result={'seed':seed,'regime':regime,'arm':arm,'world':record,'metrics':metrics,'independent_audit':physical};write_new(d/'result.json',result);rows.append(reference(d/'result.json'))
    finally:e.close()
 joint=[checked(r) for r in rows if checked(r)['arm']=='evidence_sets']
 exercised=sum(r['independent_audit']['counts']['joint_advantage_opportunities']>0 and r['independent_audit']['counts']['record_pressure']>0 for r in joint)
 manifest={'schema':'gprme.resilience_cpu_development.v1','evidence_class':'physical_CPU_fixture_development_not_model_or_heldout_results','source_sha256':capture,'protocol':reference(ROOT/'configs/evidence_resilience_v1.json'),'rows':rows,'episodes':len(rows),'model_calls':0,'joint_mechanism_exercised':exercised,'joint_views':len(joint),'wall_seconds':time.monotonic()-start,'artifact_bytes':sum(p.stat().st_size for p in out.rglob('*') if p.is_file())}
 write_new(out/'manifest.json',manifest);print(json.dumps({k:v for k,v in manifest.items() if k not in ('rows','source_sha256')}))
if __name__=='__main__':
 os.chdir(ROOT);p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();main(a.out)
