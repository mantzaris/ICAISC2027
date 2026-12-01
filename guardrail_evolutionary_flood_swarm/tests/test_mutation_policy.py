"""Explicit synthetic transport/JobStore fixtures; no model or efficacy claim."""
import copy,io,json,random,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.mutation import ModelMutation,audit_mutation_journal
from gprme.mutation_policy import (REVISION,TrainingFeedbackStore,assess_edit,family_for,digest,file_digest,validate_feedback)
from gprme.schema import DEFAULT_GENOME,compile_genome,canonical
from gprme.search import Search
from test_search import PANEL,EDGES,evaluation

class SmallTokenizer:
    def encode(self,text,**kwargs):return [1]*(len(text.encode())//4+1)
    def apply_chat_template(self,messages,**kwargs):return [1]*300

def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(value))
def fixture_panel(root,*,suite='TRAIN',revision='private_plan_v4',parent=None):
    parent=parent or copy.deepcopy(DEFAULT_GENOME);candidate=root/'candidate';jobroot=root/'jobs'
    spec={'suite':suite,'genome_hash':digest(parent),'source_commit':'synthetic-unit-test','protocol_hash':'fixture'}
    job=jobroot/digest(spec);configuration={'panel':PANEL};declaration={'genome':parent,'configuration':configuration,'job':spec,'attempt':0}
    write(candidate/'candidate.json',declaration)
    write(candidate/'partition/snapshot.json',{'genome_sha256':digest(parent),'backend_contract':{'backend':{'revision':revision}},'source_sha256':{'fixture.py':'0'*64}})
    for role in PANEL:
        metrics={'status':'completed','unfinished_requests':0,'structural_violations':0,'valid_tasks':1,'weighted_numerator':1,'weighted_denominator':8,'model_requests':2,'prompt_tokens':50,'completion_tokens':20}
        write(candidate/role/'metrics.json',{'ordinary_metrics':metrics})
        events=[{'kind':'plan_admitted'},{'kind':'observation'},{'kind':'plan_rejected','reason':'recipient not currently reachable'}]
        (candidate/role/'events.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in events))
        network=[{'kind':'message_queued','message':'e1','priority':1,'sender':'h0'},{'kind':'message_delivered','message':'e1'}]
        (candidate/role/'network_events.jsonl').write_text(''.join(json.dumps(e)+'\n' for e in network))
    artifacts={str(p.relative_to(candidate)):{'sha256':file_digest(p),'bytes':p.stat().st_size} for p in candidate.rglob('*') if p.is_file()}
    ev={'artifacts':artifacts,'episodes':[],'probes':[]};write(candidate/'evaluation.json',ev);write(job/'spec.json',spec)
    result={'job_key':job.name,'metrics':ev,'outcome':'completed','policy_failure':None,'attempt':0};write(job/'result.json',result)
    write(job/'complete.json',{'job_key':job.name,'result_sha256':file_digest(job/'result.json')})
    return candidate,job

class FeedbackTests(unittest.TestCase):
    def test_only_sealed_training_parent_is_retrieved_without_probe_scores(self):
        with tempfile.TemporaryDirectory() as folder:
            paths=fixture_panel(Path(folder));store=TrainingFeedbackStore('private_plan_v4');store.register(*paths)
            f=store.for_parent(DEFAULT_GENOME);self.assertEqual(len(f['records']),4)
            restored=TrainingFeedbackStore.from_state(json.loads(json.dumps(store.state_dict())))
            self.assertEqual(restored.for_parent(DEFAULT_GENOME),f)
            self.assertEqual(f['records'][0]['delivered_evidence'],1);self.assertEqual(f['records'][0]['rejection_counts']['unreachable'],1)
            self.assertNotIn('probes',f);self.assertNotIn('recovery',canonical(f))
            f['records'][0]['valid_tasks']=999;self.assertEqual(store.for_parent(DEFAULT_GENOME)['records'][0]['valid_tasks'],1)
            other=copy.deepcopy(DEFAULT_GENOME);other['plan']='different'
            with self.assertRaisesRegex(ValueError,'no registered TRAIN'):store.for_parent(other)
    def test_nontraining_unsealed_and_wrong_contract_fail_before_use(self):
        for kind in ('suite','seal','contract','artifact'):
            with self.subTest(kind=kind),tempfile.TemporaryDirectory() as folder:
                paths=fixture_panel(Path(folder),suite='VALIDATION' if kind=='suite' else 'TRAIN',revision='private_plan_v3' if kind=='contract' else 'private_plan_v4')
                if kind=='seal':(paths[1]/'complete.json').unlink()
                if kind=='artifact':(paths[0]/'healthy/events.jsonl').write_text('changed')
                with self.assertRaises((ValueError,FileNotFoundError)):TrainingFeedbackStore('private_plan_v4').register(*paths)
    def test_historical_contract_is_explicit_opt_in_and_missing_seed_explicit(self):
        with tempfile.TemporaryDirectory() as folder:
            paths=fixture_panel(Path(folder),revision='private_plan_v3')
            store=TrainingFeedbackStore('private_plan_v4',historical_contracts=('private_plan_v3',));store.register(*paths)
            self.assertTrue(all(r['historical'] and r['contract_revision']=='private_plan_v3' for r in store.for_parent(DEFAULT_GENOME)['records']))
        f=TrainingFeedbackStore('private_plan_v4',allow_missing_seed=True,initial_seed_hashes=(digest(DEFAULT_GENOME),)).for_parent(DEFAULT_GENOME)
        self.assertEqual(f['status'],'unavailable_initial_seed');self.assertEqual(f['records'],[])
        f['suite']='TEST'
        with self.assertRaisesRegex(ValueError,'TRAIN feedback'):validate_feedback(f,digest(DEFAULT_GENOME),'private_plan_v4')
    def test_feedback_same_parent_cannot_be_replaced_by_favorable_remeasurement(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder);a=fixture_panel(root/'a');b=fixture_panel(root/'b');store=TrainingFeedbackStore('private_plan_v4');store.register(*a)
            with self.assertRaisesRegex(ValueError,'already frozen'):store.register(*b)

class MutationRevisionTests(unittest.TestCase):
    def adapter(self,folder,tokenizer=None):
        store=TrainingFeedbackStore('private_plan_v4',allow_missing_seed=True,initial_seed_hashes=(digest(DEFAULT_GENOME),))
        return ModelMutation('http://127.0.0.1:8000','fixture-model','fixture-rev',tokenizer or SmallTokenizer(),'fixture-rev',
            lambda record:{'gpu_seconds':2,'allocation_basis':'synthetic unit test allocation'},run_id='revision-fixture',journal_dir=Path(folder)/'journal',
            operator_revision=REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4')
    def response(self,genome,reason='stop'):
        return io.BytesIO(json.dumps({'choices':[{'finish_reason':reason,'message':{'content':canonical(genome)}}],'usage':{'prompt_tokens':300,'completion_tokens':100}}).encode())
    def test_all_methods_charge_identity_and_wrong_family_without_evaluation(self):
        for method in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION'):
            with self.subTest(method=method),tempfile.TemporaryDirectory() as folder:
                adapter=self.adapter(folder);self.addCleanup(adapter.close)
                identity=copy.deepcopy(DEFAULT_GENOME);typed=copy.deepcopy(identity);typed['memory'][0]['order']='source_diverse'
                called=[];search=Search(method,PANEL,EDGES,4,mutation_revision=REVISION)
                def evaluate(g,p):called.append(copy.deepcopy(g));return evaluation()
                with patch('gprme.mutation.urlopen',side_effect=[self.response(identity),self.response(typed),self.response(typed)]):
                    search.run(adapter,compile_genome,evaluate,3,seed_genome=identity)
                self.assertEqual([e['status'] for e in search.history],['identity_proposal','wrong_mutation_family','evaluated'])
                self.assertEqual(called,[typed]);self.assertEqual(search.total_gpu_seconds,14)
                self.assertEqual(search.history[0]['raw'],canonical(identity));self.assertEqual(search.history[1]['raw'],canonical(typed))
                adapter.close();audit=audit_mutation_journal(Path(folder)/'journal');self.assertEqual(audit['status'],'settled')
                restored=Search.from_state(json.loads(json.dumps(search.state_dict())));self.assertEqual(restored.mutation_revision,REVISION)
    def test_legacy_search_cannot_silently_evaluate_versioned_identity(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(folder);search=Search('FULL',PANEL,EDGES,1)
            with patch('gprme.mutation.urlopen') as transport:
                with self.assertRaisesRegex(ValueError,'same explicit operator revision'):
                    search.run(adapter,compile_genome,lambda *a:None,1,seed_genome=DEFAULT_GENOME)
            self.assertFalse(transport.called);self.assertEqual(search.total_gpu_seconds,0);adapter.close()

    def test_model_chosen_text_is_preserved_and_fully_journaled(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(folder);child=copy.deepcopy(DEFAULT_GENOME);child['plan']='Choose the next useful step from received evidence; do not repeat a completed delivery.'
            with patch('gprme.mutation.urlopen',return_value=self.response(child)):
                proposal=adapter(DEFAULT_GENOME,1,random.Random(4))
            self.assertEqual(proposal['raw'],canonical(child));self.assertEqual(proposal['metadata']['proposal_disposition']['status'],'eligible')
            body=json.loads(proposal['metadata']['request_body']);user=json.loads(body['messages'][1]['content'])
            self.assertEqual(user['family'],'text');self.assertEqual(user['training_feedback']['status'],'unavailable_initial_seed')
            adapter.close();terminal=[json.loads(l) for l in (Path(folder)/'journal/terminal.jsonl').read_text().splitlines()][0]
            self.assertEqual(terminal['raw_completion'],canonical(child));self.assertEqual(terminal['training_feedback'],proposal['metadata']['training_feedback'])
    def test_typed_or_text_cannot_change_permissions_version_or_roles(self):
        for field,value in [('version',3),('roles',['new-role']),('tools',['code'])]:
            child=copy.deepcopy(DEFAULT_GENOME);child[field]=value
            for family in ('typed','text'):self.assertEqual(assess_edit(DEFAULT_GENOME,child,family)['status'],'wrong_mutation_family')
    def test_typed_bookkeeping_reorder_does_not_count_as_an_executable_edit(self):
        child=copy.deepcopy(DEFAULT_GENOME);child['triggers'].reverse();child['memory'].reverse()
        self.assertEqual(assess_edit(DEFAULT_GENOME,child,'typed')['status'],'no_executable_typed_edit')
        child['message_priorities'].reverse()
        self.assertEqual(assess_edit(DEFAULT_GENOME,child,'typed')['status'],'eligible')

    def test_truncation_and_prompt_limit_are_retained_not_replaced(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(folder)
            with patch('gprme.mutation.urlopen',return_value=self.response(DEFAULT_GENOME,'length')):
                proposal=adapter(DEFAULT_GENOME,0,random.Random(1))
            self.assertEqual(proposal['metadata']['proposal_disposition']['status'],'invalid_genome');self.assertEqual(proposal['gpu_seconds'],2);adapter.close()
        class TooLong(SmallTokenizer):
            def apply_chat_template(self,*args,**kwargs):return [1]*3073
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(folder,TooLong())
            with patch('gprme.mutation.urlopen') as transport:proposal=adapter(DEFAULT_GENOME,0,random.Random(1))
            self.assertFalse(transport.called);self.assertEqual(proposal['metadata']['status'],'local_prompt_limit');self.assertIn('training_feedback',proposal['metadata']);adapter.close()
    def test_http_envelope_without_usage_stays_unknown_not_zero_work(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(folder)
            envelope={'choices':[{'finish_reason':'stop','message':{'content':canonical(DEFAULT_GENOME)}}]}
            with patch('gprme.mutation.urlopen',return_value=io.BytesIO(json.dumps(envelope).encode())):
                with self.assertRaises(KeyError):adapter(DEFAULT_GENOME,0,random.Random(1))
            adapter.close();audit=audit_mutation_journal(Path(folder)/'journal')
            self.assertEqual(audit['status'],'requires_inspection');self.assertEqual(len(audit['upstream_work_unknown_attempts']),1)

    def test_missing_contract_cannot_bypass_common_search_gate(self):
        search=Search('FULL',PANEL,EDGES,1,mutation_revision=REVISION);called=[]
        with self.assertRaisesRegex(ValueError,'metered proposal'):
            search.run(lambda p,i,r:{'raw':DEFAULT_GENOME,'gpu_seconds':2,'request_id':'unbound'},compile_genome,lambda *a:called.append(a),1,seed_genome=DEFAULT_GENOME)
        self.assertEqual(called,[]);self.assertEqual(search.total_gpu_seconds,2);self.assertEqual(search.history[0]['status'],'invalid_mutation_contract')

if __name__=='__main__':unittest.main()
