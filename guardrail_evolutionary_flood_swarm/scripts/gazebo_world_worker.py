#!/usr/bin/env python3
"""Native Gazebo process: drive-wheel commands in, native measured states out."""
import argparse,json,math,os,resource,socket,xml.etree.ElementTree as ET
from pathlib import Path
from run_gazebo_primitives import robot,LIB

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--fd',type=int,required=True);parser.add_argument('--directory',type=Path,required=True);args=parser.parse_args()
 resource.setrlimit(resource.RLIMIT_CORE,(0,0))
 import gz.math7
 import gz.sim8 as sim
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
 sdf=f'''<?xml version="1.0"?><sdf version="1.10"><world name="native"><gravity>0 0 -9.81</gravity><physics name="physics" type="ignored"><max_step_size>0.01</max_step_size><real_time_factor>0</real_time_factor></physics><plugin filename="{LIB/'libgz-sim8-physics-system.so.8.15.0'}" name="gz::sim::systems::Physics"><engine><filename>{LIB/'libgz-physics7-dartsim-plugin.so.7.9.0'}</filename></engine></plugin><model name="floor"><static>true</static><link name="floor"><collision name="floor"><geometry><plane><normal>0 0 1</normal><size>100 100</size></plane></geometry><surface><friction><ode><mu>1</mu><mu2>1</mu2></ode></friction></surface></collision></link></model>{models}</world></sdf>'''
 path=args.directory/'world.sdf';path.write_text(sdf);fixture=sim.TestFixture(str(path));handles={};commands={};states={};iterations=0
 def pre(info,ecm):
  nonlocal handles
  if not handles:
   world=sim.World(sim.world_entity(ecm))
   for body in config['bodies']:
    name=body['id'];model=sim.Model(world.model_by_name(ecm,name));link=sim.Link(model.link_by_name(ecm,'body'));link.enable_velocity_checks(ecm)
    handles[name]=(link,sim.Joint(model.joint_by_name(ecm,'left_joint')),sim.Joint(model.joint_by_name(ecm,'right_joint')))
  for name,(link,left,right) in handles.items():
   velocity,yaw=commands[name]
   left.set_velocity(ecm,[(velocity-yaw*.44/2)/.1]);right.set_velocity(ecm,[(velocity+yaw*.44/2)/.1])
 def post(info,ecm):
  nonlocal states,iterations
  iterations=info.iterations
  if iterations%config['native_steps_per_tick']:return
  states={}
  for name,(link,left,right) in handles.items():
   pose=link.world_pose(ecm);vel=link.world_linear_velocity(ecm);angular=link.world_angular_velocity(ecm)
   if pose is None or vel is None or angular is None:raise RuntimeError('missing native state measurement')
   states[name]={'position':[pose.pos().x(),pose.pos().y()],'height':pose.pos().z(),'heading':pose.rot().yaw(),'velocity':[vel.x(),vel.y()],'angular_velocity':angular.z()}
 fixture.on_pre_update(pre);fixture.on_post_update(post);fixture.finalize();send({'status':'ready','sdf_path':str(path)})
 with (args.directory/'native_trace.jsonl').open('w') as trace:
  while True:
   request=receive()
   if request['operation']=='close':send({'status':'closed'});break
   if request['operation']!='step':raise ValueError('unknown native operation')
   commands=request['commands']
   if set(commands)!=set(b['id'] for b in config['bodies']):raise ValueError('body command mismatch')
   old=iterations
   if not fixture.server().run(True,config['native_steps_per_tick'],False):raise RuntimeError('native server run failed')
   if iterations-old!=config['native_steps_per_tick']:raise RuntimeError('native time did not advance exactly')
   response={'status':'stepped','iterations':iterations,'states':states};trace.write(json.dumps({'commands':commands,**response},separators=(',',':'))+'\n');trace.flush();send(response)
 stream.close();sock.close()
if __name__=='__main__':main()
