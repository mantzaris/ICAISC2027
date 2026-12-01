"""Construction tests use an explicit synthetic two-block bank, no real VALIDATION data."""
import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.aggregate import reference,sha
from gprme.schema import digest
from gprme.fixed_llm_tuning import write_new
from gprme.validation_realizations import derive_seed,build_registry,audit_registry,RULE,DOMAIN
from gprme.network import Network
from gprme.native_evaluation import world_from_record


class RealizationTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        package=Path(__file__).resolve().parents[1]/'src/gprme'
        files={p.name:reference(p) for p in package.glob('*.py')}
        source=self.root/'source.json';write_new(source,{'evidence_class':'source_inventory_before_world_construction','source_sha256':{n:r['sha256'] for n,r in files.items()},'files':files})
        bank={'suites':{'VALIDATION':[{'id':'synthetic-A','seed':910001,'bodies':4,'regime':'healthy','horizon':40.},
                                     {'id':'synthetic-B','seed':910002,'bodies':4,'regime':'mixed','horizon':40.}]}}
        bank['manifest_hash']=digest(bank);path=self.root/'bank.json';write_new(path,bank)
        self.declaration={'schema':'gprme.validation_environment_design.v1','status':'reviewed_before_validation_outcomes',
            'rule':RULE,'domain':DOMAIN,'realization_ids':[0,1],'policy_dispatch_authorized':False,'common_bank':reference(path),
            'construction_source':reference(source),'block_order':['synthetic-A','synthetic-B']}
    def tearDown(self):self.tmp.cleanup()
    def test_source_bound_pairs_preserve_all_layout_fields_and_change_network_keys(self):
        bank_before=Path(self.declaration['common_bank']['path']).read_bytes();registry=build_registry(self.declaration,fixture=True)
        self.assertEqual(audit_registry(self.declaration,registry,fixture=True)['paired_blocks'],2)
        self.assertEqual(Path(self.declaration['common_bank']['path']).read_bytes(),bank_before)
        pair=registry['blocks']['synthetic-A'];rows=list(pair['realizations'].values());self.assertNotEqual(rows[0]['world_seed'],rows[1]['world_seed'])
        arrivals=[]
        for r in rows:
            world=world_from_record(r);world.loss=0;world.delay=(.2,1.);net=Network(world)
            net.send('h0','h1',{'fixture':1},.1,10);net.tick(.1,{'h0':(5,5),'h1':(6,5)})
            arrivals.append(net.inflight[0][0])
            restored=copy.deepcopy(r['world']);restored['seed']=pair['base_world']['seed'];self.assertEqual(restored,pair['base_world'])
        self.assertNotEqual(arrivals[0],arrivals[1])
    def test_collision_aborts_before_base_world_construction_without_retry(self):
        with patch('gprme.validation_realizations.derive_seed',return_value={'world_seed':910001}),patch('gprme.validation_realizations.ScenarioBank.world') as construct:
            with self.assertRaisesRegex(ValueError,'collision; no retry'):build_registry(self.declaration,fixture=True)
        construct.assert_not_called()
    def test_changed_runtime_inventory_blocks_before_world_construction(self):
        ref=self.declaration['construction_source'];doc=__import__('json').loads(Path(ref['path']).read_text());doc['source_sha256']['world.py']='0'*64
        Path(ref['path']).write_text(__import__('json').dumps(doc));self.declaration['construction_source']=reference(ref['path'])
        with patch('gprme.validation_realizations.ScenarioBank.world') as construct:
            with self.assertRaisesRegex(ValueError,'source changed'):build_registry(self.declaration,fixture=True)
        construct.assert_not_called()
    def test_tampered_realization_rejected_even_if_scenario_hash_rewritten(self):
        registry=build_registry(self.declaration,fixture=True);r=registry['blocks']['synthetic-A']['realizations']['0'];r['world']['tasks'][0]['weight']+=1;r['scenario_sha256']=digest(r['world'])
        with self.assertRaisesRegex(ValueError,'differ from deterministic'):audit_registry(self.declaration,registry,fixture=True)

if __name__=='__main__':unittest.main()
