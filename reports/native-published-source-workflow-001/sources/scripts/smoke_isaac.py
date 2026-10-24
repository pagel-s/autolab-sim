"""Isaac Sim GPU/asset/camera smoke check. Requires installer EULA acceptance.
Run with vendor/IsaacLab/.venv/bin/python scripts/smoke_isaac.py --cell materials.
Does not claim robot reachability or a trained manipulation skill.
"""
import argparse, json, time, traceback
from pathlib import Path
parser=argparse.ArgumentParser();parser.add_argument('--cell',choices=['materials','biology'],default='materials');parser.add_argument('--steps',type=int,default=120);args=parser.parse_args()
ROOT=Path(__file__).resolve().parents[1]
report_path=ROOT/'reports'/f'{args.cell}-isaac.json'
report_path.write_text(json.dumps({'status':'running','cell':args.cell})+'\n')
from isaacsim import SimulationApp
app=SimulationApp({'headless':True,'width':960,'height':720})
try:
 import numpy as np
 from PIL import Image
 from pxr import UsdGeom, UsdPhysics
 from isaacsim.core.utils.stage import open_stage
 from isaacsim.core.api import World
 from isaacsim.sensors.camera import Camera
 open_stage(str(ROOT/'assets'/f'{args.cell}_cell.usda'))
 world=World(stage_units_in_meters=1,physics_dt=1/120,rendering_dt=1/30,physics_prim_path='/World/Physics')
 camera=Camera(prim_path='/World/Camera',resolution=(960,720));world.reset();camera.initialize()
 stage=world.stage
 joint_initial={}
 if args.cell=='biology':
  for p in ['/World/reader/Joints/drawer','/World/incubator/Joints/shuttle']:
   body='/World/reader/Drawer' if 'reader' in p else '/World/incubator/Shuttle'
   joint_initial[body]=UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath(body)).ExtractTranslation()[1]
   UsdPhysics.DriveAPI(stage.GetPrimAtPath(p),'linear').GetTargetPositionAttr().Set(-.20)
 started=time.monotonic()
 for _ in range(args.steps):world.step(render=True)
 rgba=camera.get_rgba();assert rgba is not None and rgba.size>0 and np.isfinite(rgba).all();assert rgba[:,:,:3].std()>0,'blank camera image'
 Image.fromarray(rgba.astype(np.uint8)).save(ROOT/'reports'/f'{args.cell}-isaac.png')
 pos=UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath('/World/Sample/Sample')).ExtractTranslation();assert all(np.isfinite(pos));assert pos[2]>.70,'sample fell through bench'
 joint_travel={body:UsdGeom.XformCache().GetLocalToWorldTransform(stage.GetPrimAtPath(body)).ExtractTranslation()[1]-initial for body,initial in joint_initial.items()}
 for travel in joint_travel.values():assert -.23<travel<-.17, f'Joint travel incorrect: {travel}'
 result={'joint_travel_m':joint_travel,'cell':args.cell,'steps':args.steps,'wall_seconds':time.monotonic()-started,'sample_position':list(pos),'camera_shape':list(rgba.shape),'status':'passed','robot_contact_validation':'not part of this check'}
 (ROOT/'reports'/f'{args.cell}-isaac.json').write_text(json.dumps(result,indent=2)+'\n');print(result)
except Exception as exc:
 report_path.write_text(json.dumps({'status':'failed','error':str(exc),'traceback':traceback.format_exc()},indent=2)+'\n');traceback.print_exc()
finally:app.close()
