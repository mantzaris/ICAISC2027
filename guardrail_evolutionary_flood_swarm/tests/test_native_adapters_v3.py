import math,unittest
from unittest.mock import patch
from pathlib import Path
from gprme.world import World,Body
from gprme.snapshot import encode,decode
from gprme.fidelity_vmas import clear_native_cache
from gprme.fidelity_vmas_v3 import MotorBoundedVmasWorld

@unittest.skipUnless((Path(__file__).resolve().parents[1]/'cache/fidelity_packages/vmas').exists(),'VMAS unavailable')
class MotorBoundedNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import torch;torch.set_num_threads(1)
    def test_native_motor_force_bounded_and_reference_integrator_unused(self):
        world=MotorBoundedVmasWorld.from_world(World(1,[Body('h0',5.,5.,target=(7.,5.))],[],obstacles=()))
        with patch.object(World,'physics',side_effect=AssertionError('reference integration forbidden')):
            for _ in range(25):
                world.physics()
                self.assertLessEqual(world.native_force_audit['hosts']['h0']['maximum_motor_acceleration'],.250001)
                self.assertEqual(world.native_states['h0']['position'],[world.bodies[0].x,world.bodies[0].y])
        self.assertGreater(world.bodies[0].x,5.5)
    def test_contact_impulses_remain_native_and_are_not_motor_forces(self):
        world=MotorBoundedVmasWorld.from_world(World(1,[Body('h0',5.,5.),Body('h1',5.3,5.)],[],obstacles=()))
        world.physics();audit=world.native_force_audit['hosts']['h0']
        self.assertLessEqual(audit['maximum_motor_acceleration'],.250001)
        self.assertGreater(audit['maximum_native_contact_force'],10.)
        self.assertGreater(audit['maximum_realized_acceleration'],1.)
        self.assertGreater(world.bodies[0].speed,.5) # Native impact velocity is not clipped away.
    def test_native_snapshot_preserves_velocity_and_motor_state(self):
        world=MotorBoundedVmasWorld.from_world(World(1,[Body('h0',5.,5.,target=(7.,5.))],[],obstacles=()))
        for _ in range(7):world.physics()
        restored=decode(encode(world));clear_native_cache(restored)
        for _ in range(10):world.physics();restored.physics()
        self.assertEqual(world.native_states,restored.native_states)
        self.assertEqual(world.native_force_audit,restored.native_force_audit)
if __name__=='__main__':unittest.main()
