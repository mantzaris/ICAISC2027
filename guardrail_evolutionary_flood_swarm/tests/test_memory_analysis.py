"""Independent-audit gates and tamper detection, using only synthetic fixtures."""
from pathlib import Path
from copy import deepcopy
from dataclasses import asdict
import gzip,importlib.util,json,tempfile,types,unittest
from gprme.evidence_memory import transform,support
from gprme.memory_study import diagnostic_fixtures
from gprme.schema import Task,Observation,digest
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('memory_audit_test',ROOT/'analysis/analyze_memory_study_v1.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
def dump(path,rows):
 with gzip.open(path,'wt') as f:
  for row in rows:f.write(json.dumps(row)+'\n')
def readrows(path):
 with gzip.open(path,'rt') as f:return [json.loads(line) for line in f]
class MemoryAuditTests(unittest.TestCase):
 def test_readout_gate_rejects_missing_and_partial_completion(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
   d=Path(tmp);root=d/'measurements';root.mkdir()
   for name,value in [('bundle',{}),('configuration',{'run_root':str(root)}),('matrix',{}),('freeze',{})]:(d/(name+'.json')).write_text(json.dumps(value))
   with self.assertRaisesRegex(AssertionError,'all 72 rows'):audit.analyze(d)
   (root/'study_complete.json').write_text(json.dumps({'status':'all_72_prespecified_rows_closed','results':[]}))
   with self.assertRaisesRegex(AssertionError,'incomplete study'):audit.analyze(d)
 def test_independent_oracle_preserves_source_requirement(self):
  t=asdict(Task('t',0,100,5,5,sources=2,weight=5));a=asdict(Observation('a','s0','h0',20,5,5,.2));copy=deepcopy(a);copy['id']='copy'
  b=deepcopy(a);b.update(id='b',sensor='s1',host='h1')
  self.assertEqual(audit.oracle([a,copy],[t],30,2)[0],0)
  self.assertEqual(audit.oracle([a,b],[t],30,2)[0],5)
  self.assertEqual(audit.oracle([a,b],[t],30,1)[0],0)
 def test_static_suite_is_separate_and_exact(self):
  result=audit.static_diagnostic(diagnostic_fixtures(42,12))
  self.assertEqual(result['evidence_class'],'synthetic_static_memory_views')
  self.assertEqual(len(result['rows']),48)
  for r in result['rows']:
   if r['arm']=='evidence_sets':self.assertEqual(r['complete_task_weight'],r['candidate_optimum_weight'])
 def test_memory_audit_rejects_changed_witness_or_acquisition(self):
  for arm in ('current','no_retrieval','greedy_coverage','evidence_sets'):
   with self.subTest(arm=arm),tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
    d=Path(tmp);t=asdict(Task('t',0,100,5,5,sources=2,weight=5));a=asdict(Observation('a','s0','h0',20,5,5,.2));b=deepcopy(a);b.update(id='b',sensor='s1',host='h1')
    view={'time':30.,'agent':{'id':'a0'},'tasks':[t],'observations':[a,b],'assertions':[],'sent':[]}
    final,r=transform(view,[a,b],arm);r.update(final_ids=[o['id'] for o in final['observations']],final_support=support(final['observations'],[t],30),output_context_sha256=digest(final),selector_wall_seconds=.001)
    raw=[{'server_request':True,'context':final,'prompt_tokens':100,'completion_tokens':10,'queue_inclusive_seconds':1.}]
    events=[dict(kind='observation',time=20.,**o) for o in (a,b)]+[{'kind':'memory_selection','agent':'a0','time':30.,'receipt':r}]
    dump(d/'raw_records.jsonl.gz',raw);dump(d/'events.jsonl.gz',events)
    self.assertEqual(audit.memory_audit(d,types.SimpleNamespace(rows=readrows))['counts']['requests'],1)
    changed=deepcopy(events);changed[-1]['receipt']['candidate_support'][0]['sensor_records']['s0']=['invented']
    dump(d/'events.jsonl.gz',changed)
    with self.assertRaisesRegex(AssertionError,'certificate'):audit.memory_audit(d,types.SimpleNamespace(rows=readrows))
    changed=deepcopy(events);changed[0]['value']=.9;dump(d/'events.jsonl.gz',changed)
    with self.assertRaisesRegex(AssertionError,'trusted acquisition'):audit.memory_audit(d,types.SimpleNamespace(rows=readrows))
if __name__=='__main__':unittest.main()
