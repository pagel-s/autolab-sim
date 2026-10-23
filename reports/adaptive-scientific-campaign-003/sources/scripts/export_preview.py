"""Export composed USD geometry for a diagnostic raster preview (not an RTX render)."""
import json,math
from pathlib import Path
from pxr import Usd,UsdGeom,UsdShade,Gf
root=Path(__file__).resolve().parents[1]
for kind in ['materials','biology']:
 stage=Usd.Stage.Open(str(root/'assets'/f'{kind}_cell.usda'));cache=UsdGeom.XformCache();polys=[]
 for p in stage.Traverse():
  pts=[];faces=[]
  if p.IsA(UsdGeom.Cube):
   h=UsdGeom.Cube(p).GetSizeAttr().Get()/2;pts=[(x*h,y*h,z*h) for x,y,z in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]];faces=[[0,1,2,3],[4,7,6,5],[0,4,5,1],[1,5,6,2],[2,6,7,3],[3,7,4,0]]
  elif p.IsA(UsdGeom.Cylinder):
   c=UsdGeom.Cylinder(p);r=c.GetRadiusAttr().Get();h=c.GetHeightAttr().Get()/2;n=24;pts=[(r*math.cos(i*math.tau/n),r*math.sin(i*math.tau/n),z) for z in [-h,h] for i in range(n)];faces=[list(range(n)),list(range(n,2*n))]+[[i,(i+1)%n,(i+1)%n+n,i+n] for i in range(n)]
  else:continue
  if str(p.GetPath())=='/World/Floor':continue
  transform=cache.GetLocalToWorldTransform(p);pts=[list(transform.Transform(Gf.Vec3d(*v))) for v in pts];color=(.3,.35,.4)
  binding=UsdShade.MaterialBindingAPI(p).ComputeBoundMaterial()[0]
  if binding:
   shader=UsdShade.Shader(stage.GetPrimAtPath(binding.GetPath().AppendChild('Shader')))
   if shader:color=list(shader.GetInput('diffuseColor').Get())
  polys.extend({'points':[pts[i] for i in face],'color':color} for face in faces)
 (root/'reports'/f'{kind}-geometry.json').write_text(json.dumps(polys))
