"""Native VMAS dynamics behind the shared public navigation/drive interface.

The reference controller supplies bounded drive commands only. All positions,
headings, velocities, and contacts are integrated by VMAS. Native tensors live
in an external cache; snapshots retain complete numeric native state instead.
"""
from dataclasses import dataclass,field
import copy
import hashlib
import math
from pathlib import Path
import sys
import weakref
from .world import World
from .snapshot import register_snapshot_type

_NATIVE={}
_RUNTIME=None

def _runtime():
    global _RUNTIME
    if _RUNTIME is None:
        target=next((parent/'cache/fidelity_packages' for parent in Path(__file__).resolve().parents if (parent/'cache/fidelity_packages/vmas').is_dir()),Path(__file__).resolve().parents[2]/'cache/fidelity_packages')
        if target.is_dir() and str(target) not in sys.path:sys.path.insert(0,str(target))
        import torch
        import vmas
        from vmas.simulator.core import Agent,World as NativeWorld,Sphere,Landmark,Box
        from vmas.simulator.dynamics.diff_drive import DiffDrive
        if vmas.__version__!='1.5.2':raise RuntimeError('native adapter requires pinned VMAS1.5.2')
        _RUNTIME=(torch,vmas,Agent,NativeWorld,Sphere,Landmark,Box,DiffDrive)
    return _RUNTIME

def clear_native_cache(world):
    """Drop only the disposable engine object; numeric snapshot state remains."""
    _NATIVE.pop(id(world),None)

@dataclass
class VmasWorld(World):
    native_states: dict = field(default_factory=dict,repr=False)
    native_steps: int = 0
    native_substeps: int = 1
    native_contact_force: float = 100.
    native_contact_tolerance: float = .05
    native_engine: str = 'vmas_1.5.2_diffdrive_cpu'

    @classmethod
    def from_world(cls,world,*,substeps=1,contact_force=100.):
        if type(world) is not World:raise TypeError('combine alternative truth backends with an explicit adapter class')
        result=cls.__new__(cls);result.__dict__.update(copy.deepcopy(vars(world)))
        result.native_states={};result.native_steps=0;result.native_substeps=substeps
        result.native_contact_force=contact_force;result.native_contact_tolerance=.05;result.native_engine='vmas_1.5.2_diffdrive_cpu'
        return result

    def backend_identity(self):
        torch,vmas,*_= _runtime();folder=Path(vmas.__file__).resolve().parent
        return {'engine':self.native_engine,'vmas_version':vmas.__version__,'torch_version':torch.__version__,
                'device':'cpu','dt':self.dt,'substeps':self.native_substeps,'contact_force':self.native_contact_force,
                'source_sha256':{str(path.relative_to(folder)):hashlib.sha256(path.read_bytes()).hexdigest()
                    for path in sorted(folder.rglob('*.py'))}}

    def _native_world(self):
        if id(self) in _NATIVE:return _NATIVE[id(self)]
        torch,vmas,Agent,NativeWorld,Sphere,Landmark,Box,DiffDrive=_runtime()
        if self.native_substeps<1 or self.native_contact_force<=0:raise ValueError('invalid native integration contract')
        native=NativeWorld(batch_dim=1,device=torch.device('cpu'),dt=self.dt,substeps=self.native_substeps,
            drag=0.,linear_friction=0.,angular_friction=0.,collision_force=self.native_contact_force)
        agents={}
        for body in sorted(self.bodies,key=lambda item:item.id):
            agent=Agent(name=body.id,shape=Sphere(radius=.25),collide=True,rotatable=True,
                max_speed=.5,u_range=[.5,1.],dynamics=DiffDrive(native,integration='rk4'))
            native.add_agent(agent)
            state=self.native_states.get(body.id,{'position':[body.x,body.y],'heading':body.heading,
                'velocity':[body.speed*math.cos(body.heading),body.speed*math.sin(body.heading)],'angular_velocity':0.})
            agent.set_pos(torch.tensor(state['position'],dtype=torch.float32),batch_index=None)
            agent.set_rot(torch.tensor([state['heading']],dtype=torch.float32),batch_index=None)
            agent.set_vel(torch.tensor(state['velocity'],dtype=torch.float32),batch_index=None)
            agent.set_ang_vel(torch.tensor([state['angular_velocity']],dtype=torch.float32),batch_index=None)
            agents[body.id]=agent
        # Explicit physical walls preserve the same public40m square; centers
        # are never replaced with CPU-projected positions after native stepping.
        rectangles=list(self.obstacles)+[(-1.,-1.,0.,41.),(40.,-1.,41.,41.),(0.,-1.,40.,0.),(0.,40.,40.,41.)]
        for index,(x0,y0,x1,y1) in enumerate(rectangles):
            obstacle=Landmark(name=f'obstacle{index}',shape=Box(length=x1-x0,width=y1-y0),collide=True,movable=False)
            native.add_landmark(obstacle);obstacle.set_pos(torch.tensor([(x0+x1)/2,(y0+y1)/2]),batch_index=None);obstacle.set_rot(torch.zeros(1),batch_index=None)
        _NATIVE[id(self)]=(native,agents)
        weakref.finalize(self,_NATIVE.pop,id(self),None)
        return native,agents

    def physics(self):
        if not math.isfinite(self.dt) or self.dt<=0:raise ValueError('invalid native timestep')
        torch,*_=_runtime();native,agents=self._native_world();events=[];before={b.id:(b.x,b.y) for b in self.bodies}
        commands={}
        # Shared commands use actual native positions from the preceding tick.
        # Unlike the reference's sorted sequential integration, native bodies
        # integrate together, and this scheduling difference remains explicit.
        for body in sorted(self.bodies,key=lambda item:item.id):
            command=self.drive_command(body);commands[body.id]=command
            if command is not None:events.extend(command.events)
        with torch.no_grad():
            for body in self.bodies:
                agent=agents[body.id];command=commands[body.id]
                # Pinned VMAS exposes lifecycle properties read-only. These two
                # flags implement the same externally failed-host disappearance.
                agent._movable=body.alive;agent._rotatable=body.alive;agent._collide=body.alive
                if command is None:
                    agent.set_vel(torch.zeros(2),batch_index=None);agent.set_ang_vel(torch.zeros(1),batch_index=None)
                    velocity,yaw=0.,0.
                else:velocity,yaw=command.endpoint_speed,command.yaw_rate
                agent.action.u=torch.tensor([[velocity,yaw]],dtype=torch.float32)
                agent.dynamics.process_action()
            native.step()
            for body in self.bodies:
                agent=agents[body.id]
                position=agent.state.pos[0].tolist();velocity=agent.state.vel[0].tolist()
                heading=float(agent.state.rot[0,0]);angular=float(agent.state.ang_vel[0,0])
                self.native_states[body.id]={'position':position,'velocity':velocity,'heading':heading,'angular_velocity':angular}
                body.x,body.y=position;body.heading=heading;body.speed=math.hypot(*velocity)
                if body.alive:self.settle_drive(body,math.dist(before[body.id],position))
        self.native_steps+=1
        for index,body in enumerate(self.bodies):
            if not body.alive:continue
            for other in self.bodies[index+1:]:
                if not other.alive:continue
                penetration=max(0.,.5-math.dist((body.x,body.y),(other.x,other.y)))
                if penetration>1e-6:events.append({'kind':'native_contact','engine':self.native_engine,'hosts':[body.id,other.id],'penetration_m':penetration,'exceeds_development_tolerance':penetration>self.native_contact_tolerance})
            for rectangle in self.obstacles:
                x0,y0,x1,y1=rectangle
                distance=math.hypot(body.x-max(x0,min(x1,body.x)),body.y-max(y0,min(y1,body.y)))
                penetration=max(0.,.25-distance)
                if penetration>1e-6:events.append({'kind':'native_contact','engine':self.native_engine,'host':body.id,'obstacle':list(rectangle),'penetration_m':penetration,'exceeds_development_tolerance':penetration>self.native_contact_tolerance})
        return events

register_snapshot_type('VmasWorld',VmasWorld)
