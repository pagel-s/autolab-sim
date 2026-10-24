"""Trusted negative fixtures for collider clearance, orientation and obstruction.

These deliberately malformed initial conditions are evaluator fixtures, not
agent actions or successful transport episodes.
"""
import argparse,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import load_scenario

def main():
 p=argparse.ArgumentParser();p.add_argument('--case',choices=['clearance','orientation','drawer'],required=True);a=p.parse_args()
 if a.case=='drawer':
  from labenv.biology_backend import BiologyBackend as Backend
  c=load_scenario(ROOT/'configs/biology.environment.json')
 else:
  from labenv.isaac_backend import IsaacBackend as Backend
  c=load_scenario(ROOT/'configs/materials.monitored.environment.json')
 if a.case=='orientation':c['samples'][0]['initial_yaw_deg']=30.;c['physical_safety']['max_yaw_deg']=5.
 events=[];backend=Backend();result=dict(case=a.case,status='failed')
 try:
  backend.reset(c,901,'nominal',lambda s:None,lambda event,**kw:events.append(dict(event=event,**kw)))
  sid=c['samples'][0]['id']
  if a.case=='clearance':
   for point in c['motion']['pick_transit']:backend.move_tcp(backend.frame(point['frame'])+point['offset'])
   backend.move_tcp(backend.frame('input')+[0,0,.23]);before=backend.robot_clear_of_station('input')
   backend.move_tcp(backend.frame('input')+[0,0,.09]);occupied=backend.robot_clear_of_station('input')
   backend.move_tcp(backend.frame('input')+[0,0,.23]);after=backend.robot_clear_of_station('input')
   result.update(status='passed' if before and not occupied and after else 'failed',clear_before=before,clear_while_occupied=occupied,clear_after=after)
  elif a.case=='orientation':
   evidence=backend.placement(sid,'input','input')
   result.update(status='passed' if not evidence.settled and not backend.measurements[-1]['orientation_ok'] else 'failed',measurement=backend.measurements[-1])
  else:
   from pxr import UsdGeom,UsdPhysics,Gf
   block=UsdGeom.Cube.Define(backend.world.stage,'/World/InjectedDrawerObstruction')
   block.CreateSizeAttr(1);block.AddTranslateOp().Set(Gf.Vec3d(.39,.34,.91));block.AddScaleOp().Set(Gf.Vec3f(.04,.04,.06));UsdPhysics.CollisionAPI.Apply(block.GetPrim())
   backend.settle(120)
   try:backend.slide('incubator',0.)
   except RuntimeError as exc:
    if str(exc)!='drawer motion obstructed':raise
    result.update(status='passed',rejection=str(exc),motion=backend.slide_events[-1])
 except Exception as exc:
  import traceback;traceback.print_exc();result['error']=repr(exc)
 finally:
  result['events']=events
  out=ROOT/'reports/physical-gates';out.mkdir(exist_ok=True,parents=True)
  (out/(a.case+'.json')).write_text(json.dumps(result,indent=2)+'\n');print('GATE',a.case,result['status'],flush=True);backend.close()
if __name__=='__main__':main()
