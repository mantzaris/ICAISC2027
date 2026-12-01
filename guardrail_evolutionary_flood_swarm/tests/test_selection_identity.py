import copy,tempfile,unittest
from pathlib import Path
from gprme.schema import DEFAULT_GENOME,digest
from gprme.aggregate import reference
from gprme.fixed_llm_tuning import write_new
from gprme.selection_identity import canonical_selected_policy

class IdentityTests(unittest.TestCase):
    def test_provenance_envelope_preserves_clean_deployment_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            policy={'method':'FULL','policy_seed':3100,'generation_seed':71,'genome':copy.deepcopy(DEFAULT_GENOME),'genome_sha256':digest(DEFAULT_GENOME)}
            receipt={'status':'selected_frozen','selection_split':'VALIDATION','evidence_class':'synthetic_selection_fixture',
                'method':'FULL','policy_seed':3100,'selected_policy':policy,'selected_policy_sha256':digest(policy),'selected_genome_sha256':policy['genome_sha256']}
            path=Path(folder)/'receipt.json';write_new(path,receipt);outer={**policy,'selection_evidence':reference(path)}
            self.assertNotEqual(digest(outer),digest(policy))
            self.assertEqual(digest(canonical_selected_policy(outer,fixture=True)),receipt['selected_policy_sha256'])
            bad=copy.deepcopy(outer);bad['generation_seed']+=1
            with self.assertRaisesRegex(ValueError,'outer policy differs'):canonical_selected_policy(bad,fixture=True)
            with self.assertRaisesRegex(ValueError,'evidence lane'):canonical_selected_policy(outer)
if __name__=='__main__':unittest.main()
