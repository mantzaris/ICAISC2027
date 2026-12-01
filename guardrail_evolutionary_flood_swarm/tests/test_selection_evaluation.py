"""Synthetic engine/worker integration only: zero model or validation data."""
import copy,json,tempfile,unittest
from pathlib import Path
from dataclasses import asdict
from unittest.mock import patch
from gprme.schema import DEFAULT_GENOME,Task,digest
from gprme.world import World,Body
from gprme.serving import FixtureBackend
from gprme.selection import canonical_world,ValidationAttemptError
from gprme.selection_evaluation import ValidationWorker
from gprme.aggregate import reference,sha
from gprme.fixed_llm_tuning import write_new
from gprme.jobs import JobSpec


def wait_plan(context):return {'expires':context['time']+60,'requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait'}
def backend(policy):return FixtureBackend(wait_plan,delay=.4)


class WorkerTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.config={'worker_contract':{'execution':{},'fixture':'actual synthetic Engine and immutable journal test'}}
        self.policy={'method':'FULL','policy_seed':7,'genome':copy.deepcopy(DEFAULT_GENOME),'genome_sha256':digest(DEFAULT_GENOME),'generation_seed':12}
        self.spec=JobSpec('FULL','VALIDATION','synthetic-fixture',0,7,12,'fixture','fixture',digest(DEFAULT_GENOME),'protocol','model','tokenizer','fixture')
        self.world=canonical_world(World(900004,[Body('h0',5,20),Body('h1',7,20)],[Task('ordinary-fixture',0,32,5,20)],horizon=32,loss=0,delay=(.4,.4)))
        self.probe={'id':'synthetic-cut','source_block':self.spec.block,'realization':0,'snapshot_time':.2,'cut_x':12,
                    'tasks':[asdict(Task('fresh-fixture',1,25,6,20))]}
        self.config['fresh_probe_registry']={'path':'fixture','sha256':'fixture'}
        self.worker=ValidationWorker(self.config,'fixture',self.root,fixture=True,backend_factory=backend)
    def tearDown(self):self.tmp.cleanup()
    def test_parent_journal_is_immutable_and_branch_inherits_without_resubmission(self):
        row={'job':asdict(self.spec),'policy_key':['FULL',7,digest(DEFAULT_GENOME)],'world_key':[self.spec.block,0]}
        out=self.root/'ordinary'
        with patch('gprme.evidence.os.fsync'):
            metrics,cost=self.worker.execute(row,self.spec,'one',out,self.policy,{'world':self.world},{'fixture':'bound'}, {'probes':[self.probe]})
            parent_hash=sha(out/'inference_journal.jsonl');result=self.root/'parent_result.json';write_new(result,{'fixture':'sealed separately'})
            pjob=asdict(self.spec);pjob['block']='fresh-probe::synthetic-cut';pspec=JobSpec(**pjob)
            prower={'job':pjob,'policy_key':row['policy_key'],'probe':self.probe,'parent_row':row}
            payload,pcost=self.worker.execute_probe(prower,pspec,'two',self.root/'probe',self.policy,out,reference(result))
        self.assertEqual(sha(out/'inference_journal.jsonl'),parent_hash)
        self.assertEqual(cost['requests'],0);self.assertEqual(pcost['requests'],0)
        self.assertEqual(payload['metrics']['fresh_probe']['ordinary_tasks_preserved'],['ordinary-fixture'])
        self.assertEqual(payload['metrics']['fresh_probe']['probe_task_ids'],['fresh-fixture'])
        settled=json.loads((self.root/'probe/settlement.json').read_text());self.assertTrue(settled['request_evidence_reconciliation']['complete'])
        inherited=settled['pending_inference']['inherited'];self.assertEqual(len(inherited),2)
        self.assertTrue(all(ticket.startswith('validation:') for ticket in inherited))
        child=(self.root/'probe/inference_journal.jsonl').read_bytes();self.assertTrue(child.startswith((out/'inference_journal.jsonl').read_bytes()))
    def test_unknown_dispatch_is_charged_and_never_sealed_as_zero(self):
        class Unknown(FixtureBackend):
            def close(self):
                self.lifecycle_records.append({'event':'submitted','request_id':'fixture-missing'})
                self.lifecycle_records.append({'event':'dispatch_intent','request_id':'fixture-missing'})
                raise OSError('synthetic loss after intent')
        worker=ValidationWorker(self.config,'fixture',self.root,fixture=True,backend_factory=lambda p:Unknown(wait_plan))
        w=copy.deepcopy(self.world);w['horizon']=.1
        with self.assertRaises(ValidationAttemptError) as raised:
            worker.execute({},self.spec,'one',self.root/'unknown',self.policy,{'world':w},{}, {'probes':[]})
        self.assertEqual(raised.exception.costs['requests'],1);self.assertEqual(raised.exception.classification,'infrastructure_failed')
        self.assertFalse((self.root/'unknown/metrics.json').exists())
        settlement=json.loads((self.root/'unknown/settlement.json').read_text())
        self.assertFalse(settlement['request_evidence_reconciliation']['complete'])
        self.assertIn('fixture-missing',settlement['unknown_usage_request_ids'])
    def test_programming_failure_retains_cost_and_classification(self):
        worker=ValidationWorker(self.config,'fixture',self.root,fixture=True,backend_factory=lambda p:(_ for _ in ()).throw(ValueError('bad implementation')))
        with self.assertRaises(ValidationAttemptError) as raised:
            worker.execute({},self.spec,'one',self.root/'failure',self.policy,{'world':self.world},{},{'probes':[]})
        self.assertEqual(raised.exception.classification,'execution_failed');self.assertEqual(raised.exception.costs['requests'],0)
        self.assertTrue((self.root/'failure/settlement.json').exists())

if __name__=='__main__':unittest.main()

class CleanupTests(unittest.TestCase):
    def fixture(self,root):
        config={'worker_contract':{'execution':{},'fixture':'cleanup failure test'}}
        policy={'method':'FULL','policy_seed':7,'genome':copy.deepcopy(DEFAULT_GENOME),'genome_sha256':digest(DEFAULT_GENOME),'generation_seed':12}
        spec=JobSpec('FULL','VALIDATION','synthetic-fixture',0,7,12,'fixture','fixture',digest(DEFAULT_GENOME),'protocol','model','tokenizer','fixture')
        world=canonical_world(World(900005,[Body('h0',5,20)],[Task('fixture',0,1,5,20)],horizon=.1))
        return config,policy,spec,world
    def test_verifier_failure_still_closes_all_sinks_and_preserves_known_request(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);config,policy,spec,world=self.fixture(root)
            class Evidence(FixtureBackend):
                def close(self):
                    self.lifecycle_records.append({'event':'submitted','request_id':'known-fixture'})
                    self.lifecycle_records.append({'event':'dispatch_intent','request_id':'known-fixture'})
                    self.raw_records.append({'request_id':'known-fixture','server_request':True,'prompt_tokens':7,'completion_tokens':3})
            raw=Evidence(wait_plan);worker=ValidationWorker(config,'fixture',root,fixture=True,backend_factory=lambda p:raw)
            with patch('gprme.selection_evaluation.reconcile_request_evidence',side_effect=ValueError('synthetic verifier bug')):
                with self.assertRaises(ValidationAttemptError) as raised:worker.execute({},spec,'one',root/'run',policy,{'world':world},{},{'probes':[]})
            self.assertEqual(raised.exception.costs['requests'],1);self.assertEqual(raised.exception.costs['input_tokens'],7)
            self.assertTrue(raw.raw_records.stream.closed);self.assertTrue(raw.lifecycle_records.stream.closed)
            from gprme.inference_journal import CompletionJournal
            journal=CompletionJournal(root/'run/inference_journal.jsonl');journal.close()
            receipt=json.loads((root/'run/settlement.json').read_text());self.assertFalse(receipt['request_evidence_reconciliation']['complete'])
            self.assertTrue(receipt['request_evidence_reconciliation']['unknown_additional_request_count'])
    def test_fork_evidence_failure_still_closes_journal_and_publishes_settlement(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);config,policy,spec,world=self.fixture(root);raw=backend(policy)
            worker=ValidationWorker(config,'fixture',root,fixture=True,backend_factory=lambda p:raw)
            with patch('gprme.selection_evaluation.JournaledBackend.fork_evidence',side_effect=ValueError('synthetic lineage bug')):
                with self.assertRaises(ValidationAttemptError) as raised:worker.execute({},spec,'one',root/'run',policy,{'world':world},{},{'probes':[]})
            self.assertEqual(raised.exception.classification,'execution_failed');self.assertTrue(raw.raw_records.stream.closed)
            from gprme.inference_journal import CompletionJournal
            journal=CompletionJournal(root/'run/inference_journal.jsonl');journal.close()
            receipt=json.loads((root/'run/settlement.json').read_text());self.assertEqual(receipt['pending_inference']['status'],'unknown_inherited_request_provenance')
