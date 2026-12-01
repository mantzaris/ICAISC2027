"""Error categories and all-issued-work collection are correctness contracts."""
from concurrent.futures import Future
import gzip
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from gprme.cli import main
from gprme.engine import Engine
from gprme.schema import Task, InvalidPlan, canonical, plan
from gprme.serving import Completion, FixtureBackend, LocalPromptLimit
from gprme.world import World, Body


def small_world(bodies=1):
    return World(555,[Body(f'h{i}',4+i,20) for i in range(bodies)],
                 [Task('later',100,120,4,20)],horizon=.1,
                 gateways={'g0':(5,20)},obstacles=(),loss=0,delay=(.1,.1))


def failed_future(error):
    f=Future(); f.set_exception(error); return f


class ErrorBackend:
    name='ERROR_FIXTURE'; generative=False; delay=0
    def __init__(self,error,submission=False): self.error=error; self.submission=submission
    def submit(self,context,request_id):
        if self.submission: raise self.error
        return failed_future(self.error)
    def close(self): pass


class InferenceFailureTests(unittest.TestCase):
    def test_submission_and_completion_assertions_and_programming_errors_propagate(self):
        for submission in (False,True):
            for error,classification in [(AssertionError('invariant'), 'correctness_failed'),
                                         (ValueError('programming bug'), 'execution_failed'),
                                         (KeyError('missing response field'), 'execution_failed')]:
                with self.subTest(submission=submission,error=type(error).__name__):
                    e=Engine(small_world(),ErrorBackend(error,submission))
                    try:
                        with self.assertRaises(type(error)):
                            e.step()
                            if not submission: e.step()
                        self.assertEqual(e.metrics()['status'],classification)
                        self.assertEqual(e.infrastructure_errors,[])
                        self.assertEqual(len(e.execution_errors),1)
                        self.assertIsNone(e.agents['a0'].pending)
                        self.assertEqual(e.requests_log[-1]['failure']['classification'],classification)
                    finally: e.close()

    def test_local_prompt_limit_is_policy_failure_not_transport(self):
        for submission in (False,True):
            with self.subTest(submission=submission):
                e=Engine(small_world(),ErrorBackend(LocalPromptLimit('prompt exceeds local cap'),submission))
                try:
                    e.step(); e.step()
                    self.assertEqual(e.metrics()['status'],'policy_failed')
                    self.assertEqual(e.infrastructure_errors,[])
                    self.assertEqual(len(e.policy_errors),1)
                    self.assertEqual(e.requests_log[-1]['failure']['type'],'LocalPromptLimit')
                finally: e.close()

    def test_actual_transport_error_retains_infrastructure_category(self):
        e=Engine(small_world(),ErrorBackend(TimeoutError('transport timeout')))
        try:
            e.step(); e.step()
            self.assertEqual(e.metrics()['status'],'infrastructure_failed')
            self.assertEqual(e.execution_errors,[])
            self.assertEqual(e.policy_errors,[])
            self.assertEqual(len(e.infrastructure_errors),1)
        finally: e.close()

    def test_invalid_generated_plan_is_rejected_without_aborting_episode(self):
        backend=FixtureBackend(lambda c:{'malformed':'plan'})
        e=Engine(small_world(),backend)
        try:
            e.step(); e.step()
            self.assertEqual(e.metrics()['status'],'completed')
            self.assertEqual(e.rejections,1)
            self.assertEqual(e.execution_errors,[])
            self.assertEqual(e.observation_registry,{})
        finally: e.close()

    def test_terminal_drain_meters_other_issued_work_before_raising(self):
        e=Engine(small_world(3),FixtureBackend(lambda c:plan(0,('wait',[]))))
        e.agents['a0'].pending=failed_future(ValueError('programming failure'))
        e.agents['a1'].pending=failed_future(AssertionError('structural failure'))
        future=Future(); future.set_result(Completion(canonical(plan(0,('sample',[]))),17,9))
        e.agents['a2'].pending=future
        with self.assertRaisesRegex(AssertionError,'structural'):
            e.close()
        self.assertTrue(e.closed)
        self.assertEqual((e.prompt_tokens,e.completion_tokens),(17,9))
        self.assertEqual(e.metrics()['unfinished_requests'],0)
        self.assertEqual(e.metrics()['status'],'correctness_failed')
        self.assertEqual(len(e.requests_log),3)
        self.assertEqual(e.observation_registry,{})
        e.close()  # Idempotent: no extra costs or duplicate failure records.
        self.assertEqual((e.prompt_tokens,e.completion_tokens),(17,9))
        self.assertEqual(len(e.requests_log),3)

    def test_backend_close_bug_does_not_discard_settled_responses(self):
        backend=FixtureBackend(lambda c:plan(0,('wait',[])))
        e=Engine(small_world(),backend)
        future=Future(); future.set_result(Completion(canonical(plan(0,('wait',[]))),3,2))
        e.agents['a0'].pending=future
        with patch.object(backend,'close',side_effect=AssertionError('close invariant')):
            with self.assertRaises(AssertionError): e.close()
        self.assertEqual((e.prompt_tokens,e.completion_tokens),(3,2))
        self.assertTrue(e.closed)
        self.assertEqual(len(e.requests_log),2)

    def test_cli_classifies_real_future_failure_and_retains_every_failure(self):
        for exception,status in [(AssertionError,'correctness_failed'),(ValueError,'execution_failed')]:
            def fail(context): raise exception('injected model worker failure')
            with self.subTest(status=status), tempfile.TemporaryDirectory() as tmp:
                out=Path(tmp)/'attempt'
                with patch('gprme.cli.FixtureBackend',return_value=FixtureBackend(fail)):
                    with self.assertRaises(exception): main(['episode','--out',str(out)])
                manifest=json.loads((out/'manifest.json').read_text())
                self.assertEqual(manifest['status'],status)
                self.assertFalse(manifest['retry_eligible'])
                metrics=json.loads((out/'metrics.json').read_text())
                self.assertEqual(metrics['infrastructure_errors'],[])
                self.assertEqual(metrics['unfinished_requests'],0)
                self.assertEqual(len(metrics['execution_errors']),8)
                with gzip.open(out/'completions.jsonl.gz','rt') as stream:
                    records=[json.loads(line) for line in stream]
                self.assertEqual(len(records),8)
                self.assertTrue(all(r['failure']['classification']==status for r in records))


if __name__=='__main__': unittest.main()
