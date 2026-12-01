"""Synthetic panel assignments exercise actual bank joins, never model calls."""
import copy,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.panel_assignment import validate_search_identity
from gprme.orchestration import validate_panel_bank,NeedsInspection
from gprme.search import Search
from gprme.schema import DEFAULT_GENOME
from gprme.mutation_emitter import REVISION
from test_panel_assignment import fixture_assignment,search_identity
import test_orchestration
from test_search import PANEL,EDGES
PROJECT=Path(__file__).resolve().parents[1]

class AssignmentBindingTests(unittest.TestCase):
    def test_explicit_overlay_and_all_rng_streams_bind_real_bank(self):
        with tempfile.TemporaryDirectory(dir=PROJECT/'work') as name:
            root=Path(name);ref,_=fixture_assignment(root);identity,panel=search_identity(root,ref)
            from gprme.banks import ScenarioBank
            bank=ScenarioBank(identity['bank']['path'])
            for world,cfg in panel['worlds'].items():
                cfg.update(seed=bank.scenarios[world][1]['seed'],regime=bank.scenarios[world][1]['regime'])
            wanted=validate_search_identity(identity,panel,fixture=True)
            validate_panel_bank(panel,identity['bank'],suite='TRAIN',policy_seed=3100,registered_panel=wanted['panel'])
            for change in ('parent','mutation','runtime','panel'):
                bad=copy.deepcopy(identity);cfg=copy.deepcopy(panel)
                if change=='parent':bad['parent_selection_seed']+=1
                elif change=='mutation':bad['operator_contract']['seed']+=1
                elif change=='runtime':cfg['worlds'][next(iter(wanted['runtime_generation_seeds']))]['generation_seed']+=1
                else:cfg['panel']['healthy']=cfg['panel']['mixed']
                with self.assertRaises(ValueError):validate_search_identity(bad,cfg,fixture=True)
            with self.assertRaisesRegex(ValueError,'synthetic assignment'):validate_search_identity(identity,panel)
    def test_search_initial_rng_uses_explicit_parent_stream_not_policy_label(self):
        with tempfile.TemporaryDirectory(dir=PROJECT/'work') as name:
            root=Path(name);helper=test_orchestration.OrchestrationTests();c,feedback=helper.coordinator_fixture(root)
            c.identity['parent_selection_seed']=123456;c._budget=lambda:False
            wrong=Search('FULL',PANEL,EDGES,c.identity['policy_seed'],mutation_revision=REVISION)
            with self.assertRaisesRegex(NeedsInspection,'declared seed'):c.run(wrong,feedback,proposal_limit=1,seed_genome=DEFAULT_GENOME)
            right=Search('FULL',PANEL,EDGES,123456,mutation_revision=REVISION)
            with patch('gprme.mutation.urlopen') as model:
                result,_=c.run(right,feedback,proposal_limit=1,seed_genome=DEFAULT_GENOME)
            model.assert_not_called();self.assertEqual(len(result.history),0)

if __name__=='__main__':unittest.main()
