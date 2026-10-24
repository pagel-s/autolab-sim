"""Driven four-axis contact fixture for finite recorded-position campaigns.

Each source film is provisioned externally onto the same synthetic disc. Source
XY coordinates are rescaled to an 8 mm square; this is a handling proxy, not the
paper's calibration. All four tip contacts are measured by PhysX.
"""
from pathlib import Path

class ProbeBackend:
 def __init__(self,*,contact_fault=False):
  from isaacsim import SimulationApp
  self.app=SimulationApp({'headless':True,'width':960,'height':720})
  import numpy as np
  from pxr import UsdPhysics,PhysxSchema
  from isaacsim.core.utils.stage import open_stage
  from isaacsim.core.api import World
  from isaacsim.core.prims import SingleRigidPrim
  from isaacsim.core.api.sensors import RigidContactView
  self.np=np;self.fault_pending=contact_fault;self.events=[];self.film=None
  root=Path(__file__).resolve().parents[1]
  open_stage(str(root/'assets/probe_fixture.usda'))
  self.world=World(stage_units_in_meters=1,physics_dt=.001,rendering_dt=1/30,physics_prim_path='/Asset/Physics')
  for prim in self.world.stage.Traverse():
   if prim.HasAPI(UsdPhysics.CollisionAPI):
    p=PhysxSchema.PhysxCollisionAPI.Apply(prim);p.CreateContactOffsetAttr(.00001);p.CreateRestOffsetAttr(0.)
  self.tips=[SingleRigidPrim(f'/Asset/Tip{i}',name=f'tip{i}') for i in range(4)]
  self.head=SingleRigidPrim('/Asset/Head',name='head')
  self.contacts=RigidContactView(prim_paths_expr=[f'/Asset/Tip{i}' for i in range(4)],filter_paths_expr=[['/Asset/Film'] for _ in range(4)],name='contact',prepare_contact_sensors=True,max_contact_count=64)
  self.world.reset()
  for p in self.tips+[self.head]:p.initialize()
  self.contacts.initialize(self.world.physics_sim_view)
  self.drives={n:UsdPhysics.DriveAPI(self.world.stage.GetPrimAtPath('/Asset/Joints/'+n),'angular' if n=='yaw' else 'linear') for n in ('x','y','z','yaw')}
  self.targets={n:0. for n in self.drives};self.settle(1000)
 def settle(self,n):
  for _ in range(n):self.world.step(render=False)
 def move(self,name,target):
  old=self.targets[name]
  for i in range(1000):
   u=(i+1)/1000;u=u*u*(3-2*u)
   self.drives[name].GetTargetPositionAttr().Set(old+(target-old)*u);self.world.step(render=False)
  self.targets[name]=target;self.settle(500)
 def position(self,point,positions):
  self.move('z',0.)
  if point['film']!=self.film:
   self.film=point['film'];self.events.append(dict(event='external_film_provision',film=self.film))
  same=[p['source_pose'] for p in positions.values() if p['film']==self.film]
  mapped=[]
  for axis in ('X Pose','Y Pose'):
   lo=min(p[axis] for p in same);hi=max(p[axis] for p in same)
   mapped.append(0. if hi==lo else .008*((point['source_pose'][axis]-lo)/(hi-lo)-.5))
  if self.fault_pending:mapped=[.0135,0.];self.fault_pending=False
  self.move('x',mapped[0]);self.move('y',mapped[1])
  yaw=(point['source_pose']['Theta Pose']+180)%360-180
  self.move('yaw',yaw)
  p,q=self.head.get_world_pose()
  actual_yaw=float(self.np.degrees(2*self.np.arctan2(q[3],q[0])))
  xy_error=float(self.np.linalg.norm(p[:2]-mapped));yaw_error=abs((actual_yaw-yaw+180)%360-180)
  self.events.append(dict(event='position',source_row=point['index'],proxy_xy_m=mapped,proxy_yaw_deg=yaw,measured_xy_error_m=xy_error,measured_yaw_error_deg=yaw_error))
  if xy_error>.0001 or yaw_error>1.:raise RuntimeError('probe positioning unverified')
 def valid_contact(self):
  np=self.np;forces=[]
  for _ in range(100):
   self.world.step(render=False);forces.append(np.linalg.norm(self.contacts.get_contact_force_matrix(dt=.001)[:,0,:],axis=1))
  forces=np.mean(forces,axis=0);h=self.head.get_world_pose()[0]
  strokes=[float(t.get_world_pose()[0][2]-(h[2]-.035)) for t in self.tips]
  valid=bool(np.all(forces>.02) and np.all(forces<.65) and all(-.00005<=s<=.00145 for s in strokes))
  self.events.append(dict(event='contact',forces_N=forces.tolist(),spring_travel_m=strokes,valid=valid))
  return valid
 def contact(self):self.move('z',-.0105);return self.valid_contact()
 def report(self):return dict(evidence_mode='isaac_contact',events=self.events,limitations=['synthetic disc and 8 mm XY rescaling; not source-film geometry or calibration','external provisioning between films','illumination state only; no optical/electrical physics','spring and drive gains are engineering assumptions'])
 def close(self):self.app.close()
