"""Synthetic offline fixtures verify target scope; no diversity result is inferred."""
import copy,io,json,tempfile,unittest
from collections import Counter
from pathlib import Path
from unittest.mock import patch
from gprme.mutation import ModelMutation
from gprme.mutation_emitter import REVISION,TARGETS,target_for,target_schema,target_messages,apply_target_delta
from gprme.mutation_policy import TrainingFeedbackStore,digest
from gprme.schema import DEFAULT_GENOME,canonical,compile_runtime_genome
from gprme.search import Search
from test_search import PANEL,EDGES,evaluation
from test_mutation_policy import SmallTokenizer
SEED=57001

def delta_for(target,parent,identity=False):
    if target.startswith('memory:'):
        store=target.split(':')[1];clause=next(x for x in parent['memory'] if x['store']==store)
        return {'field':'memory',**clause,'limit':clause['limit'] if identity else max(0,clause['limit']-1)}
    values=parent[target][:]
    if not identity:
        if target=='triggers':values=values[:-1]
        else:values=values[::-1]
    return {'field':target,'value':values}

class EmitterTests(unittest.TestCase):
    def adapter(self,root,seed=SEED):
        store=TrainingFeedbackStore('private_plan_v4',allow_missing_seed=True,initial_seed_hashes=(digest(DEFAULT_GENOME),))
        return ModelMutation('http://127.0.0.1:8000','fixture','fixture',SmallTokenizer(),'fixture',lambda r:{'gpu_seconds':2,'allocation_basis':'synthetic test'},run_id='target',journal_dir=root/'journal',operator_revision=REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4',seed=47000,emitter_seed=seed)
    def test_balanced_cycles_are_output_independent(self):
        sequence=[target_for(i,SEED) for i in range(24)]
        self.assertEqual(sequence,[target_for(i,SEED) for i in range(24)])
        self.assertEqual(set(sequence[::2]),set(TARGETS));self.assertEqual(sequence[1::2],[None]*12)
        self.assertEqual(sorted(Counter(sequence[::2]).values()),[2,2,2,3,3])
        for start in (0,10):self.assertEqual(set(sequence[start:start+10:2]),set(TARGETS))
        with self.assertRaises(ValueError):target_for(0,None)
    def test_each_target_preserves_unrelated_fields_byte_for_byte_and_parent_is_legal(self):
        before=canonical(DEFAULT_GENOME)
        for index in range(0,10,2):
            target=target_for(index,SEED);raw=delta_for(target,DEFAULT_GENOME);child=apply_target_delta(raw,DEFAULT_GENOME,index,SEED)
            self.assertEqual(canonical(apply_target_delta(delta_for(target,DEFAULT_GENOME,True),DEFAULT_GENOME,index,SEED)),before)
            for key in DEFAULT_GENOME:
                if key!=raw['field']:self.assertEqual(canonical(child[key]).encode(),canonical(DEFAULT_GENOME[key]).encode())
            if raw['field']=='memory':
                for previous,updated in zip(DEFAULT_GENOME['memory'],child['memory']):
                    if previous['store']!=raw['store']:self.assertEqual(canonical(previous).encode(),canonical(updated).encode())
            self.assertEqual(canonical(DEFAULT_GENOME),before)
            wrong=delta_for(next(x for x in TARGETS if x!=target),DEFAULT_GENOME)
            with self.assertRaisesRegex(ValueError,'emitter target'):apply_target_delta(wrong,DEFAULT_GENOME,index,SEED)
    def test_actual_transport_wal_and_search_bind_target_without_repair(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(Path(folder));raw=json.dumps(delta_for(target_for(0,SEED),DEFAULT_GENOME))
            response=io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':raw}}],'usage':{'prompt_tokens':300,'completion_tokens':40}}).encode())
            search=Search('FULL',PANEL,EDGES,1,mutation_revision=REVISION)
            with patch('gprme.mutation.urlopen',return_value=response):search.run(adapter,compile_runtime_genome,lambda *a:evaluation(),1,seed_genome=DEFAULT_GENOME)
            record=adapter.raw_records[0];self.assertEqual(record['raw_completion'],raw)
            self.assertEqual(record['request']['response_format']['json_schema']['schema'],target_schema(0,SEED))
            self.assertEqual(record['mutation_contract']['emitter_target'],target_for(0,SEED));self.assertEqual(search.history[0]['status'],'evaluated')
            restored=Search.from_state(json.loads(json.dumps(search.state_dict())))
            adapter.emitter_seed+=1
            with patch('gprme.mutation.urlopen') as transport:
                with self.assertRaisesRegex(ValueError,'contract differs'):restored.run(adapter,compile_runtime_genome,lambda *a:evaluation(),1,seed_genome=DEFAULT_GENOME)
            self.assertFalse(transport.called);adapter.close()
    def test_wrong_target_raw_is_charged_and_never_evaluated(self):
        with tempfile.TemporaryDirectory() as folder:
            adapter=self.adapter(Path(folder));target=next(x for x in TARGETS if x!=target_for(0,SEED));raw=json.dumps(delta_for(target,DEFAULT_GENOME))
            response=io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':raw}}],'usage':{'prompt_tokens':300,'completion_tokens':40}}).encode())
            search=Search('FULL',PANEL,EDGES,1,mutation_revision=REVISION)
            with patch('gprme.mutation.urlopen',return_value=response),patch.object(self,'unexpected_evaluation') as evaluate:search.run(adapter,compile_runtime_genome,evaluate,1,seed_genome=DEFAULT_GENOME)
            self.assertFalse(evaluate.called);self.assertEqual(search.total_gpu_seconds,2);self.assertEqual(search.history[0]['status'],'invalid_delta');adapter.close()
    def unexpected_evaluation(self,*args):raise AssertionError('invalid edit evaluated')

class PromptNoninterferenceTests(unittest.TestCase):
    def test_only_ordinary_feedback_affects_model_prompt_bytes(self):
        from test_mutation_policy import fixture_panel
        from gprme.mutation_emitter import public_feedback_digest
        with tempfile.TemporaryDirectory() as folder:
            candidate,job=fixture_panel(Path(folder));store=TrainingFeedbackStore('private_plan_v4');store.register(candidate,job)
            feedback=store.for_parent(DEFAULT_GENOME);changed=copy.deepcopy(feedback)
            changed['provenance']['artifact_sha256']['probe-only.json']='changed-probe-result-hash'
            changed['provenance']['evaluation_sha256']='changed-whole-evaluation-containing-probes'
            self.assertNotEqual(digest(feedback),digest(changed));self.assertEqual(public_feedback_digest(feedback),public_feedback_digest(changed))
            for index in (0,1):
                before=canonical(target_messages(DEFAULT_GENOME,index,feedback,'private_plan_v4',SEED)).encode()
                after=canonical(target_messages(DEFAULT_GENOME,index,changed,'private_plan_v4',SEED)).encode()
                self.assertEqual(before,after);self.assertNotIn(b'changed-probe',after)
                changed_ordinary=copy.deepcopy(feedback);changed_ordinary['records'][0]['requests']+=1
                self.assertNotEqual(before,canonical(target_messages(DEFAULT_GENOME,index,changed_ordinary,'private_plan_v4',SEED)).encode())

if __name__=='__main__':unittest.main()
