"""Independent reader regressions with explicit temporary inference fixtures."""
import importlib.util,json,tempfile,unittest
from concurrent.futures import Future
from pathlib import Path
from gprme.engine import Engine
from gprme.inference_journal import CompletionJournal,JournaledBackend
from gprme.schema import Task,canonical,digest
from gprme.serving import FixtureBackend,Completion
from gprme.world import World,Body
PROJECT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('panel_journal_audit_fixture',PROJECT/'analysis/audit_panel_integration.py')
audit=importlib.util.module_from_spec(spec);spec.loader.exec_module(audit)


def wait_plan(context):return {'expires':context['time']+30,'requires':[],'steps':[{'op':'wait','args':[]}],'fallback':'wait'}


class PanelJournalReaderTests(unittest.TestCase):
    def test_receipts_are_not_completion_seals_and_child_does_not_replace_owner(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);journal=CompletionJournal(root/'inference_journal.jsonl')
            world=World(1,[Body('h0',5,20)],[Task('t',0,2,5,20)],horizon=2)
            engine=Engine(world,JournaledBackend(FixtureBackend(wait_plan),journal,'owner'))
            engine.advance_until(.2);journal.record_collection('owner:r-1','child',.3,3,.1,'ordinary_controller_collection',True)
            engine.close();journal.close()
            dispatch,seals,collections=audit.journal_records(root,include_collections=True)
            self.assertEqual(len(dispatch),1);self.assertEqual(len(seals),1);self.assertEqual(len(collections),2)
            self.assertEqual(seals['owner:r-1']['available_sim_time'],.1)
            self.assertEqual(collections['owner:r-1','owner']['time'],.2)
            self.assertEqual(collections['owner:r-1','child']['time'],.3)
            self.assertEqual(audit.journal_records(root),(dispatch,seals))

    def test_assigned_virtual_due_is_separate_from_physical_timestamp(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);journal=CompletionJournal(root/'inference_journal.jsonl');context={'time':.1}
            timing={'timing_mode':'calibrated','context_sha256':digest(context),'request_id':'r-1',
                    'kernel_sha256':'f'*64,'raw_completion_sim_time':1.35,'available_sim_time':1.4}
            journal.dispatch('owner:r-1',context,'r-1','owner','SYNTHETIC_UNIT_FIXTURE',True,100.,timing=timing)
            f=Future();journal.attach('owner:r-1',f);f.set_result(Completion('{}',10,4,9.,'stop',True,109.))
            journal.record_collection('owner:r-1','owner',1.4,14,.1,'ordinary_controller_collection',True);journal.close()
            _,seals,collections=audit.journal_records(root,include_collections=True)
            self.assertEqual(seals['owner:r-1']['physical_completed_monotonic'],109.)
            self.assertEqual(collections['owner:r-1','owner']['causal_available_sim_time'],1.4)

    def test_valid_chain_cannot_hide_unknown_event_or_early_observation_receipt(self):
        with tempfile.TemporaryDirectory() as directory:
            root=Path(directory);path=root/'inference_journal.jsonl';journal=CompletionJournal(path)
            journal.dispatch('o:r-1',{'time':.1},'r-1','o','SYNTHETIC_UNIT_FIXTURE',False,None)
            f=Future();journal.attach('o:r-1',f);f.set_result(Completion('{}'))
            journal.record_collection('o:r-1','o',.2,2,.1,'ordinary_controller_collection',True);journal.close()
            original=[json.loads(line)['payload']['value'] for line in path.read_text().splitlines()]
            def rewrite(values):
                previous='0'*64;output=[]
                for i,value in enumerate(values):
                    payload={'sequence':i,'previous_hash':previous,'value':value};h=digest(payload)
                    output.append(canonical({'payload':payload,'sha256':h}));previous=h
                path.write_text('\n'.join(output)+'\n')
            changed=json.loads(json.dumps(original));changed[-1]['observational_replay_available_sim_time']=.1;rewrite(changed)
            with self.assertRaisesRegex(AssertionError,'eligibility'):audit.journal_records(root)
            changed=json.loads(json.dumps(original));changed[-1]['event']='unknown';rewrite(changed)
            with self.assertRaisesRegex(AssertionError,'unknown inference journal event'):audit.journal_records(root)


if __name__=='__main__':unittest.main()
