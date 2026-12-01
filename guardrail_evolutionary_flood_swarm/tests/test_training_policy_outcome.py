"""Sealed synthetic policy failures are feedback, never infrastructure retries."""
import json,tempfile,unittest
from pathlib import Path
from gprme.mutation_policy import TrainingFeedbackStore,file_digest
from gprme.schema import DEFAULT_GENOME
from test_mutation_policy import fixture_panel,write
class TrainingPolicyOutcomeTests(unittest.TestCase):
    def test_calibrated_snapshot_and_policy_failure_keep_training_outcome(self):
        with tempfile.TemporaryDirectory() as folder:
            candidate,job=fixture_panel(Path(folder))
            snapshot=json.loads((candidate/'partition/snapshot.json').read_text());snapshot['backend_contract']['backend']={'adapter':'virtual_inference_v1','transport':{'revision':'private_plan_v4'}};write(candidate/'partition/snapshot.json',snapshot)
            metrics=json.loads((candidate/'healthy/metrics.json').read_text());metrics['ordinary_metrics'].update(status='policy_failed',policy_errors=[{'type':'LocalPromptLimit'}]);write(candidate/'healthy/metrics.json',metrics)
            ev=json.loads((candidate/'evaluation.json').read_text())
            for name,artifact in ev['artifacts'].items():artifact.update(sha256=file_digest(candidate/name),bytes=(candidate/name).stat().st_size)
            write(candidate/'evaluation.json',ev);result=json.loads((job/'result.json').read_text());result.update(metrics=ev,outcome='policy_failure',policy_failure={'stages':[{'world':'fixture','kind':'ordinary','policy_errors':1}]});write(job/'result.json',result);write(job/'complete.json',{'job_key':job.name,'result_sha256':file_digest(job/'result.json')})
            store=TrainingFeedbackStore('private_plan_v4');store.register(candidate,job);feedback=store.for_parent(DEFAULT_GENOME)
            self.assertEqual(feedback['records'][0]['policy_error_requests'],1);self.assertEqual(feedback['records'][0]['valid_tasks'],1)
            self.assertEqual(feedback['provenance']['policy_failure'],result['policy_failure'])
            restored=TrainingFeedbackStore.from_state(store.state_dict());self.assertEqual(restored.for_parent(DEFAULT_GENOME),feedback)
if __name__=='__main__':unittest.main()
