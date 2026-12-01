"""No runtime: full selected-policy identity at the prospective native-v2 gate."""
import copy,unittest
from gprme.native_evaluation import validate_inputs,HOST_REMOVAL_ENGINES
from gprme.schema import digest
import test_native_evaluation as native_fixtures

class NativePolicyIdentityTests(unittest.TestCase):
    def setUp(self):
        self.f=native_fixtures.NativeEvaluationTests(methodName='runTest');self.f.setUp()
        self.f.config.update(schema='selected_native_fidelity_v2',engines=list(HOST_REMOVAL_ENGINES))
        for policy in self.f.selection['policies']:
            clean={k:v for k,v in policy.items() if k!='selection_evidence'}
            receipt={'status':'selected_frozen','selection_split':'VALIDATION','evidence_class':'synthetic_selection_fixture',
                'method':clean['method'],'policy_seed':clean['policy_seed'],'selected_genome_sha256':clean['genome_sha256'],
                'selected_policy':copy.deepcopy(clean),'selected_policy_sha256':digest(clean)}
            policy['selection_evidence']=self.f.ref('v2-'+clean['method']+'.json',receipt)
        self.f.save_inputs()
    def tearDown(self):self.f.tearDown()
    def test_v2_accepts_exact_clean_policy_and_rejects_changed_classical_settings(self):
        _,_,rows=validate_inputs(self.f.config,self.f.root,fixture=True);self.assertEqual(len(rows),8)
        classical=next(p for p in self.f.selection['policies'] if p['method']=='CLASSICAL')
        classical['classical_config']['sample_refresh']=7.;self.f.save_inputs()
        with self.assertRaisesRegex(ValueError,'outer policy differs'):validate_inputs(self.f.config,self.f.root,fixture=True)
    def test_v2_generation_seed_edit_under_same_genome_is_rejected(self):
        self.f.selection['policies'][0]['generation_seed']+=1;self.f.save_inputs()
        with self.assertRaisesRegex(ValueError,'outer policy differs'):validate_inputs(self.f.config,self.f.root,fixture=True)
    def test_v2_missing_full_identity_receipt_is_rejected(self):
        p=self.f.selection['policies'][0];p['selection_evidence']=self.f.ref('old.json',{'status':'selected_frozen','selection_split':'VALIDATION','method':p['method'],'policy_seed':p['policy_seed'],'selected_genome_sha256':p['genome_sha256']});self.f.save_inputs()
        with self.assertRaisesRegex(ValueError,'complete selected-policy'):validate_inputs(self.f.config,self.f.root,fixture=True)
if __name__=='__main__':unittest.main()
