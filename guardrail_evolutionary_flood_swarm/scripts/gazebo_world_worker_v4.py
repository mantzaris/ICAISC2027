#!/usr/bin/env python3
"""Revision4 native Gazebo: verified recursive host removal during zero-time paused updates."""
import argparse,json,math,os,resource,socket,time,xml.etree.ElementTree as ET
from pathlib import Path
from run_gazebo_primitives import robot
ROOT=next(p for p in Path(__file__).resolve().parents if (p/'cache/gazebo/root/usr/lib').is_dir())
LIB=ROOT/'cache/gazebo/root/usr/lib/x86_64-linux-gnu'

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--fd',type=int,required=True);parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args()
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 import gz.math7
 import gz.sim8 as sim
 from gz.transport13 import Node
 from gz.msgs10.entity_pb2 import Entity
 from gz.msgs10.boolean_pb2 import Boolean
 from gz.msgs10.world_control_pb2 import WorldControl
 node=Node()
 sock=socket.socket(fileno=args.fd);stream=sock.makefile('rwb',buffering=0)
 def receive():
  line=stream.readline()
  if not line:raise EOFError('parent closed native channel')
  return json.loads(line)
 def send(value):stream.write((json.dumps(value,separators=(',',':'),allow_nan=False)+'\n').encode())
 config=receive();models=''
 for body in config['bodies']:
  element=ET.fromstring(robot(body['id'],body['x'],body['heading']));element.find('pose').text=f"{body['x']} {body['y']} 0 0 0 {body['heading']}";models+=ET.tostring(element,encoding='unicode')
 for index,(x0,y0,x1,y1) in enumerate(config['obstacles']+[[-1,-1,0,41],[40,-1,41,41],[0,-1,40,0],[0,40,40,41]]):
  models+=f'<model name="obstacle{index}"><static>true</static><pose>{(x0+x1)/2} {(y0+y1)/2} 1 0 0 0</pose><link name="wall"><collision name="wall"><geometry><box><size>{x1-x0} {y1-y0} 2</size></box></geometry></collision></link></model>'
 sdf=f'''<?xml version="1.0"?><sdf version="1.10"><world name="native"><gravity>0 0 -9.81</gravity><physics name="physics" type="ignored"><max_step_size>0.01</max_step_size><real_time_factor>0</real_time_factor></physics><plugin filename="{LIB/'libgz-sim8-physics-system.so.8.15.0'}" name="gz::sim::systems::Physics"><engine><filename>{LIB/'libgz-physics7-dartsim-plugin.so.7.9.0'}</filename></engine></plugin><plugin filename="{LIB/'libgz-sim8-user-commands-system.so.8.15.0'}" name="gz::sim::systems::UserCommands"/><model name="floor"><static>true</static><link name="floor"><collision name="floor"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry><surface><friction><ode><mu>1</mu><mu2>1</mu2></ode></friction></surface></collision></link></model>{models}</world></sdf>'''
 path=args.directory/'world.sdf';path.write_text(sdf);fixture=sim.TestFixture(str(path));handles={};commands={};states={};iterations=0;microstates=[];desired_heading={} ;command_audit={};removed=set();pending_removals=set();removal_audit=[];pause_started=None;unpause_requested=False;sim_time=0.
 def pre(info,ecm):
  nonlocal handles
  if not handles:
   world=sim.World(sim.world_entity(ecm))
   for body in config['bodies']:
    name=body['id'];model=sim.Model(world.model_by_name(ecm,name));link=sim.Link(model.link_by_name(ecm,'body'));link.enable_velocity_checks(ecm)
    handles[name]=(link,sim.Joint(model.joint_by_name(ecm,'left_joint')),sim.Joint(model.joint_by_name(ecm,'right_joint')))
  if info.paused:return
  if pending_removals and not unpause_requested:raise RuntimeError('physics advanced before removal acknowledgement')
  for name,(link,left,right) in handles.items():
   if name in removed:continue
   command=commands[name];phase=(info.iterations-1)%config['native_steps_per_tick']
   fraction=(phase+1)/config['native_steps_per_tick']
   velocity=command['old_speed']+(command['endpoint_speed']-command['old_speed'])*fraction
   pose=link.world_pose(ecm);heading=pose.rot().yaw() if pose is not None else command['old_heading']
   error=(desired_heading[name]-heading+math.pi)%(2*math.pi)-math.pi
   yaw=max(-1.,min(1.,command['yaw_rate']+config['heading_gain']*error))
   left.set_velocity(ecm,[(velocity-yaw*config['effective_track']/2)/.1]);right.set_velocity(ecm,[(velocity+yaw*config['effective_track']/2)/.1])
   command_audit[name]={'linear_command':velocity,'yaw_command':yaw,'native_heading_before':heading,'desired_heading_before':desired_heading[name]}
   desired_heading[name]+=command['yaw_rate']*.01
 def post(info,ecm):
  nonlocal states,iterations,unpause_requested,sim_time
  sim_time=info.sim_time.total_seconds()
  if info.paused:
   if not pending_removals:raise RuntimeError('unexpected paused update')
   if time.monotonic()-pause_started>10.:raise RuntimeError('native removal acknowledgement timeout')
   native_world=sim.World(sim.world_entity(ecm))
   presence={name:bool(native_world.model_by_name(ecm,name)) for name in pending_removals}
   removal_audit.append({'iteration':info.iterations,'sim_time':sim_time,'paused':True,'dt':info.dt.total_seconds(),'presence':presence})
   trace.write(json.dumps({'event':'paused_removal_audit',**removal_audit[-1]})+'\n');trace.flush();os.fsync(trace.fileno())
   if not any(presence.values()) and not unpause_requested:
    for name in pending_removals:
     model=sim.Model(native_world.model_by_name(ecm,name))
     if model.valid(ecm):raise RuntimeError('removed model still valid')
    removed.update(pending_removals)
    ok,response=node.request('/world/native/control',WorldControl(pause=False),WorldControl,Boolean,1000)
    if not ok or not response.data:raise RuntimeError('native resume request failed')
    unpause_requested=True
   return
  iterations=info.iterations
  states={}
  for name,(link,left,right) in handles.items():
   if name in removed:continue
   pose=link.world_pose(ecm);vel=link.world_linear_velocity(ecm);angular=link.world_angular_velocity(ecm)
   if pose is None or vel is None or angular is None:raise RuntimeError('missing native state measurement')
   states[name]={'position':[pose.pos().x(),pose.pos().y()],'height':pose.pos().z(),'heading':pose.rot().yaw(),'velocity':[vel.x(),vel.y()],'angular_velocity':angular.z()}
  microstates.append({'iteration':iterations,'sim_time':sim_time,'states':states.copy(),'actuator':command_audit.copy(),'removed':sorted(removed)})
 fixture.on_pre_update(pre);fixture.on_post_update(post);fixture.finalize();send({'status':'ready','sdf_path':str(path)})
 with (args.directory/'native_trace.jsonl').open('w') as trace:
  while True:
   request=receive()
   trace.write(json.dumps({'event':'request_received','request':request,'prior_sim_time':sim_time})+'\n');trace.flush();os.fsync(trace.fileno())
   if request['operation']=='close':send({'status':'closed'});break
   if request['operation']!='step':raise ValueError('unknown native operation')
   commands=request['commands'];microstates.clear();command_audit.clear();removal_audit.clear()
   requested=set(request.get('remove',[]));all_names=set(b['id'] for b in config['bodies'])
   if not requested<=all_names or requested & removed:raise ValueError('unknown or repeated removal')
   pending_removals=requested;unpause_requested=False;pause_started=time.monotonic()
   for name in sorted(requested):
    if not fixture.server().has_entity(name,0):raise RuntimeError('requested native host absent before removal')
    ok,response=node.request('/world/native/remove',Entity(name=name,type=Entity.MODEL),Entity,Boolean,1000)
    if not ok or not response.data:raise RuntimeError('native removal enqueue failed')
   desired_heading={name:command['old_heading'] for name,command in commands.items()}
   if set(commands)!=(all_names-removed-requested):raise ValueError('body command mismatch')
   old=iterations;old_time=sim_time
   if not fixture.server().run(True,config['native_steps_per_tick'],bool(requested)):raise RuntimeError('native server run failed')
   if iterations-old!=config['native_steps_per_tick']:raise RuntimeError('native time did not advance exactly')
   if abs(sim_time-old_time-config['native_steps_per_tick']*.01)>1e-9:raise RuntimeError('native simulation clock changed incorrectly')
   if requested and (not unpause_requested or any(fixture.server().has_entity(name,0) for name in requested)):raise RuntimeError('native removal not verified')
   if any(row['sim_time']!=old_time or row['dt']!=0. for row in removal_audit):raise RuntimeError('removal advanced native simulation clock')
   response={'status':'stepped','iterations':iterations,'sim_time':sim_time,'states':states,'microstates':microstates,'removed':sorted(removed),'removal_audit':removal_audit};trace.write(json.dumps({'commands':commands,**response},separators=(',',':'))+'\n');trace.flush();os.fsync(trace.fileno());send(response)
 stream.close();sock.close()
if __name__=='__main__':main()
