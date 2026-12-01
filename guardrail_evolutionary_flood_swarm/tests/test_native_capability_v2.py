"""CPU-only capability/ref-capture joins; no model or native physics execution."""
import copy,importlib.util,json,tempfile,unittest
from pathlib import Path
from historical_source import historical_root
from unittest.mock import patch
from gprme.native_evaluation import validate_capabilities,reference,document,adapt_world,HOST_REMOVAL_ENGINES
from gprme.fixed_llm_tuning import checksum
from gprme.world import World,Body
from gprme.schema import Task
from dataclasses import asdict
import test_native_evaluation as native_fixtures
ROOT=Path(__file__).resolve().parents[1]

class CapabilityTests(unittest.TestCase):
    def setUp(self):
        self.config=json.loads((ROOT/'configs/selected_native_fidelity_v2.json').read_text());self.bank={'worlds':[{'world':{'host_failure':[2.,'h1']}}]}
        archived=historical_root()/'src/gprme/native_evaluation.py'
        self.assertEqual(checksum(archived),checksum(ROOT/'src/gprme/native_evaluation.py'))
        spec=importlib.util.spec_from_file_location('gprme.historical_native_capability',archived)
        self.historical=importlib.util.module_from_spec(spec);spec.loader.exec_module(self.historical)

    def test_audited_capability_allows_preflight_not_protocol_freeze(self):
        self.historical.validate_capabilities(self.config,self.bank,ROOT)
        # Compact executor amendments do not inherit the old source-bound gate.
        with self.assertRaisesRegex(ValueError,'capability source changed'):
            validate_capabilities(self.config,self.bank,ROOT)
        self.assertIsNone(self.config['frozen_protocol']);self.assertIsNone(self.config['selection_manifest'])
    def test_changed_backend_or_missing_receipt_rejected(self):
        c=copy.deepcopy(self.config);c['backend_identities']['host_removal_gazebo_v4']['host_failure_supported']=False
        with self.assertRaisesRegex(ValueError,'backend differs'):self.historical.validate_capabilities(c,self.bank,ROOT)
        c=copy.deepcopy(self.config);c['host_removal_capability']=None
        with self.assertRaisesRegex(ValueError,'reference required'):validate_capabilities(c,self.bank,ROOT)
    def test_declared_capability_source_change_rejected(self):
        original=checksum
        with patch('gprme.native_evaluation.checksum',side_effect=lambda p:'0'*64 if Path(p).name=='fidelity_gazebo_v4.py' else original(p)):
            with self.assertRaisesRegex(ValueError,'capability source changed'):validate_capabilities(self.config,self.bank,ROOT)
    def test_explicit_v4_factory_and_unknown_engine_rejection(self):
        row={'world':asdict(World(1,[Body('h0',5,5)],[Task('t',0,5,5,5)],host_failure=(2,'h0')))}
        w=adapt_world(row,HOST_REMOVAL_ENGINES[1],ROOT/'scripts/gazebo_world_worker_v4.py')
        self.assertEqual(w.host_failure,(2,'h0'));self.assertEqual(w.native_steps,0)
        with self.assertRaisesRegex(ValueError,'unknown native engine'):adapt_world(row,'unregistered',None)

class AbsoluteCaptureTests(unittest.TestCase):
    def test_original_absolute_references_capture_inside_bundle_and_replay(self):
        fixture=native_fixtures.NativeEvaluationTests(methodName='runTest');fixture.setUp()
        try:
            for policy in fixture.selection['policies']:
                ref=policy['selection_evidence'];ref['path']=str(fixture.root/ref['path'])
            fixture.save_inputs()
            c=fixture.config
            for key in ['selection_manifest','world_manifest']:
                c[key]['path']=str(fixture.root/c[key]['path'])
            cfg=fixture.root/'config-absolute.json';cfg.write_text(json.dumps(c));install=fixture.root/'installation.json';install.write_text('{}')
            before={p:checksum(p) for p in fixture.root.rglob('*') if p.is_file()}
            spec=importlib.util.spec_from_file_location('native_capture_test',ROOT/'scripts/run_native_fidelity.py');module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
            bundle=fixture.root/'captured';manifest=module.prepare(cfg,bundle,install,fixture=True)
            self.assertTrue(manifest['fixture']);self.assertEqual(manifest['model_calls'],0)
            for p,h in before.items():self.assertEqual(checksum(p),h)
            copied=document(bundle/'inputs',c['selection_manifest']);self.assertEqual(copied,fixture.selection)
            for policy in copied['policies']:
                p=reference(bundle/'inputs',policy['selection_evidence']);self.assertIn(bundle/'inputs',p.parents)
            self.assertEqual(module.check_bundle(bundle),manifest)
        finally:fixture.tearDown()
    def test_absolute_reference_cannot_escape_declared_or_captured_origin(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as tmp:
            root=Path(tmp);outside=root/'original.json';outside.write_text('{}');captured=root/'inputs';captured.mkdir()
            ref={'path':str(outside),'sha256':checksum(outside)}
            with self.assertRaisesRegex(ValueError,'outside declared root'):reference(captured,ref)
            (captured/'reference_origin.json').write_text(json.dumps({'schema':'gprme.immutable_input_origin.v1','project_root':str(root/'wrong-origin')}))
            with self.assertRaisesRegex(ValueError,'escapes captured original'):reference(captured,ref)
if __name__=='__main__':unittest.main()
