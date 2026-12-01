"""Offline-only sampling binding tests; all generated text is an explicit fixture."""
import io,json,random,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.mutation import ModelMutation
from gprme.mutation_policy import EXPLORATION_REVISION,TrainingFeedbackStore,digest
from gprme.schema import DEFAULT_GENOME,compile_runtime_genome
from gprme.search import Search
from test_search import PANEL,EDGES,evaluation
from test_mutation_policy import SmallTokenizer

class ExplorationTests(unittest.TestCase):
    def adapter(self,root):
        store=TrainingFeedbackStore('private_plan_v4',allow_missing_seed=True,initial_seed_hashes=(digest(DEFAULT_GENOME),))
        return ModelMutation('http://127.0.0.1:8000','fixture','fixture',SmallTokenizer(),'fixture',lambda r:{'gpu_seconds':2,'allocation_basis':'synthetic test'},run_id='exploration',journal_dir=root/'journal',operator_revision=EXPLORATION_REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4',seed=46000)
    def test_exact_offline_sampling_is_in_request_wal_and_search_checkpoint(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);adapter=self.adapter(root);search=Search('FULL',PANEL,EDGES,1,mutation_revision=EXPLORATION_REVISION)
            response=io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':'{"field":"memory","store":"observations","order":"source_diverse","limit":8}'}}],'usage':{'prompt_tokens':300,'completion_tokens':40}}).encode())
            with patch('gprme.mutation.urlopen',return_value=response):search.run(adapter,compile_runtime_genome,lambda *a:evaluation(),1,seed_genome=DEFAULT_GENOME)
            expected={'temperature':1.0,'top_p':1.0,'top_k':-1};row=adapter.raw_records[0]
            self.assertEqual({k:row['request'][k] for k in expected},expected);self.assertEqual(row['request']['seed'],46000)
            self.assertEqual(row['mutation_contract']['sampling'],expected);self.assertEqual(row['operator_snapshot_contract'],adapter.snapshot_contract())
            state=json.loads(json.dumps(search.state_dict()));restored=Search.from_state(state);self.assertEqual(restored.mutation_backend_contract,adapter.snapshot_contract())
            adapter.seed=999
            with patch('gprme.mutation.urlopen') as transport:
                with self.assertRaisesRegex(ValueError,'contract differs'):restored.run(adapter,compile_runtime_genome,lambda *a:evaluation(),1,seed_genome=DEFAULT_GENOME)
            self.assertFalse(transport.called);adapter.close()
            manifest=json.loads((root/'journal/manifest.json').read_text());self.assertEqual(manifest['sampling'],expected)
    def test_sampling_cannot_silently_change_within_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(Path(folder));adapter.sampling['top_p']=.8
            with patch('gprme.mutation.urlopen') as transport:
                with self.assertRaisesRegex(ValueError,'sampling differs'):adapter(DEFAULT_GENOME,0,random.Random(0))
            self.assertFalse(transport.called);adapter.close()

if __name__=='__main__':unittest.main()
