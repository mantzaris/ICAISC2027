"""Host-removal extension; v3 actuation and all historical adapters retained."""
from dataclasses import dataclass
import copy,hashlib,json,math,os,socket,subprocess,uuid,weakref
from pathlib import Path
from .world import World
from .fidelity_gazebo import _project,_NATIVE,_close
from .fidelity_gazebo_v3 import CalibratedGazeboWorld

@dataclass
class HostRemovalGazeboWorld(CalibratedGazeboWorld):
    native_engine: str = 'gazebo_8.15_dart_host_removal_v4_cpu'
    @classmethod
    def from_world(cls,world,*,worker_path=None):
        if type(world) is not World:raise TypeError('alternative truth requires explicit adapter')
        clean=copy.deepcopy(world);clean.host_failure=None
        result=super().from_world(clean,worker_path=worker_path)
        result.host_failure=world.host_failure
        result.native_engine='gazebo_8.15_dart_host_removal_v4_cpu'
        result.removed_native_hosts=set();result.native_removal_audit=[]
        return result
    def _worker(self):
        return Path(self.worker_script_path) if self.worker_script_path else _project()/'scripts/gazebo_world_worker_v4.py'
    def backend_identity(self):
        result=super().backend_identity()
        result.update(host_failure_supported=True,host_removal_contract='recursive_native_model_removal_during_zero_time_paused_updates_before_next_physics_tick',capability_validation_required=True,
            user_commands_plugin_sha256=hashlib.sha256((_project()/'cache/gazebo/root/usr/lib/x86_64-linux-gnu/libgz-sim8-user-commands-system.so.8.15.0').read_bytes()).hexdigest())
        return result
    def _native(self):
        if id(self) in _NATIVE:return _NATIVE[id(self)]
        if self.native_steps:raise RuntimeError('cannot restore hidden Gazebo solver state')
        if not math.isfinite(self.dt) or self.dt<=0 or abs(round(self.dt/.01)*.01-self.dt)>1e-10:raise ValueError('native dt must divide positive command dt')
        root=_project();lib=root/'cache/gazebo/root/usr/lib/x86_64-linux-gnu'
        folder=root/'work/fidelity/gazebo-native-v4'/uuid.uuid4().hex;folder.mkdir(parents=True)
        self.native_run_path=str(folder.relative_to(root))
        owner=getattr(self,'evidence_owner',None)
        (folder/'owner.json').write_text(json.dumps({'parent_pid':os.getpid(),'owner':owner,'backend_identity':self.backend_identity()},indent=2)+'\n')
        if owner is not None:
            with Path(owner['native_paths_journal']).open('a') as journal:
                journal.write(json.dumps({'native_run_path':self.native_run_path,'parent_pid':os.getpid(),'backend_identity':self.backend_identity()})+'\n');journal.flush();os.fsync(journal.fileno())
        left,right=socket.socketpair();left.settimeout(45)
        env=dict(os.environ,GZ_SIM_SERVER_CONFIG_PATH=str(root/'cache/gazebo/root/usr/share/gz/gz-sim8/server.config'),GZ_PARTITION='gprme-v4-'+folder.name,GZ_IP='127.0.0.1',GZ_SIM_SYSTEM_PLUGIN_PATH=str(lib),GZ_SIM_PHYSICS_ENGINE_PATH=str(lib),SDF_PATH=str(root/'cache/gazebo/root/usr/share/sdformat14/1.11'),PYTHONPATH=str(root/'cache/gazebo/root/usr/lib/python3/dist-packages'),LD_LIBRARY_PATH=str(lib),CUDA_VISIBLE_DEVICES='',OMP_NUM_THREADS='1',OPENBLAS_NUM_THREADS='1',MKL_NUM_THREADS='1')
        log=(folder/'worker.log').open('x')
        try:process=subprocess.Popen(['/usr/bin/python3',str(self._worker()),'--fd',str(right.fileno()),'--directory',str(folder)],pass_fds=(right.fileno(),),cwd=root,env=env,stdout=log,stderr=subprocess.STDOUT)
        except BaseException:right.close();left.close();log.close();raise
        right.close();stream=left.makefile('rwb');native=(process,stream,left,log);_NATIVE[id(self)]=native;weakref.finalize(self,_close,id(self))
        config={'bodies':[{'id':b.id,'x':b.x,'y':b.y,'heading':b.heading} for b in self.bodies],'obstacles':list(self.obstacles),'native_steps_per_tick':round(self.dt/.01),'effective_track':.4,'heading_gain':2.}
        (folder/'initial_config.json').write_text(json.dumps(config,indent=2)+'\n')
        stream.write((json.dumps(config)+'\n').encode());stream.flush();response=json.loads(stream.readline())
        if response['status']!='ready':raise RuntimeError('native worker failed startup')
        return native
    def physics(self):
        if self.removed_native_hosts & {b.id for b in self.bodies if b.alive}:raise ValueError('native host resurrection unsupported')
        process,stream,sock,log=self._native()
        before={b.id:(b.x,b.y) for b in self.bodies};events=[];commands={}
        removed={b.id for b in self.bodies if not b.alive};new_removed=removed-self.removed_native_hosts
        for body in sorted(self.bodies,key=lambda b:b.id):
            if not body.alive:continue
            command=self.drive_command(body);events.extend(command.events)
            commands[body.id]={key:getattr(command,key) for key in ['old_speed','endpoint_speed','old_heading','yaw_rate']}
        stream.write((json.dumps({'operation':'step','commands':commands,'remove':sorted(new_removed)},allow_nan=False)+'\n').encode());stream.flush()
        response=json.loads(stream.readline())
        if response.get('status')!='stepped' or set(response['states'])!=set(commands) or set(response['removed'])!=removed:raise RuntimeError('invalid native removal response')
        if new_removed and (not response['removal_audit'] or any(response['removal_audit'][-1]['presence'].values())):raise RuntimeError('native removal acknowledgement missing')
        self.native_states=response['states'];self.native_microstates=response['microstates'];self.native_removal_audit=response['removal_audit'];self.native_steps+=1
        self.removed_native_hosts=removed
        for body in self.bodies:
            if not body.alive:body.speed=0.;body.target=None;continue
            state=self.native_states[body.id];body.x,body.y=state['position'];body.heading=state['heading'];body.speed=math.hypot(*state['velocity']);self.settle_drive(body,math.dist(before[body.id],state['position']))
        for host in sorted(new_removed):events.append({'kind':'native_host_removed','host':host,'native_sim_time':self.native_removal_audit[-1]['sim_time'],'paused_updates':len(self.native_removal_audit)})
        return events
