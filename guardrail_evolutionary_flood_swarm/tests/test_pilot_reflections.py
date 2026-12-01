"""Pilot reflection citations must remain in the supplied private snapshot."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import unittest

script=Path(__file__).resolve().parents[1]/'scripts/run_local_pilot.py'
spec=importlib.util.spec_from_file_location('local_pilot_script',script)
pilot=importlib.util.module_from_spec(spec); spec.loader.exec_module(pilot)


class PilotReflectionTests(unittest.TestCase):
    def setUp(self):
        self.context={'observations':[{'id':'local-o','sensor':'physical-s0','acquired':12.}],
                      'tasks':[{'id':'delivered-task'}]}
        self.valid={'summary':'One local observation; corroboration remains uncertain.',
                    'evidence_ids':['local-o'],'task_ids':['delivered-task']}

    def test_valid_citations_preserve_private_input_and_physical_identity(self):
        before=deepcopy(self.context)
        value=pilot.validate_reflection(json.dumps(self.valid),self.context)
        self.assertEqual(value,self.valid)
        value['evidence_ids'].append('output-only-mutation')
        self.assertEqual(self.context,before)
        self.assertEqual(self.context['observations'][0]['sensor'],'physical-s0')

    def test_unknown_or_other_actor_evidence_cannot_be_cited(self):
        for reference in ('other-private-o','future-o','invented-o'):
            value=deepcopy(self.valid); value['evidence_ids']=[reference]
            with self.subTest(reference=reference),self.assertRaisesRegex(ValueError,'invented'):
                pilot.validate_reflection(json.dumps(value),self.context)

    def test_known_task_does_not_authorize_undelivered_task_or_observation_id(self):
        value=deepcopy(self.valid); value['task_ids']=['unannounced-task']
        with self.assertRaisesRegex(ValueError,'invented'):
            pilot.validate_reflection(json.dumps(value),self.context)
        value=deepcopy(self.valid); value['evidence_ids']=['delivered-task']
        with self.assertRaisesRegex(ValueError,'invented'):
            pilot.validate_reflection(json.dumps(value),self.context)

    def test_empty_local_context_allows_no_citations(self):
        context={'observations':[],'tasks':[]}
        valid={'summary':'No local evidence is available.','evidence_ids':[],'task_ids':[]}
        self.assertEqual(pilot.validate_reflection(json.dumps(valid),context),valid)
        with self.assertRaises(ValueError): pilot.validate_reflection(json.dumps(self.valid),context)

    def test_reference_type_shape_and_boundaries_are_enforced(self):
        cases=[]
        for key,invalid in [('summary','x'*321),('summary',[]),('evidence_ids','local-o'),
                            ('evidence_ids',[12]),('task_ids',['delivered-task']*9)]:
            value=deepcopy(self.valid); value[key]=invalid; cases.append(value)
        cases.extend([dict(self.valid,raw_truth=.6),{'summary':'missing fields'},[]])
        for value in cases:
            with self.subTest(value=value),self.assertRaises(ValueError):
                pilot.validate_reflection(json.dumps(value),self.context)
        value=deepcopy(self.valid); value['summary']='x'*320
        self.assertEqual(len(pilot.validate_reflection(json.dumps(value),self.context)['summary']),320)


if __name__=='__main__': unittest.main()
