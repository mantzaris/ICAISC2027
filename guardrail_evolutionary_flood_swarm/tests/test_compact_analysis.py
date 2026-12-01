import importlib.util,json,tempfile,unittest
from pathlib import Path
from gprme.engine import Engine
from gprme.world import World,Body
from gprme.schema import Task,plan
from gprme.serving import FixtureBackend
from test_compact_evaluation import policies
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('compact_analysis_test',ROOT/'analysis/analyze_compact_study_v1.py');a=importlib.util.module_from_spec(spec);spec.loader.exec_module(a)

class CompactAnalysisTests(unittest.TestCase):
    def test_complete_only_gate_precedes_any_outcome_read(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
            p=Path(tmp);(p/'configuration.json').write_text(json.dumps({'run_root':str(p/'absent')}))
            with self.assertRaisesRegex(AssertionError,'entire compact matrix'):a.analyze(p)
    def test_activity_extension_covers16_and24_without_new_measurement(self):
        for n in (8,16,24):
            with self.subTest(n=n),tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
                world=World(1,[Body('h'+str(i),4+(i%4)*9,17+i//4) for i in range(n)],[Task('t',0,.2,5,5)],horizon=.2)
                e=Engine(world,FixtureBackend(lambda c:plan(c['time'],('wait',[]))),journal=Path(tmp)/'credits.jsonl')
                try:m=e.run()
                finally:e.close()
                record=a.activity(e.events,Path(tmp)/'credits.jsonl',.2,bodies=n)
                self.assertEqual(record['credit_supply'],2*n);self.assertAlmostEqual(record['charged_credit_seconds'],n*.2)
                self.assertAlmostEqual(m['charged_fraction'],record['charged_credit_seconds']/(2*n*.2))
    def test_descriptive_summary_retains_failure_and_does_not_impute_missing(self):
        records=[]
        for i in range(8):
            for key,p in policies().items():
                records.append({'phase':'test','world_id':str(i),'method':p['method'],'policy_seed':p['policy_seed'],
                    'status':'policy_failed' if i==0 else 'completed','completion':.5,'weighted_numerator':1,'weighted_denominator':2,
                    'costs':{'requests':1,'gpu_seconds':2},'structural_violations':0})
        for method in ('FULL','FIXED_LLM','CLASSICAL'):
            for i in range(4):
                records.append({'phase':'transfer','world_id':str(i),'method':method,'policy_seed':3100 if method=='FULL' else 0,'condition':'base','engine':'cpu_reference_v1','bodies':8,
                    'completion':None if i==1 else .5,'weighted_numerator':1,'weighted_denominator':2})
        summary=a.summarize(records)
        self.assertEqual(len(summary['core_table']),6);self.assertTrue(all(x['mean_completion']==.5 for x in summary['core_table']))
        self.assertTrue(all(x['mean_difference']==0 and x['confidence_interval'] is None for x in summary['paired_contrasts']))
        self.assertEqual(len(summary['auxiliary']['transfer']),3)
        for row in summary['auxiliary']['transfer']:
            self.assertEqual((row['declared_rows'],row['available_rows'],row['mean_completion']),(4,3,.5))
        with self.assertRaisesRegex(AssertionError,'complete core'):a.summarize(records[1:])
