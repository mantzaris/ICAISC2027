from copy import deepcopy
import importlib.util,json
from pathlib import Path
import unittest
from gprme.execution_evidence import *
from gprme.evidence_resilience import world_from_scenario,forwarding_plan
from gprme.serving import FixtureBackend
from gprme.schema import compile_plan_v4_for_context

class ExecutionEvidenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.settings={'prefix_loss':0.,'generous':{'deadline':40.,'bytes_per_second':2048.,'loss':0.}}
        cls.row=study_scenario(9140000,'host_failure',4,'generous',cls.settings)
        cls.engine=ExecutionEvidenceEngine(world_from_scenario(cls.row),FixtureBackend(forwarding_plan),scenario_record=cls.row,selector='evidence_sets',genome=study_genome(4))
        cls.engine.run();cls.engine.close()
        cls.receipt=next(e['receipt'] for e in cls.engine.events if e['kind']=='resilience_selection')
        cls.context=deepcopy(cls.receipt['base_view']);by={o['id']:o for o in cls.receipt['available_observations']}
        cls.context['observations']=[by[i] for i in cls.receipt['selected_ids']]
    def test_pruning_preserves_mask_but_removes_partial_utility(self):
        c=self.context;old=c['observations'];new=minimal_certificate(old,c['tasks'],c['time'])
        self.assertEqual((len(old),len(new)),(4,3))
        self.assertEqual(complete_mask(old,c['tasks'],c['time']),complete_mask(new,c['tasks'],c['time']))
        self.assertGreater(objective(old,c['tasks'],c['time'])[1],objective(new,c['tasks'],c['time'])[1])
        self.assertLess(set(o['id'] for o in new),set(o['id'] for o in old))
    def test_alias_roundtrip_preserves_explicit_model_decision(self):
        c=self.context;g=study_genome(4)
        for enc in ('literal','compact'):
            binding=alias_binding(c,'a7-1',enc);wire=encoded_context(c,binding);ids=[o['id'] for o in wire['observations']]
            raw=canonical({'validity':'short','requires':[],'steps':[{'op':'transmit','args':['g0',ids[-1],ids[0]]}],'fallback':'wait'})
            decoded=json.loads(decode_plan(raw,c,'a7-1',binding,g))
            self.assertEqual(decoded['steps'][0]['args'],['g0',binding['references'][ids[-1]],binding['references'][ids[0]]])
            self.assertEqual(decoded['requires'],[])
    def test_unknown_stale_fabricated_and_altered_refs_rejected(self):
        c=self.context;g=study_genome(4);b=alias_binding(c,'a7-1','compact')
        raw=canonical({'validity':'short','requires':[],'steps':[{'op':'transmit','args':['g0','e0']}],'fallback':'wait'})
        with self.assertRaises(InvalidPlan):decode_plan(raw,c,'a7-2',b,g)
        altered=deepcopy(c);altered['observations'][0]['value']+=.1
        with self.assertRaises(InvalidPlan):decode_plan(raw,altered,'a7-1',b,g)
        wrong=deepcopy(b);wrong['references']['e0']='fabricated'
        with self.assertRaises(InvalidPlan):decode_plan(raw,c,'a7-1',wrong,g)
        with self.assertRaises(InvalidPlan):decode_plan(raw.replace('e0','e99'),c,'a7-1',b,g)
    def test_cap2_cap6_negative_controls_and_faults(self):
        for cap in (2,6):
          for regime in ('healthy','host_failure','partition'):
            outcomes=[]
            for selector in ('evidence_sets','minimal_certificate'):
                row=study_scenario(9140000,regime,cap,'generous',self.settings)
                e=ExecutionEvidenceEngine(world_from_scenario(row),FixtureBackend(forwarding_plan),scenario_record=row,selector=selector,genome=study_genome(cap))
                m=e.run();e.close();r=next(x['receipt'] for x in e.events if x['kind']=='resilience_selection')
                outcomes.append((m['completion'],r['final_ids']))
            self.assertEqual(outcomes[0],outcomes[1])
            self.assertGreater(outcomes[0][0],0.)
    def test_smaller_physical_message_same_completed_tasks(self):
        row=self.row;old=self.engine
        new=ExecutionEvidenceEngine(world_from_scenario(row),FixtureBackend(forwarding_plan),scenario_record=row,selector='minimal_certificate',genome=study_genome(4));new.run();new.close()
        def packets(e):
            return [v for v in e.network.events if v['kind']=='message_queued' and v['time']>=12 and v['receiver']=='g0']
        self.assertEqual(set(old.completed),set(new.completed))
        self.assertLess(packets(new)[0]['bytes'],packets(old)[0]['bytes'])
        # Identical prefix, including raw sensor measurements and lost messages.
        self.assertEqual([e for e in old.events if e['kind']=='observation'],[e for e in new.events if e['kind']=='observation'])
        self.assertEqual([e for e in old.network.events if e['time']<12],[e for e in new.network.events if e['time']<12])

if __name__=='__main__':unittest.main()
