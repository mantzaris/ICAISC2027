"""Independent adversarial review tests for the preliminary CPU reference."""
from concurrent.futures import Future
import copy
import unittest
import time

from gprme.controllers import ClassicalController
from gprme.engine import Engine
from gprme.network import Network
from gprme.schema import Task, Observation, InvalidPlan, canonical, compile_plan, plan
from gprme.serving import Completion, FixtureBackend
from gprme.world import World, Body, development_world


def fixture_world(horizon=2):
    return World(871, [Body("h0", 4, 20), Body("h1", 7, 20)],
                 [Task("visible-after-release", 0, horizon, 4, 20)],
                 horizon=horizon, gateways={"g0": (5, 20)}, obstacles=(), loss=0, delay=(.1,.1))


class PendingBackend:
    name = "PENDING_TEST_FIXTURE"
    generative = False
    delay = 0
    def __init__(self): self.futures=[]; self.contexts=[]
    def submit(self, context, request_id):
        self.contexts.append(copy.deepcopy(context))
        future=Future(); self.futures.append(future); return future
    def close(self):
        for future in self.futures:
            if not future.done():
                future.set_result(Completion(canonical(plan(0, ("wait", []))), 7, 3))


class RuntimeReviewTests(unittest.TestCase):
    def backend(self):
        return FixtureBackend(lambda context: plan(context["time"], ("wait", [])))

    def test_schema_rejects_extra_permissions_and_nonfinite_move(self):
        legitimate=plan(0, ("wait", []))
        with self.assertRaises(InvalidPlan): compile_plan(dict(legitimate, bypass_guardrail=True))
        with self.assertRaises(InvalidPlan): plan(0, ("move", ["nan", "1"]))
        with self.assertRaises(InvalidPlan): plan(0, ("eval", ["arbitrary code"]))

    def test_actor_context_excludes_private_and_future_information(self):
        world=fixture_world(); world.host_failure=(1,"h1"); world.bias={"s1":(0,2,.2)}
        engine=Engine(world,self.backend())
        private=Observation("secret", "s1", "h1", 0, 7, 20, .5)
        engine.agents["a1"].observations[private.id]=private
        engine.completed["hidden-completion"]={}
        actor=engine.actor_context(engine.agents["a0"])
        text=canonical(actor)
        for secret in ("secret", "hidden-completion", "host_failure", "bias", "truth"):
            self.assertNotIn(secret,text)
        self.assertEqual(actor["tasks"], [])  # Undelivered announcement is unavailable.
        actor["host"]["position"][0]=99
        self.assertEqual(world.bodies[0].x,4)
        engine.close()

    def test_invented_evidence_cannot_execute(self):
        engine=Engine(fixture_world(),self.backend()); agent=engine.agents["a0"]
        agent.plan=plan(0,("transmit",["g0","made-up"]))
        with self.assertRaises(InvalidPlan): engine._primitive(agent,agent.plan["steps"][0])
        self.assertEqual(engine.network.bytes_sent,0)
        self.assertEqual(engine.completed,{})
        engine.close()

    def test_shared_physical_sensor_identity_and_sampling_period(self):
        engine=Engine(fixture_world(),self.backend()); parent=engine.agents["a0"]
        parent.plan=plan(0,("spawn",["h0","analyst"]))
        engine._primitive(parent,parent.plan["steps"][0])
        _,host,payload=engine.local_starts.pop()
        engine.now=1; engine._start(payload,host)
        child=engine.agents[payload["agent"]]
        engine._primitive(parent,{"op":"sample","args":[]})
        with self.assertRaises(InvalidPlan): engine._primitive(child,{"op":"sample","args":[]})
        engine.now=2; engine._primitive(child,{"op":"sample","args":[]})
        self.assertEqual({o.sensor for o in engine.observation_registry.values()},{"s0"})
        engine.close()

    def test_child_has_independent_memory_with_only_authorized_inheritance(self):
        engine=Engine(fixture_world(),self.backend()); parent=engine.agents["a0"]
        first=Observation("permitted","s0","h0",0,4,20,.5)
        second=Observation("private","s0","h0",0,4,20,.6)
        parent.observations={first.id:first,second.id:second}
        parent.plan=plan(0,("spawn",["h0","analyst",first.id]))
        engine._primitive(parent,parent.plan["steps"][0])
        _,host,payload=engine.local_starts.pop()
        engine.now=1; engine._start(payload,host)
        child=engine.agents[payload["agent"]]
        self.assertEqual(set(child.observations),{first.id})
        child.observations.clear()
        self.assertEqual(set(parent.observations),{first.id,second.id})
        self.assertIsNot(child.tasks,parent.tasks)
        engine.close()

    def test_pending_generation_does_not_pause_physics_or_deliver_future(self):
        backend=PendingBackend(); engine=Engine(fixture_world(),backend)
        body=engine.hosts["h0"]; body.target=(10,20)
        for _ in range(5): engine.step()
        self.assertEqual(engine.tick_index,5)
        self.assertGreater(body.x,4)
        self.assertTrue(all(not future.done() for future in backend.futures))
        self.assertFalse(any(event["kind"]=="plan_admitted" for event in engine.events))
        engine.close()

    def test_late_completion_is_rejected(self):
        backend=FixtureBackend(lambda c:plan(c["time"],("sample",[]),ttl=.2),delay=1)
        engine=Engine(fixture_world(),backend)
        for _ in range(12): engine.step()
        self.assertGreater(engine.late_plans,0)
        self.assertEqual(engine.observation_registry,{})
        engine.close()

    def test_new_wait_plan_clears_old_actuator_command(self):
        engine=Engine(fixture_world(),self.backend()); agent=engine.agents["a0"]
        engine.hosts["h0"].target=(10,20); engine.actuator_owners["h0"]=agent.id
        agent.plan=plan(0,("move",[10,20]))
        agent.pending=Future(); agent.pending.set_result(Completion(canonical(plan(0,("wait",[])))))
        engine.step()
        self.assertIsNone(engine.hosts["h0"].target)
        self.assertNotIn("h0",engine.actuator_owners)
        engine.close()

    def test_event_provenance_is_not_changed_by_plan_execution(self):
        engine=Engine(fixture_world(),self.backend())
        proposal=plan(0,("wait",[]))
        engine.emit("plan_admitted",plan=proposal)
        proposal["steps"].clear()
        self.assertEqual(engine.events[-1]["plan"]["steps"],[{"op":"wait","args":[]}])
        engine.close()

    def test_remote_start_requires_transport_then_startup(self):
        engine=Engine(fixture_world(),self.backend()); parent=engine.agents["a0"]
        parent.plan=plan(0,("spawn",["h1","analyst"]))
        engine._primitive(parent,parent.plan["steps"][0])
        parent.plan=None  # Manual execution above consumed the proposal.
        for _ in range(9): engine.step()
        self.assertEqual(len(engine.agents),2)
        for _ in range(20): engine.step()
        starts=[event for event in engine.events if event["kind"]=="child_started"]
        self.assertEqual(len(starts),1)
        self.assertGreater(starts[0]["time"],1.1)
        engine.close()

    def test_over_cap_completion_is_metered_but_not_executed(self):
        engine=Engine(fixture_world(),self.backend()); agent=engine.agents["a0"]
        agent.pending=Future()
        agent.pending.set_result(Completion(canonical(plan(0,("sample",[]))),3905,193))
        engine.step()
        self.assertEqual(engine.prompt_tokens,3905)
        self.assertEqual(engine.completion_tokens,193)
        self.assertEqual(engine.observation_registry,{})
        self.assertGreater(engine.rejections,0)
        engine.close()

    def test_wall_clock_backlog_cannot_admit_future_completion_into_past(self):
        engine=Engine(fixture_world(),self.backend(),wall_clock=True)
        engine.wall_start=time.monotonic()-1.0  # Simulate a one-second host stall.
        agent=engine.agents["a0"]; agent.pending=Future()
        agent.pending.set_result(Completion(canonical(plan(0,("sample",[]))),
                                          completed_monotonic=engine.wall_start+.8))
        engine.step()  # Simulation is only at t=.1.
        self.assertEqual(engine.observation_registry,{})
        self.assertIsNotNone(agent.pending)
        for _ in range(8): engine.step()
        self.assertTrue(engine.observation_registry)
        event=next(e for e in engine.events if e["kind"]=="observation")
        self.assertGreaterEqual(event["time"],.8)
        engine.close()

    def test_depleted_host_cannot_sample_transmit_spawn_or_request_inference(self):
        engine=Engine(fixture_world(),self.backend()); agent=engine.agents["a0"]
        engine.hosts["h0"].energy=0
        for operation,args in [("sample",[]),("transmit",["g0","x"]),("spawn",["h1","analyst"])]:
            with self.assertRaises(InvalidPlan):
                engine._primitive(agent,{"op":operation,"args":args})
        self.assertTrue(engine._primitive(agent,{"op":"wait","args":[]}))
        engine.step()
        self.assertIsNone(agent.pending)
        self.assertNotIn("h0",engine.positions())
        engine.close()

    def test_token_energy_charge_is_explicit_and_configurable(self):
        engine=Engine(fixture_world(),self.backend(),inference_energy_per_token=.01)
        agent=engine.agents["a0"]; prior=engine.hosts["h0"].energy
        engine._meter_response(agent,Completion("",7,3))
        self.assertAlmostEqual(engine.hosts["h0"].energy,prior-.1)
        self.assertEqual(engine.metrics()["inference_energy_per_token"],.01)
        self.assertFalse(engine.metrics()["energy_calibrated"])
        engine.close()

    def test_fixed_total_24_bodies_starts_only_eight_agents(self):
        engine=Engine(development_world(bodies=24),self.backend(),fixed_total=True)
        self.assertEqual(len(engine.agents),8)
        self.assertEqual(engine.ledger.credits,16)
        self.assertEqual(engine.request_cap,96)
        self.assertEqual(len(engine.hosts),24)
        engine.close()

    def test_terminal_requests_are_metered_without_late_execution(self):
        engine=Engine(fixture_world(.3),PendingBackend())
        metrics=engine.run()
        self.assertEqual(metrics["requests_pending_at_horizon"],2)
        self.assertEqual(metrics["prompt_tokens"],14)
        self.assertEqual(metrics["completion_tokens"],6)
        self.assertEqual(metrics["unfinished_requests"],0)
        self.assertEqual(engine.observation_registry,{})
        self.assertTrue(all(row.get("executed") is False for row in engine.requests_log))
        engine.close()

    def test_failed_host_terminal_request_is_metered(self):
        world=fixture_world(.3); world.host_failure=(.2,"h0")
        engine=Engine(world,PendingBackend()); metrics=engine.run()
        self.assertFalse(engine.agents["a0"].alive)
        self.assertEqual(metrics["prompt_tokens"],14)
        self.assertEqual(metrics["credits"]["Q"],1)
        engine.close()

    def test_network_fragment_reassembly_and_byte_accounting(self):
        network=Network(fixture_world()); positions={"h0":(4,20),"h1":(7,20)}
        payload={"kind":"test","blob":"z"*1200}
        message=network.send("h0","h1",payload,0,5)
        queued=network.events[-1]; expected=queued["bytes"]
        self.assertGreater(queued["fragments"],1)
        completed=[]
        for i in range(1,31): completed.extend(network.tick(i*.1,positions))
        self.assertEqual(len(completed),1)
        self.assertEqual(completed[0].message,message)
        self.assertEqual(network.bytes_sent,expected)
        self.assertLessEqual(network.bytes_sent,2048*3)
        self.assertEqual(network.reassembly,{})

    def test_network_snapshots_payload_at_send(self):
        network=Network(fixture_world()); positions={"h0":(4,20),"h1":(7,20)}
        payload={"kind":"test","ids":["observed-at-send"]}
        network.send("h0","h1",payload,0,5)
        payload["ids"].append("learned-after-send")
        completed=[]
        for i in range(1,10): completed.extend(network.tick(i*.1,positions))
        self.assertEqual(completed[0].payload["ids"],["observed-at-send"])

    def test_network_expiry_discards_incomplete_message(self):
        network=Network(fixture_world()); positions={"h0":(4,20),"h1":(7,20)}
        network.send("h0","h1",{"blob":"z"*2000},0,.35)
        completed=[]
        for i in range(1,20): completed.extend(network.tick(i*.1,positions))
        self.assertEqual(completed,[])
        self.assertEqual(network.reassembly,{})
        self.assertEqual(len(network.queues["h0"]),0)

    def test_empty_task_set_fails_before_metrics_divide(self):
        world=fixture_world(); world.tasks=[]
        with self.assertRaises(ValueError): Engine(world,self.backend())


if __name__ == "__main__": unittest.main()
