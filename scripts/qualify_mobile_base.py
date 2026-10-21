"""Physical differential-drive lab transport base, not arm manipulation.

Wheel joints apply velocity drives. Pose is read for a privileged waypoint
controller; the chassis is never teleported during execution. Records actual
pose, wheel commands and obstacle-contact force for the independent evaluator.
"""
import json,math,sys,hashlib,argparse
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
parser=argparse.ArgumentParser();parser.add_argument('--diagnostic-model-endpoint');parser.add_argument('--diagnostic-model');parser.add_argument('--diagnostic-model-revision');parser.add_argument('--measurement-diagnostic',action='store_true');parser.add_argument('--facility-scheduler',action='store_true');parser.add_argument('--facility-api-port',type=int);parser.add_argument('--facility-api-idle-timeout',type=float,default=900.);parser.add_argument('--plan-transfers',action='store_true');parser.add_argument('--station-network',type=Path);parser.add_argument('--scientific-process',action='store_true');parser.add_argument('--agent-endpoint');parser.add_argument('--agent-model');parser.add_argument('--agent-revision');parser.add_argument('--agent-max-calls',type=int,default=16);parser.add_argument('--start-docked',action='store_true');parser.add_argument('--pickup',action='store_true');parser.add_argument('--payload',action='store_true');parser.add_argument('--dock',action='store_true');parser.add_argument('--arm',action='store_true');parser.add_argument('--config',type=Path,default=ROOT/'benchmarks/mobile-transport-v1.json');parser.add_argument('--output',type=Path,default=ROOT/'reports/mobile-base');parser.add_argument('--diagnostic-model-token-cap',type=int,default=1536);parser.add_argument('--diagnostic-lighting',choices=['original','soft_fill'],default='original');parser.add_argument('--export-native-template',action='store_true');args=parser.parse_args()
if args.facility_api_port is not None and (not args.facility_scheduler or not 1<=args.facility_api_port<=65535):parser.error('Physical API requires scheduler and a valid port')
if not math.isfinite(args.facility_api_idle_timeout) or args.facility_api_idle_timeout<=0:parser.error('Positive finite API idle timeout required')
if args.scientific_process and not args.pickup:parser.error('Scientific process requires physical pickup and transfer')
if not 1<=args.agent_max_calls<=64:parser.error('Agent call cap must be 1..64')
if args.agent_endpoint and not (args.pickup and args.agent_model and args.agent_revision):parser.error('Agent mode requires pickup, model and revision')
if args.agent_endpoint and args.start_docked:parser.error('Agent mode must start at the origin')
if args.agent_endpoint and not args.output.resolve().is_relative_to(ROOT):parser.error('Agent replay output must be inside this repository')
if args.start_docked and not args.pickup:parser.error('--start-docked is only a manipulation development reset')
if args.pickup and not (args.arm and args.dock):parser.error('--pickup requires --arm --dock')
if args.station_network and (not args.pickup or args.agent_endpoint or args.start_docked):parser.error('Station network currently requires a full-route reference pickup run, without an agent')
if args.facility_scheduler and not (args.station_network and args.scientific_process):parser.error('Scheduler requires station network and scientific process')
if args.plan_transfers and not args.station_network:parser.error('Transfer planning requires a station network')
if args.diagnostic_model_endpoint and not (args.measurement_diagnostic and args.diagnostic_model and args.diagnostic_model_revision):parser.error('Visual diagnostic model requires diagnostic fixture and pinned model identity')
if args.measurement_diagnostic and not args.facility_scheduler:parser.error('Measurement diagnostic requires physical scheduler')
if args.export_native_template and not (args.station_network and args.pickup):parser.error('Native template requires the complete mobile station topology')
network=None
if args.station_network:
    from labenv.physical_facility import validate_station_network
    network=validate_station_network(json.loads(args.station_network.read_text()))
    if args.plan_transfers:
        from labenv.facility_route_planner import plan_network
        network=validate_station_network(plan_network(network))
if args.facility_scheduler:
    from labenv.physical_scheduler import scheduler_config
    scheduler_configuration=scheduler_config(network)
out=args.output;out.mkdir(parents=True,exist_ok=False)
SOURCE_BYTES=Path(__file__).read_bytes()
(out/'source.py').write_bytes(SOURCE_BYTES)
if args.scientific_process:
    for name in ('mobile_science.py','elastic_process.py'):(out/name).write_bytes((ROOT/'labenv'/name).read_bytes())
configuration=json.loads(args.config.read_text());goals=configuration['nominal_waypoints_m']
if network:
    stations={s['id']:s for s in network['stations']}
    source_station=stations[network['transfer']['source']]
    destination_station=stations[network['transfer']['destination']]
    if goals[-1]!=source_station['dock_xy_m']:raise ValueError('Initial route must end at source station')
    (out/'station-network.json').write_text(json.dumps(network,indent=2)+'\n')
    (out/'physical_facility.py').write_bytes((ROOT/'labenv/physical_facility.py').read_bytes())
    (out/'facility_route_planner.py').write_bytes((ROOT/'labenv/facility_route_planner.py').read_bytes())
    if args.facility_scheduler:
        for name in ('facility.py','physical_scheduler.py','mobile_visual_diagnostic.py','remote_model.py'):(out/name).write_bytes((ROOT/'labenv'/name).read_bytes())
        (out/'run_facility.py').write_bytes((ROOT/'scripts/run_facility.py').read_bytes())
        if args.facility_api_port is not None:
            for name in ('physical_facility_api.py','facility_api.py','http_api.py'):(out/name).write_bytes((ROOT/'labenv'/name).read_bytes())
if args.start_docked:goals=[goals[-1]]
if not goals or any(len(g)!=2 or any(not math.isfinite(v) for v in g) for g in goals):raise ValueError('Finite XY waypoints required')
from isaacsim import SimulationApp
app=SimulationApp({'headless':True,'width':960,'height':720})
report=dict(status='running',control='privileged-pose waypoint controller, wheel velocity drives',
            initialization='docked_reset_for_manipulation_debug' if args.start_docked else 'origin_reset_then_wheel_navigation',scope=('Dock, physical contact grasp and deposit using privileged IK; no learned policy or general obstacle planner' if args.pickup else 'Mounted arm transport and small joint motion; no specimen transfer or general obstacle planner' if args.arm else 'Mobile-base navigation only; no arm manipulation, specimen transfer or general obstacle planner'),configuration=configuration,trace=[])
try:
    import numpy as np
    from pxr import UsdGeom,UsdPhysics,PhysxSchema,Gf,UsdLux
    from isaacsim.core.api import World
    from isaacsim.core.api.objects import DynamicCuboid,FixedCuboid
    from isaacsim.core.api.sensors import RigidContactView
    from isaacsim.core.prims import SingleRigidPrim,SingleArticulation
    from isaacsim.sensors.camera import Camera
    from isaacsim.core.utils.rotations import euler_angles_to_quat
    world=World(stage_units_in_meters=1.,physics_dt=1/240,rendering_dt=1/30)
    world.scene.add_default_ground_plane()
    stage=world.stage
    if args.diagnostic_lighting=='soft_fill':
        observation_light=UsdLux.DomeLight.Define(stage,'/World/ObservationFill')
        observation_light.CreateIntensityAttr(900.)
        report['observation_lighting']=dict(mode='soft_fill',intensity=900.,scope='Uniform render illumination; no physical state or evaluator-dependent changes')
    light=UsdGeom.Xform.Define(stage,'/World/Mobile')
    if args.start_docked:light.AddTranslateOp().Set(Gf.Vec3d(goals[-1][0],goals[-1][1],0.))
    UsdPhysics.ArticulationRootAPI.Apply(light.GetPrim())
    base_api=PhysxSchema.PhysxArticulationAPI.Apply(light.GetPrim());base_api.CreateSleepThresholdAttr(0.);base_api.CreateSolverPositionIterationCountAttr(64);base_api.CreateSolverVelocityIterationCountAttr(16)
    body=UsdGeom.Xform.Define(stage,'/World/Mobile/chassis')
    body.AddTranslateOp().Set(Gf.Vec3d(0,0,.18))
    UsdPhysics.RigidBodyAPI.Apply(body.GetPrim());UsdPhysics.MassAPI.Apply(body.GetPrim()).CreateMassAttr(135. if args.pickup else 45. if args.arm else 20.)
    shape=UsdGeom.Cube.Define(stage,'/World/Mobile/chassis/shape');shape.CreateSizeAttr(1.);shape.AddScaleOp().Set(Gf.Vec3d(.9,.65,.12) if args.pickup else Gf.Vec3d(.5,.32,.12));shape.CreateDisplayColorAttr([(.2,.35,.4)]);UsdPhysics.CollisionAPI.Apply(shape.GetPrim())
    chassis=world.scene.add(SingleRigidPrim('/World/Mobile/chassis',name='chassis'))
    def material(path,friction):
        m=UsdPhysics.MaterialAPI.Apply(stage.DefinePrim(path,'Material'))
        m.CreateStaticFrictionAttr(friction);m.CreateDynamicFrictionAttr(friction);m.CreateRestitutionAttr(0.)
        return m
    from pxr import UsdShade
    tire=material('/World/Tire',1.0);castermat=material('/World/CasterMaterial',.005)
    drives=[];half_track=.375 if args.pickup else .20
    report['cosmetic_mounts']='Caster stems and stabilizer legs/brackets are visual geometry; rigid-joint forces connect the bodies'
    report['base_geometry']=dict(chassis_size_m=[.9,.65,.12] if args.pickup else [.5,.32,.12],chassis_mass_kg=135. if args.pickup else 45. if args.arm else 20.,wheel_track_m=2*half_track,reference='Ridgeback mass/footprint scale only; authored differential-drive base, not a replica')
    for name,y in [('left',half_track),('right',-half_track)]:
        path='/World/Mobile/'+name
        wheel=UsdGeom.Cylinder.Define(stage,path);wheel.CreateRadiusAttr(.1);wheel.CreateHeightAttr(.05);wheel.CreateAxisAttr('Y')
        wheel.AddTranslateOp().Set(Gf.Vec3d(0,y,.1));wheel.CreateDisplayColorAttr([(0.08,.08,.08)])
        UsdPhysics.RigidBodyAPI.Apply(wheel.GetPrim());UsdPhysics.CollisionAPI.Apply(wheel.GetPrim());UsdPhysics.MassAPI.Apply(wheel.GetPrim()).CreateMassAttr(.5)
        UsdShade.MaterialBindingAPI.Apply(wheel.GetPrim()).Bind(UsdShade.Material(tire.GetPrim()),materialPurpose='physics')
        joint=UsdPhysics.RevoluteJoint.Define(stage,'/World/Mobile/'+name+'Joint')
        joint.CreateBody0Rel().SetTargets(['/World/Mobile/chassis']);joint.CreateBody1Rel().SetTargets([path]);joint.CreateAxisAttr('Y')
        joint.CreateLocalPos0Attr(Gf.Vec3f(0,y,-.08));joint.CreateLocalPos1Attr(Gf.Vec3f(0,0,0))
        drive=UsdPhysics.DriveAPI.Apply(joint.GetPrim(),'angular');drive.CreateTypeAttr('force');drive.CreateDampingAttr(100. if args.arm else 20.);drive.CreateStiffnessAttr(0.);drive.CreateMaxForceAttr(40. if args.arm else 20.);drive.CreateTargetVelocityAttr(0.)
        drives.append(drive)
    for i,x in enumerate((-.4,.4) if args.pickup else (-.2,.2)):
        sphere=UsdGeom.Sphere.Define(stage,f'/World/Mobile/caster{i}');sphere.CreateRadiusAttr(.04);sphere.AddTranslateOp().Set(Gf.Vec3d(x,0,.04))
        UsdPhysics.RigidBodyAPI.Apply(sphere.GetPrim());UsdPhysics.CollisionAPI.Apply(sphere.GetPrim());UsdPhysics.MassAPI.Apply(sphere.GetPrim()).CreateMassAttr(.1)
        UsdShade.MaterialBindingAPI.Apply(sphere.GetPrim()).Bind(UsdShade.Material(castermat.GetPrim()),materialPurpose='physics')
        stem=UsdGeom.Cylinder.Define(stage,f'/World/Mobile/caster{i}/stem');stem.CreateRadiusAttr(.012);stem.CreateHeightAttr(.11);stem.CreateAxisAttr('Z');stem.AddTranslateOp().Set(Gf.Vec3d(0,0,.055));stem.CreateDisplayColorAttr([(.35,.4,.45)])
        joint=UsdPhysics.FixedJoint.Define(stage,f'/World/Mobile/casterJoint{i}');joint.CreateBody0Rel().SetTargets(['/World/Mobile/chassis']);joint.CreateBody1Rel().SetTargets([sphere.GetPath()]);joint.CreateLocalPos0Attr(Gf.Vec3f(x,0,-.14));joint.CreateLocalPos1Attr(Gf.Vec3f(0,0,0))
    stabilizers=[]
    if args.pickup:
        footmat=material('/World/StabilizerMaterial',1.2)
        for i,(x,y) in enumerate(((-.43,-.38),(-.43,.38),(.43,-.38),(.43,.38))):
            path=f'/World/Mobile/stabilizer{i}'
            foot=UsdGeom.Sphere.Define(stage,path);foot.CreateRadiusAttr(.035);foot.AddTranslateOp().Set(Gf.Vec3d(x,y,.06));foot.CreateDisplayColorAttr([(.15,.15,.15)])
            leg=UsdGeom.Cylinder.Define(stage,path+'/leg');leg.CreateRadiusAttr(.012);leg.CreateHeightAttr(.13);leg.CreateAxisAttr('Z');leg.AddTranslateOp().Set(Gf.Vec3d(0,0,.065));leg.CreateDisplayColorAttr([(.4,.45,.5)])
            bracket=UsdGeom.Cube.Define(stage,f'/World/Mobile/chassis/bracket{i}');bracket.CreateSizeAttr(1.);bracket.AddScaleOp().Set(Gf.Vec3d(.07,.13,.03));bracket.AddTranslateOp().Set(Gf.Vec3d(x,y*.92,-.015));bracket.CreateDisplayColorAttr([(.2,.35,.4)])
            UsdPhysics.RigidBodyAPI.Apply(foot.GetPrim());UsdPhysics.CollisionAPI.Apply(foot.GetPrim());UsdPhysics.MassAPI.Apply(foot.GetPrim()).CreateMassAttr(.2)
            UsdShade.MaterialBindingAPI.Apply(foot.GetPrim()).Bind(UsdShade.Material(footmat.GetPrim()),materialPurpose='physics')
            joint=UsdPhysics.PrismaticJoint.Define(stage,f'/World/Mobile/stabilizerJoint{i}');joint.CreateBody0Rel().SetTargets(['/World/Mobile/chassis']);joint.CreateBody1Rel().SetTargets([path]);joint.CreateAxisAttr('Z');joint.CreateLocalPos0Attr(Gf.Vec3f(x,y,-.12));joint.CreateLocalPos1Attr(Gf.Vec3f(0,0,0));joint.CreateLowerLimitAttr(-.04);joint.CreateUpperLimitAttr(0.)
            drive=UsdPhysics.DriveAPI.Apply(joint.GetPrim(),'linear');drive.CreateTypeAttr('force');drive.CreateStiffnessAttr(100000.);drive.CreateDampingAttr(1000.);drive.CreateMaxForceAttr(500.);drive.CreateTargetPositionAttr(0.);stabilizers.append(drive)
    arm=None
    if args.arm:
        pedestal=UsdGeom.Cylinder.Define(stage,'/World/Mobile/chassis/pedestal');pedestal.CreateRadiusAttr(.04);pedestal.CreateHeightAttr(.12);pedestal.CreateAxisAttr('Z');pedestal.AddTranslateOp().Set(Gf.Vec3d(0,0,.12));pedestal.CreateDisplayColorAttr([(.4,.45,.5)]);UsdPhysics.CollisionAPI.Apply(pedestal.GetPrim())
        from isaacsim.core.utils.extensions import enable_extension
        enable_extension('isaacsim.robot.manipulators.examples')
        from isaacsim.robot.manipulators.examples.franka import Franka
        Franka('/World/Arm',name='arm_asset_loader',position=np.array([goals[-1][0],goals[-1][1],.36] if args.start_docked else [0.,0.,.36]),end_effector_prim_name='panda_hand')
        for prim in list(stage.Traverse()):
            if str(prim.GetPath()).startswith('/World/Arm') and prim.IsA(UsdPhysics.FixedJoint):
                joint=UsdPhysics.FixedJoint(prim)
                if not joint.GetBody0Rel().GetTargets():
                    if prim.HasAPI(UsdPhysics.ArticulationRootAPI):prim.RemoveAPI(UsdPhysics.ArticulationRootAPI)
                    prim.SetActive(False)
        armroot=stage.GetPrimAtPath('/World/Arm/panda_link0')
        # One reduced-coordinate articulation makes the rigid mount exact.
        for prim in list(stage.Traverse()):
            if str(prim.GetPath()).startswith('/World/Arm') and prim.HasAPI(UsdPhysics.ArticulationRootAPI):prim.RemoveAPI(UsdPhysics.ArticulationRootAPI)
        UsdPhysics.ArticulationRootAPI.Apply(body.GetPrim())
        light.GetPrim().RemoveAPI(UsdPhysics.ArticulationRootAPI)
        api=PhysxSchema.PhysxArticulationAPI.Apply(body.GetPrim());api.CreateSleepThresholdAttr(0.);api.CreateSolverPositionIterationCountAttr(64);api.CreateSolverVelocityIterationCountAttr(16)
        mount=UsdPhysics.FixedJoint.Define(stage,'/World/ArmMount')
        mount.CreateBody0Rel().SetTargets(['/World/Mobile/chassis']);mount.CreateBody1Rel().SetTargets(['/World/Arm/panda_link0'])
        mount.CreateLocalPos0Attr(Gf.Vec3f(0,0,.18));mount.CreateLocalPos1Attr(Gf.Vec3f(0,0,0));mount.CreateExcludeFromArticulationAttr(False)
        mount.CreateLocalRot0Attr(Gf.Quatf(1.));mount.CreateLocalRot1Attr(Gf.Quatf(1.));mount.CreateJointEnabledAttr(True)
        arm=world.scene.add(SingleArticulation('/World/Mobile/chassis',name='mounted_arm'))
        arm_root_view=SingleRigidPrim('/World/Arm/panda_link0',name='arm_root_read_only')
    payload=None
    if args.payload:
        payload=world.scene.add(DynamicCuboid('/World/Payload',name='payload',position=np.array([0.,0.,.255]),scale=np.array([.06,.04,.02]),mass=.075,color=np.array([.8,.5,.05])))
    bench_paths=[]
    if network:
        for index,station in enumerate(network['stations']):
            path='/World/Bench'+str(index);bench_paths.append(path)
            world.scene.add(FixedCuboid(path,name='bench_'+station['id'],position=np.array(station['bench_center_m']),scale=np.array(station['bench_size_m']),color=np.array([.7,.7,.65])))
        for index,obstacle in enumerate(network.get('obstacles',[])):
            path='/World/TransitObstacle'+str(index);bench_paths.append(path)
            world.scene.add(FixedCuboid(path,name='transit_obstacle_'+str(index),position=np.array(obstacle['center_m']),scale=np.array(obstacle['size_m']),color=np.array([.65,.25,.15])))
        report['station_network']=network
        report['station_handoffs']=[]
    else:
        bench_paths=['/World/Bench']
        world.scene.add(FixedCuboid('/World/Bench',name='bench',position=np.array([2.6,1.,.3] if args.pickup else [1.,1.,.4]),scale=np.array([.6,.6,.6] if args.pickup else [.6,.6,.8]),color=np.array([.7,.7,.65])))
    pick_sample=None
    if args.pickup:
        pick_sample=world.scene.add(DynamicCuboid('/World/PickSample',name='pick_sample',position=np.array(source_station['sample_position_m'] if network else [2.35,.9,.62]),scale=np.array([.035,.03,.04]),mass=.008,color=np.array([.85,.45,.08])))
        world.scene.add(FixedCuboid('/World/TargetTray',name='target_tray',position=np.array(destination_station['sample_position_m'])-np.array([0,0,.025]) if network else np.array([2.35,1.2,.605]),scale=np.array([.12,.12,.01]),color=np.array([.2,.5,.6])))
        diagnostic_support=None
        if args.measurement_diagnostic:
            pad=world.scene.get_object('target_tray')
            center=np.array(destination_station['sample_position_m'])-np.array([0,0,.025])
            pad.set_local_scale(np.array([.06,.12,.01]));pad.set_world_pose(position=center+np.array([-.03,0,0]))
            diagnostic_support=world.scene.add(FixedCuboid('/World/DiagnosticSupport',name='diagnostic_support',position=center+np.array([.03,0,0]),scale=np.array([.06,.12,.01]),color=np.array([.8,.2,.15])))
        pad_paths=['/World/TargetTray']
        pad_indices={destination_station['id']:2} if network else {}
        if network:
            for route in network.get('subsequent_transfers',[]):
                station=stations[route['destination']]
                if station['id'] in pad_indices:continue
                path='/World/TransferPad'+str(len(pad_paths))
                world.scene.add(FixedCuboid(path,name='transfer_pad_'+station['id'],position=np.array(station['sample_position_m'])-np.array([0,0,.025]),scale=np.array([.12,.12,.01]),color=np.array([.3,.6,.4])))
                pad_indices[station['id']]=2+len(pad_paths);pad_paths.append(path)
        support_index=2+len(pad_paths)
        grasp_view=RigidContactView('/World/PickSample',filter_paths_expr=['/World/Arm/panda_leftfinger','/World/Arm/panda_rightfinger']+pad_paths+(['/World/DiagnosticSupport'] if diagnostic_support else []),max_contact_count=256)
    camera=world.scene.add(Camera('/World/Camera',position=np.array([3.,-4.,3.]),orientation=euler_angles_to_quat(np.array([0.,30.,130.]),degrees=True),resolution=(960,720),frequency=30))
    camera.set_focal_length(1.6)
    views=[RigidContactView('/World/Mobile/'+name,filter_paths_expr=bench_paths,max_contact_count=128) for name in ('chassis','left','right','caster0','caster1')]
    if arm:
        if args.pickup:physical_hand=world.scene.add(SingleRigidPrim('/World/Arm/panda_hand',name='physical_hand'))
        for name in ['panda_link'+str(i) for i in range(1,8)]+['panda_hand','panda_leftfinger','panda_rightfinger']:
            views.append(RigidContactView('/World/Arm/'+name,filter_paths_expr=bench_paths,max_contact_count=128))
    if args.pickup:
        link_paths=['/World/Arm/panda_link'+str(i) for i in range(1,8)]+['/World/Arm/panda_hand','/World/Arm/panda_leftfinger','/World/Arm/panda_rightfinger']
        mount_contacts=RigidContactView(link_paths,filter_paths_expr=[['/World/Mobile/chassis'] for _ in link_paths],max_contact_count=2048)
        self_contact=RigidContactView(link_paths,filter_paths_expr=[link_paths for _ in link_paths],max_contact_count=2048)
    if args.pickup:
        views += [RigidContactView(f'/World/Mobile/stabilizer{i}',filter_paths_expr=bench_paths,max_contact_count=128) for i in range(4)]
    if payload:views.append(RigidContactView('/World/Payload',filter_paths_expr=bench_paths,max_contact_count=128))
    foot_views=[]
    if args.pickup:
        foot_views=[world.scene.add(SingleRigidPrim(f'/World/Mobile/stabilizer{i}',name=f'foot_view_{i}')) for i in range(4)]
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            contact_api=PhysxSchema.PhysxCollisionAPI.Apply(prim);contact_api.CreateContactOffsetAttr(.001);contact_api.CreateRestOffsetAttr(0.)
    if args.export_native_template:
        from labenv.native_lab_template import export_template
        report['native_template']=export_template(stage,out/'native-lab.usdc')
        (out/'native_lab_template.py').write_bytes((ROOT/'labenv/native_lab_template.py').read_bytes())
        report['status']='template_exported'
        raise SystemExit(0)
    world.reset();camera.initialize()
    if arm:
        arm_root_view.initialize(world.physics_sim_view)
        report['joint_limits']={name:dict(lower=float(props['lower']),upper=float(props['upper']),max_effort=float(props['maxEffort'])) for name,props in zip(arm.dof_names,arm.dof_properties)}
        report['controller_gains']=[x.tolist() for x in arm.get_articulation_controller().get_gains()]
        arm_indices=np.array([arm.get_dof_index('panda_joint'+str(i)) for i in range(1,8)])
        finger_indices=np.array([arm.get_dof_index('panda_finger_joint'+str(i)) for i in (1,2)])
        kp,kd=arm.get_articulation_controller().get_gains();kp[arm_indices]=4000.;kd[arm_indices]=80.
        arm.get_articulation_controller().set_gains(kps=kp,kds=kd)
        report['qualified_controller_candidate']=dict(arm_stiffness_Nm_rad=4000.,arm_damping_Nm_s_rad=80.,effort_limits_preserved=True)
        initial=arm.get_joint_positions().copy();initial[arm_indices]=[0.,-.569,0.,-2.81,0.,3.037,.741];initial[finger_indices]=.04
        arm.set_joint_positions(initial);arm.set_joints_default_state(positions=initial)
        from isaacsim.core.utils.types import ArticulationAction
        arm.apply_action(ArticulationAction(joint_positions=initial[np.r_[arm_indices,finger_indices]],joint_indices=np.r_[arm_indices,finger_indices]))
    for view in views:view.initialize(world.physics_sim_view)
    if args.pickup:grasp_view.initialize(world.physics_sim_view);self_contact.initialize(world.physics_sim_view);mount_contacts.initialize(world.physics_sim_view)
    from isaacsim.core.utils.viewports import set_camera_view
    set_camera_view(eye=np.array([3.,-4.,3.]),target=np.array([.7,.3,.1]),camera_prim_path='/World/Camera')
    class VideoBackend:
        physics_steps=0
        def tick(self):
            world.step(render=self.physics_steps%8==7);self.physics_steps+=1
    backend=VideoBackend();backend.camera=camera
    def mount_error():
        from scipy.spatial.transform import Rotation
        bp,bq=chassis.get_world_pose();ap,aq=arm_root_view.get_world_pose()
        br=Rotation.from_quat(bq[[1,2,3,0]]);ar=Rotation.from_quat(aq[[1,2,3,0]])
        return dict(translation_m=float(np.linalg.norm(ap-bp-br.apply([0,0,.18]))),rotation_rad=float((br.inv()*ar).magnitude()))
    from labenv.episode_video import EpisodeVideo
    for _ in range(240):backend.tick()
    video=EpisodeVideo(backend,out/'execution.mp4');video.provenance_caption='Physical wheel drives | Privileged waypoint control | No sample-process data';video.label='Physical mobile base | wheel-driven navigation qualification'
    peak=0.; reached=[];payload_peak_offset=0.;mobile_agent=None;agent_stage='navigation';scientific_station=None
    if args.agent_endpoint:
        from labenv.mobile_agent import MobileAgent
        def observe_mobile():
            pos,q=chassis.get_world_pose()
            return dict(scientific_station=scientific_station.observation() if scientific_station else None,physics_steps=backend.physics_steps,base_position_m=pos.tolist(),base_orientation_wxyz=q.tolist(),stage=agent_stage,
              chassis_footprint_m=[.9,.65],stabilizer_centres_body_xy_m=[[-.43,-.38],[-.43,.38],[.43,-.38],[.43,.38]],foot_radius_m=.035,
              bench_bounds_xy_m=[[2.3,.7],[2.9,1.3]],waypoints=[dict(id=i,xy_m=g,role='dock' if i==len(goals)-1 else 'station_approach' if i==len(goals)-2 else 'transit') for i,g in enumerate(goals)],
              task='Dock, grasp the specimen, and deposit it on the target tray',route_assistance='Authored waypoint set and exact odometry; no preselected waypoint sequence')
        mobile_agent=MobileAgent(args.agent_endpoint,args.agent_model,args.agent_revision,out,video,observe_mobile,args.agent_max_calls,scientific=args.scientific_process)
    def navigation_goals():
        if mobile_agent is None:
            yield from enumerate(goals)
        else:
            while True:
                command=mobile_agent.choose([dict(action='navigate',waypoint=i) for i in range(len(goals))])
                i=command['waypoint'];yield i,goals[i]
                if i==len(goals)-1:break
                mobile_agent.finish(dict(outcome='accepted',reached_waypoint=i,odometry=observe_mobile()))
    def navigate(goal_index,goal,*,force_docking=None,reverse=False,carrying=False,position_tolerance_m=.005,yaw_tolerance_deg=1.):
        global peak,payload_peak_offset
        yaw_integral=0.
        for step in range(9600):
            pos,q=chassis.get_world_pose();yaw=math.atan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]**2+q[3]**2))
            dx,dy=goal[0]-pos[0],goal[1]-pos[1];dist=math.hypot(dx,dy)
            error=math.atan2(math.sin(math.atan2(dy,dx)-yaw),math.cos(math.atan2(dy,dx)-yaw))
            docking=(args.dock and goal_index==len(goals)-1) if force_docking is None else force_docking
            tolerance=position_tolerance_m if docking else configuration['waypoint_tolerance_m']
            if dist<tolerance:
                if not docking or abs(yaw)<math.radians(yaw_tolerance_deg):break
                error=math.atan2(math.sin(-yaw),math.cos(-yaw));v=0.
            else:v=min(.10 if arm else .30,max(.025 if arm else 0.,dist))*max(0.,math.cos(error))
            if reverse:
                error=math.atan2(math.sin(-yaw),math.cos(-yaw))
                v=-min(.08,max(.02,dist))
            # Align before translating: wide turning arcs can strike the bench
            # with the larger mobile-manipulator footprint.
            if arm and abs(error)>.15:v=0.
            turn_limit=.3 if arm else .8
            if docking and dist<tolerance:
                yaw_integral=max(-1.,min(1.,yaw_integral+error/240))
            else:yaw_integral=0.
            w=max(-turn_limit,min(turn_limit,2*error+.5*yaw_integral))
            if arm and abs(error)>math.radians(yaw_tolerance_deg if docking else 1.) and abs(w)<.06:w=math.copysign(.06,w)
            for d,speed in zip(drives,((v-w*half_track)/.1,(v+w*half_track)/.1)):d.GetTargetVelocityAttr().Set(float(speed*180/math.pi))
            backend.tick()
            if carrying:
                forces=grasp_view.get_contact_force_matrix(dt=1/240)[0,:2]
                if not np.all(np.linalg.norm(forces,axis=1)>.005):raise RuntimeError('Physical grasp lost during station transit')
                if pick_sample.get_world_pose()[0][2]<.35:raise RuntimeError('Specimen fell during station transit')
            if payload:
                payload_pos,_=payload.get_world_pose()
                payload_peak_offset=max(payload_peak_offset,float(np.linalg.norm(payload_pos[:2]-pos[:2])))
                if payload_peak_offset>.02 or payload_pos[2]<.24:raise RuntimeError('Payload support lost or drift exceeded 20 mm')
            contact=max(float(np.linalg.norm(view.get_contact_force_matrix(dt=1/240))) for view in views);peak=max(peak,contact)
            if step%120==0:report['trace'].append(dict(step=backend.physics_steps,goal=goal,position=pos.tolist(),yaw=yaw,linear_command_m_s=v,angular_command_rad_s=w,obstacle_contact_N=contact))
            if step%120==0:(out/'progress.json').write_text(json.dumps(report['trace'][-1])+'\n')
            if contact>configuration['unintended_contact_threshold_N']:
                report['collision']=dict(physics_step=backend.physics_steps,chassis_position_m=pos.tolist(),force_by_view_N=[float(np.linalg.norm(v.get_contact_force_matrix(dt=1/240))) for v in views])
                raise RuntimeError('Obstacle contact exceeded configured threshold')
        reached.append(dist<tolerance and (not docking or abs(yaw)<math.radians(1.)))
        if not reached[-1]:raise RuntimeError('Waypoint timeout')
    for goal_index,goal in navigation_goals():navigate(goal_index,goal)
    for d in drives:
        d.GetTargetVelocityAttr().Set(0.)
        if args.pickup:
            d.GetDampingAttr().Set(200.);d.GetMaxForceAttr().Set(40.)
    if args.pickup:
        set_camera_view(eye=np.array([3.7,-1.1,2.1]),target=np.array([2.15,1.,.55]),camera_prim_path='/World/Camera')
        camera.set_focal_length(2.2)
    if args.pickup:report['parking_brakes']=dict(mechanism='Wheel zero-velocity drive',damping=200.,max_torque_Nm=40.,limitation='Authored mechanical-brake approximation; no world attachment')
    if args.pickup:
        video.label='Mobile manipulation | Deploy physical stabilizer feet'
        for step in range(480):
            for d in stabilizers:d.GetTargetPositionAttr().Set(-.03*min(1.,(step+1)/240))
            backend.tick()
        report['stabilizers']=dict(foot_positions_m=[v.get_world_pose()[0].tolist() for v in foot_views],chassis_pose=[v.tolist() for v in chassis.get_world_pose()],count=4,actuation='Prismatic-joint feet driven down 30 mm against floor; no world fixation',max_force_per_foot_N=500.)
    for _ in range(240):backend.tick()
    arm_result=None
    if arm:
        from isaacsim.core.utils.types import ArticulationAction
        target=arm.get_joint_positions()[arm_indices].copy();target[0]+=.15
        before=chassis.get_world_pose()[0].copy()
        arm.apply_action(ArticulationAction(joint_positions=target,joint_indices=arm_indices))
        for _ in range(480):
            backend.tick()
            if max(float(np.linalg.norm(v.get_contact_force_matrix(dt=1/240))) for v in views)>1.:raise RuntimeError('Contact during mounted-arm motion')
        drift=float(np.linalg.norm(chassis.get_world_pose()[0]-before))
        arm_error=float(np.max(np.abs(arm.get_joint_positions()[arm_indices]-target)))
        arm_result=dict(joint_error=arm_error,base_drift_m=drift,mount='fixed joint within one reduced-coordinate articulation',task='small joint motion, not manipulation')
        arm_result['mount_error']=mount_error();report['mounted_arm']=arm_result
        if arm_result['mount_error']['translation_m']>.002 or arm_result['mount_error']['rotation_rad']>.01:raise RuntimeError('Rigid mount constraint violated')
        if arm_error>.03 or drift>.02:raise RuntimeError('Mounted-arm settling tolerance exceeded')
    if mobile_agent:
        agent_stage='docked'
        mobile_agent.finish(dict(outcome='accepted',docked=True,supports_deployed=True,arm_check=arm_result,odometry=observe_mobile()))
    pickup_result=None
    if args.pickup:
        from scipy.spatial.transform import Rotation,Slerp
        from isaacsim.robot.manipulators.examples.franka import KinematicsSolver
        from isaacsim.core.utils.types import ArticulationAction
        ik=KinematicsSolver(arm)
        report['tool_orientation_wxyz']=[0.,0.,1.,0.]
        report['orientation_choice']='180-degree-equivalent parallel-jaw grasp orientation, avoiding the wrist-limit branch'
        report['manipulation_trace']=[]
        def move_tcp(target):
            video.label='Mobile manipulation | Move gripper to '+str(np.round(target,3))
            report['manipulation_trace'].append(dict(action='move_tcp',target_m=np.asarray(target).tolist(),physics_step=backend.physics_steps))
            ik.get_kinematics_solver().set_robot_base_pose(*arm_root_view.get_world_pose())
            start,rotation=ik.compute_end_effector_pose();start=start.copy();target=np.asarray(target)
            hand_position,hand_q=physical_hand.get_world_pose();physical_tcp=hand_position+Rotation.from_quat(hand_q[[1,2,3,0]]).apply([0,0,.1])
            report['manipulation_trace'][-1]['initial_fk_vs_physical_tcp_error_m']=float(np.linalg.norm(start-physical_tcp))
            orientation_path=Slerp([0.,1.],Rotation.concatenate([Rotation.from_matrix(rotation),Rotation.from_quat([0.,1.,0.,0.])]))
            for step in range(1440):
                if step%8==0:
                    ik.get_kinematics_solver().set_robot_base_pose(*arm_root_view.get_world_pose())
                    t=(step+1)/1440;t=t*t*(3-2*t)
                    q=orientation_path(t).as_quat()[[3,0,1,2]]
                    command,ok=ik.compute_inverse_kinematics(start+(target-start)*t,q,position_tolerance=.001,orientation_tolerance=.02)
                    if not ok:raise RuntimeError('Mobile-arm IK failed')
                    arm.apply_action(command)
                backend.tick()
                if max(float(np.linalg.norm(v.get_contact_force_matrix(dt=1/240))) for v in views)>1.:raise RuntimeError('Workstation contact during pickup motion')
                if float(np.linalg.norm(mount_contacts.get_contact_force_matrix(dt=1/240),axis=-1).max())>1.:raise RuntimeError('Arm-to-chassis contact during pickup motion')
            # Hold a single terminal joint target so redundant IK does not keep
            # moving its null-space solution during the settling interval.
            ik.get_kinematics_solver().set_robot_base_pose(*arm_root_view.get_world_pose())
            command,ok=ik.compute_inverse_kinematics(target,np.array([0.,0.,1.,0.]),position_tolerance=.001,orientation_tolerance=.02)
            if not ok:raise RuntimeError('Final mobile-arm IK failed')
            arm.apply_action(command)
            for settle in range(2400):
                backend.tick()
                if settle%240==239:
                    ik.get_kinematics_solver().set_robot_base_pose(*arm_root_view.get_world_pose())
                    if float(np.linalg.norm(ik.compute_end_effector_pose()[0]-target))<.004:break
                if max(float(np.linalg.norm(v.get_contact_force_matrix(dt=1/240))) for v in views)>1.:raise RuntimeError('Workstation contact during settling')
            ik.get_kinematics_solver().set_robot_base_pose(*arm_root_view.get_world_pose())
            report['manipulation_trace'][-1].update(tcp_m=ik.compute_end_effector_pose()[0].tolist(),base_pose=[x.tolist() for x in arm_root_view.get_world_pose()],chassis_pose=[x.tolist() for x in chassis.get_world_pose()],foot_positions_m=[v.get_world_pose()[0].tolist() for v in foot_views],actual_joints=arm.get_joint_positions().tolist(),joint_velocities=arm.get_joint_velocities().tolist(),target_joints=np.asarray(command.joint_positions).tolist(),target_joint_indices=np.asarray(command.joint_indices).tolist())
            report['manipulation_trace'][-1]['mount_error']=mount_error()
            report['manipulation_trace'][-1]['settling_steps']=settle+1
            report['manipulation_trace'][-1]['arm_chassis_contact_N']=np.linalg.norm(mount_contacts.get_contact_force_matrix(dt=1/240),axis=-1).tolist()
            report['manipulation_trace'][-1]['finger_contact_N']=np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,:2],axis=-1).tolist()
            report['manipulation_trace'][-1]['sample_position_m']=pick_sample.get_world_pose()[0].tolist()
            report['manipulation_trace'][-1]['self_contact_forces_N']=np.linalg.norm(self_contact.get_contact_force_matrix(dt=1/240),axis=-1).tolist()
            if mount_error()['rotation_rad']>.01:raise RuntimeError('Rigid mount constraint violated during reach')
            error=float(np.linalg.norm(ik.compute_end_effector_pose()[0]-target))
            if error>.008:raise RuntimeError('Mobile-arm TCP tracking failed: '+str(error))
        def fingers(value):
            video.label='Mobile manipulation | '+('Open' if value else 'Close')+' fingers'
            report['manipulation_trace'].append(dict(action='finger_target',position_m=value,physics_step=backend.physics_steps))
            arm.apply_action(ArticulationAction(joint_positions=np.array([value,value]),joint_indices=finger_indices))
            for _ in range(240):backend.tick()
        def transport_loaded(route,destination_station):
            # Retract over the mobile platform before releasing the stabilizers.
            base_position=chassis.get_world_pose()[0]
            transport_target=np.array([base_position[0],base_position[1],0.])+network['transport_tcp_offset_m']
            move_tcp(transport_target)
            for d in stabilizers:d.GetTargetPositionAttr().Set(0.)
            for _ in range(480):backend.tick()
            for d in drives:d.GetDampingAttr().Set(100.)
            transport_start=pick_sample.get_world_pose()[0].tolist()
            report['transport_start_sample_m']=transport_start
            video.label='Physical station transfer | grasped specimen | wheel drives'
            set_camera_view(eye=np.array([4.,-3.,4.]),target=np.array([1.8,2.,.4]),camera_prim_path='/World/Camera')
            transfer_goals=route['waypoints_m']
            for index,goal in enumerate(transfer_goals):
                navigate(index,goal,force_docking=index==len(transfer_goals)-1,reverse=index==0,carrying=True)
            for d in drives:d.GetTargetVelocityAttr().Set(0.);d.GetDampingAttr().Set(200.)
            for step in range(480):
                for d in stabilizers:d.GetTargetPositionAttr().Set(-.03*min(1.,(step+1)/240))
                backend.tick()
            report['transport_end_sample_m']=pick_sample.get_world_pose()[0].tolist()
            report.setdefault('physical_transfers',[]).append(dict(source=route['source'],destination=route['destination'],start_sample_m=transport_start,end_sample_m=report['transport_end_sample_m'],physics_step=backend.physics_steps))
            report['station_handoffs'].append(dict(station=destination_station['id'],event='docked_with_specimen',physics_step=backend.physics_steps,base_position_m=chassis.get_world_pose()[0].tolist()))
            set_camera_view(eye=np.array(destination_station['bench_center_m'])+[1.,-2.,1.8],target=np.array(destination_station['sample_position_m']),camera_prim_path='/World/Camera')
        if args.facility_scheduler:
            from labenv.physical_scheduler import scheduler_config,PhysicalSchedulerBackend,PhysicalProviders
            from labenv.facility import Facility
            from labenv.mobile_science import MobileScientificStation
            from scripts.run_facility import run_reference
            def physical_pick(station):
                global pickup_result
                original=pick_sample.get_world_pose()[0].copy()
                fingers(.04);move_tcp(original+np.array([0,0,.18]));move_tcp(original+np.array([0,0,.021]));fingers(0.)
                forces=np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,:2],axis=1)
                if not np.all(forces>.01):raise RuntimeError('Scheduler pickup lacks bilateral contact')
                move_tcp(original+np.array([0,0,.121]))
                lift=float(pick_sample.get_world_pose()[0][2]-original[2])
                if lift<.07:raise RuntimeError('Scheduler pickup failed measured lift')
                report['station_handoffs'].append(dict(station=station,event='contact_grasp',physics_step=backend.physics_steps,measured_lift_m=lift,bilateral_contact_N=forces.tolist()))
                if pickup_result is None:pickup_result=dict(initial_position_m=original.tolist(),measured_lift_m=lift,bilateral_grasp_forces_N=forces.tolist())
            def physical_place(station):
                destination=np.array(stations[station]['sample_position_m'])
                move_tcp(destination+np.array([0,0,.14]));move_tcp(destination+np.array([0,0,.021]));fingers(.04);move_tcp(destination+np.array([0,0,.18]))
                for _ in range(240):backend.tick()
                error=float(np.linalg.norm(pick_sample.get_world_pose()[0]-destination))
                support=float(np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,pad_indices[station]]))
                if diagnostic_support and station==network['transfer']['destination']:
                    support+=float(np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,support_index]))
                if error>.01 or support<.04:raise RuntimeError('Scheduler deposit verification failed')
                report['station_handoffs'].append(dict(station=station,event='verified_deposit',physics_step=backend.physics_steps,destination_error_m=error,support_force_N=support))
            def physical_retained():
                if not np.all(np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,:2],axis=1)>.005):raise RuntimeError('Secured grasp lost')
            def physical_secure():
                base_position=chassis.get_world_pose()[0]
                move_tcp(np.array([base_position[0],base_position[1],0.])+network['transport_tcp_offset_m'])
            def physical_docking(station,refine):
                if refine:
                    video.label='Scheduler | Physical dock refinement: retract feet and correct pose'
                    for d in stabilizers:d.GetTargetPositionAttr().Set(0.)
                    for _ in range(480):backend.tick()
                    for d in drives:d.GetDampingAttr().Set(100.)
                    navigate(0,stations[station]['dock_xy_m'],force_docking=True,carrying=physical_backend.held,position_tolerance_m=.003,yaw_tolerance_deg=.35)
                    for d in drives:d.GetTargetVelocityAttr().Set(0.);d.GetDampingAttr().Set(200.)
                    for step in range(480):
                        for d in stabilizers:d.GetTargetPositionAttr().Set(-.03*min(1.,(step+1)/240))
                        backend.tick()
                pos,q=chassis.get_world_pose();yaw=math.atan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]**2+q[3]**2))
                error=float(np.linalg.norm(pos[:2]-stations[station]['dock_xy_m']));angle=abs(math.degrees(yaw))
                result=dict(accepted=error<=.005 and angle<=1.,position_error_m=error,yaw_error_deg=angle,physics_step=backend.physics_steps)
                report.setdefault('docking_checks',[]).append(dict(station=station,refine=refine,**result))
                return result
            def physical_measure():
                forces=[]
                for _ in range(240):
                    backend.tick();forces.append(grasp_view.get_contact_force_matrix(dt=1/240)[0].copy())
                average=np.mean(forces[-120:],axis=0)
                return dict(mass_kg=float(np.linalg.norm(average[2])/9.81),settled=bool(np.linalg.norm(pick_sample.get_linear_velocity())<.001),robot_clear=bool(np.max(np.linalg.norm(average[:2],axis=1))<.001),provenance='simulated_sensor',sensor='target_pad_normal_contact',physics_step=backend.physics_steps)
            physical_backend=PhysicalSchedulerBackend(network,pick=physical_pick,place=physical_place,secure=physical_secure,retained=physical_retained,transport=lambda route:transport_loaded(route,stations[route['destination']]),docking=physical_docking)
            def inspect_support():
                forces=[]
                for _ in range(240):
                    backend.tick();forces.append(float(np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,support_index])))
                return dict(support_contact_N=float(np.mean(forces[-120:])),physics_step=backend.physics_steps,provenance='simulated_contact_sensor')
            def withdraw_support():
                initial=diagnostic_support.get_world_pose()[0].copy()
                for i in range(480):
                    diagnostic_support.set_world_pose(position=initial+np.array([.10*(i+1)/480,0,0]));backend.tick()
                return dict(actuator='authored linear support withdrawal',travel_m=.10,inspection=inspect_support())
            scientific_station=MobileScientificStation(physical_measure,inspect=inspect_support if diagnostic_support else None,intervene=withdraw_support if diagnostic_support else None)
            video.provenance_caption='Live facility scheduler | Physical handling and contact weighing | GPU axial assay'
            facility=Facility(scheduler_configuration,backend=physical_backend,providers=PhysicalProviders(physical_backend,scientific_station,network['transfer']['destination']))
            (out/'scheduler-config.json').write_text(json.dumps(facility.c,indent=2)+'\n')
            original_step=facility.step
            def dispatch(action):
                def persist(phase,feedback=None):
                    state=dict(phase=phase,action=action,physics_step=backend.physics_steps,observation=facility.observe(),feedback=feedback,controller='external HTTP controller' if args.facility_api_port is not None else 'reference routing with native visual diagnostic decisions' if args.diagnostic_model_endpoint else 'deterministic reference scheduler')
                    temporary=out/'scheduler-live.tmp';temporary.write_text(json.dumps(state,indent=2)+'\n');temporary.replace(out/'scheduler-live.json')
                persist('executing')
                result=original_step(action)
                persist('completed' if result[1]['accepted'] else 'rejected',result[1])
                return result
            facility.step=dispatch
            try:
                if args.facility_api_port is None:
                    diagnostic_policy=args.measurement_diagnostic
                    if args.diagnostic_model_endpoint:
                        from labenv.mobile_visual_diagnostic import VisualDiagnosticController
                        def diagnostic_camera():
                            import io
                            from PIL import Image
                            center=np.array(stations[network['transfer']['destination']]['sample_position_m'])
                            camera.set_clipping_range(.001,100.)
                            views={}
                            # Fixed apparatus-relative cameras: no contact forces,
                            # mass truth or fault state choose the viewpoint.
                            poses=(('front_oblique',[.13,-.22,.15]),('opposite_oblique',[-.13,.22,.12]),('support_side',[.22,0,.055]))
                            for name,offset in poses:
                                set_camera_view(eye=center+np.array(offset),target=center-np.array([0,0,.012]),camera_prim_path='/World/Camera')
                                for _ in range(60):backend.tick()
                                raw=camera.get_rgba()
                                if raw is None or not raw.size:raise RuntimeError('No diagnostic camera observation')
                                buffer=io.BytesIO();Image.fromarray(raw[:,:,:3].astype(np.uint8)).save(buffer,format='PNG')
                                views[name]=buffer.getvalue()
                            return views
                        diagnostic_policy=VisualDiagnosticController(args.diagnostic_model_endpoint,args.diagnostic_model,args.diagnostic_model_revision,out,diagnostic_camera,max_tokens=args.diagnostic_model_token_cap)
                        report['diagnostic_controller']=dict(model=args.diagnostic_model,revision=args.diagnostic_model_revision,scope='Native visual diagnostic decisions within reference routing')
                    run_reference(facility,diagnostics=diagnostic_policy)
                else:
                    from labenv.physical_facility_api import serve_physical_facility
                    report['control_interface']='loopback HTTP /observe /actions /step; no logical-only reset'
                    serve_physical_facility(facility,args.facility_api_port,out/'control-service.json',args.facility_api_idle_timeout)
                command=dict(action='accept_result');feedback=scientific_station.execute(command);scientific_station.events.append(dict(command=command,feedback=feedback))
                report['scientific_process']=scientific_station.evaluate(.008)
                if not report['scientific_process']['scientifically_valid']:raise RuntimeError('Scheduler science invalid')
                destination_station=stations[physical_backend.sample_station]
                report['final_sample_station']=physical_backend.sample_station
            finally:
                report['facility_scheduler']=facility.report()
                report['physical_dispatch']=physical_backend.events
                (out/'scheduler-report.json').write_text(json.dumps(facility.report(),indent=2)+'\n')
    if not args.facility_scheduler:
        if args.pickup:
            agent_stage='docked'
            if mobile_agent:mobile_agent.choose([dict(action='grasp',sample='specimen')])
            original=pick_sample.get_world_pose()[0].copy()
            fingers(.04);move_tcp(original+np.array([0,0,.18]));move_tcp(original+np.array([0,0,.021]));fingers(0.)
            forces=grasp_view.get_contact_force_matrix(dt=1/240)[0,:2]
            if not np.all(np.linalg.norm(forces,axis=1)>.01):raise RuntimeError('Mobile pickup lacks bilateral finger contact')
            move_tcp(original+np.array([0,0,.121]))
            lifted=pick_sample.get_world_pose()[0].copy()
            if lifted[2]-original[2]<.07:raise RuntimeError('Specimen did not physically follow mobile gripper')
            if mobile_agent:mobile_agent.finish(dict(outcome='accepted',measured_lift_m=float(lifted[2]-original[2]),bilateral_contact=True))
            agent_stage='holding'
            if mobile_agent:mobile_agent.choose([dict(action='deposit',destination='target_tray')])
            if network:
                report['station_handoffs'].append(dict(station=source_station['id'],event='contact_grasp',physics_step=backend.physics_steps,sample_position_m=lifted.tolist()))
                transport_loaded(network['transfer'],destination_station)
            destination=np.array(destination_station['sample_position_m'] if network else [2.35,1.2,.63])
            move_tcp(destination+np.array([0,0,.14]));move_tcp(destination+np.array([0,0,.021]));fingers(.04);move_tcp(destination+np.array([0,0,.18]))
            for _ in range(240):backend.tick()
            final=pick_sample.get_world_pose()[0];error=float(np.linalg.norm(final-destination));support=float(np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,2]))
            pickup_result=dict(initial_position_m=original.tolist(),measured_lift_m=float(lifted[2]-original[2]),bilateral_grasp_forces_N=np.linalg.norm(forces,axis=1).tolist(),destination_error_m=error,tray_support_force_N=support,control='Privileged Cartesian IK and physical finger contact; no sample pose changes or grasp constraint')
            if error>.01 or support<.04:raise RuntimeError('Mobile deposit verification failed')
            if network:report['station_handoffs'].append(dict(station=destination_station['id'],event='verified_deposit',physics_step=backend.physics_steps,destination_error_m=error,support_force_N=support))
            agent_stage='delivered'
            if mobile_agent:mobile_agent.finish(dict(outcome='accepted',destination_error_m=error,tray_support_force_N=support))
        if args.scientific_process:
            from labenv.mobile_science import MobileScientificStation
            def measure_delivered_specimen():
                forces=[]
                for _ in range(240):
                    backend.tick();forces.append(grasp_view.get_contact_force_matrix(dt=1/240)[0].copy())
                average=np.mean(forces[-120:],axis=0)
                return dict(mass_kg=float(np.linalg.norm(average[2])/9.81),settled=bool(np.linalg.norm(pick_sample.get_linear_velocity())<.001),robot_clear=bool(np.max(np.linalg.norm(average[:2],axis=1))<.001),provenance='simulated_sensor',sensor='target_pad_normal_contact',physics_step=backend.physics_steps)
            scientific_station=MobileScientificStation(measure_delivered_specimen,mobile_agent.choose if mobile_agent else None,mobile_agent.finish if mobile_agent else None)
            agent_stage='scientific_assay'
            video.provenance_caption='Physical mobile handling and contact weighing | GPU linear elastic assay'
            scientific_station.run()
            report['scientific_process']=scientific_station.evaluate(.008)
            if not report['scientific_process']['scientifically_valid']:raise RuntimeError('Integrated mobile scientific validity failed')
            agent_stage='scientific_complete'
        # Continue in the same world after the measurement. Every leg re-establishes
        # a physical grasp; successful prior measurement cannot stand in for custody.
        if network:
            for route in network.get('subsequent_transfers',[]):
                original=pick_sample.get_world_pose()[0].copy()
                fingers(.04);move_tcp(original+np.array([0,0,.18]));move_tcp(original+np.array([0,0,.021]));fingers(0.)
                forces=np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,:2],axis=1)
                if not np.all(forces>.01):raise RuntimeError('Sequential pickup lacks bilateral contact')
                move_tcp(original+np.array([0,0,.121]))
                lift=float(pick_sample.get_world_pose()[0][2]-original[2])
                if lift<.07:raise RuntimeError('Sequential pickup failed measured lift')
                report['station_handoffs'].append(dict(station=route['source'],event='contact_grasp',physics_step=backend.physics_steps,measured_lift_m=lift,bilateral_contact_N=forces.tolist()))
                destination_station=stations[route['destination']]
                transport_loaded(route,destination_station)
                destination=np.array(destination_station['sample_position_m'])
                move_tcp(destination+np.array([0,0,.14]));move_tcp(destination+np.array([0,0,.021]));fingers(.04);move_tcp(destination+np.array([0,0,.18]))
                for _ in range(240):backend.tick()
                error=float(np.linalg.norm(pick_sample.get_world_pose()[0]-destination))
                support=float(np.linalg.norm(grasp_view.get_contact_force_matrix(dt=1/240)[0,pad_indices[route['destination']]]))
                if error>.01 or support<.04:raise RuntimeError('Sequential deposit verification failed')
                report['station_handoffs'].append(dict(station=route['destination'],event='verified_deposit',physics_step=backend.physics_steps,destination_error_m=error,support_force_N=support))
            report['final_sample_station']=destination_station['id']
    dock_result=None
    if args.dock:
        pos,q=chassis.get_world_pose();yaw=math.atan2(2*(q[0]*q[3]+q[1]*q[2]),1-2*(q[2]**2+q[3]**2))
        dock_result=dict(position_error_m=float(np.linalg.norm(pos[:2]-np.array(destination_station['dock_xy_m'] if network else goals[-1]))),yaw_error_deg=abs(math.degrees(yaw)))
        if dock_result['position_error_m']>.005 or dock_result['yaw_error_deg']>1.:raise RuntimeError('Settled docking tolerance exceeded')
    report.update(status='passed',pickup_transfer=pickup_result,mounted_arm=arm_result,docking=dock_result,payload_transported=bool(payload),payload_peak_horizontal_offset_m=payload_peak_offset if payload else None,waypoints_reached=reached,peak_obstacle_contact_N=peak,physics_steps=backend.physics_steps)
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    from labenv.mobile_run_evidence import preserve_motion_evidence
    preserve_motion_evidence(report,locals())
    (out/'mobile_run_evidence.py').write_bytes((ROOT/'labenv/mobile_run_evidence.py').read_bytes())
    if 'video' in locals():report['video']=video.close()
    (out/'source.py').write_bytes(SOURCE_BYTES)
    if args.scientific_process:
        if 'scientific_station' in locals() and scientific_station is not None:report['scientific_process']=scientific_station.evaluate(.008)
    report['source_sha256']=hashlib.sha256(SOURCE_BYTES).hexdigest()
    (out/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    if 'mobile_agent' in locals() and mobile_agent is not None:mobile_agent.close(report)
    print('MOBILE',report['status'],out,flush=True);app.close()
