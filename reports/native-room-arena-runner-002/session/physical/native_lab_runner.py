"""Native GPU scene and bounded reference skills for independent mobile labs.

The USD template retains the qualified classic scene topology. This backend
requires its own qualification: export, scene loading and joint tracking alone
do not establish a complete laboratory. Simulator poses use xyzw quaternions.
"""
import hashlib
import json
import math
import time


def run(args, report):
    import torch
    import isaaclab.sim as sim_utils
    from isaaclab.actuators import ImplicitActuatorCfg
    from isaaclab.assets import ArticulationCfg, AssetBaseCfg, RigidObjectCfg
    from isaaclab.controllers import DifferentialIKController, DifferentialIKControllerCfg
    from isaaclab.scene import InteractiveScene, InteractiveSceneCfg
    from isaaclab.sensors import ContactSensorCfg
    from isaaclab.utils import configclass
    from isaaclab.utils.math import (matrix_from_quat, quat_apply, quat_inv,
                                    subtract_frame_transforms, quat_slerp)

    n = args.num_envs
    controlled=getattr(args,'control_port',None) is not None
    session_control=controlled and getattr(args,'control_protocol',1)==2
    backend_config = json.loads(args.backend_config.read_text())
    wheel_radius = backend_config['wheel_radius_m']
    if not .09 <= wheel_radius <= .12:
        raise ValueError('Native engineering wheel radius must be 90..120 mm')
    network = json.loads(args.network.read_text())
    spatial_profile=args.process_provider=='spatial'
    if spatial_profile:
        from labenv.room_scientific import validate_room_network
        network=validate_room_network(network)
    world_bundle=getattr(args,'world_bundle_data',None)
    networks=world_bundle['networks'] if world_bundle else [network]*n
    world_contexts=None
    if spatial_profile:
        from labenv.room_worlds import world_context
        world_contexts=[world_context(value,backend_config,args.stage) for value in networks]
    stations = {s['id']: s for s in network['stations']}
    source = stations[network['transfer']['source']]
    measurement = stations[network['transfer']['destination']]
    archive = stations[network['spatial_instrument']['archive_station'] if spatial_profile else network['subsequent_transfers'][0]['destination']]
    support_position = [measurement['sample_position_m'][0]+backend_config['external_support_offset_x_m'],
                        measurement['sample_position_m'][1],
                        measurement['sample_position_m'][2]-.025+backend_config['external_support_height_offset_m']]
    sample_initial_position = measurement['sample_position_m'] if args.stage in ('balance','archive') else source['sample_position_m']
    placement_cases=getattr(args,'placement_cases_data',None)
    initial_station=measurement if args.stage=='archive' or (placement_cases is not None and args.stage=='balance') else source
    if spatial_profile and args.stage=='balance':initial_station=measurement
    init_joints = {'leftJoint|rightJoint|stabilizerJoint.*': 0., 'panda_joint1': 0., 'panda_joint2': -.569,
                   'panda_joint3': 0., 'panda_joint4': -2.81, 'panda_joint5': 0.,
                   'panda_joint6': 3.037, 'panda_joint7': .741, 'panda_finger_joint.*': .04}
    @configclass
    class NativeLabScene(InteractiveSceneCfg):
        ground = AssetBaseCfg(prim_path='/World/Ground', spawn=sim_utils.GroundPlaneCfg(color=(.20,.23,.26)))
        light = AssetBaseCfg(prim_path='/World/Light', spawn=sim_utils.DomeLightCfg(intensity=900.))
        cell = AssetBaseCfg(prim_path='{ENV_REGEX_NS}/Cell',
                            spawn=sim_utils.UsdFileCfg(usd_path=str(args.template.resolve())))
        robot = ArticulationCfg(
            prim_path='{ENV_REGEX_NS}/Cell/Mobile/chassis', spawn=None,
            init_state=ArticulationCfg.InitialStateCfg(
                pos=(*initial_station['dock_xy_m'], .18) if args.start_docked else (0., 0., .18),
                joint_pos=init_joints),
            actuators={
                'wheels': ImplicitActuatorCfg(joint_names_expr=['leftJoint', 'rightJoint'],
                                             stiffness=0., damping=200., effort_limit_sim=40.),
                'feet': ImplicitActuatorCfg(joint_names_expr=['stabilizerJoint.*'],
                                           stiffness=100000., damping=1000., effort_limit_sim=500.),
                'arm': ImplicitActuatorCfg(joint_names_expr=['panda_joint[1-7]'],
                                          stiffness=4000., damping=80.),
                'gripper': ImplicitActuatorCfg(joint_names_expr=['panda_finger_joint.*'],
                                              stiffness=None, damping=None),
            })
        sample = RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/PickSample', spawn=None,
                               init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(sample_initial_position)))
        support = RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/DiagnosticSupport', spawn=None,
                                init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(support_position)))
        sample_contacts = ContactSensorCfg(
            prim_path='{ENV_REGEX_NS}/Cell/PickSample', update_period=0.,
            max_contact_data_count_per_prim=256,
            filter_prim_paths_expr=[
                '{ENV_REGEX_NS}/Cell/Arm/panda_leftfinger',
                '{ENV_REGEX_NS}/Cell/Arm/panda_rightfinger',
                '{ENV_REGEX_NS}/Cell/TargetTray',
                '{ENV_REGEX_NS}/Cell/TransferPad1',
                '{ENV_REGEX_NS}/Cell/DiagnosticSupport'])

    range_enabled=any(value.get('online_navigation') for value in networks)
    sim_cfg = sim_utils.SimulationCfg(dt=1/240, device='cuda:0',enable_scene_query_support=range_enabled)
    sim = sim_utils.SimulationContext(sim_cfg)
    scene_cfg = NativeLabScene(num_envs=n, env_spacing=network.get('environment_spacing_m',8.), replicate_physics=True)
    if world_bundle:
        from labenv.room_world_scene import configure
        configure(scene_cfg,world_bundle)
    if spatial_profile:
        from pxr import Usd,UsdGeom
        authored=Usd.Stage.Open(str(args.template.resolve()))
        for name,key in [('compression_crosshead',network['spatial_instrument']['crosshead_prim']),('compression_guard',network['compression_guard']['prim'])]:
            transform=UsdGeom.Xformable(authored.GetPrimAtPath('/World/'+key)).ComputeLocalToWorldTransform(Usd.TimeCode.Default())
            pos=transform.ExtractTranslation();quat=transform.ExtractRotationQuat();imag=quat.GetImaginary()
            setattr(scene_cfg,name,RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Cell/'+key,spawn=None,
                init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(pos),rot=(*imag,quat.GetReal()))))
        scene_cfg.sample_contacts.filter_prim_paths_expr.append('{ENV_REGEX_NS}/Cell/'+network['spatial_instrument']['pad_prim'])
    monitored_partners=network.get('contact_partners',['Bench'+str(k) for k in range(len(stations))])
    if args.cameras:
        from isaaclab.sensors import CameraCfg
        camera_resolution=network.get('observer_camera',{}).get('resolution_px',[640,480])
        scene_cfg.camera = CameraCfg(prim_path='{ENV_REGEX_NS}/Camera', update_period=0.,
            width=camera_resolution[0], height=camera_resolution[1], data_types=['rgb'],
            spawn=sim_utils.PinholeCameraCfg(focal_length=24.,horizontal_aperture=20.955,clipping_range=(.05,40.)))
    monitored_bodies = ['Mobile/'+name for name in ('chassis','left','right','caster0','caster1')]
    monitored_bodies += ['Arm/panda_link'+str(i) for i in range(1,8)]
    monitored_bodies += ['Arm/panda_hand','Arm/panda_leftfinger','Arm/panda_rightfinger']
    monitored_bodies += ['Mobile/stabilizer'+str(i) for i in range(4)]
    for j, path in enumerate(monitored_bodies):
        setattr(scene_cfg, 'obstacle_contact_'+str(j), ContactSensorCfg(
            prim_path='{ENV_REGEX_NS}/Cell/'+path, update_period=0., max_contact_data_count_per_prim=128,
            filter_prim_paths_expr=['{ENV_REGEX_NS}/Cell/'+path for path in monitored_partners]))
    scene = InteractiveScene(scene_cfg)
    from pxr import PhysxSchema, UsdPhysics, UsdGeom, Gf
    for i in range(n):
        for name in ('left','right'):
            UsdGeom.Cylinder(sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/Mobile/'+name)).GetRadiusAttr().Set(wheel_radius)
        for name in ('caster0','caster1'):
            UsdGeom.Sphere(sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/Mobile/'+name)).GetRadiusAttr().Set(backend_config['caster_radius_m'])
        pan=sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/TargetTray')
        pan_measurement=world_contexts[i]['measurement'] if world_contexts else measurement
        pan.GetAttribute('xformOp:scale').Set(Gf.Vec3d(backend_config['balance_pan_width_m'],.12,.01))
        pan.GetAttribute('xformOp:translate').Set(Gf.Vec3d(
            pan_measurement['sample_position_m'][0]+backend_config['balance_pan_center_offset_x_m'],
            pan_measurement['sample_position_m'][1],pan_measurement['sample_position_m'][2]-.025))
        specimen=sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample')
        # A body may sleep with residual velocity above the acquisition limit.
        # Keep the specimen's contact dynamics awake rather than zeroing its
        # velocity or weakening the physical measurement acceptance threshold.
        PhysxSchema.PhysxRigidBodyAPI.Apply(specimen).CreateSleepThresholdAttr(backend_config['specimen_sleep_threshold'])
    for prim in sim.stage.Traverse():
        if prim.HasAPI(UsdPhysics.RigidBodyAPI):
            PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.)
    from labenv.native_specimens import cuboid_inertia,DIMENSIONS_M,true_mass,verify_dynamics_readback
    variable_specimens=getattr(args,'specimens_data',None)
    architecture_data=None
    if spatial_profile and network.get('spatial_architectures')is not None:
        from labenv.room_architectures import prepare,attach_handling_meshes
        if variable_specimens is not None:raise ValueError('Architecture provisioning and external mass-only specimens are distinct profiles')
        scale=sim.stage.GetPrimAtPath('/World/envs/env_0/Cell/PickSample').GetAttribute('xformOp:scale').Get()
        architecture_data=prepare(network,n,[float(v) for v in scale]);variable_specimens=architecture_data['specimens']
        report['specimens']=variable_specimens
        (args.output/'specimens.json').write_text(json.dumps(variable_specimens,indent=2)+'\n')
        attach_handling_meshes(sim,architecture_data['meshes'],args.output,report)
    # Author visual children before PhysX initializes rigid-body tensor views.
    sim.reset()
    robot, sample, support = scene['robot'], scene['sample'], scene['support']
    sensor = scene['sample_contacts']
    device, dt = sim.device, sim.get_physics_dt()
    loaded_contact_floor=.005 if variable_specimens is not None else .04
    if variable_specimens is not None:
        for i in range(n):
            scale=sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample').GetAttribute('xformOp:scale').Get()
            if scale is None or any(abs(float(a)-b)>1e-8 for a,b in zip(scale,DIMENSIONS_M)):raise RuntimeError('Specimen inertia requires the declared native cuboid geometry')
        inertias=architecture_data['inertias'] if architecture_data is not None else [cuboid_inertia(row['mass_kg']) for row in variable_specimens['specimens']]
        from labenv.native_dynamics import provision
        report['specimen_property_provisioning']=provision(sample,[row['mass_kg'] for row in variable_specimens['specimens']],inertias,device,args.output)
        report['specimen_dynamics']=dict(body_mass_kg=sample.root_view.get_masses().numpy().reshape(n).tolist(),
            body_inertia_kg_m2=sample.root_view.get_inertias().numpy().reshape(n,9).tolist(),dimensions_m=list(DIMENSIONS_M),
            sdk_backend=type(sample).__module__,readback='Actual PhysX root_view get_masses/get_inertias after setter calls',
            scope=('Rigid envelope collider with mass and inertia from explicit porous tetrahedral volume; separate deformable process.' if architecture_data is not None else 'Uniform rigid cuboid proxy with mass matched to its declared specimen; not printed topology or deformation.'))
        verify_dynamics_readback(report['specimen_dynamics']['body_mass_kg'],report['specimen_dynamics']['body_inertia_kg_m2'],[row['mass_kg'] for row in variable_specimens['specimens']],inertias)
        report['minimum_loaded_contact_N']=loaded_contact_floor
    origins = scene.env_origins.torch if hasattr(scene.env_origins, 'torch') else scene.env_origins
    if world_bundle:
        from labenv.room_world_scene import initialize_defaults,verify_mapping
        report['native_world_mapping'],report['native_sdk_world_sources']=verify_mapping(sim,scene_cfg,world_bundle,origins.cpu().tolist(),backend_config,args.output)
        report['world_initialization']=initialize_defaults(world_contexts,world_bundle['templates'],start_docked=args.start_docked)
        report['world_networks']=networks
        report['physics_replication_enabled']=scene_cfg.replicate_physics
    arm_ids, _ = robot.find_joints('panda_joint[1-7]')
    finger_ids, _ = robot.find_joints('panda_finger_joint.*')
    wheel_ids, _ = robot.find_joints(['leftJoint', 'rightJoint'], preserve_order=True)
    foot_ids, _ = robot.find_joints('stabilizerJoint.*')
    hand_id = robot.find_bodies('panda_hand')[0][0]
    jacobian_id = hand_id - int(robot.is_fixed_base)
    joint_pos = robot.data.default_joint_pos.torch.clone()
    robot.write_joint_position_to_sim_index(position=joint_pos)
    robot.write_joint_velocity_to_sim_index(velocity=torch.zeros_like(joint_pos))
    # Root writes occur only at episode initialization/reset, never navigation.
    root = robot.data.default_root_state.torch[:, :7].clone()
    if world_bundle:root[:,:3]=torch.tensor([row['local_default_positions_m']['robot'] for row in report['world_initialization']],device=device)
    root[:, :3] += origins
    initialization_poses={'robot':root.clone()}
    robot.write_root_pose_to_sim_index(root_pose=root)
    for asset in (sample, support,*([scene['compression_crosshead'],scene['compression_guard']] if spatial_profile else [])):
        pose = asset.data.default_root_state.torch[:, :7].clone()
        if world_bundle:
            asset_name=next(name for name in ('sample','support','compression_crosshead','compression_guard') if scene[name]is asset)
            pose[:,:3]=torch.tensor([row['local_default_positions_m'][asset_name] for row in report['world_initialization']],device=device)
        if asset is support and getattr(args,'physical_cases_data',None) is not None:
            for i,case in enumerate(args.physical_cases_data['cases']):
                pose[i,2]+=case['support_height_delta_m']
        if asset is sample and placement_cases is not None and args.stage=='balance':
            for i,case in enumerate(placement_cases['cases']):pose[i,0]+=case['placement_offset_x_m']
        pose[:, :3] += origins
        if world_bundle:initialization_poses[asset_name]=pose
        asset.write_root_pose_to_sim_index(root_pose=pose)
        if asset is support:
            support_episode_initial_pose=pose.clone()
        if asset is sample:sample_episode_initial_pose=pose.clone()
    scene.reset()
    robot.set_joint_position_target_index(target=joint_pos)
    velocity = torch.zeros_like(joint_pos)
    ik = DifferentialIKController(DifferentialIKControllerCfg(
        command_type='pose', use_relative_mode=False, ik_method='dls'), num_envs=n, device=device)
    gpu_dynamics = PhysxSchema.PhysxSceneAPI(sim.stage.GetPrimAtPath(sim_cfg.physics_prim_path)).GetEnableGPUDynamicsAttr().Get()
    report.update(status='running', backend='native Isaac Lab GPU PhysX', gpu_dynamics_enabled=gpu_dynamics,
                  specimen_sleep_threshold=backend_config['specimen_sleep_threshold'],
                  physics_dt=dt, robot_joints=robot.joint_names,
                  robot_bodies=robot.body_names, is_fixed_base=robot.is_fixed_base,
                  environment_origins_m=origins.cpu().tolist(),
                  control='Privileged odometry, differential IK with arm-only gravity compensation; '+
                    ('live independent public scientific controllers' if controlled else 'externally authored scientific plan' if getattr(args,'science_plan_data',None) is not None else 'reference scientific sequence')+'; no learned robot policy',
                  steps=0, worlds=[dict(id=i, events=[], status='running',
                    **({} if args.process_provider in ('recorded_compression','spatial') else dict(assay_force_N=(-400.*(i+1)/n if args.process_provider=='hyperelastic' else -10.*(i+1))))) for i in range(n)])
    obstacle_sensors = [scene['obstacle_contact_'+str(j)] for j in range(len(monitored_bodies))]
    peak_obstacle = torch.zeros(n, device=device)
    report['contact_monitoring'] = dict(bodies=monitored_bodies, partners=monitored_partners,
        threshold_N=1., scope='Robot to workstation contacts; sample contacts assessed separately. Self-collisions, inter-world collision filtering and other hazards need separate evidence.')
    if network.get('room') is not None:report['room']=network['room']
    (args.output/'scene.json').write_text(json.dumps(report, indent=2)+'\n')
    print('NATIVE scene initialized', robot.num_instances, 'articulations', flush=True)
    camera=scene['camera'] if args.cameras else None
    if camera is not None:
        camera.set_world_poses_from_view(origins+torch.tensor([6.,-3.,4.8],device=device),
                                         origins+torch.tensor([1.8,2.5,.45],device=device))

    def save_live():
        if camera is not None:
            from PIL import Image
            base=robot.data.root_pose_w.torch[:,:3]
            observer=network.get('observer_camera')
            if observer:
                camera.set_world_poses_from_view(origins+torch.tensor(observer['eye_m'],device=device),
                    origins+torch.tensor(observer['target_m'],device=device))
            else:
                camera.set_world_poses_from_view(base+torch.tensor([1.8,-2.2,1.65],device=device),
                                                 base+torch.tensor([.35,.1,.35],device=device))
            sim.render()
            camera.update(dt,force_recompute=True)
            rgb=camera.data.output['rgb']
            if hasattr(rgb,'torch'):rgb=rgb.torch
            for i,pixels in enumerate(rgb[:,:,:,:3].cpu().numpy()):
                base=args.output/f'world-{i}';base.mkdir(exist_ok=True)
                temp=base/'live-frame.tmp'
                Image.fromarray(pixels.astype('uint8')).save(temp,format='PNG')
                temp.replace(base/'live-frame.png')
                (base/'frame.json').write_text(json.dumps(dict(step=report['steps'],scope='Actual native camera snapshot; no interpolation or video production'))+'\n')
        temp=args.output/'live.tmp'
        temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(args.output/'live.json')

    def tick():
        if getattr(args,'cancelled',None) is not None and args.cancelled.is_set():
            raise KeyboardInterrupt('Native laboratory cancellation requested')
        robot.set_joint_position_target_index(target=joint_pos)
        robot.set_joint_velocity_target_index(target=velocity)
        scene.write_data_to_sim()
        sim.step(render=False)
        scene.update(dt)
        for obstacle_sensor in obstacle_sensors:
            forces = obstacle_sensor.data.normal_force_matrix_w.torch
            peak_obstacle.copy_(torch.maximum(peak_obstacle,torch.linalg.vector_norm(forces,dim=-1).amax(dim=(1,2))))
        report['steps'] += 1

    for _ in range(240):
        tick()
    if world_bundle:
        observations=[]
        for i in range(n):
            actual={name:(scene[name].data.root_pose_w.torch[i,:3]-origins[i]).cpu().tolist() for name in initialization_poses}
            wanted={name:(pose[i,:3]-origins[i]).cpu().tolist() for name,pose in initialization_poses.items()}
            xy_error={name:math.dist(actual[name][:2],wanted[name][:2]) for name in actual}
            if max(xy_error.values())>.005 or any(abs(actual[name][2]-wanted[name][2])>1e-5 for name in ('support','compression_crosshead','compression_guard')):raise RuntimeError('Native per-world bodies did not initialize at their declared room ports')
            observations.append(dict(world=i,actual_local_body_positions_m=actual,declared_local_body_positions_m=wanted,xy_error_m=xy_error))
        report['world_initialization_readbacks']=observations
    report['peak_workstation_contact_N'] = peak_obstacle.cpu().tolist()
    report['initial_sample_positions_m'] = (sample.data.root_pose_w.torch[:, :3]-origins).cpu().tolist()
    report['contact_matrix_shape'] = list(sensor.data.normal_force_matrix_w.torch.shape)
    range_sensors={}
    range_collision_models={}
    if range_enabled:
        from labenv.range_navigation import NativeRangeSensor
        from pathlib import Path
        import omni.physx.bindings._physx as physx_bindings
        api=Path(physx_bindings.__file__).parent/'_physx.pyi';raw=api.read_bytes();(args.output/'range-scene-query-api.pyi').write_bytes(raw)
        report['range_sensor_sdk']=dict(interface='omni.physx.PhysXSceneQuery.raycast_all',source_path=str(api),source_sha256=hashlib.sha256(raw).hexdigest(),scene_query_support=sim_cfg.enable_scene_query_support)
        report['initial_range_scans']=[]
        for i,value in enumerate(networks):
            if not value.get('online_navigation'):continue
            range_sensors[i]=NativeRangeSensor(value['online_navigation'],origins[i].tolist(),i,args.output)
            envelope=None
            if value['online_navigation']['schema_version']!='native-range-navigation-1':
                from labenv.native_footprint import collision_model,capture
                model=collision_model(sim.stage,f'/World/envs/env_{i}/Cell',robot.body_names);range_collision_models[i]=model
                raw=(json.dumps(model,indent=2)+'\n').encode();name=f'range-robot-collision-model-world-{i}.json';(args.output/name).write_bytes(raw)
                report.setdefault('range_robot_collision_models',[]).append(dict(world=i,path=name,sha256=hashlib.sha256(raw).hexdigest(),collider_count=len(model['colliders'])))
                pose=robot.data.root_pose_w.torch[i].clone();pose[:3]-=origins[i];bodies=robot.data.body_pose_w.torch[i].clone();bodies[:,:3]-=origins[i]
                envelope=capture(model,pose.cpu().tolist(),bodies.cpu().tolist())
            scan=range_sensors[i].scan((robot.data.root_pose_w.torch[i,:3]-origins[i]).tolist(),report['steps'],envelope)
            report['initial_range_scans'].append(dict(world=i,scan_id=scan['scan_id'],hit_count=sum(ray['hit']is not None for ray in scan['rays'])))
    save_live()
    if args.stage == 'scene':
        if robot.num_instances != n or sample.num_instances != n or support.num_instances != n:
            raise RuntimeError('Scene instance count mismatch')
        report.update(status='scene_passed', workflow_qualified=False)
        return
    if args.stage == 'drive':
        start=robot.data.root_pose_w.torch[:,:3].clone()
        report['drive_trace']=[]
        velocity[:,wheel_ids]=.8
        for k in range(960):
            tick()
            if k%120==119:
                report['drive_trace'].append(dict(step=k+1,
                    root_positions=robot.data.root_pose_w.torch[:,:3].cpu().tolist(),
                    wheel_speeds=robot.data.joint_vel.torch[:,wheel_ids].cpu().tolist(),
                    body_positions=robot.data.body_pose_w.torch[:,:,:3].cpu().tolist(),
                    ground_support_forces={path:scene['obstacle_contact_'+str(j)].data.net_forces_w.torch.cpu().tolist()
                                           for j,path in enumerate(monitored_bodies[:5])},
                    foot_positions=robot.data.joint_pos.torch[:,foot_ids].cpu().tolist(),
                    wheel_targets=velocity[:,wheel_ids].cpu().tolist()))
        report['drive_displacement_m']=(robot.data.root_pose_w.torch[:,:3]-start).cpu().tolist()
        report.update(status='drive_observed', workflow_qualified=False)
        return

    # A command queue per world permits independent transitions and different
    # diagnostic policies. All queues share one physics step and GPU buffers.
    queues, states = [], []
    from copy import deepcopy
    from labenv.native_scientific_plan import compile_plan
    custom_plan=getattr(args,'science_plan_data',None)
    custom_science=controlled or custom_plan is not None
    science_commands=compile_plan(custom_plan) if custom_plan is not None else [
        dict(kind='weigh',label='initial'),dict(kind='inspect'),dict(kind='withdraw'),
        dict(kind='weigh',label='fresh'),dict(kind='assay'),dict(kind='accept')]
    if controlled:
        from labenv.native_control import NativeScientificControl
        if session_control:
            from labenv.native_session_control import NativeSessionControl
            profile_options={}
            if spatial_profile:
                from labenv.room_scientific import compile_room_plan,public_room_evidence
                profile_options=dict(compiler=compile_room_plan,evidence=public_room_evidence)
            args.control_bridge=bridge=NativeSessionControl(n,args.command_budget,args.episodes_per_world,args.control_session_id,**profile_options)
            report.update(completed_episodes=[],episode_resets=[],session_evidence_version=4)
        else:args.control_bridge=bridge=NativeScientificControl(n)
        port=bridge.serve(args.control_port)
        report['public_control']=dict(endpoint=f'http://127.0.0.1:{port}',worlds=n,
            scope='Released per-world instrument events only. Independent asynchronous scientific commands; privileged odometry/IK transport skills.')
        (args.output/'control-service.json').write_text(json.dumps(report['public_control'],indent=2)+'\n')
        science_commands=[dict(kind='await_scientific_action')]
    from labenv.native_jobs import NativeInstrumentJobs
    from labenv.native_process import parameters as process_parameters, solve as solve_process, within_domain,request_supported
    instrument_jobs=NativeInstrumentJobs(n,max_delay_steps=960 if spatial_profile else 64)
    if spatial_profile:report['spatial_process_batch_delay_steps']=960
    report['instrument_batches']=instrument_jobs.batches
    def command(kind, **kw):
        return dict(kind=kind, **kw)
    def pickup(station,approach_offset=.18):
        return [command('fingers', value=.04), command('tcp', station=station, z=approach_offset),
                command('tcp', station=station, z=.021), command('fingers', value=0.),
                command('check_grasp'), command('tcp', station=station, z=.121), command('check_lift')]
    def transfer(route):
        return [command('tcp', transport=True), command('feet', value=0.)] + [
            command('navigate', goal=g, reverse=k==0, dock=k==len(route['waypoints_m'])-1,
                    carrying=True) for k, g in enumerate(route['waypoints_m'])] + [command('feet', value=-.03)]
    def place(station,loading_offset=None,retract_offset=.18):
        options={} if loading_offset is None else dict(placement_offset_x_m=loading_offset)
        return [command('tcp', station=station, z=.14,**options), command('tcp', station=station, z=.021,**options),
                command('fingers', value=.04), command('tcp', station=station, z=retract_offset,**options),
                command('deposit', station=station,**({} if loading_offset is None else dict(perturbed_loading=True)))]
    def episode_queue(i,settling_ticks=0):
        if world_contexts:
            context=world_contexts[i];local_network=context['network'];local_measurement=context['measurement'];local_source=context['source'];local_archive=context['archive']
        else:local_network=network;local_measurement=measurement;local_source=source;local_archive=archive
        q=[command('wait',ticks=i*48+settling_ticks)]
        if args.stage=='archive':
            return q+[command('feet',value=-.03)]+pickup(local_measurement['id'])+transfer(local_network['subsequent_transfers'][0])+place(local_archive['id'])
        if args.stage=='balance':
            if placement_cases is not None:q+=[command('feet',value=-.03)]
            q+=deepcopy(science_commands)
        elif not args.start_docked:
            q += [command('navigate', goal=g, dock=k==3) for k,g in enumerate(
                ((.8,.2),(1.6,.2),(1.65,1.),tuple(local_source['dock_xy_m'])))]
        if args.stage!='balance':q += [command('feet',value=-.03)]+pickup(local_source['id'])
        if args.stage not in ('pickup','balance'):
            loading_offset=placement_cases['cases'][i]['placement_offset_x_m'] if placement_cases is not None else None
            q += transfer(local_network['transfer'])+place(local_measurement['id'],loading_offset)+deepcopy(science_commands)
            q += [command('archive_from_loaded')] if spatial_profile else pickup(local_measurement['id'])+transfer(local_network['subsequent_transfers'][0])+place(local_archive['id'])
        return q
    def episode_state():
        return dict(index=0,age=0,initialized=False,done=False,sample_start_z=None,
                    support_revision=0,mass=None,assay=None,loaded_station=initial_station['id'])
    for i in range(n):
        queues.append(episode_queue(i));states.append(episode_state())
    offset = torch.tensor([0.,0.,.1], device=device).expand(n, -1)
    desired_quat = torch.tensor([0.,1.,0.,0.], device=device).expand(n, -1)
    started = time.perf_counter()
    last_heartbeat = started

    def save_progress(boundary=None):
        current_hand=robot.data.body_pose_w.torch[:,hand_id]
        current_tcp=current_hand[:,:3]+quat_apply(current_hand[:,3:],offset)-origins
        def measured_articulation(i):
            root=robot.data.root_pose_w.torch[i].clone();root[:3]-=origins[i]
            bodies=robot.data.body_pose_w.torch[i].clone();bodies[:,:3]-=origins[i]
            specimen=sample.data.root_pose_w.torch[i].clone();specimen[:3]-=origins[i]
            return dict(root_pose_m_xyzw=root.tolist(),body_poses_m_xyzw=bodies.tolist(),sample_pose_m_xyzw=specimen.tolist())
        progress=dict(steps=report['steps'],worlds=[dict(id=i,
            command=queues[i][min(s['index'],len(queues[i])-1)],age=s['age'],
            base_m=(robot.data.root_pose_w.torch[i,:3]-origins[i]).tolist(),
            sample_m=(sample.data.root_pose_w.torch[i,:3]-origins[i]).tolist(),tcp_m=current_tcp[i].tolist(),
            wheel_speeds_rad_s=robot.data.joint_vel.torch[i,wheel_ids].tolist(),
            wheel_targets_rad_s=velocity[i,wheel_ids].tolist(),feet_m=robot.data.joint_pos.torch[i,foot_ids].tolist(),
            articulation=measured_articulation(i),done=s['done'],**(dict(epoch=report['worlds'][i].get('epoch'),
                episode_status=report['worlds'][i].get('status'),
                operations_completed=report['worlds'][i].get('operations_completed',False)) if session_control else {})) for i,s in enumerate(states)])
        if boundary is not None:progress['boundary']=boundary
        temp=args.output/'progress.tmp';temp.write_text(json.dumps(progress,indent=2)+'\n');temp.replace(args.output/'progress.json')
        with (args.output/'trajectory.jsonl').open('a') as stream:stream.write(json.dumps(progress)+'\n')

    def event(i, **data):
        report['worlds'][i]['events'].append(dict(step=report['steps'], **data))
        print('NATIVE', i, data, flush=True)
    range_navigators={}
    if range_sensors:
        from labenv.range_navigation import OnlineTransit
        for i,sensor_value in range_sensors.items():
            range_navigators[i]=OnlineTransit(networks[i]['online_navigation'],sensor_value,lambda i=i,**data:event(i,**data))

    spatial_runtime=None
    if spatial_profile:
        from labenv.room_instrument_runtime import RoomSpatialInstrument
        spatial_runtime=RoomSpatialInstrument(network=network,networks=networks,scene=scene,sim=sim,sample=sample,origins=origins,report=report,output=args.output,event=event)

    def capture_spatial_views():
        if spatial_runtime is None or not spatial_runtime.render_requests:return
        requested=spatial_runtime.render_requests;spatial_runtime.render_requests=[]
        if camera is None:return
        from PIL import Image
        from pxr import UsdGeom
        center=torch.tensor([next(s for s in value['stations'] if s['id']==value['spatial_instrument']['station'])['sample_position_m'] for value in networks],device=device)
        camera.set_world_poses_from_view(origins+center+torch.tensor([-.22,-.24,.18],device=device),origins+center)
        sim.render();camera.update(dt,force_recompute=True);rgb=camera.data.output['rgb']
        if hasattr(rgb,'torch'):rgb=rgb.torch
        for request in requested:
            i=request['world'];folder=args.output/f'world-{i}';folder.mkdir(exist_ok=True)
            stem=request['job_id']+f'-frame-{request["frame"]}'
            file=folder/(stem+'.png');Image.fromarray(rgb[i,:,:,:3].cpu().numpy().astype('uint8')).save(file)
            points=[list(p) for p in UsdGeom.Mesh(spatial_runtime.meshes[i]).GetPointsAttr().Get()]
            actual=dict(**request,step=report['steps'],mesh_points_m=points,
                mesh_visibility=UsdGeom.Imageable(spatial_runtime.meshes[i]).ComputeVisibility(),
                proxy_visibility=UsdGeom.Imageable(sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell/PickSample')).ComputeVisibility(),
                crosshead_pose_m=(spatial_runtime.crosshead.data.root_pose_w.torch[i,:3]-origins[i]).tolist(),image_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
            state_file=folder/(stem+'.json');state_file.write_text(json.dumps(actual)+'\n')
            report['worlds'][i].setdefault('spatial_camera_records',[]).append(dict(**request,step=report['steps'],path=str(file.relative_to(args.output)),
                image_sha256=actual['image_sha256'],state_path=str(state_file.relative_to(args.output)),state_sha256=hashlib.sha256(state_file.read_bytes()).hexdigest()))
        if network.get('instrument_detail'):
            from labenv.native_instrument_detail import read_rendered_readout,DETAIL
            # Same native state, two additional camera poses; no physics step,
            # replay interpolation or substitute scene is introduced here.
            selected=[r for r in requested if r['frame']==27]
            for view in ('instrument_context','instrument_panel') if selected else ():
                if view=='instrument_context':
                    targets=origins+center+torch.tensor([.1,0.,.5],device=device)
                    eyes=origins+center+torch.tensor([-2.4,-1.6,1.4],device=device)
                else:
                    transform_cache=UsdGeom.XformCache()
                    centers=[list(transform_cache.GetLocalToWorldTransform(sim.stage.GetPrimAtPath(f'/World/envs/env_{i}/Cell'+DETAIL.removeprefix('/World')+'/Monitor')).ExtractTranslation()) for i in range(args.num_envs)]
                    targets=torch.tensor(centers,device=device);eyes=targets+torch.tensor([-.62,-.3,.18],device=device)
                camera.set_world_poses_from_view(eyes,targets);sim.render();camera.update(dt,force_recompute=True)
                pixels=camera.data.output['rgb'];pixels=pixels.torch if hasattr(pixels,'torch') else pixels
                for request in selected:
                    i=request['world'];folder=args.output/f'world-{i}';stem=request['job_id']+f'-frame-{request["frame"]}-'+view
                    file=folder/(stem+'.png');Image.fromarray(pixels[i,:,:,:3].cpu().numpy().astype('uint8')).save(file)
                    state=dict(**request,view=view,step=report['steps'],camera_eye_m=eyes[i].tolist(),camera_target_m=targets[i].tolist(),
                        rendered_readout=read_rendered_readout(sim.stage,f'/World/envs/env_{i}/Cell'),
                        process_readout=spatial_runtime.display_states[i]['values'],image_sha256=hashlib.sha256(file.read_bytes()).hexdigest())
                    state_file=folder/(stem+'.json');state_file.write_text(json.dumps(state)+'\n')
                    report['worlds'][i].setdefault('instrument_camera_records',[]).append(dict(**request,view=view,step=report['steps'],path=str(file.relative_to(args.output)),
                        image_sha256=state['image_sha256'],state_path=str(state_file.relative_to(args.output)),state_sha256=hashlib.sha256(state_file.read_bytes()).hexdigest()))
        save_live()

    diagnostic_cache={}
    def diagnostic_views(i):
        if not getattr(args,'diagnostic_views',False):return None
        import io,hashlib
        from PIL import Image
        step=report['steps']
        if diagnostic_cache.get('step')!=step:
            diagnostic_cache.clear();diagnostic_cache.update(step=step,worlds=[{} for _ in range(n)])
            center=origins+torch.tensor([context['measurement']['sample_position_m'] for context in world_contexts],device=device) if world_contexts else origins+torch.tensor(measurement['sample_position_m'],device=device)
            for name,eye in {'oblique':(.18,-.20,.16),'side':(-.16,-.16,.05),'overhead':(.03,-.015,.28)}.items():
                camera.set_world_poses_from_view(center+torch.tensor(eye,device=device),center-torch.tensor([0.,0.,.008],device=device))
                sim.render();camera.update(dt,force_recompute=True)
                rgb=camera.data.output['rgb']
                if hasattr(rgb,'torch'):rgb=rgb.torch
                for world,pixels in enumerate(rgb[:,:,:,:3].cpu().numpy()):
                    buffer=io.BytesIO();Image.fromarray(pixels.astype('uint8')).save(buffer,format='PNG')
                    diagnostic_cache['worlds'][world][name]=dict(png=buffer.getvalue(),step=step)
        views=diagnostic_cache['worlds'][i];revision=bridge.observe(i)['revision']+1
        records=[]
        folder=args.output/f'world-{i}';folder.mkdir(exist_ok=True)
        for name,view in views.items():
            file=folder/f'diagnostic-revision-{revision}-{name}.png';file.write_bytes(view['png'])
            records.append(dict(view=name,path=str(file.relative_to(args.output)),step=step,revision=revision,
                image_sha256=hashlib.sha256(view['png']).hexdigest()))
        report['worlds'][i].setdefault('diagnostic_camera_records',[]).extend(records)
        return views

    reset_snapshots=[];pending_finishes=[]
    def begin_episode(i,epoch):
        report['worlds'][i]['epoch']=epoch
        event(i,outcome='episode_started',epoch=epoch,command_budget=args.command_budget)
        event(i,outcome='support_actuator_calibrated',contract='native-support-absolute-1',episode_initial_pose_m_xyzw=support_episode_initial_pose[i].tolist())
        if variable_specimens is not None:
            verify_dynamics_readback(sample.root_view.get_masses().numpy().reshape(n).tolist(),sample.root_view.get_inertias().numpy().reshape(n,9).tolist(),[row['mass_kg'] for row in variable_specimens['specimens']],inertias)
            event(i,outcome='specimen_dynamics_observation',specimen_id=variable_specimens['specimens'][i]['id'],
                mass_kg=float(sample.root_view.get_masses().numpy().reshape(n)[i]),
                inertia_kg_m2=sample.root_view.get_inertias().numpy().reshape(n,9)[i].tolist())

    def finish_episode(i,*,status=None,reason=None):
        if states[i]['done']:raise RuntimeError('Episode already closing')
        states[i]['done']=True
        pending_finishes.append((i,status,reason))

    def finalize_episode(i,status,reason):
        # Close only after the final integration step and contact check. This
        # also keeps FK/root snapshots on the same updated physics timestamp.
        state=states[i];world=report['worlds'][i]
        completed=status is None
        state['done']=True
        world.update(status='completed' if completed else status,operations_completed=completed,
            final_sample_position_m=(sample.data.root_pose_w.torch[i,:3]-origins[i]).tolist())
        event(i,outcome=(args.stage+'_complete' if completed else 'episode_aborted' if status=='aborted' else 'episode_truncated'),
              **({} if completed else dict(reason=reason)))
        verdict=bridge.finish(i,world['events'],stage=args.stage,operational_success=completed,
            scientifically_valid=world.get('scientific_evaluation',{}).get('scientifically_valid'),
            status=status,reason=reason,monitored_contact_N=float(peak_obstacle[i]))
        world['terminal_evaluation']=verdict
        closed=deepcopy(world)
        closed['requested_commands']=deepcopy(report['requested_scientific_plans'][str(i)])
        report['completed_episodes'].append(closed)
        folder=args.output/'episodes';folder.mkdir(exist_ok=True)
        (folder/f'world-{i}-epoch-{world["epoch"]}.json').write_text(json.dumps(closed,indent=2)+'\n')
        save_progress(dict(kind='episode_end',world=i,epoch=world['epoch']))

    def reset_episode(i,epoch):
        # These writes occur only after a trusted terminal boundary. Other labs
        # keep their controllers and physics clock; there is no global settling
        # loop that could move another robot without updating its controller.
        if not states[i]['done']:raise RuntimeError('Active laboratory reset was rejected too late')
        other=[j for j in range(n) if j!=i]
        before_root=robot.data.root_pose_w.torch[other].clone()
        before_sample=sample.data.root_pose_w.torch[other].clone()
        before_targets=joint_pos[other].clone()
        before_cursors=[(states[j]['index'],states[j]['age'],states[j]['done']) for j in other]
        before_jobs=deepcopy({k:v for k,v in instrument_jobs.pending.items() if v['world']!=i})
        before_results=deepcopy({k:v for k,v in instrument_jobs.results.items() if not k.startswith(f'world-{i}-')})
        instrument_jobs.reset(i)
        if spatial_runtime is not None:spatial_runtime.reset(i)
        pose=initialization_poses['robot'][i:i+1].clone() if world_bundle else robot.data.default_root_state.torch[i:i+1,:7].clone()
        if not world_bundle:pose[:,:3]+=origins[i:i+1]
        robot.write_root_pose_to_sim_index(root_pose=pose,env_ids=[i])
        robot.write_root_velocity_to_sim_index(root_velocity=torch.zeros((1,6),device=device),env_ids=[i])
        joint_pos[i]=robot.data.default_joint_pos.torch[i];velocity[i]=0.
        robot.write_joint_position_to_sim_index(position=joint_pos[i:i+1],env_ids=[i])
        robot.write_joint_velocity_to_sim_index(velocity=torch.zeros_like(joint_pos[i:i+1]),env_ids=[i])
        for asset in (sample,support):
            pose=initialization_poses['sample' if asset is sample else 'support'][i:i+1].clone() if world_bundle else asset.data.default_root_state.torch[i:i+1,:7].clone()
            if not world_bundle:pose[:,:3]+=origins[i:i+1]
            if asset is support:pose=support_episode_initial_pose[i:i+1].clone()
            if asset is sample and placement_cases is not None:pose=sample_episode_initial_pose[i:i+1].clone()
            asset.write_root_pose_to_sim_index(root_pose=pose,env_ids=[i])
            asset.write_root_velocity_to_sim_index(root_velocity=torch.zeros((1,6),device=device),env_ids=[i])
        scene.reset(env_ids=[i])
        intact=(torch.equal(before_root,robot.data.root_pose_w.torch[other])
            and torch.equal(before_sample,sample.data.root_pose_w.torch[other])
            and torch.equal(before_targets,joint_pos[other])
            and before_cursors==[(states[j]['index'],states[j]['age'],states[j]['done']) for j in other]
            and before_jobs=={k:v for k,v in instrument_jobs.pending.items() if v['world']!=i}
            and before_results=={k:v for k,v in instrument_jobs.results.items() if not k.startswith(f'world-{i}-')})
        report['episode_resets'].append(dict(world=i,epoch=epoch,step=report['steps'],
            terminal_boundary=True,other_worlds=other,immediate_other_state_unchanged=bool(intact),
            other_worlds_active=[j for j in other if not states[j]['done']],
            scope='Immediate pose/target/cursor/job preservation; subsequent physical evolution of active worlds is expected.'))
        if not intact:raise RuntimeError('Per-world episode reset changed another laboratory')
        queues[i]=episode_queue(i,settling_ticks=240);states[i]=episode_state()
        report['requested_scientific_plans'][str(i)]=[]
        report['worlds'][i]=dict(id=i,events=[],status='running',
            **({} if args.process_provider in ('recorded_compression','spatial') else dict(assay_force_N=(-400.*(i+1)/n if args.process_provider=='hyperelastic' else -10.*(i+1)))))
        begin_episode(i,epoch)
        reset_snapshots.append(dict(kind='episode_reset',world=i,epoch=epoch))

    if session_control:
        for i in range(n):begin_episode(i,0)
    else:
        for i in range(n):event(i,outcome='support_actuator_calibrated',contract='native-support-absolute-1',episode_initial_pose_m_xyzw=support_episode_initial_pose[i].tolist())
    while report['steps'] < args.max_steps:
        if session_control:
            if args.cancelled.is_set():raise KeyboardInterrupt('Native session interrupted')
            for i in range(n):
                epoch=bridge.take_reset(i)
                if epoch is not None:reset_episode(i,epoch)
            if all(s['done'] for s in states):
                if bridge.all_finished() and bridge.terminals_acknowledged():break
                # Between closed episodes the simulation is explicitly paused.
                # Active worlds are never paused for another world's reset.
                time.sleep(.02)
                continue
        elif all(s['done'] for s in states):break
        hand_pose = robot.data.body_pose_w.torch[:, hand_id]
        hand_pos = hand_pose[:, :3] + quat_apply(hand_pose[:, 3:], offset)
        root_pose = robot.data.root_pose_w.torch
        local_base = root_pose[:, :3] - origins
        sample_pos = sample.data.root_pose_w.torch[:, :3] - origins
        contact = sensor.data.normal_force_matrix_w.torch[:, 0]
        report['peak_workstation_contact_N'] = peak_obstacle.cpu().tolist()
        if bool((peak_obstacle>1.).any()):
            report['collision_evidence']=dict(step=report['steps'],
                local_base_poses=(root_pose[:,:3]-origins).cpu().tolist(),
                active_commands=[queues[i][s['index']] if not s['done'] else None for i,s in enumerate(states)],
                force_by_body={path:torch.linalg.vector_norm(obstacle_sensors[j].data.normal_force_matrix_w.torch,dim=-1).cpu().tolist()
                               for j,path in enumerate(monitored_bodies)},
                column_scope='Sensor filter columns; partner expressions recorded in contact_monitoring')
            raise RuntimeError('Robot-to-workstation contact exceeded 1 N')
        # Only active TCP commands run IK. Inactive worlds retain their joint
        # targets; a station command cannot overwrite another world's command.
        ik_goal = torch.cat((hand_pos.clone(), hand_pose[:, 3:].clone()), dim=-1)
        active_ik = []
        for i, s in enumerate(states):
            context=world_contexts[i] if world_contexts else None
            local_network=context['network'] if context else network
            local_stations=context['stations'] if context else stations
            local_measurement=context['measurement'] if context else measurement
            local_archive=context['archive'] if context else archive
            if s['done']:
                continue
            if session_control:
                abort=bridge.take_abort(i)
                if abort is not None:
                    finish_episode(i,status='aborted',reason=abort)
                    continue
            q = queues[i][s['index']]
            kind = q['kind']
            if not s['initialized']:
                s.update(initialized=True, age=0)
                event(i, action=kind, command=q)
                if kind == 'tcp':
                    s['start_tcp'] = hand_pos[i].clone()
                    s['start_quat'] = hand_pose[i,3:].clone()
                    if q.get('transport'):
                        target = local_base[i].clone(); target[2] = 0.
                        target += torch.tensor(local_network['transport_tcp_offset_m'], device=device)
                    elif 'target_m' in q:
                        target=torch.tensor(q['target_m'],device=device)
                    else:
                        target = torch.tensor(local_stations[q['station']]['sample_position_m'], device=device)
                        target[2] += q['z']
                        target[0] += q.get('placement_offset_x_m',0.)
                    s['target_tcp'] = target + origins[i]
                if kind == 'fingers' and q['value'] == 0.:
                    s['sample_start_z'] = float(sample_pos[i,2])
                if kind == 'feet':
                    s['feet_start'] = joint_pos[i, foot_ids].clone()
                if kind == 'weigh':
                    from labenv.balance_acquisition import BalanceAcquisition
                    s['acquisition'] = BalanceAcquisition()
                    # A new acquisition replaces the current mass. A refused
                    # reading must not silently leave an older value current.
                    s['mass'] = None
                if kind == 'withdraw':
                    from labenv.native_support import plan_withdrawal
                    s['support_plan']=plan_withdrawal(support_episode_initial_pose[i].tolist(),support.data.root_pose_w.torch[i].tolist())
                    if s['support_plan']['invalidates_measurements']:
                        s['mass'] = s['assay'] = None
                        s['support_revision'] += 1
                    event(i,outcome='support_withdrawal_started' if s['support_plan']['invalidates_measurements'] else 'support_withdrawal_no_effect',revision=s['support_revision'],**s['support_plan'])
                if kind == 'assay':
                    # Each requested assay owns a new job, including repeats.
                    s.pop('assay_job_id',None)
                    s['assay']=None
                if kind=='navigate' and q.get('dock'):
                    from labenv.native_navigation import NativeDockController
                    s['dock_controller']=NativeDockController(q['goal'],staging_clearance_m=local_network.get('dock_staging_clearance_m',.15))
                if kind=='navigate':
                    s.pop('online_path',None);s.pop('online_path_index',None)
                    s.pop('online_aligned',None);s.pop('online_mode',None)
                    s.pop('online_alignment',None);s.pop('online_alignment_velocity',None)
                if kind=='await_scientific_action':
                    available=bridge.ready(i,report['worlds'][i]['events'],diagnostic_views(i))
                    if session_control and not available:
                        finish_episode(i,status='budget_exhausted',reason='command_budget')
                        continue
            finished = False
            age = s['age']
            if kind == 'wait':
                finished = age >= q['ticks']
            elif kind in ('move_sample','archive_from_loaded'):
                from labenv.room_scientific import route_for
                destination=q['destination'] if kind=='move_sample' else local_archive['id']
                try:
                    if not spatial_profile:raise ValueError('Specimen transfer profile unavailable')
                    if s.get('loaded_station') is None:raise ValueError('Released source custody required')
                    route=route_for(local_network,s['loaded_station'],destination)
                except ValueError:
                    if kind=='archive_from_loaded':raise RuntimeError('No qualified archive route from current custody')
                    event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='qualified_loaded_route_required')
                    s.update(index=s['index']+1,initialized=False,age=0);continue
                retract=local_stations[destination].get('placement_retract_offset_m',.18)
                approach=local_stations[s['loaded_station']].get('pickup_approach_offset_m',.18)
                operations=[] if route is None else pickup(s['loaded_station'],approach_offset=approach)+transfer(route)+place(destination,retract_offset=retract)+[command('tcp',transport=True)]
                marker=command('move_complete',destination=destination,**(dict(attempt_id=q['attempt_id']) if 'attempt_id' in q else {}))
                queues[i][s['index']:s['index']+1]=operations+[marker]
                s.update(initialized=False,age=0);continue
            elif kind=='move_complete':
                if s.get('loaded_station')!=q['destination']:raise RuntimeError('Specimen move ended without verified destination custody')
                event(i,outcome='specimen_transfer_completed',station=q['destination'],attempt_id=q.get('attempt_id'));finished=True
            elif kind=='await_scientific_action':
                chosen=bridge.take(i)
                if chosen is not None:
                    history=report['requested_scientific_plans'][str(i)]
                    if chosen['kind']=='weigh':chosen['label']='initial' if not any(c['action']=='weigh' for c in history) else 'fresh' if s['support_revision'] else 'repeat'
                    history.append(chosen['requested_action'])
                    queues[i][s['index']]=chosen
                    if chosen['kind']!='accept' or session_control:queues[i].insert(s['index']+1,dict(kind='await_scientific_action'))
                    s.update(initialized=False,age=0)
                continue
            elif kind == 'feet':
                t = min(1., age/240)
                joint_pos[i,foot_ids] = s['feet_start']*(1-t)+q['value']*t
                finished = age >= 480
            elif kind == 'fingers':
                joint_pos[i,finger_ids] = q['value']
                finished = age >= 240
            elif kind == 'navigate':
                x,y,z,w = root_pose[i,3:].tolist()
                yaw = math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
                goal=q['goal'];hold=False
                oriented_range=i in range_collision_models
                if i in range_navigators and (oriented_range or not q.get('dock') and not q.get('reverse')):
                    def own_footprint():
                        pose=root_pose[i].clone();pose[:3]-=origins[i];bodies=robot.data.body_pose_w.torch[i].clone();bodies[:,:3]-=origins[i]
                        carried=None
                        if q.get('carrying'):
                            carried=sample.data.root_pose_w.torch[i].clone();carried[:3]-=origins[i];carried=carried.cpu().tolist()
                        return capture(range_collision_models[i],pose.cpu().tolist(),bodies.cpu().tolist(),carried)
                    try:goal,hold=range_navigators[i].target(s,local_base[i,:2].tolist(),q['goal'],report['steps'],yaw=yaw,footprint=own_footprint,reverse=q.get('reverse',False))
                    except ValueError as exc:
                        velocity[i,wheel_ids]=0.;event(i,outcome='range_navigation_stopped',reason=str(exc))
                        if not session_control:raise
                        finish_episode(i,status='aborted',reason='navigation_path_unavailable');continue
                dx,dy = goal[0]-float(local_base[i,0]), goal[1]-float(local_base[i,1])
                dist = math.hypot(dx,dy)
                angle = math.atan2(dy,dx)-yaw
                error = math.atan2(math.sin(angle),math.cos(angle))
                dock = q.get('dock', False)
                if dist < .005:
                    finished = not dock or abs(yaw) < math.radians(1.)
                    error = math.atan2(math.sin(-yaw),math.cos(-yaw))
                    v = 0.
                else:
                    v = min(.10,max(.025,dist))*max(0., math.cos(error))
                if q.get('reverse') and dist >= .005:
                    error = math.atan2(math.sin(-yaw),math.cos(-yaw)); v = -min(.08,max(.02,dist))
                if abs(error) > .15:
                    v=0.
                angular = max(-.3,min(.3,2*error))
                if abs(error)>math.radians(1.) and abs(angular)<.06:
                    angular=math.copysign(.06,angular)
                mode=s.get('online_mode') if oriented_range else None
                if mode=='align_at_anchor':
                    v,angular=s['online_alignment_velocity'];finished=False
                if mode=='aligned_departure':
                    error=math.atan2(math.sin(-yaw),math.cos(-yaw));angular=max(-.2,min(.2,2*error))
                    v=-min(.06,max(.01,dist)) if abs(yaw)<.02 else 0.;finished=False
                if mode=='aligned':
                    wanted=0. if dist<.005 else max(-.01,min(.01,10*dy))
                    error=math.atan2(math.sin(wanted-yaw),math.cos(wanted-yaw))
                    angular=max(-.2,min(.2,2*error))
                    v=min(.06,max(.01,dx)) if dist>=.005 and dx>.002 and abs(yaw)<.02 else 0.
                    finished=dist<.005 and abs(yaw)<.008
                if dock and not oriented_range:
                    controller=s['dock_controller'];prior_phase=controller.phase
                    v,angular,finished=controller.step(float(local_base[i,0]),float(local_base[i,1]),yaw)
                    if controller.phase!=prior_phase:
                        event(i,outcome='dock_phase',phase=controller.phase,corrections=controller.corrections,
                              base_position_m=local_base[i].tolist(),yaw_rad=yaw)
                if hold:v=angular=0.;finished=False
                velocity[i,wheel_ids] = torch.tensor([(v-angular*.375)/wheel_radius,(v+angular*.375)/wheel_radius],device=device)
                if finished:
                    velocity[i,wheel_ids] = 0.
                    event(i, outcome='docked' if dock else 'waypoint', error_m=dist, yaw_rad=yaw)
                if q.get('carrying'):
                    if bool((torch.linalg.vector_norm(contact[i,:2],dim=-1)<.005).any()) or float(sample_pos[i,2])<.35:
                        raise RuntimeError(f'World {i} lost physical grasp during transit')
                if age > (36000 if i in range_navigators else 24000 if dock else 12000):
                    if session_control:
                        event(i,outcome='navigation_timeout',distance_m=dist,yaw_rad=yaw)
                        velocity[i,wheel_ids]=0.
                        finish_episode(i,status='aborted',reason='navigation_timeout')
                        continue
                    raise RuntimeError(f'World {i} navigation timeout: {dist}, yaw {yaw}')
            elif kind == 'tcp':
                t=min(1.,age/1440); t=t*t*(3-2*t)
                ik_goal[i,:3] = s['start_tcp']+(s['target_tcp']-s['start_tcp'])*t
                # Pinned runtime's SLERP may negate its second argument in place.
                ik_goal[i,3:] = quat_slerp(s['start_quat'], desired_quat[i].clone(), t)
                active_ik.append(i)
                err=float(torch.linalg.vector_norm(hand_pos[i]-s['target_tcp']))
                finished=age>=1680 and err<.004
                if finished:
                    event(i,outcome='tcp_reached',error_m=err)
                if age>3840:
                    event(i,outcome='tcp_failed',error_m=err,tcp_world_m=hand_pos[i].tolist(),target_world_m=s['target_tcp'].tolist())
                    if session_control:
                        finish_episode(i,status='aborted',reason='tcp_tracking_failed')
                        continue
                    raise RuntimeError(f'World {i} TCP tracking failed: {err}')
            elif kind == 'check_grasp':
                forces=torch.linalg.vector_norm(contact[i,:2],dim=-1)
                if bool((forces<.01).any()):
                    raise RuntimeError(f'World {i} lacks bilateral physical finger contact: {forces.tolist()}')
                event(i,outcome='bilateral_grasp',finger_forces_N=forces.tolist())
                if spatial_profile:s['loaded_station']=None
                finished=True
            elif kind == 'check_lift':
                lift=float(sample_pos[i,2])-s['sample_start_z']
                if lift<.07:
                    raise RuntimeError(f'World {i} specimen lift insufficient: {lift}')
                event(i,outcome='lift_verified',measured_lift_m=lift)
                finished=True
            elif kind == 'deposit':
                if age>=240:
                    target=torch.tensor(local_stations[q['station']]['sample_position_m'],device=device)
                    err=float(torch.linalg.vector_norm(sample_pos[i]-target))
                    indices=[2,4] if q['station']==local_measurement['id'] else [5] if spatial_profile and q['station']==local_network['spatial_instrument']['station'] else [3]
                    force=float(torch.linalg.vector_norm(contact[i,indices],dim=-1).sum())
                    if force<loaded_contact_floor:
                        raise RuntimeError(f'World {i} unverified deposit: {err} m, {force} N')
                    if err>.01 and not q.get('perturbed_loading'):
                        raise RuntimeError(f'World {i} unverified deposit: {err} m, {force} N')
                    event(i,outcome='measurement_loading_pose_unverified' if err>.01 else 'verified_deposit',
                        station=q['station'],error_m=err,support_force_N=force,
                        **(dict(sample_position_m=sample_pos[i].tolist()) if placement_cases is not None else {}))
                    s['loaded_station']=q['station'] if err<=.01 else None
                    finished=True
            elif kind == 'weigh':
                if spatial_profile and s.get('loaded_station')!=local_measurement['id']:
                    event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='balance_loading_required')
                    s.update(index=s['index']+1,initialized=False,age=0);continue
                finger_force=float(torch.linalg.vector_norm(contact[i,:2]))
                speed=float(torch.linalg.vector_norm(sample.data.root_vel_w.torch[i,:3]))
                mass,quality=s['acquisition'].observe(sample_pos[i].tolist(),float(contact[i,2,2]),
                                                      finger_force,speed,enabled=age>=240)
                report['worlds'][i]['measurement_quality']=quality
                if mass is not None:
                    s['mass']=dict(kg=mass,revision=s['support_revision'])
                    event(i,outcome='mass',label=q['label'],mass_kg=mass,revision=s['support_revision'],quality=quality)
                    finished=True
                elif age>=2400:
                    event(i,outcome='measurement_quality_failed',quality=quality)
                    if controlled:
                        # Return this measured refusal to this world's agent.
                        # Preserve the acceptance limits; choose no recovery
                        # command here. Other laboratories continue normally.
                        finished=True
                    else:
                        raise RuntimeError(f'World {i} weighing exhausted settling budget without a stable acquisition window')
            elif kind == 'inspect':
                event(i,outcome='support_observation',external_support_force_N=float(torch.linalg.vector_norm(contact[i,4])),
                      external_vertical_force_N=abs(float(contact[i,4,2])),
                      **(dict(revision=s['support_revision']) if session_control else {}))
                finished=True
            elif kind == 'withdraw':
                from labenv.native_support import withdrawal_pose,parked
                if s['support_plan']['status']=='no_effect':
                    s['operation_no_effect']=True;finished=True
                else:
                    pose=torch.tensor(withdrawal_pose(s['support_plan'],age),device=device)
                    support.write_root_pose_to_sim_index(root_pose=pose.unsqueeze(0),env_ids=[i])
                    finished=age>=720
                    if finished:
                        observed=support.data.root_pose_w.torch[i].tolist()
                        if not parked(s['support_plan'],observed):raise RuntimeError('Support actuator did not reach its calibrated park endpoint')
                        event(i,outcome='support_withdrawal_completed',revision=s['support_revision'],observed_pose_m_xyzw=observed,external_support_force_N=float(torch.linalg.vector_norm(contact[i,4])))
            elif kind=='recenter':
                from labenv.native_placement import recenter_steps
                x,y,z,w=root_pose[i,3:].tolist()
                heading=math.atan2(2*(w*z+x*y),1-2*(y*y+z*z))
                if math.dist(local_base[i,:2].tolist(),local_measurement['dock_xy_m'])>.015 or abs(heading)>.03:
                    event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='regrasp_requires_measurement_dock')
                    s.update(index=s['index']+1,initialized=False,age=0)
                    continue
                try:
                    recovery=recenter_steps(sample_pos[i].tolist(),local_measurement['sample_position_m'])
                except ValueError:
                    event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='outside_regrasp_capture_volume')
                    s.update(index=s['index']+1,initialized=False,age=0)
                    continue
                s['mass']=s['assay']=None;s['support_revision']+=1
                event(i,outcome='loading_recovery_started',attempt_id=q['attempt_id'],revision=s['support_revision'],
                    sample_position_m=sample_pos[i].tolist(),control='Privileged pose + IK reference skill; no specimen pose writes')
                recovery.append(command('recenter_complete',parent_attempt_id=q['attempt_id']))
                queues[i][s['index']+1:s['index']+1]=recovery
                s.update(index=s['index']+1,initialized=False,age=0)
                continue
            elif kind=='recenter_complete':
                event(i,outcome='loading_recovery_completed',attempt_id=q['parent_attempt_id'],revision=s['support_revision'],
                    sample_position_m=sample_pos[i].tolist())
                event(i,outcome='operation_finished',attempt_id=q['parent_attempt_id'],status='completed')
                finished=True
            elif kind == 'assay':
                if spatial_runtime is not None:
                    status,reason=spatial_runtime.handle(i,s,q,sample_position=sample_pos[i],hand_position=hand_pos[i]-origins[i],contacts=contact[i],jobs=instrument_jobs,epoch=report['worlds'][i].get('epoch',0))
                    if status=='pending':s['age']+=8;continue
                    if status=='refused':event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason=reason)
                    else:event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='completed')
                    s.update(index=s['index']+1,initialized=False,age=0);continue
                target=torch.tensor(local_measurement['sample_position_m'],device=device)
                if (float(torch.linalg.vector_norm(sample_pos[i]-target))>.01
                        or float(torch.linalg.vector_norm(contact[i,:2]))>.001
                        or float(torch.linalg.vector_norm(contact[i,2]))<.005
                        or float(torch.linalg.vector_norm(contact[i,[2,4]],dim=-1).sum())<loaded_contact_floor):
                    if session_control:
                        event(i,outcome='assay_loading_refused',attempt_id=q['attempt_id'],
                            position_error_m=float(torch.linalg.vector_norm(sample_pos[i]-target)),
                            finger_contact_N=float(torch.linalg.vector_norm(contact[i,:2])),
                            pan_contact_N=float(torch.linalg.vector_norm(contact[i,2])),
                            total_support_contact_N=float(torch.linalg.vector_norm(contact[i,[2,4]],dim=-1).sum()))
                        q['refusal_reason']='loaded_released_specimen_required'
                        finished=True
                    else:raise RuntimeError(f'World {i} assay requires physically loaded, released specimen')
                if finished:
                    event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason=q['refusal_reason'])
                    s.update(index=s['index']+1,initialized=False,age=0)
                    continue
                if 'assay_job_id' not in s:
                    recorded=args.process_provider=='recorded_compression'
                    if session_control and bool(q.get('recorded_compression')) is not recorded:
                        event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='provider_command_not_supported')
                        s.update(index=s['index']+1,initialized=False,age=0)
                        continue
                    force=None if recorded else q.get('force_N',report['worlds'][i]['assay_force_N'])
                    if session_control and not recorded and not request_supported(args.process_provider,force):
                        event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='force_outside_provider_range')
                        s.update(index=s['index']+1,initialized=False,age=0)
                        continue
                    if session_control:
                        event(i,outcome='assay_loading_observation',sample_position_m=sample_pos[i].tolist(),
                            position_error_m=float(torch.linalg.vector_norm(sample_pos[i]-target)),
                            finger_contact_N=float(torch.linalg.vector_norm(contact[i,:2])),
                            pan_contact_N=float(torch.linalg.vector_norm(contact[i,2])),
                            total_support_contact_N=float(torch.linalg.vector_norm(contact[i,[2,4]],dim=-1).sum()))
                    if not recorded:report['worlds'][i]['assay_force_N']=force
                    parameters=dict(specimen_id=variable_specimens['specimens'][i]['id'],compression=variable_specimens['specimens'][i]['compression']) if recorded else process_parameters(args.process_provider,force)
                    s['assay_job_id']=instrument_jobs.submit(i,parameters,report['steps'])
                    report['worlds'][i]['instrument_job_id']=s['assay_job_id']
                    report['worlds'][i].setdefault('instrument_job_ids',[]).append(s['assay_job_id'])
                    event(i,outcome='assay_submitted',job_id=s['assay_job_id'],parameters=parameters)
                result=instrument_jobs.result(i,s['assay_job_id'])
                if result is not None:
                    s['assay']=result
                    event(i,outcome='assay',job_id=s['assay_job_id'],result=result)
                    finished=True
            elif kind == 'accept':
                if s['mass'] is None or s['mass']['revision']!=s['support_revision'] or s['assay'] is None:
                    if session_control:
                        event(i,outcome='operation_finished',attempt_id=q['attempt_id'],status='refused',reason='current_mass_and_assay_required')
                        s.update(index=s['index']+1,initialized=False,age=0)
                        continue
                    raise RuntimeError(f'World {i} invalid measurement lineage')
                recorded=args.process_provider=='recorded_compression'
                error=abs(s['mass']['kg']/true_mass(report,i)-1)
                valid=error<=.05 and (s['assay'].get('source_integrity_verified') is True if recorded else within_domain(s['assay']))
                energy=s['assay']['author_reported_toughness_J'] if recorded else s['assay']['elastic_strain_energy_J']
                report['worlds'][i]['scientific_evaluation']=dict(scientifically_valid=valid,relative_mass_error=error,
                    **({'specific_absorbed_energy_J_per_kg':energy/s['mass']['kg']} if recorded else {'specific_elastic_energy_J_per_kg':energy/s['mass']['kg']}),
                    scope=('Private evaluation: declared physical body mass and pinned published compression replay; not a constitutive simulation.' if recorded else 'Private evaluation: bounded numerical '+args.process_provider+' provider and authored mass; not exposed in public observations'))
                if not valid and not custom_science:
                    raise RuntimeError(f'World {i} scientific validity failed: {error}')
                # An agent may finish operations while accepting an invalid
                # measurement. Keep that scientifically consequential failure;
                # never insert a recovery command into the requested plan.
                event(i,outcome='result_accepted',mass_kg=s['mass']['kg'],revision=s['support_revision'],
                      energy_J=energy)
                if session_control:
                    # Only successful acceptance exits the scientific gate.
                    queues[i].pop(s['index']+1)
                finished=True
            if finished:
                if session_control and 'attempt_id' in q:
                    refused=kind=='weigh' and s['mass'] is None
                    event(i,outcome='operation_finished',attempt_id=q['attempt_id'],
                        status='measurement_refused' if refused else 'no_effect' if s.get('operation_no_effect') else 'completed',
                        **(dict(reason='acquisition_quality') if refused else dict(reason='support_already_parked') if s.get('operation_no_effect') else {}))
                s.pop('operation_no_effect',None)
                s.update(index=s['index']+1, initialized=False, age=0)
                if s['index']==len(queues[i]):
                    if session_control:
                        finish_episode(i)
                        continue
                    s['done']=True
                    report['worlds'][i].update(status='completed' if custom_science else 'passed',
                                             operations_completed=True,final_sample_position_m=sample_pos[i].tolist())
                    event(i,outcome='workflow_complete' if args.stage=='workflow' else args.stage+'_complete')
                    if controlled:bridge.archived(i,report['worlds'][i]['events'],args.stage)
            else:
                s['age']+=8
        if args.process_provider=='recorded_compression':
            from labenv.native_recorded_process import solve_records
            instrument_jobs.dispatch(report['steps'],lambda inputs:solve_records(inputs,args.output))
        elif spatial_runtime is not None:instrument_jobs.dispatch(report['steps'],lambda inputs:spatial_runtime.solve(inputs,len(instrument_jobs.batches)))
        else:instrument_jobs.dispatch(report['steps'],lambda inputs:solve_process(args.process_provider,inputs))
        gravity = robot.data.gravity_compensation_forces.torch
        robot.set_joint_effort_target_index(target=gravity[:,[j+robot.num_base_dofs for j in arm_ids]],joint_ids=arm_ids)
        if active_ik:
            root_quat=root_pose[:,3:]
            goal_pos_b,goal_quat_b=subtract_frame_transforms(root_pose[:,:3],root_quat,ik_goal[:,:3],ik_goal[:,3:])
            ee_pos_b,ee_quat_b=subtract_frame_transforms(root_pose[:,:3],root_quat,hand_pos,hand_pose[:,3:])
            jacobian=robot.data.body_link_jacobian_w.torch[:,jacobian_id].clone()
            jacobian=jacobian[:,:,[j+robot.num_base_dofs for j in arm_ids]]
            rotated_offset=quat_apply(hand_pose[:,3:],offset)
            jacobian[:,:3,:]+=torch.cross(jacobian[:,3:,:].transpose(1,2),rotated_offset[:,None,:].expand(-1,7,-1),dim=-1).transpose(1,2)
            rotation=matrix_from_quat(quat_inv(root_quat))
            jacobian[:,:3,:]=torch.bmm(rotation,jacobian[:,:3,:])
            jacobian[:,3:,:]=torch.bmm(rotation,jacobian[:,3:,:])
            ik.set_command(torch.cat((goal_pos_b,goal_quat_b),dim=-1))
            actual = robot.data.joint_pos.torch[:,arm_ids]
            targets=ik.compute(ee_pos_b,ee_quat_b,jacobian,actual)
            targets=actual+(targets-actual).clamp(-.03,.03)
            limits=robot.data.soft_joint_pos_limits.torch[:,arm_ids]
            targets=torch.minimum(torch.maximum(targets,limits[:,:,0]),limits[:,:,1])
            for i in active_ik:
                joint_pos[i,arm_ids]=targets[i]
        for _ in range(8):
            tick()
        capture_spatial_views()
        if pending_finishes:
            if args.cancelled.is_set():raise KeyboardInterrupt('Native episode closure interrupted')
            report['peak_workstation_contact_N']=peak_obstacle.cpu().tolist()
            if not bool(torch.isfinite(peak_obstacle).all()) or bool((peak_obstacle>1.).any()):
                raise RuntimeError('Final episode integration failed workstation contact monitoring')
            for i,status,reason in pending_finishes:finalize_episode(i,status,reason)
            pending_finishes.clear()
        # FK/contact views must advance after indexed reset writes before a
        # pose snapshot is recorded. Active siblings keep stepping normally.
        for boundary in reset_snapshots:save_progress(boundary)
        reset_snapshots.clear()
        if time.perf_counter()-last_heartbeat>5:
            save_progress()
            save_live()
            last_heartbeat=time.perf_counter()
    if not all(s['done'] for s in states):
        raise RuntimeError('Native laboratory step budget exhausted')
    elapsed=time.perf_counter()-started
    evaluations=[w.get('scientific_evaluation',{}).get('scientifically_valid') for w in report['worlds']]
    episodes=report.get('completed_episodes',[])
    report.update(status='evaluated' if custom_science else 'passed' if args.stage=='workflow' else args.stage+'_passed',
                  operations_completed=all(e.get('operations_completed') is True for e in episodes) if session_control else True,
                  scientific_valid_worlds=sum(v is True for v in evaluations),
                  scientific_invalid_worlds=sum(v is False for v in evaluations),
                  workflow_qualified=args.stage=='workflow' and not custom_science, elapsed_seconds=elapsed,
                  environment_steps_per_second=(report['steps']-240)*n/elapsed,
                  timing_scope='Physical workflow after startup and initial settling')
    if session_control:
        report.update(all_episodes_terminal=bridge.all_finished(),
            scientific_valid_episodes=sum(e['terminal_evaluation']['scientifically_valid'] is True for e in episodes),
            scientific_invalid_episodes=sum(e['terminal_evaluation']['scientifically_valid'] is False for e in episodes),
            scientific_unscored_episodes=sum(e['terminal_evaluation']['scientifically_valid'] is None for e in episodes))
    save_progress()
    save_live()
    if args.stage=='workflow' and n>1 and not session_control:
        # Episode-boundary reset of world 0 only. Other worlds remain archived
        # and physically simulated; measure their drift and command preservation.
        before_sample=sample.data.root_pose_w.torch[1:,:3].clone()
        before_root=robot.data.root_pose_w.torch[1:,:3].clone()
        before_commands=joint_pos[1:].clone()
        before_results=json.loads(json.dumps([w['scientific_evaluation'] for w in report['worlds'][1:]]))
        before_jobs={w['instrument_job_id']:instrument_jobs.result(w['id'],w['instrument_job_id']) for w in report['worlds'][1:]}
        old_job=states[0]['assay_job_id']
        instrument_jobs.reset(0)
        states[0].update(mass=None,assay=None,support_revision=0)
        reset_root=robot.data.default_root_state.torch[0:1,:7].clone()
        reset_root[:,:3]+=origins[0:1]
        robot.write_root_pose_to_sim_index(root_pose=reset_root,env_ids=[0])
        robot.write_root_velocity_to_sim_index(root_velocity=torch.zeros((1,6),device=device),env_ids=[0])
        joint_pos[0]=robot.data.default_joint_pos.torch[0]
        velocity[0]=0.
        robot.write_joint_position_to_sim_index(position=joint_pos[0:1],env_ids=[0])
        robot.write_joint_velocity_to_sim_index(velocity=torch.zeros_like(joint_pos[0:1]),env_ids=[0])
        for asset in (sample,support):
            pose=asset.data.default_root_state.torch[0:1,:7].clone();pose[:,:3]+=origins[0:1]
            if asset is support:pose=support_episode_initial_pose[0:1].clone()
            asset.write_root_pose_to_sim_index(root_pose=pose,env_ids=[0])
            asset.write_root_velocity_to_sim_index(root_velocity=torch.zeros((1,6),device=device),env_ids=[0])
        scene.reset(env_ids=[0])
        for _ in range(240):
            tick()
        sample_drift=torch.linalg.vector_norm(sample.data.root_pose_w.torch[1:,:3]-before_sample,dim=-1)
        base_drift=torch.linalg.vector_norm(robot.data.root_pose_w.torch[1:,:3]-before_root,dim=-1)
        results_unchanged=(before_results==[w['scientific_evaluation'] for w in report['worlds'][1:]]
            and before_jobs=={w['instrument_job_id']:instrument_jobs.result(w['id'],w['instrument_job_id']) for w in report['worlds'][1:]})
        reset_cleared=states[0]['mass'] is None and states[0]['assay'] is None and old_job not in instrument_jobs.results
        passed=bool((sample_drift<.001).all() and (base_drift<.001).all()
                    and torch.equal(joint_pos[1:],before_commands) and results_unchanged and reset_cleared)
        report['reset_isolation']=dict(passed=passed,reset_world=0,untouched_worlds=list(range(1,n)),
            specimen_drift_m=sample_drift.cpu().tolist(),base_drift_m=base_drift.cpu().tolist(),
            commands_unchanged=bool(torch.equal(joint_pos[1:],before_commands)),results_unchanged=results_unchanged,
            reset_world_measurements_and_jobs_cleared=reset_cleared,
            scope='One bounded episode-boundary reset; not arbitrary multi-agent isolation')
        if not passed:
            raise RuntimeError('Independent native environment reset disturbed another laboratory')
