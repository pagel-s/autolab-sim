"""Original modular OpenUSD lab prototypes. Z-up, metres, no manufacturer logos.
Chassis use separate walls so loading apertures are not blocked by bounding boxes.
Mass/contact values are estimates awaiting physical calibration.
"""
from pathlib import Path
import json, math
from pxr import Usd, UsdGeom, UsdPhysics, UsdShade, UsdLux, Gf, Sdf
ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'assets'; OUT.mkdir(exist_ok=True)
COLORS={'shell':(.76,.79,.8),'dark':(.055,.07,.085),'metal':(.48,.53,.58),'blue':(.035,.27,.42),'screen':(.015,.09,.12),'green':(.1,.8,.46),'red':(.75,.04,.025),'polymer':(.8,.33,.08),'black':(.025,.028,.034)}
class Asset:
 def __init__(self,name):
  self.name=name; self.s=Usd.Stage.CreateNew(str(OUT/(name+'.usda')))
  UsdGeom.SetStageUpAxis(self.s,UsdGeom.Tokens.z); UsdGeom.SetStageMetersPerUnit(self.s,1)
  UsdPhysics.SetStageKilogramsPerUnit(self.s,1)
  self.root=UsdGeom.Xform.Define(self.s,'/Asset'); self.s.SetDefaultPrim(self.root.GetPrim())
  self.root.GetPrim().SetCustomData({'asset_id':name,'dimension_status':'reference-inspired; see docs/references.md','front':'-Y'})
  self.materials={}
  for k,c in COLORS.items():
   m=UsdShade.Material.Define(self.s,'/Asset/Looks/'+k); sh=UsdShade.Shader.Define(self.s,m.GetPath().AppendChild('Shader')); sh.CreateIdAttr('UsdPreviewSurface'); sh.CreateInput('diffuseColor',Sdf.ValueTypeNames.Color3f).Set(c); sh.CreateInput('roughness',Sdf.ValueTypeNames.Float).Set(.27 if k=='metal' else .46);sh.CreateInput('metallic',Sdf.ValueTypeNames.Float).Set(.8 if k=='metal' else 0);m.CreateSurfaceOutput().ConnectToSource(sh.ConnectableAPI(),'surface');self.materials[k]=m
  contact=UsdPhysics.MaterialAPI.Apply(self.materials['shell'].GetPrim()); contact.CreateStaticFrictionAttr(.6);contact.CreateDynamicFrictionAttr(.45);contact.CreateRestitutionAttr(.02)
 def body(self,name,pos=(0,0,0),mass=1,anchored=False):
  x=UsdGeom.Xform.Define(self.s,'/Asset/'+name);x.AddTranslateOp().Set(Gf.Vec3d(*pos)); b=UsdPhysics.RigidBodyAPI.Apply(x.GetPrim());b.CreateKinematicEnabledAttr(anchored);UsdPhysics.MassAPI.Apply(x.GetPrim()).CreateMassAttr(mass);return name
 def box(self,path,pos,size,mat='shell',collision=True):
  p=UsdGeom.Cube.Define(self.s,'/Asset/'+path);p.CreateSizeAttr(1);p.AddTranslateOp().Set(Gf.Vec3d(*pos));p.AddScaleOp().Set(Gf.Vec3f(*size));self.finish(p,mat,collision);return p
 def cylinder(self,path,pos,r,h,mat='metal',collision=True):
  p=UsdGeom.Cylinder.Define(self.s,'/Asset/'+path);p.CreateRadiusAttr(r);p.CreateHeightAttr(h);p.CreateAxisAttr('Z');p.AddTranslateOp().Set(Gf.Vec3d(*pos));self.finish(p,mat,collision);return p
 def finish(self,p,mat,collision):
  UsdShade.MaterialBindingAPI.Apply(p.GetPrim()).Bind(self.materials[mat]);
  if collision:UsdPhysics.CollisionAPI.Apply(p.GetPrim());UsdShade.MaterialBindingAPI(p.GetPrim()).Bind(self.materials['shell'],materialPurpose='physics')
 def frame(self,parent,name,pos):
  x=UsdGeom.Xform.Define(self.s,f'/Asset/{parent}/Frames/{name}');x.AddTranslateOp().Set(Gf.Vec3d(*pos));x.GetPrim().SetCustomData({'frame_role':name})
 def slider(self,name,body,origin,axis,limits):
  j=UsdPhysics.PrismaticJoint.Define(self.s,'/Asset/Joints/'+name);j.CreateBody0Rel().SetTargets(['/Asset/Base']);j.CreateBody1Rel().SetTargets(['/Asset/'+body]);j.CreateLocalPos0Attr(Gf.Vec3f(*origin));j.CreateLocalPos1Attr(Gf.Vec3f(0));j.CreateAxisAttr(axis);j.CreateLowerLimitAttr(limits[0]);j.CreateUpperLimitAttr(limits[1]);j.CreateCollisionEnabledAttr(False)
  drive=UsdPhysics.DriveAPI.Apply(j.GetPrim(),'linear');drive.CreateTypeAttr('force');drive.CreateStiffnessAttr(12000);drive.CreateDampingAttr(500);drive.CreateMaxForceAttr(3000);drive.CreateTargetPositionAttr(0)
 def feet(self,w,d):
  for i,(x,y) in enumerate([(x,y) for x in [-w/2+.04,w/2-.04] for y in [-d/2+.04,d/2-.04]]):self.cylinder(f'Base/foot{i}',(x,y,.013),.025,.026,'dark')
 def panel(self,parent,pos,width=.12):
  x,y,z=pos;self.box(parent+'/display',(x,y,z),(width,.008,.055),'screen',False)
  for i in range(3):self.box(parent+f'/displayLine{i}',(x-width*.1,y-.005,z+.015-i*.015),(width*.65,.001,.003),'green',False)
 def save(self):self.s.GetRootLayer().Save()

def compression():
 a=Asset('compression');a.body('Base',mass=140,anchored=True);a.feet(.779,.725)
 a.box('Base/plinth',(0,0,.105),(.779,.725,.16),'dark');a.box('Base/bed',(0,-.0975,.21),(.65,.47,.05),'metal')
 for i,x in enumerate([-.30,.30]):
  a.box(f'Base/column{i}',(x,.07,.91),(.105,.16,1.4),'shell')
  a.cylinder(f'Base/leadScrew{i}',(x,-.025,.89),.015,1.28)
  for n in range(30):a.cylinder(f'Base/thread{i}_{n}',(x,-.025,.3+n*.04),.018,.008,'dark',False)
 a.box('Base/top',(0,.07,1.604),(.779,.18,.06),'blue')
 a.box('Base/motor',(0,.24,.30),(.40,.22,.206),'shell')
 a.cylinder('Base/lowerPlaten',(0,-.0975,.257),.07,.034)
 a.frame('Base','load',(0,-.0975,.274));a.frame('Base','approach',(0,-.30,.35))
 a.body('Crosshead',(0,0,.55),15)
 a.box('Crosshead/beam',(0,.035,0),(.66,.19,.09),'blue');a.cylinder('Crosshead/loadcell',(0,-.0975,-.075),.038,.06)
 a.cylinder('Crosshead/shaft',(0,-.0975,-.125),.018,.04);a.cylinder('Crosshead/upperPlaten',(0,-.0975,-.16),.07,.03)
 a.slider('crosshead','Crosshead',(0,0,.55),'Z',(-.105,.8))
 a.box('Base/control',( .25,-.34,.27),(.23,.035,.14),'dark');a.panel('Base',(.25,-.361,.28))
 a.box('Base/estop',(-.28,-.371,.17),(.035,.02,.035),'red')
 for i in range(8):a.box(f'Base/vent{i}',(-.16+i*.045,.351,.29),(.006,.004,.1),'dark',False)
 a.save()

def balance():
 a=Asset('balance');a.body('Base',mass=4,anchored=True);a.feet(.28,.32)
 a.box('Base/base',(0,0,.05),(.28,.32,.06));a.box('Base/back',(0,.143,.16),(.28,.03,.22));a.cylinder('Base/pan',(0,.01,.09),.065,.012)
 # Automation configuration: removable draft shield is not installed.
 # This is an open-pan handling prototype, not a validated analytical balance.
 a.root.GetPrim().SetCustomDataByKey('configuration','open_pan; removable draft shield omitted for robot access')
 a.panel('Base',(0,-.164,.052))
 a.frame('Base','load',(0,.01,.096));a.frame('Base','approach',(0,-.18,.16));a.save()

def reader():
 a=Asset('reader');a.body('Base',mass=20,anchored=True);a.feet(.48,.48)
 a.box('Base/floor',(0,0,.045),(.48,.48,.04),'dark');a.box('Base/roof',(0,0,.335),(.48,.48,.04))
 for i,x in enumerate([-.23,.23]):a.box(f'Base/side{i}',(x,0,.19),(.02,.48,.27))
 a.box('Base/back',(0,.23,.19),(.44,.02,.27));a.box('Base/upperFront',(0,-.23,.245),(.44,.02,.16),'blue')
 a.box('Base/frontSill',(0,-.23,.083),(.44,.02,.036),'dark')
 # Aperture z=.101..165, enough for plate/carrier assembly.
 a.body('Drawer',(0,-.12,.112),.8);a.box('Drawer/tray',(0,0,0),(.19,.28,.012),'metal');a.box('Drawer/fascia',(0,-.13,.019),(.205,.018,.05),'dark')
 for i,x in enumerate([-.078,.078]):a.box(f'Drawer/guide{i}',(x,0,.01),(.008,.10,.012),'blue')
 a.frame('Drawer','load',(0,0,.006));a.frame('Drawer','approach',(0,0,.15));a.slider('drawer','Drawer',(0,-.12,.112),'Y',(-.26,0))
 a.panel('Base',(0,-.245,.245),.17)
 for i in range(13):a.box(f'Base/vent{i}',(.241,-.13+i*.021,.24),(.002,.010,.08),'dark',False)
 a.save()

def incubator():
 a=Asset('incubator');a.body('Base',mass=55,anchored=True);a.feet(.46,.49)
 a.box('Base/floor',(0,0,.04),(.46,.49,.04),'dark');a.box('Base/roof',(0,0,.80),(.46,.49,.04))
 for i,x in enumerate([-.22,.22]):a.box(f'Base/side{i}',(x,0,.42),(.02,.49,.72))
 a.box('Base/back',(0,.235,.42),(.42,.02,.72));a.box('Base/front',(0,-.235,.50),(.42,.02,.56),'shell')
 a.box('Base/sill',(0,-.235,.09),(.42,.02,.06),'dark');a.panel('Base',(0,-.25,.64),.16)
 for i in range(5):a.box(f'Base/shelf{i}',(0,.04,.27+i*.09),(.34,.32,.008),'metal')
 a.body('Shuttle',(0,-.12,.147),1);a.box('Shuttle/tray',(0,0,0),(.19,.28,.012),'metal');a.box('Shuttle/door',(0,-.13,.024),(.22,.018,.075),'blue')
 a.frame('Shuttle','load',(0,0,.006));a.frame('Shuttle','approach',(0,0,.15));a.slider('shuttle','Shuttle',(0,-.12,.147),'Y',(-.28,0));a.save()

def rack(name,plate=False):
 a=Asset(name);a.body('Base',mass=1,anchored=True)
 w,d=(.20,.22) if plate else (.24,.14)
 a.box('Base/floor',(0,0,.008),(w,d,.016),'dark')
 for i,x in enumerate([-w/2+.004,w/2-.004]):a.box(f'Base/guide{i}',(x,0,.024),(.008,d,.03),'blue')
 a.frame('Base','load',(0,0,.016));a.frame('Base','approach',(0,0,.18));a.save()

def specimen():
 a=Asset('specimen');a.body('Sample',mass=.008)
 for i,z in enumerate([.002,.038]):a.cylinder(f'Sample/platform{i}',(0,0,z),.018,.004,'polymer')
 for i in range(8):
  t=i*math.tau/8;u=t+math.radians(70)
  start=Gf.Vec3d(.012*math.cos(t),.012*math.sin(t),.004);end=Gf.Vec3d(.012*math.cos(u),.012*math.sin(u),.036)
  v=end-start;p=a.cylinder(f'Sample/column{i}',tuple((start+end)/2),.002,v.GetLength(),'polymer');p.AddOrientOp().Set(Gf.Quatf(Gf.Rotation(Gf.Vec3d(0,0,1),v).GetQuat()))
 a.frame('Sample','grasp',(0,0,.02));a.frame('Sample','base',(0,0,0));a.save()

def plate():
 a=Asset('plate384_carrier');a.body('Sample',mass=.075)
 # 127.76 x 85.48 mm footprint; height14.4mm; simplified rectangular well walls.
 a.box('Sample/bottom',(0,0,.004),(.12776,.08548,.001),'black')
 for i,x in enumerate([-.063,.063]):a.box(f'Sample/end{i}',(x,0,.009),(.00176,.08548,.0144),'black')
 for i,y in enumerate([-.042,.042]):a.box(f'Sample/side{i}',(0,y,.009),(.12776,.00148,.0144),'black')
 for r in range(17):a.box(f'Sample/rowwall{r}',(0,(r-8)*.0045,.009),(.108,.0008,.010),'black',False)
 for c in range(25):a.box(f'Sample/colwall{c}',((c-12)*.0045,0,.009),(.0008,.072,.010),'black',False)
 for r in range(16):
  for c in range(24):a.box(f'Sample/well_{r}_{c}',((c-11.5)*.0045,(r-7.5)*.0045,.0046),(.0036,.0036,.0002),'green',False)
 # A collision shell, bottom, sidewalls and grasp tab, no full solid block.
 a.box('Sample/carrier',(0,0,.001),(.146,.104,.002),'blue');a.box('Sample/graspTab',(0,-.070,.009),(.045,.036,.016),'blue')
 a.box('Sample/idmark',(-.055,-.0429,.010),(.008,.0003,.008),'shell',False)
 a.frame('Sample','grasp',(0,-.070,.012));a.frame('Sample','base',(0,0,0));a.save()

def scene(kind):
 cfg=json.loads((ROOT/'configs'/f'{kind}.layout.json').read_text());s=Usd.Stage.CreateNew(str(OUT/(kind+'_cell.usda')));UsdGeom.SetStageUpAxis(s,UsdGeom.Tokens.z);UsdGeom.SetStageMetersPerUnit(s,1);UsdPhysics.SetStageKilogramsPerUnit(s,1)
 root=UsdGeom.Xform.Define(s,'/World');s.SetDefaultPrim(root.GetPrim());p=UsdPhysics.Scene.Define(s,'/World/Physics');p.CreateGravityDirectionAttr((0,0,-1));p.CreateGravityMagnitudeAttr(9.81)
 def cube(path,pos,size):
  c=UsdGeom.Cube.Define(s,path);c.CreateSizeAttr(1);c.AddTranslateOp().Set(Gf.Vec3d(*pos));c.AddScaleOp().Set(Gf.Vec3f(*size));c.CreateDisplayColorAttr([(.20,.24,.28)]);UsdPhysics.CollisionAPI.Apply(c.GetPrim())
 cube('/World/Bench',(0,0,.715),(1.8,1.6,.07));cube('/World/Floor',(0,0,-.05),(5,5,.1))
 for i,(x,y) in enumerate([(x,y) for x in [-.8,.8] for y in [-.7,.7]]):cube(f'/World/Leg{i}',(x,y,.34),(.06,.06,.68))
 for obj in cfg['instances']:
  x=UsdGeom.Xform.Define(s,'/World/'+obj['id']);x.GetPrim().GetReferences().AddReference('./'+obj['asset']);x.AddTranslateOp().Set(Gf.Vec3d(*obj['position']))
 cube('/World/RobotMountPlate',(0,-.38,.76),(.16,.16,.02))
 base=UsdGeom.Xform.Define(s,'/World/RobotMount');base.AddTranslateOp().Set(Gf.Vec3d(*cfg['robot_base']));base.GetPrim().SetCustomData({'status':'mount frame only; load supported Franka through Isaac adapter'})
 x=UsdGeom.Xform.Define(s,'/World/Sample');x.GetPrim().GetReferences().AddReference('./'+('specimen.usda' if kind=='materials' else 'plate384_carrier.usda'));x.AddTranslateOp().Set(Gf.Vec3d(.43,-.1 if kind=='materials' else -.24,.766))
 light=UsdLux.DomeLight.Define(s,'/World/Light');light.CreateIntensityAttr(800)
 camera=UsdGeom.Camera.Define(s,'/World/Camera');m=Gf.Matrix4d().SetLookAt(Gf.Vec3d(2.6,-3.3,2.8),Gf.Vec3d(0,0,1.1),Gf.Vec3d(0,0,1));camera.AddTransformOp().Set(m.GetInverse());camera.CreateClippingRangeAttr((.01,100));camera.CreateFocalLengthAttr(24);s.GetRootLayer().Save()

if __name__=='__main__':
 compression();balance();reader();incubator();rack('specimen_rack');rack('plate_rack',True);specimen();plate();scene('materials');scene('biology');print('Built 8 reusable USD assets and 2 composed cells.')
