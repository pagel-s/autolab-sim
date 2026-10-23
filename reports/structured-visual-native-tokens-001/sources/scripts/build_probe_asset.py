"""Original four-axis probe fixture with four independently sprung contact tips.

Soft probe spacing/radius/stroke are sourced from Ossila's probe-head specs.
Frame dimensions, masses, drive gains and film geometry are design assumptions.
This is a contact-validation fixture, not a calibrated replica of the paper robot.
"""
from build_assets import Asset
from pxr import UsdGeom,UsdPhysics,Gf,UsdLux

def joint(a,name,b0,b1,offset,axis,limits,angular=False,stiffness=15000,damping=150):
 cls=UsdPhysics.RevoluteJoint if angular else UsdPhysics.PrismaticJoint
 j=cls.Define(a.s,'/Asset/Joints/'+name)
 j.CreateBody0Rel().SetTargets(['/Asset/'+b0]);j.CreateBody1Rel().SetTargets(['/Asset/'+b1])
 j.CreateLocalPos0Attr(Gf.Vec3f(*offset));j.CreateLocalPos1Attr(Gf.Vec3f(0))
 j.CreateAxisAttr(axis);j.CreateLowerLimitAttr(limits[0]);j.CreateUpperLimitAttr(limits[1]);j.CreateCollisionEnabledAttr(False)
 d=UsdPhysics.DriveAPI.Apply(j.GetPrim(),'angular' if angular else 'linear')
 d.CreateTypeAttr('force');d.CreateStiffnessAttr(stiffness);d.CreateDampingAttr(damping);d.CreateMaxForceAttr(100 if angular else 300);d.CreateTargetPositionAttr(0)

def build():
 a=Asset('probe_fixture');a.root.GetPrim().SetCustomDataByKey('reference','https://www.ossila.com/products/four-point-probe-head')
 a.root.GetPrim().SetCustomDataByKey('status','engineering contact fixture; synthetic film; not paper robot calibration')
 a.body('Base',mass=8,anchored=True);a.box('Base/plinth',(0,0,.01),(.24,.22,.02),'dark')
 a.box('Base/glass',(0,0,.028),(.08,.07,.004),'metal')
 for i,x in enumerate([-.105,.105]):a.box(f'Base/post{i}',(x,.07,.11),(.015,.02,.20),'metal')
 a.box('Base/rail',(0,.07,.20),(.23,.018,.018),'metal')
 a.body('Film',pos=(0,0,.0301),mass=.001,anchored=True)
 a.cylinder('Film/region',(0,0,0),.012,.0002,'polymer')
 a.body('X',(0,0,.18),.5);a.box('X/beam',(0,0,0),(.025,.15,.018),'blue')
 joint(a,'x','Base','X',(0,0,.18),'X',(-.06,.06))
 a.body('Y',(0,0,.14),.2);a.box('Y/carriage',(0,0,0),(.025,.028,.025),'metal')
 a.box('Y/railSlide',(0,0,.025),(.028,.025,.025),'dark')
 joint(a,'y','X','Y',(0,0,-.04),'Y',(-.06,.06))
 a.body('Z',(0,0,.10),.1);a.cylinder('Z/spindle',(0,0,.015),.008,.075,'metal')
 joint(a,'z','Y','Z',(0,0,-.04),'Z',(-.025,.025))
 a.body('Head',(0,0,.08),.025);a.box('Head/housing',(0,0,0),(.012,.009,.018),'dark')
 a.box('Head/neck',(0,0,-.020),(.006,.004,.026),'dark')
 joint(a,'yaw','Z','Head',(0,0,-.02),'Z',(-180,180),angular=True)
 for i in range(4):
  x=(i-1.5)*.00127
  a.body(f'Tip{i}',(x,0,.045),.0005)
  a.cylinder(f'Tip{i}/shaft',(0,0,0),.00024,.0094,'metal')
  sphere=UsdGeom.Sphere.Define(a.s,f'/Asset/Tip{i}/contact');sphere.CreateRadiusAttr(.00024);sphere.AddTranslateOp().Set(Gf.Vec3d(0,0,-.0047));a.finish(sphere,'metal',True)
  # Linear approximation to the stated 25–60 gf force range over 1.4 mm:
  # k≈245 N/m and 0.245 N preload. Target below the lower stop supplies preload.
  joint(a,f'spring{i}','Head',f'Tip{i}',(x,0,-.035),'Z',(0,.0014),stiffness=245,damping=.35)
  UsdPhysics.DriveAPI(a.s.GetPrimAtPath(f'/Asset/Joints/spring{i}'),'linear').GetTargetPositionAttr().Set(-.001)
 for i,(x,y) in enumerate([(-.006,.004),(.006,.004),(0,-.006)]):
  a.cylinder(f'Head/led{i}',(x,y,-.014),.0012,.002,'shell',False)
 scene=UsdPhysics.Scene.Define(a.s,'/Asset/Physics');scene.CreateGravityDirectionAttr((0,0,-1));scene.CreateGravityMagnitudeAttr(9.81)
 light=UsdLux.DomeLight.Define(a.s,'/Asset/Light');light.CreateIntensityAttr(1000)
 camera=UsdGeom.Camera.Define(a.s,'/Asset/Camera');m=Gf.Matrix4d().SetLookAt(Gf.Vec3d(.28,-.35,.28),Gf.Vec3d(0,0,.09),Gf.Vec3d(0,0,1));camera.AddTransformOp().Set(m.GetInverse());camera.CreateClippingRangeAttr((.001,10));camera.CreateFocalLengthAttr(30)
 a.save()
if __name__=='__main__':build()
