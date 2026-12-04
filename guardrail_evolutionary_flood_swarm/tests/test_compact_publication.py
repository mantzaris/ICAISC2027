import importlib.util,json,tempfile,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def module(name,path):
 s=importlib.util.spec_from_file_location(name,ROOT/path);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
resource=module('compact_resource_test','analysis/audit_compact_resources_v1.py')
report=module('compact_report_test','manuscript_archive/compact/write_results.py')
class CompactPublicationTests(unittest.TestCase):
 def test_report_refuses_partial_status_before_any_outcome_access(self):
  with self.assertRaisesRegex(ValueError,'complete actual'):report.validate({'status':'running'},None,None)
 def test_no_missing_score_imputation(self):
  with self.assertRaisesRegex(ValueError,'missing'):report.mean([{'completion':None}])
 def test_exact_score_arithmetic(self):
  self.assertEqual(report.mean([{'completion':1/3,'weighted_numerator':1,'weighted_denominator':3},{'completion':2/3,'weighted_numerator':2,'weighted_denominator':3}]),.5)
 def test_resource_census_waits_for_whole_analysis(self):
  with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
   root=Path(tmp);(root/'configuration.json').write_text(json.dumps({'run_root':str(root/'empty')}))
   with self.assertRaisesRegex(ValueError,'complete audited'):resource.audit(root,root/'absent-result.json')
 def check_meter(self,method,counters,energy):
  with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
   p=Path(tmp)/'synthetic-telemetry.jsonl';data=[{'wall_seconds':float(i+1),'total_energy_mj':v,'power_mw':10000,'gpu_uuid':resource.GPU,'memory_used_bytes':100+i} for i,v in enumerate(counters)];p.write_text(''.join(json.dumps(x)+'\n' for x in data))
   return resource.meter({'wall_start':0.,'wall_end':4.,'allocated_gpu_seconds':4.,'energy_method':method,'gpu_energy_joules':energy,'peak_vram_bytes':102},p,'explicit_unit_fixture')
 def test_energy_uses_sample_span_without_extrapolation(self):
  r=self.check_meter('nvml_counter_delta',[1000,2500,4000],3.);self.assertEqual(r['gpu_seconds'],4.);self.assertEqual(r['energy_covered_seconds'],2.);self.assertEqual(r['gpu_energy_joules'],3.)
 def test_counter_reset_rejected(self):
  with self.assertRaisesRegex(ValueError,'reset'):self.check_meter('nvml_counter_delta',[1000,2500,100],0.)
 def test_power_estimate_explicit(self):
  r=self.check_meter('trapezoidal_power_estimate',[None,None,None],20.);self.assertEqual(r['energy_method'],'trapezoidal_power_estimate');self.assertEqual(r['gpu_energy_joules'],20.)
if __name__=='__main__':unittest.main()
