"""Prospective matrix, independent inference units and closed evidence checks."""
from collections import Counter
from copy import deepcopy
from dataclasses import asdict
import importlib.util,json,tempfile,unittest
from pathlib import Path
from gprme.aggregate import reference,checked
from gprme.schema import digest
from gprme.jobs import JobSpec
from gprme.serving import FixtureBackend
from gprme.evidence_resilience import forwarding_plan,policy_genome,scenario
from gprme.resilience_study import inputs,matrix,validate_freeze,ResilienceWorker
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('resilience_readout',ROOT/'analysis/analyze_evidence_resilience_v1.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)

def config(stage):
 ref=reference(ROOT/'configs/evidence_resilience_v1.json');worlds,policies=inputs(checked(ref),stage)
 return {'stage':stage,'protocol':ref,'world_registry':worlds,'policies':policies,'source_commit':'fixture','worker_contract':{'execution':{'model_revision':'m','tokenizer_revision':'t'}}}

class ResilienceStudyTests(unittest.TestCase):
 def test_matrix_counts_pairing_and_balanced_order(self):
  for stage,n,g in [('pilot',54,54),('evaluation',2328,1692)]:
   cfg=config(stage);rows=matrix(cfg)['rows'];self.assertEqual(len(rows),n)
   self.assertEqual(sum(r['controller']=='generative' for r in rows),g)
   self.assertEqual(rows,matrix(cfg)['rows'])
   for block in {r['block_index'] for r in rows}:
    group=[r for r in rows if r['block_index']==block]
    self.assertEqual(len({r['job']['generation_seed'] for r in group}),1)
    self.assertEqual(len({r['world_id'] for r in group}),1)
   primary=[r for r in rows if r['phase']=='primary' and r['controller']=='generative']
   for arm in {r['condition'] for r in primary}:
    counts=Counter(r['position_in_block'] for r in primary if r['condition']==arm)
    self.assertLessEqual(max(counts.values())-min(counts.values()),1)
 def test_freeze_rejects_changed_rows(self):
  cfg=config('pilot');rows=matrix(cfg);f={'schema':'gprme.resilience_freeze.v1','status':'FROZEN','configuration_sha256':digest(cfg),'matrix_sha256':digest(rows)};f['protocol_hash']=digest(f)
  validate_freeze(cfg,f,rows);rows['rows'][0]['condition']='no_retrieval'
  with self.assertRaises(ValueError):validate_freeze(cfg,f,rows)
 def test_complete_only_readout_gate(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
   d=Path(tmp);root=d/'measurements';root.mkdir()
   for key,value in [('bundle',{}),('configuration',{'run_root':str(root)}),('matrix',{'rows':[{}]}),('freeze',{})]:(d/(key+'.json')).write_text(json.dumps(value))
   with self.assertRaisesRegex(AssertionError,'entire declared stage'):audit.analyze(d)
   (root/'study_complete.json').write_text(json.dumps({'status':'all_prespecified_rows_closed','results':[]}))
   with self.assertRaisesRegex(AssertionError,'incomplete stage'):audit.analyze(d)
 def test_repeats_are_averaged_before_world_bootstrap(self):
  records=[{'world_seed':1,'completion':0.} for _ in range(12)]+[{'world_seed':2,'completion':1.}]
  a=audit.means(records,lambda r:True);self.assertEqual(a,{'1':0.,'2':1.})
  r=audit.paired(a,{'1':0.,'2':0.},{'bootstrap_seed':7,'bootstrap_draws':20000})
  self.assertEqual(r['mean'],.5);self.assertEqual(len(r['worlds']),2)
 def test_secondary_factorial_and_controller_comparisons(self):
  cfg=config('evaluation');rows=matrix(cfg)['rows'];records=[]
  values={'current':.4,'observations_only':.3,'no_observations':.2,'no_retrieval':0.,'greedy_coverage':.3,'exact_fractional':.3,'evidence_sets':.5}
  for row in rows:
   world=cfg['world_registry']['worlds'][row['world_id']]
   value=values[row['condition']]+(.1 if row['controller']=='conventional' else 0.)
   if row['phase']=='nonbinding':value=.8
   if row['phase']=='no_sharing':value=0.
   records.append(dict(row,regime=world['regime'],completion=value,costs={'requests':int(row['controller']=='generative')},counts={'joint_advantage_opportunities':1,'record_pressure':1,'two_source_complete_candidates':int(row['phase']!='no_sharing')},final_selected_ids=[],completed_two_source_tasks=0))
  r=audit.summarize(records,checked(cfg['protocol']),'evaluation')
  self.assertAlmostEqual(r['secondary_contrasts']['factorial_interaction']['mean'],-.1)
  self.assertAlmostEqual(r['secondary_contrasts']['generative_minus_conventional_evidence_sets']['mean'],-.1)
  self.assertTrue(r['hypothesis_decisions']['H1_supported']);self.assertTrue(r['hypothesis_decisions']['H3_supported'])
 def test_full_fixture_worker_and_independent_row_audit(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
   root=Path(tmp);cfg=config('pilot');world=scenario(9130001,loss=0.);genome=policy_genome()
   policy={'method':'CLASSICAL','policy_seed':0,'genome':genome,'genome_sha256':digest(genome)}
   cfg['policies']={'fixture':policy};cfg['world_registry']={'worlds':{world['id']:world}}
   row={'phase':'fixture','world_id':world['id'],'world_seed':9130001,'condition':'evidence_sets','controller':'conventional','policy_key':'fixture','generation_repeat':0}
   def make(policy):
    b=FixtureBackend(forwarding_plan);b.name='CLASSICAL';b.genome=policy['genome'];b.context_token_counter=None;return b
   worker=ResilienceWorker(cfg,'fixture',ROOT,fixture=True,backend_factory=make)
   spec=JobSpec('CLASSICAL','FIXTURE','fixture',0,0,1,'cpu_reference_v1','conventional_reference',policy['genome_sha256'],'f','m','t','f')
   payload,cost=worker.execute_resilience(row,spec,'a',root/'episode',policy,world)
   result={'job_key':spec.key,'metrics':payload,'costs':cost};jobdir=root/'jobs'/spec.key;jobdir.mkdir(parents=True);(jobdir/'result.json').write_text(json.dumps(result))
   independent=audit.audit_row(cfg,row,result,root)
   self.assertEqual(independent['completion'],.4);self.assertEqual(independent['costs']['requests'],0)
