"""CPU-only declaration tests; no synthetic result qualifies live edges."""
import copy
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('descriptor_preparation',ROOT/'scripts/prepare_descriptor_pilot.py')
module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
from gprme.orchestration import NeedsInspection,reference,validate_panel_bank

class DescriptorPreparationTests(unittest.TestCase):
    def test_common_panel_is_disjoint_and_probe_geometry_is_unchanged(self):
        panel=module.read(ROOT/'configs/descriptor_pilot_v1_panel.json')
        bank=validate_panel_bank(panel,reference(ROOT/'configs/descriptor_pilot_v1_bank.json'),
            suite='PILOT',policy_seed=5100,common_bank_reference=reference(ROOT/'configs/development_banks.json'))
        self.assertEqual({r['seed'] for _,r in bank.scenarios.values()},set(range(2500,2504)))
        old=module.read(ROOT/'configs/integration_development.json')['probes']
        def erase_ids(value):
            if isinstance(value,dict):return {k:erase_ids(v) for k,v in value.items() if k!='id'}
            if isinstance(value,list):return [erase_ids(v) for v in value]
            return value
        self.assertEqual(erase_ids(panel['probes']),erase_ids(old))
        self.assertEqual(panel['record_format'],'gzip_members_v1')
        self.assertEqual(panel['execution_contract']['timing_mode'],'measured_wall_clock')
    def test_resource_threshold_reserves_whole_candidate_and_concurrent_growth(self):
        r=module.resource_projection(19,1000,960,10000,10,30*module.GIB)
        self.assertEqual(r['maximum_new_runtime_requests'],14592)
        self.assertEqual(r['candidate_primary_plus_backup_bytes'],8000)
        self.assertEqual(r['gpu_budget_seconds'],36480)
        self.assertEqual(r['minimum_free_bytes'],20*module.GIB+8000+r['concurrent_mappo_growth_allowance_bytes'])
        self.assertEqual(r['batch_required_free_bytes'],20*module.GIB+19*8000+r['concurrent_mappo_growth_allowance_bytes'])
        self.assertTrue(r['storage_launch_admissible'])
        self.assertFalse(module.resource_projection(19,1000,960,10000,10,20*module.GIB)['storage_launch_admissible'])
    def test_edge_declaration_binds_complete_result_without_mutating_launch(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);run=root/'run';(run/'pilot').mkdir(parents=True)
            launch={'run_kind':'descriptor','run_directory':str(run)}
            path=root/'launch.json';path.write_text(json.dumps(launch));before=path.read_bytes()
            result={'status':'completed_actual_descriptor_pilot','identity':launch,'costs':{'unknown':[]},
                'observations':[{'proposal_index':i} for i in module.INDICES]}
            rp=run/'pilot/result.json';rp.write_text(json.dumps(result))
            receipt=module.prepare_edges(path,root/'edge')
            edge=module.read(root/'edge/edge_execution.json')
            self.assertEqual(edge['descriptor_result'],reference(rp));self.assertEqual(path.read_bytes(),before)
            self.assertIn('GPRME_FROZEN_LAUNCH=',receipt['command'])
            self.assertEqual(edge['run_kind'],'freeze-edges')
            result['observations'].pop();rp.write_text(json.dumps(result))
            with self.assertRaisesRegex(NeedsInspection,'complete original'):module.prepare_edges(path,root/'bad')
    def test_prospective_protocol_cannot_filter_duplicates_or_lower_bins(self):
        protocol=module.read(ROOT/'configs/descriptor_pilot_v1_protocol.json')
        self.assertEqual(protocol['eligible_proposal_indices'],module.INDICES)
        self.assertEqual(protocol['bins_per_axis'],6)
        self.assertEqual(protocol['simulated_seconds_per_proposal'],4*180+4*30)
        self.assertEqual(protocol['archives'],{'FULL':['rho','recovery'],'ordinary':['rho','switch']})


class LaunchReceiptTests(unittest.TestCase):
    @staticmethod
    def launcher():
        spec=importlib.util.spec_from_file_location('descriptor_launch',ROOT/'scripts/run_descriptor_search.py')
        value=importlib.util.module_from_spec(spec);spec.loader.exec_module(value);return value
    def test_changed_or_missing_optional_receipt_fails_closed(self):
        launcher=self.launcher()
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            p=Path(folder)/'protocol.json';p.write_text('{"scope":"fixed"}')
            cfg={'protocol':reference(p)};launcher.validate_additional_receipts(cfg)
            p.write_text('{"scope":"changed"}')
            with self.assertRaisesRegex(NeedsInspection,'changed/missing'):launcher.validate_additional_receipts(cfg)
            p.unlink()
            with self.assertRaisesRegex(NeedsInspection,'changed/missing'):launcher.validate_additional_receipts(cfg)
    def test_fresh_insufficient_batch_space_is_retained_and_blocks_dispatch(self):
        from unittest.mock import patch
        from types import SimpleNamespace
        launcher=self.launcher()
        with tempfile.TemporaryDirectory(dir=ROOT/'work') as folder:
            root=Path(folder);r={'gpu_budget_seconds':100,'candidate_reservation_seconds':20,
                'minimum_free_bytes':200,'maximum_new_runtime_requests':96,'batch_required_free_bytes':300}
            p=root/'resources.json';p.write_text(json.dumps(r));cfg={k:r[k] for k in r if k!='batch_required_free_bytes'};cfg['resources']=reference(p)
            with patch('shutil.disk_usage',return_value=SimpleNamespace(free=250)):
                with self.assertRaisesRegex(NeedsInspection,'fresh initial'):launcher.first_dispatch_storage_check(cfg,root)
            receipts=list((root/'verification_receipts').glob('storage-*.json'))
            self.assertEqual(len(receipts),1);row=json.loads(receipts[0].read_text())
            self.assertFalse(row['admitted']);self.assertEqual(row['free_bytes'],250)
            self.assertEqual(row['actual_model_requests_before_check'],0)
            with patch('shutil.disk_usage',return_value=SimpleNamespace(free=350)):
                launcher.first_dispatch_storage_check(cfg,root)
            self.assertEqual(len(list((root/'verification_receipts').glob('storage-*.json'))),2)

if __name__=='__main__':unittest.main()
