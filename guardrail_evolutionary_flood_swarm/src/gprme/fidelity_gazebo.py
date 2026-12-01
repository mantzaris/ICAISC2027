"""Independent wheel-driven Gazebo/DART World adapter through a local CPU process.

Native positions are never supplied by the reference integrator. Native hidden
solver state is not serializable here: snapshot registration is intentionally
absent, and host-failure worlds are explicitly unsupported in this first adapter.
"""
from dataclasses import dataclass,field
import copy,hashlib,json,math,os,socket,subprocess,uuid,weakref
from pathlib import Path
from .world import World

_NATIVE={}
def _project():
 return next(parent for parent in Path(__file__).resolve().parents if (parent/'cache/gazebo/root/usr/lib').is_dir())
def _close(key):
 native=_NATIVE.pop(key,None)
 if native is None:return
 process,stream,sock,log=native
 try:
  stream.write(b'{"operation":"close"}\n');stream.flush();stream.readline()
 except (OSError,ValueError):pass
 finally:
  stream.close();sock.close()
  try:process.wait(timeout=5)
  except subprocess.TimeoutExpired:process.terminate();process.wait(timeout=5)
  log.close()

@dataclass
class GazeboWorld(World):
 native_engine: str = 'gazebo_8.15_dart_wheels_cpu'
 native_states: dict = field(default_factory=dict,repr=False)
 native_steps: int = 0
 native_run_path: str | None = None

 @classmethod
 def from_world(cls,world):
  if type(world) is not World:raise TypeError('alternative truth requires explicit adapter')
  if world.host_failure is not None or any(not b.alive or b.speed!=0 for b in world.bodies):raise ValueError('Gazebo adapter requires initially live stationary bodies and no host-failure intervention')
  result=cls.__new__(cls);result.__dict__.update(copy.deepcopy(vars(world)));result.native_engine='gazebo_8.15_dart_wheels_cpu';result.native_states={};result.native_steps=0;result.native_run_path=None
  return result

 def backend_identity(self):
  root=_project();sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
  return {'engine':self.native_engine,'device':'cpu','native_dt':.01,'command_dt':self.dt,'wheel_radius':.1,'track_width':.44,'body_radius':.25,'dependency_manifest_sha256':sha(root/'data/manifests/local_gazebo_dependencies.json'),'worker_sha256':sha(root/'scripts/gazebo_world_worker.py'),'embodiment_source_sha256':sha(root/'scripts/run_gazebo_primitives.py'),'snapshot_supported':False,'host_failure_supported':False}

 def _native(self):
  if id(self) in _NATIVE:return _NATIVE[id(self)]
  if self.native_steps:raise RuntimeError('cannot reconstruct native hidden Gazebo state from measured poses')
  if not math.isfinite(self.dt) or self.dt<=0 or abs(round(self.dt/.01)*.01-self.dt)>1e-10:raise ValueError('Gazebo command dt must be positive finite integral0.01s native steps')
  root=_project();lib=root/'cache/gazebo/root/usr/lib/x86_64-linux-gnu';folder=root/'work/fidelity/gazebo-native'/uuid.uuid4().hex;folder.mkdir(parents=True)
  self.native_run_path=str(folder.relative_to(root));left,right=socket.socketpair();left.settimeout(45)
  env=dict(os.environ,GZ_SIM_SERVER_CONFIG_PATH=str(root/'cache/gazebo/root/usr/share/gz/gz-sim8/server.config'),GZ_PARTITION='gprme-native-'+folder.name,GZ_IP='127.0.0.1',GZ_SIM_SYSTEM_PLUGIN_PATH=str(lib),GZ_SIM_PHYSICS_ENGINE_PATH=str(lib),SDF_PATH=str(root/'cache/gazebo/root/usr/share/sdformat14/1.11'),PYTHONPATH=str(root/'cache/gazebo/root/usr/lib/python3/dist-packages'),LD_LIBRARY_PATH=str(lib),CUDA_VISIBLE_DEVICES='')
  log=(folder/'worker.log').open('w');process=subprocess.Popen(['/usr/bin/python3',str(root/'scripts/gazebo_world_worker.py'),'--fd',str(right.fileno()),'--directory',str(folder)],pass_fds=(right.fileno(),),cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT);right.close();stream=left.makefile('rwb')
  native=(process,stream,left,log);_NATIVE[id(self)]=native;weakref.finalize(self,_close,id(self))
  config={'bodies':[{'id':b.id,'x':b.x,'y':b.y,'heading':b.heading} for b in self.bodies],'obstacles':list(self.obstacles),'native_steps_per_tick':round(self.dt/.01)};(folder/'initial_config.json').write_text(json.dumps(config,indent=2)+'\n')
  stream.write((json.dumps(config)+'\n').encode());stream.flush();response=json.loads(stream.readline())
  if response['status']!='ready':raise RuntimeError('native Gazebo startup failed')
  return native

 def physics(self):
  if self.host_failure is not None or any(not b.alive for b in self.bodies):raise RuntimeError('native Gazebo host removal is not implemented')
  native=self._native();process,stream,sock,log=native;before={b.id:(b.x,b.y) for b in self.bodies};events=[];commands={}
  for body in sorted(self.bodies,key=lambda b:b.id):
   command=self.drive_command(body);events.extend(command.events);commands[body.id]=[command.endpoint_speed,command.yaw_rate]
  stream.write((json.dumps({'operation':'step','commands':commands},allow_nan=False)+'\n').encode());stream.flush();response=json.loads(stream.readline())
  if response.get('status')!='stepped' or set(response['states'])!=set(commands):raise RuntimeError('invalid native response')
  self.native_states=response['states'];self.native_steps+=1
  for body in self.bodies:
   state=self.native_states[body.id];body.x,body.y=state['position'];body.heading=state['heading'];body.speed=math.hypot(*state['velocity']);self.settle_drive(body,math.dist(before[body.id],state['position']))
  return events

 def close(self):_close(id(self))
