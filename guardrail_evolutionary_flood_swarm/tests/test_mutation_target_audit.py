"""Independent closed-pilot reconstruction handles inadmissible actual outputs."""
import importlib.util,json,unittest
from pathlib import Path
from gprme import schema
spec=importlib.util.spec_from_file_location('target_audit',Path(__file__).resolve().parents[1]/'analysis/audit_mutation_target.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)
class TargetAuditTests(unittest.TestCase):
    def test_valid_typed_replacement_preserves_other_fields(self):
        p=schema.DEFAULT_GENOME
        child=audit.reconstruct(p,{'field':'memory','store':'observations','order':'recent','limit':3},'typed','memory:observations',schema,None)
        self.assertEqual({k:v for k,v in p.items() if k!='memory'},{k:v for k,v in child.items() if k!='memory'})
        self.assertEqual(next(v for v in child['memory'] if v['store']=='observations')['limit'],3)
    def test_invalid_raw_and_wrong_target_cannot_become_a_child(self):
        for raw in ('{"field":', '{"field":"memory","field":"triggers"}', {'invalid_mutation':'truncated or token-budget violation'}, {'field':'memory','store':'tasks','order':'recent','limit':3}, {'field':'plan','value':'x'*513}):
            with self.subTest(raw=str(raw)[:40]),self.assertRaises((ValueError,TypeError,KeyError)):
                audit.reconstruct(schema.DEFAULT_GENOME,raw,'typed','memory:observations',schema,None)
        self.assertEqual(audit.delta_field('{'), 'invalid')
    def test_text_family_rejects_valid_typed_delta(self):
        with self.assertRaisesRegex(ValueError,'family'):
            audit.reconstruct(schema.DEFAULT_GENOME,{'field':'memory','store':'observations','order':'recent','limit':3},'text',None,schema,None)
    def test_text_bound_and_parent_identity_are_not_repaired(self):
        p=schema.DEFAULT_GENOME
        with self.assertRaises(ValueError):audit.reconstruct(p,{'field':'plan','value':'x'*513},'text',None,schema,None)
        self.assertEqual(audit.reconstruct(p,{'field':'plan','value':p['plan']},'text',None,schema,None),p)
if __name__=='__main__':unittest.main()
