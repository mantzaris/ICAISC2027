"""Explicit matched-search factors, never matching by coincident seed numbers."""
import copy,json,tempfile,unittest
from pathlib import Path
from gprme.aggregate import validate_replicate_factors,matched_policy_pairs,compare_replicate_factors,validate_deployment_policies,reference
from test_panel_assignment import fixture_assignment,search_identity,ROOT

class ReplicateFactorTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'work');self.root=Path(self.temp.name)
        ref,assignment=fixture_assignment(self.root)
        methods={};factors={}
        for method in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION'):
            methods[method]={'policy_seeds':list(range(3100,3105)),'genomes':{str(s):'a'*64 for s in range(3100,3105)}}
            identities={};receipts={}
            for seed in range(3100,3105):
                identity,panel=search_identity(self.root,ref,method,seed)
                ip=self.root/(method+str(seed)+'-identity.json');ip.write_text(json.dumps(identity));identities[str(seed)]=reference(ip)
                receipt={'status':'selected_frozen','selection_split':'VALIDATION','method':method,'policy_seed':seed,
                    'selected_genome_sha256':'a'*64,'search_identity':reference(ip)}
                rp=self.root/(method+str(seed)+'-selected.json');rp.write_text(json.dumps(receipt));receipts[str(seed)]=reference(rp)
            factors[method]={'factor_id':'search_panel_draw','levels':{k:v['policy_seed'] for k,v in assignment['panels'].items()},'search_identities':identities,'selection_receipts':receipts}
        for method in ('MAPPO','FIXED_LLM','CLASSICAL'):
            seeds=[0] if method=='CLASSICAL' else list(range(3100,3105))
            methods[method]={'policy_seeds':seeds,'genomes':{str(s):'b'*64 for s in seeds}}
            factors[method]={'factor_id':('deterministic:' if method=='CLASSICAL' else 'independent:')+method,
                'levels':{'configuration':0} if method=='CLASSICAL' else {'seed:'+str(s):s for s in seeds}}
        self.matrix={'methods':methods,'replicate_factors':{'schema':'gprme.replicate_factors.v2','conditioning':'fixed_train_and_validation_banks','panel_assignment':ref,'methods':factors}}
    def tearDown(self):self.temp.cleanup()
    def test_actual_draw_factor_pairs_search_only_despite_equal_numeric_ids(self):
        validate_replicate_factors(self.matrix,fixture=True)
        self.assertEqual(matched_policy_pairs(self.matrix,'FULL','ORDINARY_QD'),[(s,s) for s in range(3100,3105)])
        self.assertIsNone(matched_policy_pairs(self.matrix,'FULL','MAPPO'))
        self.assertIsNone(matched_policy_pairs(self.matrix,'MAPPO','FIXED_LLM'))
        self.assertIsNone(matched_policy_pairs(self.matrix,'FULL','CLASSICAL'))
        validation=copy.deepcopy(self.matrix);del validation['methods']['FULL'];del validation['replicate_factors']['methods']['FULL']
        validate_replicate_factors(validation,fixture=True);compare_replicate_factors(self.matrix,validation)
    def test_missing_mapping_actual_lane_and_synthetic_qualification_fail(self):
        with self.assertRaisesRegex(ValueError,'explicit replicate-factor'):validate_replicate_factors({'methods':{}})
        with self.assertRaisesRegex(ValueError,'synthetic assignment'):validate_replicate_factors(self.matrix)
    def test_wrong_or_missing_matched_level_and_false_baseline_pairing_fail(self):
        for kind in ('missing','changed','baseline'):
            matrix=copy.deepcopy(self.matrix)
            if kind=='missing':del matrix['replicate_factors']['methods']['FULL']['levels']['P0']
            elif kind=='changed':matrix['replicate_factors']['methods']['FULL']['levels']['P0']=3101
            else:matrix['replicate_factors']['methods']['MAPPO']['factor_id']='search_panel_draw'
            with self.assertRaises(ValueError):validate_replicate_factors(matrix,fixture=True)
    def test_selected_genome_must_belong_to_exact_search_identity(self):
        matrix=copy.deepcopy(self.matrix);matrix['methods']['FULL']['genomes']['3100']='c'*64
        with self.assertRaisesRegex(ValueError,'selected genome'):validate_replicate_factors(matrix,fixture=True)
        matrix=copy.deepcopy(self.matrix);matrix['replicate_factors']['methods']['FULL']['search_identities']['3100']=matrix['replicate_factors']['methods']['FULL']['search_identities']['3101']
        with self.assertRaisesRegex(ValueError,'search identity'):validate_replicate_factors(matrix,fixture=True)
    def test_same_named_world_with_changed_exogenous_seed_is_rejected(self):
        matrix=copy.deepcopy(self.matrix);r=matrix['replicate_factors']['methods']['FULL']['search_identities']['3100'];ip=Path(r['path']);identity=json.loads(ip.read_text())
        pp=Path(identity['panel_configuration']['path']);panel=json.loads(pp.read_text());next(iter(panel['worlds'].values()))['seed']+=1;pp.write_text(json.dumps(panel))
        identity['panel_configuration']=reference(pp);ip.write_text(json.dumps(identity));matrix['replicate_factors']['methods']['FULL']['search_identities']['3100']=reference(ip)
        with self.assertRaisesRegex(ValueError,'immutable bank'):validate_replicate_factors(matrix,fixture=True)
    def test_full_policy_identity_required_and_selected_receipt_joined(self):
        definition=self.matrix['methods']['FULL']
        with self.assertRaisesRegex(ValueError,'complete deployment policy'):validate_deployment_policies(definition)
        definition['deployment_policy_sha256']={str(s):'c'*64 for s in definition['policy_seeds']}
        with self.assertRaisesRegex(ValueError,'selected deployment policy'):validate_replicate_factors(self.matrix,fixture=True)
        for seed,ref in self.matrix['replicate_factors']['methods']['FULL']['selection_receipts'].items():
            path=Path(ref['path']);selected=json.loads(path.read_text());selected['selected_policy_sha256']='c'*64;path.write_text(json.dumps(selected))
            self.matrix['replicate_factors']['methods']['FULL']['selection_receipts'][seed]=reference(path)
        validate_replicate_factors(self.matrix,fixture=True)
        del definition['deployment_policy_sha256']['3100']
        with self.assertRaisesRegex(ValueError,'per-seed deployment'):validate_replicate_factors(self.matrix,fixture=True)

    def test_validation_test_pairing_contract_cannot_change(self):
        validation=copy.deepcopy(self.matrix);validation['replicate_factors']['methods']['MAPPO']['levels']={'fake':3100}
        with self.assertRaisesRegex(ValueError,'replicate lineage'):compare_replicate_factors(self.matrix,validation)
if __name__=='__main__':unittest.main()
