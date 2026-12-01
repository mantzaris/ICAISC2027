"""Explicit calibrated wheel-actuator revision; original Gazebo adapter retained."""
from dataclasses import dataclass
import hashlib,json,math,os,socket,subprocess,uuid,weakref
from pathlib import Path
from .fidelity_gazebo import GazeboWorld,_project,_NATIVE,_close

@dataclass
class CalibratedGazeboWorld(GazeboWorld):
    native_engine: str = 'gazebo_8.15_dart_calibrated_actuator_v3_cpu'
    worker_script_path: str | None = None
    native_microstates: list | None = None

    @classmethod
    def from_world(cls,world,*,worker_path=None):
        result=super().from_world(world);result.native_engine='gazebo_8.15_dart_calibrated_actuator_v3_cpu'
        result.worker_script_path=str(Path(worker_path).resolve()) if worker_path else None;result.native_microstates=[]
        return result

    def _worker(self):return Path(self.worker_script_path) if self.worker_script_path else _project()/'scripts/gazebo_world_worker_v3.py'

    def backend_identity(self):
        root=_project();sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest();worker=self._worker()
        geometry=worker.parent/'run_gazebo_primitives.py'
        return {'engine':self.native_engine,'device':'cpu','native_dt':.01,'command_dt':self.dt,
                'wheel_radius':.1,'physical_track':.44,'effective_kinematic_track':.4,'heading_gain':2.,'body_radius':.25,
                'dependency_manifest_sha256':sha(root/'data/manifests/local_gazebo_dependencies.json'),
                'worker_sha256':sha(worker),'geometry_source_sha256':sha(geometry),
                'snapshot_supported':False,'host_failure_supported':False,'motor_force_observed':False,
                'pose_or_velocity_injection':False,'heading_phase':'Reset from measured actual heading at each0.1s shared command boundary; native feedback thereafter.'}

    def _native(self):
        if id(self) in _NATIVE:return _NATIVE[id(self)]
        if self.native_steps:raise RuntimeError('cannot restore hidden Gazebo solver state from measured poses')
        if not math.isfinite(self.dt) or self.dt<=0 or abs(round(self.dt/.01)*.01-self.dt)>1e-10:raise ValueError('native dt must divide positive command dt')
        root=_project();lib=root/'cache/gazebo/root/usr/lib/x86_64-linux-gnu';folder=root/'work/fidelity/gazebo-native-v3'/uuid.uuid4().hex;folder.mkdir(parents=True)
        self.native_run_path=str(folder.relative_to(root));left,right=socket.socketpair();left.settimeout(45)
        env=dict(os.environ,GZ_SIM_SERVER_CONFIG_PATH=str(root/'cache/gazebo/root/usr/share/gz/gz-sim8/server.config'),GZ_PARTITION='gprme-v3-'+folder.name,GZ_IP='127.0.0.1',GZ_SIM_SYSTEM_PLUGIN_PATH=str(lib),GZ_SIM_PHYSICS_ENGINE_PATH=str(lib),SDF_PATH=str(root/'cache/gazebo/root/usr/share/sdformat14/1.11'),PYTHONPATH=str(root/'cache/gazebo/root/usr/lib/python3/dist-packages'),LD_LIBRARY_PATH=str(lib),CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
        log=(folder/'worker.log').open('x');process=subprocess.Popen(['/usr/bin/python3',str(self._worker()),'--fd',str(right.fileno()),'--directory',str(folder)],pass_fds=(right.fileno(),),cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        right.close();stream=left.makefile('rwb');native=(process,stream,left,log);_NATIVE[id(self)]=native;weakref.finalize(self,_close,id(self))
        config={'bodies':[{'id':b.id,'x':b.x,'y':b.y,'heading':b.heading} for b in self.bodies],'obstacles':list(self.obstacles),'native_steps_per_tick':round(self.dt/.01),'effective_track':.4,'heading_gain':2.}
        (folder/'initial_config.json').write_text(json.dumps(config,indent=2)+'\n');stream.write((json.dumps(config)+'\n').encode());stream.flush();response=json.loads(stream.readline())
        if response['status']!='ready':raise RuntimeError('native worker failed startup')
        return native

    def physics(self):
        if self.host_failure is not None or any(not b.alive for b in self.bodies):raise RuntimeError('Gazebo host removal unsupported')
        process,stream,sock,log=self._native();before={b.id:(b.x,b.y) for b in self.bodies};events=[];commands={}
        for body in sorted(self.bodies,key=lambda b:b.id):
            command=self.drive_command(body);events.extend(command.events)
            commands[body.id]={key:getattr(command,key) for key in ['old_speed','endpoint_speed','old_heading','yaw_rate']}
        stream.write((json.dumps({'operation':'step','commands':commands},allow_nan=False)+'\n').encode());stream.flush();response=json.loads(stream.readline())
        if response.get('status')!='stepped' or set(response['states'])!=set(commands):raise RuntimeError('invalid native response')
        self.native_states=response['states'];self.native_microstates=response['microstates'];self.native_steps+=1
        for body in self.bodies:
            state=self.native_states[body.id];body.x,body.y=state['position'];body.heading=state['heading'];body.speed=math.hypot(*state['velocity']);self.settle_drive(body,math.dist(before[body.id],state['position']))
        return events
