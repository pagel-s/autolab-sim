"""Four independent contact measurements: nominal, retracted and edge failure.

Drives physical joints; never teleports probe bodies or overrides contact data.
This validates a synthetic handling fixture, not source-film electrical physics.
"""
import json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]

def main():
 from isaacsim import SimulationApp
 app=SimulationApp({'headless':True,'width':960,'height':720})
 out=ROOT/'reports/probe-contact';out.mkdir(parents=True,exist_ok=True)
 report={'status':'running','evidence_mode':'isaac_contact','tests':[]}
 try:
  import numpy as np
  from pxr import UsdPhysics,PhysxSchema
  from isaacsim.core.utils.stage import open_stage
  from isaacsim.core.api import World
  from isaacsim.core.prims import SingleRigidPrim
  from isaacsim.core.api.sensors import RigidContactView
  from isaacsim.sensors.camera import Camera
  open_stage(str(ROOT/'assets/probe_fixture.usda'))
  world=World(stage_units_in_meters=1,physics_dt=.001,rendering_dt=1/30,physics_prim_path='/Asset/Physics')
  for prim in world.stage.Traverse():
   if prim.HasAPI(UsdPhysics.CollisionAPI):
    api=PhysxSchema.PhysxCollisionAPI.Apply(prim);api.CreateContactOffsetAttr(.00001);api.CreateRestOffsetAttr(0.)
  tips=[SingleRigidPrim(f'/Asset/Tip{i}',name=f'tip{i}') for i in range(4)]
  head=SingleRigidPrim('/Asset/Head',name='probe_head')
  contacts=RigidContactView(prim_paths_expr=[f'/Asset/Tip{i}' for i in range(4)],filter_paths_expr=[['/Asset/Film'] for _ in range(4)],name='tip_contacts',prepare_contact_sensors=True,max_contact_count=64)
  world.reset()
  for b in tips+[head]:b.initialize()
  contacts.initialize(world.physics_sim_view)
  camera=Camera('/Asset/Camera',resolution=(960,720));camera.initialize()
  drives={n:UsdPhysics.DriveAPI(world.stage.GetPrimAtPath('/Asset/Joints/'+n),'angular' if n=='yaw' else 'linear') for n in ('x','y','z','yaw')}
  targets={n:0. for n in drives}
  def settle(n):
   for _ in range(n):world.step(render=False)
  def move(name,target):
   old=targets[name]
   for i in range(1000):
    u=(i+1)/1000;u=u*u*(3-2*u)
    drives[name].GetTargetPositionAttr().Set(old+(target-old)*u);world.step(render=False)
   targets[name]=target;settle(500)
  def evidence(label):
   samples=[]
   for _ in range(100):
    world.step(render=False);samples.append(np.linalg.norm(contacts.get_contact_force_matrix(dt=.001)[:,0,:],axis=1))
   forces=np.mean(samples,axis=0)
   h=head.get_world_pose()[0]
   strokes=[float(t.get_world_pose()[0][2]-(h[2]-.035)) for t in tips]
   data=dict(case=label,forces_N=forces.tolist(),spring_travel_m=strokes,head_position_m=h.tolist(),
             valid_contact=bool(np.all(forces>.02) and np.all(forces<.65) and all(-.00005<=s<=.00145 for s in strokes)))
   report['tests'].append(data);print(data,flush=True)
   for _ in range(5):world.render()
   from PIL import Image
   rgba=camera.get_rgba()
   if rgba is not None and rgba.size:Image.fromarray(rgba.astype(np.uint8)).save(out/(label+'.png'))
   return data
  settle(1000);move('z',-.0105);nominal=evidence('nominal')
  move('z',0.);retracted=evidence('retracted')
  move('x',.012);move('z',-.0105);edge=evidence('edge')
  move('z',0.);move('x',0.);move('yaw',30.);move('z',-.0105);recovery=evidence('recovery')
  report['status']='passed' if nominal['valid_contact'] and recovery['valid_contact'] and not retracted['valid_contact'] and not edge['valid_contact'] else 'failed'
  report['limitations']=['synthetic circular film; no paper-film boundary claim','joint gains and masses are engineering assumptions','force calibration unvalidated','no current-voltage or optical physics','fixture acceptance only; campaign integration pending']
 except Exception as exc:
  import traceback;traceback.print_exc();report.update(status='failed',error=repr(exc))
 finally:
  (out/'acceptance.json').write_text(json.dumps(report,indent=2)+'\n');print('PROBE',report['status'],flush=True);app.close()
if __name__=='__main__':main()
