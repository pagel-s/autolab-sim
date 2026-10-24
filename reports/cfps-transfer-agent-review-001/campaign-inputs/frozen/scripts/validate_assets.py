from pathlib import Path
import json
from pxr import Usd, UsdGeom, UsdPhysics
root=Path(__file__).resolve().parents[1];report=[]
for file in sorted((root/'assets').glob('*.usda')):
 s=Usd.Stage.Open(str(file));assert s and s.GetDefaultPrim();assert UsdGeom.GetStageMetersPerUnit(s)==1;assert UsdGeom.GetStageUpAxis(s)=='Z'
 joints=[];bodies=[];collisions=0
 for p in s.Traverse():
  if p.HasAPI(UsdPhysics.RigidBodyAPI):
   mass=UsdPhysics.MassAPI(p).GetMassAttr().Get();assert mass and mass>0,(file,p);bodies.append(str(p.GetPath()))
  if p.HasAPI(UsdPhysics.CollisionAPI):collisions+=1
  if p.IsA(UsdPhysics.PrismaticJoint):
   j=UsdPhysics.PrismaticJoint(p);assert j.GetLowerLimitAttr().Get()<j.GetUpperLimitAttr().Get()
   for rel in [j.GetBody0Rel(),j.GetBody1Rel()]:
    for target in rel.GetTargets():assert s.GetPrimAtPath(target),(file,target)
   joints.append(str(p.GetPath()))
 assert collisions>0
 report.append(dict(file=file.name,rigid_bodies=len(bodies),colliders=collisions,joints=joints,usd_structure='passed',dynamic_validation='pending'))
for kind in ['materials','biology']:
 w=json.loads((root/'configs'/f'{kind}.workflow.json').read_text());done=set()
 for step in w['steps']:assert set(step['requires'])<=done;done.add(step['id'])
report_path=root/'reports'/'asset-validation.json';report_path.write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
