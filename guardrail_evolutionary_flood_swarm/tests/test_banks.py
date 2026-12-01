import json
from pathlib import Path
import tempfile
import unittest
from gprme.banks import ScenarioBank
from gprme.schema import digest
PROJECT=Path(__file__).resolve().parents[1]
class BankTests(unittest.TestCase):
    def test_balanced_identical_fixed_panels_and_disjoint_development(self):
        bank=ScenarioBank(PROJECT/'configs/development_banks.json')
        self.assertEqual(len(bank.document['suites']['TRAIN']),48)
        self.assertEqual(len(bank.document['suites']['VALIDATION']),12)
        for seed in bank.document['policy_seeds']:
            p=bank.training_panel(seed);self.assertEqual(len(set(p.values())),4)
            self.assertEqual(p,bank.training_panel(seed))
            for identifier in p.values():self.assertEqual(len(bank.world(identifier).tasks),16)
    def test_overlap_and_test_access_fail_closed(self):
        doc=json.loads((PROJECT/'configs/development_banks.json').read_text())
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/'bank.json'
            doc['suites']['TEST']=[{'id':'heldout','seed':99999,'regime':'healthy'}]
            doc['manifest_hash']=digest({k:v for k,v in doc.items() if k!='manifest_hash'})
            path.write_text(json.dumps(doc));bank=ScenarioBank(path)
            with self.assertRaises(ValueError):bank.world('heldout')
            doc['suites']['TEST'][0]['seed']=2300
            doc['manifest_hash']=digest({k:v for k,v in doc.items() if k!='manifest_hash'})
            path.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):ScenarioBank(path)
if __name__=='__main__':unittest.main()
