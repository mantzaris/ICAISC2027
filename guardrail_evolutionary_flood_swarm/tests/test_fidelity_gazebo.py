import math,unittest
from pathlib import Path
from unittest.mock import patch
from gprme.world import World,Body
from gprme.fidelity_gazebo import GazeboWorld
from gprme.snapshot import encode

@unittest.skipUnless((Path(__file__).resolve().parents[1]/'cache/gazebo/root/usr/lib/x86_64-linux-gnu/libgz-sim8-physics-system.so.8.15.0').exists(),'local native Gazebo unavailable')
class GazeboAdapterTests(unittest.TestCase):
 def test_native_wheel_motion_never_calls_reference_integrator(self):
  world=GazeboWorld.from_world(World(1,[Body('h0',5.,5.,target=(8.,5.))],[],obstacles=()))
  try:
   with patch.object(World,'physics',side_effect=AssertionError('reference integration forbidden')):
    for _ in range(20):world.physics()
   self.assertGreater(world.bodies[0].x,5.35);self.assertEqual(world.native_steps,20)
   self.assertTrue(math.isfinite(world.bodies[0].speed));self.assertEqual(world.backend_identity()['device'],'cpu')
   self.assertTrue((Path(__file__).resolve().parents[1]/world.native_run_path/'native_trace.jsonl').is_file())
  finally:world.close()
 def test_invalid_native_dt_rejected_before_process_start(self):
  for dt in (0.,-.1,.015,float('nan'),float('inf')):
   world=GazeboWorld.from_world(World(1,[Body('h0',5.,5.)],[],dt=dt))
   with patch('gprme.fidelity_gazebo.subprocess.Popen',side_effect=AssertionError('invalid input started native process')):
    with self.assertRaises(ValueError):world._native()
 def test_unavailable_state_and_host_removal_cannot_silently_substitute(self):
  with self.assertRaises(ValueError):GazeboWorld.from_world(World(1,[Body('h0',5.,5.)],[],host_failure=(5.,'h0')))
  world=GazeboWorld.from_world(World(1,[Body('h0',5.,5.)],[]))
  with self.assertRaises((ValueError,TypeError)):encode(world)
if __name__=='__main__':unittest.main()
