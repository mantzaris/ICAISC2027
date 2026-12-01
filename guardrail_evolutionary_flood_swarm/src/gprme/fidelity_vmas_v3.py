"""Revisioned native microstep adapter with separately bounded motor force.

Contact forces remain native and uncapped. Neither pose nor velocity is replaced
with CPU integration results; actual native velocity feeds the next outer tick.
"""
from dataclasses import dataclass,field
import copy,math,weakref
from .world import World
from .fidelity_vmas import VmasWorld,_runtime,_NATIVE
from .snapshot import register_snapshot_type

@dataclass
class MotorBoundedVmasWorld(VmasWorld):
    native_microsteps: int = 4
    native_contact_force: float = 800.
    motor_acceleration_limit: float = .25
    native_force_audit: dict = field(default_factory=dict)
    native_engine: str = 'vmas_1.5.2_microstep4_motorbound_v3_cpu'

    @classmethod
    def from_world(cls,world):
        if type(world) is not World:raise TypeError('explicit truth composition required')
        result=cls.__new__(cls);result.__dict__.update(copy.deepcopy(vars(world)))
        result.native_states={};result.native_steps=0;result.native_substeps=1
        result.native_microsteps=4;result.native_contact_force=800.;result.native_contact_tolerance=.05
        result.motor_acceleration_limit=.25;result.native_force_audit={}
        result.native_engine='vmas_1.5.2_microstep4_motorbound_v3_cpu'
        return result

    def backend_identity(self):
        identity=super().backend_identity()
        identity.update(native_microsteps=self.native_microsteps,native_dt=self.dt/self.native_microsteps,
                        motor_acceleration_limit=self.motor_acceleration_limit,
                        motor_force_policy='cap only commanded translation force at mass*0.25; preserve independent native contact force',
                        pose_or_velocity_injection=False,contact_velocity_clamping=False)
        return identity

    def _native_world(self):
        if id(self) in _NATIVE:return _NATIVE[id(self)]
        torch,vmas,Agent,NativeWorld,Sphere,Landmark,Box,DiffDrive=_runtime()
        if self.native_microsteps!=4 or self.native_substeps!=1 or self.motor_acceleration_limit!=.25:raise ValueError('unregistered native actuator settings')
        native=NativeWorld(batch_dim=1,device=torch.device('cpu'),dt=self.dt/self.native_microsteps,
                          substeps=1,drag=0.,linear_friction=0.,angular_friction=0.,collision_force=self.native_contact_force)
        agents={}
        for body in sorted(self.bodies,key=lambda b:b.id):
            # No post-contact speed clipping; only motor force is bounded.
            agent=Agent(name=body.id,shape=Sphere(radius=.25),collide=True,rotatable=True,
                        u_range=[.5,1.],dynamics=DiffDrive(native,integration='rk4'))
            native.add_agent(agent)
            state=self.native_states.get(body.id,{'position':[body.x,body.y],'heading':body.heading,
                         'velocity':[body.speed*math.cos(body.heading),body.speed*math.sin(body.heading)],'angular_velocity':0.})
            agent.set_pos(torch.tensor(state['position'],dtype=torch.float32),batch_index=None)
            agent.set_rot(torch.tensor([state['heading']],dtype=torch.float32),batch_index=None)
            agent.set_vel(torch.tensor(state['velocity'],dtype=torch.float32),batch_index=None)
            agent.set_ang_vel(torch.tensor([state['angular_velocity']],dtype=torch.float32),batch_index=None)
            agents[body.id]=agent
        rectangles=list(self.obstacles)+[(-1.,-1.,0.,41.),(40.,-1.,41.,41.),(0.,-1.,40.,0.),(0.,40.,40.,41.)]
        for index,(x0,y0,x1,y1) in enumerate(rectangles):
            obstacle=Landmark(name=f'obstacle{index}',shape=Box(length=x1-x0,width=y1-y0),collide=True,movable=False)
            native.add_landmark(obstacle);obstacle.set_pos(torch.tensor([(x0+x1)/2,(y0+y1)/2]),batch_index=None);obstacle.set_rot(torch.zeros(1),batch_index=None)
        _NATIVE[id(self)]=(native,agents);weakref.finalize(self,_NATIVE.pop,id(self),None)
        return native,agents

    def physics(self):
        if not math.isfinite(self.dt) or self.dt<=0:raise ValueError('invalid native timestep')
        torch,*_=_runtime();native,agents=self._native_world();before={b.id:(b.x,b.y) for b in self.bodies};events=[];commands={}
        for body in sorted(self.bodies,key=lambda b:b.id):
            command=self.drive_command(body);commands[body.id]=command
            if command is not None:events.extend(command.events)
        audit={body.id:{'maximum_motor_acceleration':0.,'maximum_requested_motor_acceleration':0.,
                       'maximum_native_contact_force':0.,'maximum_realized_acceleration':0.,'force_saturated_microsteps':0} for body in self.bodies}
        peakpenetration=0.
        with torch.no_grad():
            for micro in range(self.native_microsteps):
                previous_velocity={name:agent.state.vel.clone() for name,agent in agents.items()}
                for body in self.bodies:
                    agent=agents[body.id];command=commands[body.id]
                    agent._movable=body.alive;agent._rotatable=body.alive;agent._collide=body.alive
                    if command is None:
                        # Lifecycle removal only, matching the original adapter.
                        agent.set_vel(torch.zeros(2),batch_index=None);agent.set_ang_vel(torch.zeros(1),batch_index=None);speed,yaw=0.,0.
                    else:
                        fraction=(micro+1)/self.native_microsteps
                        speed=command.old_speed+(command.endpoint_speed-command.old_speed)*fraction;yaw=command.yaw_rate
                    agent.action.u=torch.tensor([[speed,yaw]],dtype=torch.float32);agent.dynamics.process_action()
                    force=agent.state.force;norm=torch.linalg.vector_norm(force,dim=-1,keepdim=True);maximum=agent.mass*self.motor_acceleration_limit
                    requested=float(norm[0,0])/agent.mass
                    if requested>self.motor_acceleration_limit+1e-6:audit[body.id]['force_saturated_microsteps']+=1
                    agent.state.force=force*torch.clamp(maximum/torch.clamp(norm,min=1e-30),max=1.)
                    audit[body.id]['maximum_requested_motor_acceleration']=max(audit[body.id]['maximum_requested_motor_acceleration'],requested)
                    audit[body.id]['maximum_motor_acceleration']=max(audit[body.id]['maximum_motor_acceleration'],float(torch.linalg.vector_norm(agent.state.force))/agent.mass)
                native.step()
                for body in self.bodies:
                    agent=agents[body.id]
                    contact=native.forces_dict[agent]-agent.state.force
                    audit[body.id]['maximum_native_contact_force']=max(audit[body.id]['maximum_native_contact_force'],float(torch.linalg.vector_norm(contact)))
                    audit[body.id]['maximum_realized_acceleration']=max(audit[body.id]['maximum_realized_acceleration'],float(torch.linalg.vector_norm(agent.state.vel-previous_velocity[body.id]))/native.dt)
                living=[agents[b.id] for b in self.bodies if b.alive]
                for i,a in enumerate(living):
                    for b in living[i+1:]:peakpenetration=max(peakpenetration,.5-float(torch.linalg.vector_norm(a.state.pos-b.state.pos)))
            for body in self.bodies:
                agent=agents[body.id];position=agent.state.pos[0].tolist();velocity=agent.state.vel[0].tolist()
                heading=float(agent.state.rot[0,0]);angular=float(agent.state.ang_vel[0,0])
                self.native_states[body.id]={'position':position,'velocity':velocity,'heading':heading,'angular_velocity':angular}
                body.x,body.y=position;body.heading=heading;body.speed=math.hypot(*velocity)
                if body.alive:self.settle_drive(body,math.dist(before[body.id],position))
        self.native_steps+=1;self.native_force_audit={'hosts':audit,'maximum_microstep_pair_penetration_m':peakpenetration}
        events.append({'kind':'native_actuator_audit','engine':self.native_engine,**self.native_force_audit})
        return events

register_snapshot_type('MotorBoundedVmasWorld',MotorBoundedVmasWorld)
