"""Physical differential-drive lab transport base, not arm manipulation.

Wheel joints apply velocity drives. Pose is read for a privileged waypoint
controller; the chassis is never teleported during execution. Records actual
pose, wheel commands and obstacle-contact force for the independent evaluator.
"""
import json,math,sys,hashlib,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser();parser.add_argument('--payload',action='store_true');parser.add_argument('--output',type=Path,default=ROOT/'reports/mobile-base');args=parser.parse_args()
out=args.output;out.mkdir(parents=True,exist_ok=True)
from isaacsim import SimulationApp
app=SimulationApp({'headless':True,'width':960,'height':720})
report=dict(status='running',control='privileged-pose waypoint controller, wheel velocity drives',
            scope='Mobile-base navigation only; no arm, specimen transfer or general obstacle planner',trace=[])
try:
    import numpy as np
    from pxr import UsdGeom,UsdPhysics,PhysxSchema,Gf
    from isaacsim.core.api import World
    from isaacsim.core.api.objects import DynamicCuboid,FixedCuboid
    from isaacsim.core.api.sensors import RigidContactView
    from isaacsim.core.prims import SingleRigidPrim
    from isaacsim.sensors.camera import Camera
    from isaacsim.core.utils.rotations import euler_angles_to_quat
    world=World(stage_units_in_meters=1.,physics_dt=1/240,rendering_dt=1/30)
    world.scene.add_default_ground_plane()
    stage=world.stage
    light=UsdGeom.Xform.Define(stage,'/World/Mobile')
    UsdPhysics.ArticulationRootAPI.Apply(light.GetPrim())
    body=UsdGeom.Xform.Define(stage,'/World/Mobile/chassis')
    body.AddTranslateOp().Set(Gf.Vec3d(0,0,.18))
    UsdPhysics.RigidBodyAPI.Apply(body.GetPrim());UsdPhysics.MassAPI.Apply(body.GetPrim()).CreateMassAttr(20.)
    shape=UsdGeom.Cube.Define(stage,'/World/Mobile/chassis/shape');shape.CreateSizeAttr(1.);shape.AddScaleOp().Set(Gf.Vec3d(.5,.32,.12));shape.CreateDisplayColorAttr([(.2,.35,.4)]);UsdPhysics.CollisionAPI.Apply(shape.GetPrim())
    chassis=world.scene.add(SingleRigidPrim('/World/Mobile/chassis',name='chassis'))
    def material(path,friction):
        m=UsdPhysics.MaterialAPI.Apply(stage.DefinePrim(path,'Material'))
        m.CreateStaticFrictionAttr(friction);m.CreateDynamicFrictionAttr(friction);m.CreateRestitutionAttr(0.)
        return m
    from pxr import UsdShade
    tire=material('/World/Tire',1.0);castermat=material('/World/CasterMaterial',.005)
    drives=[]
    for name,y in [('left',.20),('right',-.20)]:
        path='/World/Mobile/'+name
        wheel=UsdGeom.Cylinder.Define(stage,path);wheel.CreateRadiusAttr(.1);wheel.CreateHeightAttr(.05);wheel.CreateAxisAttr('Y')
        wheel.AddTranslateOp().Set(Gf.Vec3d(0,y,.1));wheel.CreateDisplayColorAttr([(0.08,.08,.08)])
        UsdPhysics.RigidBodyAPI.Apply(wheel.GetPrim());UsdPhysics.CollisionAPI.Apply(wheel.GetPrim());UsdPhysics.MassAPI.Apply(wheel.GetPrim()).CreateMassAttr(.5)
        UsdShade.MaterialBindingAPI.Apply(wheel.GetPrim()).Bind(UsdShade.Material(tire.GetPrim()),materialPurpose='physics')
        joint=UsdPhysics.RevoluteJoint.Define(stage,'/World/Mobile/'+name+'Joint')
        joint.CreateBody0Rel().SetTargets(['/World/Mobile/chassis']);joint.CreateBody1Rel().SetTargets([path]);joint.CreateAxisAttr('Y')
        joint.CreateLocalPos0Attr(Gf.Vec3f(0,y,-.08));joint.CreateLocalPos1Attr(Gf.Vec3f(0,0,0))
        drive=UsdPhysics.DriveAPI.Apply(joint.GetPrim(),'angular');drive.CreateTypeAttr('force');drive.CreateDampingAttr(20.);drive.CreateStiffnessAttr(0.);drive.CreateMaxForceAttr(20.);drive.CreateTargetVelocityAttr(0.)
        drives.append(drive)
    for i,x in enumerate((-.2,.2)):
        sphere=UsdGeom.Sphere.Define(stage,f'/World/Mobile/caster{i}');sphere.CreateRadiusAttr(.04);sphere.AddTranslateOp().Set(Gf.Vec3d(x,0,.04))
        UsdPhysics.RigidBodyAPI.Apply(sphere.GetPrim());UsdPhysics.CollisionAPI.Apply(sphere.GetPrim());UsdPhysics.MassAPI.Apply(sphere.GetPrim()).CreateMassAttr(.1)
        UsdShade.MaterialBindingAPI.Apply(sphere.GetPrim()).Bind(UsdShade.Material(castermat.GetPrim()),materialPurpose='physics')
        joint=UsdPhysics.FixedJoint.Define(stage,f'/World/Mobile/casterJoint{i}');joint.CreateBody0Rel().SetTargets(['/World/Mobile/chassis']);joint.CreateBody1Rel().SetTargets([sphere.GetPath()]);joint.CreateLocalPos0Attr(Gf.Vec3f(x,0,-.14));joint.CreateLocalPos1Attr(Gf.Vec3f(0,0,0))
    payload=None
    if args.payload:
        payload=world.scene.add(DynamicCuboid('/World/Payload',name='payload',position=np.array([0.,0.,.255]),scale=np.array([.06,.04,.02]),mass=.075,color=np.array([.8,.5,.05])))
    world.scene.add(FixedCuboid('/World/Bench',name='bench',position=np.array([1.,1.,.4]),scale=np.array([.6,.6,.8]),color=np.array([.7,.7,.65])))
    camera=world.scene.add(Camera('/World/Camera',position=np.array([3.,-4.,3.]),orientation=euler_angles_to_quat(np.array([0.,30.,130.]),degrees=True),resolution=(960,720),frequency=30))
    camera.set_focal_length(12.)
    views=[RigidContactView('/World/Mobile/'+name,filter_paths_expr=['/World/Bench'],max_contact_count=128) for name in ('chassis','left','right','caster0','caster1')]
    if payload:views.append(RigidContactView('/World/Payload',filter_paths_expr=['/World/Bench'],max_contact_count=128))
    world.reset();camera.initialize()
    for view in views:view.initialize(world.physics_sim_view)
    from isaacsim.core.utils.viewports import set_camera_view
    set_camera_view(eye=np.array([3.,-4.,3.]),target=np.array([.7,.3,.1]),camera_prim_path='/World/Camera')
    class VideoBackend:
        physics_steps=0
        def tick(self):
            world.step(render=self.physics_steps%8==7);self.physics_steps+=1
    backend=VideoBackend();backend.camera=camera
    from labenv.episode_video import EpisodeVideo
    for _ in range(240):backend.tick()
    video=EpisodeVideo(backend,out/'execution.mp4');video.provenance_caption='Physical wheel drives | Privileged waypoint control | No sample-process data';video.label='Physical mobile base | wheel-driven navigation qualification'
    peak=0.; reached=[];payload_peak_offset=0.
    for goal in ([1.,0.],[1.8,0.],[1.8,1.]):
        for step in range(9600):
            pos,q=chassis.get_world_pose();yaw=math.atan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]**2+q[3]**2))
            dx,dy=goal[0]-pos[0],goal[1]-pos[1];dist=math.hypot(dx,dy)
            error=math.atan2(math.sin(math.atan2(dy,dx)-yaw),math.cos(math.atan2(dy,dx)-yaw))
            if dist<.06:break
            v=min(.30,dist)*max(0.,math.cos(error));w=max(-.8,min(.8,2*error))
            for d,speed in zip(drives,((v-w*.2)/.1,(v+w*.2)/.1)):d.GetTargetVelocityAttr().Set(float(speed*180/math.pi))
            backend.tick()
            if payload:
                payload_pos,_=payload.get_world_pose()
                payload_peak_offset=max(payload_peak_offset,float(np.linalg.norm(payload_pos[:2]-pos[:2])))
                if payload_peak_offset>.02 or payload_pos[2]<.24:raise RuntimeError('Payload support lost or drift exceeded 20 mm')
            contact=max(float(np.linalg.norm(view.get_contact_force_matrix(dt=1/240))) for view in views);peak=max(peak,contact)
            if step%120==0:report['trace'].append(dict(step=backend.physics_steps,goal=goal,position=pos.tolist(),yaw=yaw,linear_command_m_s=v,angular_command_rad_s=w,obstacle_contact_N=contact))
            if contact>1.:raise RuntimeError('Obstacle contact exceeded 1 N')
        reached.append(dist<.06)
        if not reached[-1]:raise RuntimeError('Waypoint timeout')
    for d in drives:d.GetTargetVelocityAttr().Set(0.)
    for _ in range(240):backend.tick()
    report.update(status='passed',payload_transported=bool(payload),payload_peak_horizontal_offset_m=payload_peak_offset if payload else None,waypoints_reached=reached,peak_obstacle_contact_N=peak,physics_steps=backend.physics_steps)
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    if 'video' in locals():report['video']=video.close()
    (out/'source.py').write_bytes(Path(__file__).read_bytes())
    report['source_sha256']=hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    print('MOBILE',report['status'],out,flush=True);app.close()
