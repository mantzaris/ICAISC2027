import copy,math,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.world import World,Body
from gprme.snapshot import encode,decode
from gprme.fidelity_vmas import VmasWorld,clear_native_cache

@unittest.skipUnless((Path(__file__).resolve().parents[1]/'cache/fidelity_packages/vmas').is_dir(),'pinned native VMAS runtime unavailable')
class VmasAdapterTests(unittest.TestCase):
    def world(self):
        return VmasWorld.from_world(World(1,[Body('h0',5.,5.,target=(8.,5.))],[],obstacles=(),dt=.1,horizon=30))
    def test_native_integration_never_calls_reference_physics(self):
        world=self.world()
        with patch.object(World,'physics',side_effect=AssertionError('reference integration forbidden')):
            for _ in range(20):world.physics()
        self.assertGreater(world.bodies[0].x,5.4);self.assertEqual(world.native_steps,20)
        self.assertLessEqual(world.bodies[0].speed,.500001)
        self.assertEqual(world.backend_identity()['device'],'cpu')
    def test_shared_controller_preserves_obstacle_route(self):
        base=World(1,[Body('h0',16.,10.,target=(24.,10.))],[],dt=.1)
        native=VmasWorld.from_world(base)
        expected=base.route_to((16.,10.),(24.,10.))
        native.physics()
        self.assertEqual(native.bodies[0].route,expected)
    def test_numeric_native_state_restores_exact_continuation(self):
        world=self.world()
        for _ in range(13):world.physics()
        restored=decode(encode(world));clear_native_cache(restored)
        for _ in range(20):
            world.physics();restored.physics()
        self.assertEqual(world.native_states,restored.native_states)
        self.assertEqual(vars(world.bodies[0]),vars(restored.bodies[0]))
    def test_contact_state_restores_exact_native_continuation(self):
        world=VmasWorld.from_world(World(1,[Body('h0',5.,5.),Body('h1',5.3,5.)],[],obstacles=()))
        world.physics()
        # Actual native contact can resolve the overlap within one tick; its
        # force must separate stationary, uncommanded bodies regardless.
        self.assertLess(world.bodies[0].x,5.)
        self.assertGreater(world.bodies[1].x,5.3)
        self.assertTrue(all(body.speed>.01 for body in world.bodies))
        self.assertTrue(all(agent.action.u.tolist()==[[0.,0.]] for agent in world._native_world()[1].values()))
        restored=decode(encode(world))
        for _ in range(12):
            world.physics();restored.physics()
        self.assertEqual(world.native_states,restored.native_states)
        self.assertEqual([vars(b) for b in world.bodies],[vars(b) for b in restored.bodies])
    def test_host_failure_does_not_leave_a_free_moving_native_body(self):
        world=self.world()
        for _ in range(10):world.physics()
        body=world.bodies[0];body.alive=False;position=(body.x,body.y)
        world.physics()
        self.assertEqual((body.x,body.y),position);self.assertEqual(body.speed,0.)

if __name__=='__main__':unittest.main()
