import importlib.util,math,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def load(name,path):
    spec=importlib.util.spec_from_file_location(name,path);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
@unittest.skipUnless((ROOT/'cache/fidelity_packages/vmas').exists(),'native VMAS unavailable')
class NativeMicrostepDevelopmentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner=load('microstep_runner',ROOT/'scripts/run_vmas_microstep_development.py')
        cls.native=load('native_primitives',ROOT/'scripts/run_vmas_primitives.py');cls.native.torch.set_num_threads(1)
    def test_recomputed_native_microsteps_remove_known_heading_lag(self):
        m=self.native;w=self.runner.make_world(m,4,800,False,False);a=w.agents[0]
        for _ in range(4):
            a.action.u=m.torch.tensor([[0.,.5]]);a.dynamics.process_action();w.step()
        self.assertAlmostEqual(float(a.state.rot[0,0]),.05,places=6)
        self.assertEqual(w._substeps,1);self.assertEqual(w.dt,.025)
        # Compare the unmodified retained internal-substep force contract.
        old=m.World(batch_dim=1,device=m.torch.device('cpu'),dt=.1,substeps=4,drag=0,linear_friction=0,angular_friction=0)
        b=m.Agent(name='old',rotatable=True,dynamics=m.DiffDrive(old,integration='rk4'));old.add_agent(b)
        b.set_pos(m.torch.zeros(2),batch_index=None);b.set_rot(m.torch.zeros(1),batch_index=None);b.set_vel(m.torch.zeros(2),batch_index=None);b.set_ang_vel(m.torch.zeros(1),batch_index=None)
        b.action.u=m.torch.tensor([[0.,.5]]);b.dynamics.process_action();old.step()
        self.assertAlmostEqual(float(b.state.rot[0,0]),.03125,places=6)
    def test_contact_state_is_native_and_force_spikes_are_visible(self):
        m=self.native;w=self.runner.make_world(m,4,800,True,False);a,b=w.agents
        a.set_pos(m.torch.tensor([-.2,0.]),batch_index=None);b.set_pos(m.torch.tensor([.2,0.]),batch_index=None)
        for agent in [a,b]:agent.action.u=m.torch.zeros((1,2));agent.dynamics.process_action()
        w.step()
        self.assertLess(float(a.state.pos[0,0]),-.2);self.assertGreater(float(b.state.pos[0,0]),.2)
        self.assertGreater(float(m.torch.linalg.vector_norm(w.forces_dict[a])),10.)
        self.assertEqual(float(m.torch.linalg.vector_norm(a.state.force)),0.)
if __name__=='__main__':unittest.main()
