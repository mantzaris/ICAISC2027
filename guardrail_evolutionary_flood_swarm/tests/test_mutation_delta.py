"""Single-edit compiler/transport tests; all model responses are explicit fixtures."""
import copy,io,json,random,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.mutation_delta import REVISION,apply_delta,delta_schema
from gprme.mutation_policy import TrainingFeedbackStore,assess_edit,digest
from gprme.mutation import ModelMutation
from gprme.schema import DEFAULT_GENOME,canonical,compile_runtime_genome
from gprme.search import Search
from test_search import PANEL,EDGES,evaluation
from test_mutation_policy import SmallTokenizer

class DeltaTests(unittest.TestCase):
    def test_only_declared_field_or_clause_changes_and_parent_is_immutable(self):
        original=copy.deepcopy(DEFAULT_GENOME)
        cases=[({'field':'memory','store':'observations','order':'source_diverse','limit':8},'typed','memory'),
               ({'field':'triggers','value':['new_task','plan_done']},'typed','triggers'),
               ({'field':'message_priorities','value':['task','fresh_evidence','corroboration']},'typed','message_priorities'),
               ({'field':'plan','value':'Attend to received task deadlines using held evidence.'},'text','plan')]
        for raw,family,field in cases:
            child=apply_delta(raw,original,family)
            self.assertEqual([k for k in original if original[k]!=child[k]],[field]);self.assertEqual(original,DEFAULT_GENOME)
            if field=='memory':self.assertEqual(child['memory'][1:],original['memory'][1:]);self.assertEqual(child['memory'][0],{'store':'observations','order':'source_diverse','limit':8})
            else:self.assertEqual(child[field],raw['value'])
    def test_identity_and_cosmetic_edits_remain_possible_and_charged_rejections(self):
        child=apply_delta({'field':'plan','value':DEFAULT_GENOME['plan']},DEFAULT_GENOME,'text')
        self.assertEqual(assess_edit(DEFAULT_GENOME,child,'text')['status'],'identity_proposal')
        child=apply_delta({'field':'triggers','value':list(reversed(DEFAULT_GENOME['triggers']))},DEFAULT_GENOME,'typed')
        self.assertEqual(assess_edit(DEFAULT_GENOME,child,'typed')['status'],'no_executable_typed_edit')
    def test_invalid_values_are_never_clamped_coerced_or_repaired(self):
        bad=[{'field':'memory','store':'observations','order':'recent','limit':25},
             {'field':'memory','store':'assertions','order':'recent','limit':9},
             {'field':'memory','store':'observations','order':'recent','limit':'8'},
             {'field':'memory','store':'observations','order':'recent','limit':8.0},
             {'field':'memory','store':'observations','order':'recent','limit':True},
             {'field':'memory','store':'neighbor-private-store','order':'recent','limit':8},
             {'field':'message_priorities','value':['task','task','corroboration']},
             {'field':'triggers','value':['new_tool']},{'field':'roles','value':['scripted-role']},
             {'field':'triggers','value':['new_task'],'code':'exec()'}]
        for raw in bad:
            with self.subTest(raw=raw),self.assertRaises(ValueError):apply_delta(raw,DEFAULT_GENOME,'typed')
        with self.assertRaises(ValueError):apply_delta({'field':'plan','value':'x'*513},DEFAULT_GENOME,'text')
        with self.assertRaises(ValueError):apply_delta('{"field":"plan","field":"delegation","value":"x"}',DEFAULT_GENOME,'text')
        with self.assertRaises(ValueError):apply_delta({'field':'plan','value':'x'},DEFAULT_GENOME,'typed')
        with self.assertRaises(ValueError):apply_delta({'field':'triggers','value':['new_task']},DEFAULT_GENOME,'text')
    def test_full_genome_token_limit_still_applies_after_small_delta(self):
        baseline=canonical(DEFAULT_GENOME)
        with self.assertRaisesRegex(ValueError,'tokenizer cap'):
            apply_delta({'field':'plan','value':'new text'},DEFAULT_GENOME,'text',lambda value:1024 if value==baseline else 1025)
    def test_real_search_independently_applies_raw_delta_for_every_method(self):
        for method in ('FULL','ORDINARY_QD','SCALAR_EVOLUTION'):
            with self.subTest(method=method),tempfile.TemporaryDirectory() as folder:
                store=TrainingFeedbackStore('private_plan_v4',allow_missing_seed=True,initial_seed_hashes=(digest(DEFAULT_GENOME),))
                adapter=ModelMutation('http://127.0.0.1:8000','fixture','fixture',SmallTokenizer(),'fixture',lambda r:{'gpu_seconds':2,'allocation_basis':'synthetic fixture'},run_id='delta',journal_dir=Path(folder)/'journal',operator_revision=REVISION,feedback_provider=store,runtime_contract_revision='private_plan_v4')
                raw={'field':'memory','store':'observations','order':'source_diverse','limit':8};wire=canonical(raw)
                response=io.BytesIO(json.dumps({'choices':[{'finish_reason':'stop','message':{'content':wire}}],'usage':{'prompt_tokens':300,'completion_tokens':40}}).encode())
                seen=[];search=Search(method,PANEL,EDGES,5,mutation_revision=REVISION)
                with patch('gprme.mutation.urlopen',return_value=response):search.run(adapter,compile_runtime_genome,lambda g,p:(seen.append(g) or evaluation()),1,seed_genome=DEFAULT_GENOME)
                self.assertEqual(seen,[apply_delta(raw,DEFAULT_GENOME,'typed')]);self.assertEqual(search.history[0]['raw'],wire)
                record=adapter.raw_records[0];self.assertEqual(record['raw_completion'],wire);self.assertEqual(record['compiled_genome'],seen[0]);self.assertEqual(record['request']['response_format']['json_schema']['schema'],delta_schema('typed'));adapter.close()

if __name__=='__main__':unittest.main()
