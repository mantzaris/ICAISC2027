"""Read-only audit tests; mutate in-memory copies, never the retained draw."""
import ast
import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('independent_panel_auditor',ROOT/'analysis/audit_search_panel_assignment_v2.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


class IndependentPanelAuditTests(unittest.TestCase):
    def setUp(self):
        root=ROOT/'work/search_panel_assignment_v2/draw0'
        self.declaration=audit.read(root/'declaration.json');self.intent=audit.read(root/'intent.json')
        self.bank=audit.read(root/'bank.json');self.assignment=audit.read(root/'assignment.json')

    def check(self):return audit.reconstruct(self.declaration,self.intent,self.bank,self.assignment)

    def test_independent_mt_matches_explicit_integer_core_across_twists(self):
        # _random itself has no implicit module-global Random instance; explicit
        # integer constructors use no entropy. This is not the producer builder.
        import _random
        for seed in (0,1,(1<<255)+123456789):
            actual=audit.IntegerSeedMT(seed);expected=_random.Random(seed)
            self.assertEqual(actual.state_record()[1],list(expected.getstate()))
            self.assertEqual([actual.word() for _ in range(1300)],[expected.getrandbits(32) for _ in range(1300)])
            self.assertEqual(actual.state_record()[1],list(expected.getstate()))

    def test_retained_single_draw_reconstructs_with_entropy_api_disabled(self):
        with patch('os.urandom',side_effect=AssertionError('no entropy acquisition')):
            result=self.check()
        self.assertEqual((result['ordered_choices_verified'],result['named_seeds_verified'],result['model_ranges_verified']),(20,55,35))
        self.assertEqual(result['mt_uint32_words_consumed'],25)
        self.assertEqual(result['sampler_rejected_four_bit_values'],5)
        self.assertEqual(result['unique_selected_worlds'],16)

    def test_complete_retained_artifacts_and_git_are_verified(self):
        with patch('os.urandom',side_effect=AssertionError('no entropy acquisition')):
            result=audit.audit()
        self.assertEqual(result['status'],'passed_independent_artifact_reconstruction')
        self.assertEqual(result['captured_files'],9)
        self.assertEqual(result['audit_performed_panel_draws'],0)

    def test_changed_choice_is_rejected(self):
        self.assignment['ordered_draws'][0]['index']+=1
        with self.assertRaisesRegex(ValueError,'ordered_draws'):self.check()

    def test_changed_rng_state_is_rejected(self):
        self.assignment['rng_after'][1][10]^=1
        with self.assertRaisesRegex(ValueError,'rng_after'):self.check()

    def test_changed_seed_family_is_rejected(self):
        self.assignment['panels']['P0']['parent_selection_seeds']['FULL']+=1
        with self.assertRaisesRegex(ValueError,'panels'):self.check()

    def test_changed_range_is_rejected(self):
        self.assignment['model_seed_ranges'][0][1]+=1
        with self.assertRaisesRegex(ValueError,'model_seed_ranges'):self.check()

    def test_missing_entropy_byte_is_rejected(self):
        self.intent['entropy_hex']=self.intent['entropy_hex'][:-2]
        with self.assertRaisesRegex(ValueError,'exact64-byte'):self.check()

    def test_bank_edit_with_recomputed_manifest_is_rejected(self):
        self.bank['suites']['TRAIN'][0]['seed']+=1
        self.bank['manifest_hash']=audit.digest({k:v for k,v in self.bank.items() if k!='manifest_hash'})
        with self.assertRaisesRegex(ValueError,'train_records_sha256'):self.check()

    def test_scope_metadata_cannot_be_added_to_assignment(self):
        self.assignment['redraws']=0
        with self.assertRaisesRegex(ValueError,'unexpected/missing'):self.check()

    def test_auditor_imports_no_production_or_random_module(self):
        source=Path(audit.__file__).read_text();tree=ast.parse(source)
        imports=[]
        for node in ast.walk(tree):
            if isinstance(node,ast.Import):imports.extend(alias.name for alias in node.names)
            elif isinstance(node,ast.ImportFrom):imports.append(node.module or '')
        self.assertFalse(any(name=='random' or name.startswith('gprme') for name in imports))
        self.assertFalse(any(isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and isinstance(n.func.value,ast.Name) and n.func.value.id=='os' and n.func.attr=='urandom' for n in ast.walk(tree)))


if __name__=='__main__':unittest.main()
