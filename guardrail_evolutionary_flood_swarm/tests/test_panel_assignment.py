"""Synthetic fixture-only panel draws; no actual entropy or policy outcomes."""
import copy,json,platform,random,subprocess,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme import panel_assignment as p
ROOT=Path(__file__).resolve().parents[1]

def fixture_declaration(root):
    value=json.loads((ROOT/'configs/search_panel_pairing_v2.json').read_text())
    value.update(evidence_class='synthetic_panel_fixture',output_directory=str(root/'draw'))
    value['source_sha256']={name:p.sha(ROOT/name) for name in value['source_sha256']}
    path=root/'declaration.json';path.write_text(json.dumps(value));return path

def fixture_assignment(root):
    declaration=fixture_declaration(root)
    with patch.object(p.os,'urandom',side_effect=AssertionError('no actual entropy in tests')):
        assignment=p.draw(declaration,fixture_entropy=bytes(range(64)))
    return p.reference(root/'draw/assignment.json'),assignment

def search_identity(root,ref,method='FULL',seed=3100):
    a=p.assignment_for(ref,method,seed,fixture=True)
    rows={row['id']:row for row in p.checked(p.load_assignment(ref,fixture=True)['bank'])['suites']['TRAIN']}
    panel={'panel':a['panel'],'worlds':{w:{**rows[w],'generation_seed':s} for w,s in a['runtime_generation_seeds'].items()}}
    panelpath=root/(method+str(seed)+'-panel.json');panelpath.write_text(json.dumps(panel))
    identity={'method':method,'policy_seed':seed,'bank':p.load_assignment(ref,fixture=True)['bank'],
        'panel_assignment':ref,'panel_draw_id':a['panel_draw_id'],'parent_selection_seed':a['parent_selection_seed'],
        'proposal_limit':64,'panel_configuration':p.reference(panelpath),
        'operator_contract':{'seed':a['mutation_seed'],'target_emitter':{'seed':a['emitter_seed']}}}
    return identity,panel

class PanelAssignmentTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory(dir=ROOT/'work');self.root=Path(self.temp.name)
    def tearDown(self):self.temp.cleanup()
    def test_overlay_replays_without_changing_bank_or_drawing_entropy(self):
        before=p.sha(ROOT/'configs/development_banks.json');ref,value=fixture_assignment(self.root)
        with patch.object(p.os,'urandom',side_effect=AssertionError('replay acquired entropy')):
            self.assertEqual(p.replay(self.root/'draw'),value)
        self.assertEqual(before,p.sha(ROOT/'configs/development_banks.json'))
        self.assertEqual(len(value['ordered_draws']),20);self.assertEqual(len(value['panels']),5)
        self.assertEqual(value['independent_search_units'],5)
    def test_shared_panels_runtime_emitter_and_distinct_method_streams(self):
        ref,_=fixture_assignment(self.root)
        a=p.assignment_for(ref,'FULL',3100,fixture=True);b=p.assignment_for(ref,'ORDINARY_QD',3100,fixture=True)
        for key in ('panel','emitter_seed','runtime_generation_seeds','panel_draw_id'):self.assertEqual(a[key],b[key])
        for key in ('parent_selection_seed','mutation_seed'):self.assertNotEqual(a[key],b[key])
        identity,panel=search_identity(self.root,ref);p.validate_search_identity(identity,panel,fixture=True)
        for key in ('parent_selection_seed','panel_draw_id'):
            changed=copy.deepcopy(identity);changed[key]=0
            with self.assertRaises(ValueError):p.validate_search_identity(changed,panel,fixture=True)
        changed=copy.deepcopy(identity);changed['operator_contract']['seed']+=1
        with self.assertRaisesRegex(ValueError,'mutation/emitter'):p.validate_search_identity(changed,panel,fixture=True)
        changed=copy.deepcopy(panel);next(iter(changed['worlds'].values()))['generation_seed']+=1
        with self.assertRaisesRegex(ValueError,'runtime common'):p.validate_search_identity(identity,changed,fixture=True)
    def test_claimed_output_never_redraws_or_accepts_substitute_entropy(self):
        declaration=fixture_declaration(self.root);p.draw(declaration,fixture_entropy=bytes(range(64)))
        original=(self.root/'draw/intent.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'already claimed'):p.draw(declaration,fixture_entropy=b'z'*64)
        self.assertEqual(original,(self.root/'draw/intent.json').read_bytes())
    def test_failure_after_intent_replays_same_assignment(self):
        declaration=fixture_declaration(self.root)
        original=p.write_new
        def fail_result(path,value):
            if Path(path).name=='assignment.json':raise OSError('synthetic crash after intent')
            return original(path,value)
        with patch.object(p,'write_new',side_effect=fail_result):
            with self.assertRaises(OSError):p.draw(declaration,fixture_entropy=bytes(range(64)))
        with patch.object(p.os,'urandom',side_effect=AssertionError('replacement entropy')):
            value=p.replay(self.root/'draw')
        self.assertEqual(value['panel_master_hex'],bytes(range(32)).hex())
    def test_failure_before_durable_intent_stays_unresolved(self):
        declaration=fixture_declaration(self.root);original=p.write_new
        def fail_intent(path,value):
            if Path(path).name=='intent.json':raise OSError('synthetic uncertain entropy persistence')
            return original(path,value)
        with patch.object(p,'write_new',side_effect=fail_intent):
            with self.assertRaises(OSError):p.draw(declaration,fixture_entropy=bytes(range(64)))
        with self.assertRaisesRegex(ValueError,'no durable intent'):p.replay(self.root/'draw')
        with self.assertRaisesRegex(ValueError,'already claimed'):p.draw(declaration,fixture_entropy=bytes(range(64)))
    def test_tampered_result_and_source_fail_independent_replay(self):
        ref,value=fixture_assignment(self.root);path=Path(ref['path']);value['panels']['P0']['emitter_seed']+=1;path.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'existing assignment differs'):p.load_assignment(p.reference(path),fixture=True)
        source=self.root/'draw/source/src/gprme/panel_assignment.py';source.write_text('changed')
        with self.assertRaisesRegex(ValueError,'captured draw code'):p.replay(self.root/'draw')
    def test_actual_lane_refuses_synthetic_and_uncommitted_inputs(self):
        ref,_=fixture_assignment(self.root)
        with self.assertRaisesRegex(ValueError,'synthetic assignment'):p.load_assignment(ref)
        other=self.root/'other';other.mkdir();declaration=fixture_declaration(other);value=p.read(declaration);value['evidence_class']='prospective_randomized_assignment';declaration.write_text(json.dumps(value))
        with patch.object(p.os,'urandom',side_effect=AssertionError('unreviewed entropy')):
            with self.assertRaisesRegex(ValueError,'fixture API'):p.draw(declaration,fixture_entropy=b'x'*64)
            with self.assertRaises(Exception):p.draw(declaration)
        self.assertFalse((other/'draw').exists())
    def test_complete_panel_duplicates_are_allowed_not_filtered(self):
        declaration=p.read(fixture_declaration(self.root));intent={'schema':'gprme.panel_draw_intent.v2','declaration_sha256':p.digest(declaration),
            'evidence_class':'synthetic_panel_fixture','entropy_provider':'explicit_synthetic_fixture','entropy_hex':bytes(range(64)).hex(),'source_commit':None}
        class RepeatingFixture:
            def __init__(self,*args):pass
            def choice(self,values):return values[0]
            def getstate(self):return (3,(),None)
        with patch.object(p.random,'Random',RepeatingFixture):value=p.derive(declaration,intent)
        self.assertEqual(len({p.digest(x['panel']) for x in value['panels'].values()}),1)
        self.assertEqual(value['independent_search_units'],5)
    def test_executing_replay_source_and_read_only_seal_are_bound(self):
        ref,_=fixture_assignment(self.root);original=p.sha
        def changed_executing_source(path):
            return '0'*64 if Path(path).resolve()==Path(p.__file__).resolve() else original(path)
        with patch.object(p,'sha',side_effect=changed_executing_source):
            with self.assertRaisesRegex(ValueError,'executing panel implementation'):p.replay(self.root/'draw')
        Path(ref['path']).unlink()
        with self.assertRaisesRegex(ValueError,'existing seal'):p.replay(self.root/'draw',create_missing=False)
        self.assertFalse(Path(ref['path']).exists())
        with self.assertRaises(ValueError):p.load_assignment(ref,fixture=True)
        self.assertFalse(Path(ref['path']).exists())
        p.replay(self.root/'draw');self.assertTrue(Path(ref['path']).is_file())

    def test_archived_package_blocks_regular_package_shadowing(self):
        ref,value=fixture_assignment(self.root)
        archive=self.root/'draw/source/src'
        shadow=self.root/'shadow';(shadow/'gprme').mkdir(parents=True)
        (shadow/'gprme/__init__.py').write_text("raise AssertionError('current package shadowed archive')\n")
        script="import sys; from pathlib import Path; sys.path[:0]=[sys.argv[1],sys.argv[2]]; import gprme.panel_assignment as p; assert Path(p.__file__).resolve()==Path(sys.argv[1])/'gprme/panel_assignment.py'; assert p.replay(sys.argv[3],create_missing=False)['evidence_class']=='synthetic_panel_fixture'"
        subprocess.run([sys.executable,'-I','-B','-c',script,str(archive),str(shadow),str(self.root/'draw')],check=True,capture_output=True,text=True)
        (archive/'gprme/__init__.py').write_text('changed package anchor\n')
        with self.assertRaisesRegex(ValueError,'package anchor'):p.replay(self.root/'draw')

    def test_changed_declared_source_fails_before_claim(self):
        declaration=fixture_declaration(self.root);value=p.read(declaration);value['source_sha256']['src/gprme/panel_assignment.py']='0'*64;declaration.write_text(json.dumps(value))
        with self.assertRaisesRegex(ValueError,'executing panel implementation'):p.draw(declaration,fixture_entropy=bytes(range(64)))
        self.assertFalse((self.root/'draw').exists())
if __name__=='__main__':unittest.main()
