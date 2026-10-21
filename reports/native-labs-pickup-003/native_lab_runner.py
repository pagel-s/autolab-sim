"""Native GPU scene and bounded reference skills for independent mobile labs.

The USD template retains the qualified classic scene topology. This backend
requires its own qualification: export, scene loading and joint tracking alone
do not establish a complete laboratory. Simulator poses use xyzw quaternions.
"""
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
    network = json.loads(args.network.read_text())
    stations = {s['id']: s for s in network['stations']}
    source = stations[network['transfer']['source']]
    measurement = stations[network['transfer']['destination']]
    archive = stations[network['subsequent_transfers'][0]['destination']]
    support_position = [measurement['sample_position_m'][0]+.03,
                        measurement['sample_position_m'][1],
                        measurement['sample_position_m'][2]-.025]
    init_joints = {'leftJoint|rightJoint|stabilizerJoint.*': 0., 'panda_joint1': 0., 'panda_joint2': -.569,
                   'panda_joint3': 0., 'panda_joint4': -2.81, 'panda_joint5': 0.,
                   'panda_joint6': 3.037, 'panda_joint7': .741, 'panda_finger_joint.*': .04}
    @configclass
    class NativeLabScene(InteractiveSceneCfg):
        ground = AssetBaseCfg(prim_path='/World/Ground', spawn=sim_utils.GroundPlaneCfg())
        light = AssetBaseCfg(prim_path='/World/Light', spawn=sim_utils.DomeLightCfg(intensity=900.))
        cell = AssetBaseCfg(prim_path='{ENV_REGEX_NS}/Cell',
                            spawn=sim_utils.UsdFileCfg(usd_path=str(args.template.resolve())))
        robot = ArticulationCfg(
            prim_path='{ENV_REGEX_NS}/Cell/Mobile/chassis', spawn=None,
            init_state=ArticulationCfg.InitialStateCfg(
                pos=(*source['dock_xy_m'], .18) if args.start_docked else (0., 0., .18),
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
                               init_state=RigidObjectCfg.InitialStateCfg(pos=tuple(source['sample_position_m'])))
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

    sim_cfg = sim_utils.SimulationCfg(dt=1/240, device='cuda:0')
    sim = sim_utils.SimulationContext(sim_cfg)
    scene = InteractiveScene(NativeLabScene(num_envs=n, env_spacing=8., replicate_physics=True))
    sim.reset()
    robot, sample, support = scene['robot'], scene['sample'], scene['support']
    sensor = scene['sample_contacts']
    device, dt = sim.device, sim.get_physics_dt()
    origins = scene.env_origins.torch if hasattr(scene.env_origins, 'torch') else scene.env_origins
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
    root[:, :3] += origins
    robot.write_root_pose_to_sim_index(root_pose=root)
    for asset in (sample, support):
        pose = asset.data.default_root_state.torch[:, :7].clone()
        pose[:, :3] += origins
        asset.write_root_pose_to_sim_index(root_pose=pose)
    scene.reset()
    robot.set_joint_position_target_index(target=joint_pos)
    velocity = torch.zeros_like(joint_pos)
    ik = DifferentialIKController(DifferentialIKControllerCfg(
        command_type='pose', use_relative_mode=False, ik_method='dls'), num_envs=n, device=device)
    from pxr import PhysxSchema
    gpu_dynamics = PhysxSchema.PhysxSceneAPI(sim.stage.GetPrimAtPath(sim_cfg.physics_prim_path)).GetEnableGPUDynamicsAttr().Get()
    report.update(status='running', backend='native Isaac Lab GPU PhysX', gpu_dynamics_enabled=gpu_dynamics,
                  physics_dt=dt, robot_joints=robot.joint_names,
                  robot_bodies=robot.body_names, is_fixed_base=robot.is_fixed_base,
                  environment_origins_m=origins.cpu().tolist(),
                  control='Privileged odometry, differential IK with arm-only gravity compensation and reference workflow; no learned policy',
                  steps=0, worlds=[dict(id=i, events=[], status='running') for i in range(n)])
    (args.output/'scene.json').write_text(json.dumps(report, indent=2)+'\n')
    print('NATIVE scene initialized', robot.num_instances, 'articulations', flush=True)

    def tick():
        robot.set_joint_position_target_index(target=joint_pos)
        robot.set_joint_velocity_target_index(target=velocity)
        scene.write_data_to_sim()
        sim.step(render=False)
        scene.update(dt)
        report['steps'] += 1

    for _ in range(240):
        tick()
    report['initial_sample_positions_m'] = (sample.data.root_pose_w.torch[:, :3]-origins).cpu().tolist()
    report['contact_matrix_shape'] = list(sensor.data.normal_force_matrix_w.torch.shape)
    if args.stage == 'scene':
        if robot.num_instances != n or sample.num_instances != n or support.num_instances != n:
            raise RuntimeError('Scene instance count mismatch')
        report.update(status='scene_passed', workflow_qualified=False)
        return

    # A command queue per world permits independent transitions and different
    # diagnostic policies. All queues share one physics step and GPU buffers.
    queues, states = [], []
    def command(kind, **kw):
        return dict(kind=kind, **kw)
    def pickup(station):
        return [command('fingers', value=.04), command('tcp', station=station, z=.18),
                command('tcp', station=station, z=.021), command('fingers', value=0.),
                command('check_grasp'), command('tcp', station=station, z=.121), command('check_lift')]
    def transfer(route):
        return [command('tcp', transport=True), command('feet', value=0.)] + [
            command('navigate', goal=g, reverse=k==0, dock=k==len(route['waypoints_m'])-1,
                    carrying=True) for k, g in enumerate(route['waypoints_m'])] + [command('feet', value=-.03)]
    def place(station):
        return [command('tcp', station=station, z=.14), command('tcp', station=station, z=.021),
                command('fingers', value=.04), command('tcp', station=station, z=.18),
                command('deposit', station=station)]
    for i in range(n):
        q = [command('wait', ticks=i*48)]
        if not args.start_docked:
            q += [command('navigate', goal=g, dock=k==3) for k,g in enumerate(
                ((.8,.2),(1.6,.2),(1.65,1.),tuple(source['dock_xy_m'])))]
        q += [command('feet', value=-.03)] + pickup(source['id'])
        if args.stage != 'pickup':
            q += transfer(network['transfer']) + place(measurement['id'])
            q += [command('weigh', label='initial'), command('inspect'),
                  command('withdraw'), command('weigh', label='fresh'),
                  command('assay'), command('accept')]
            q += pickup(measurement['id']) + transfer(network['subsequent_transfers'][0]) + place(archive['id'])
        queues.append(q)
        states.append(dict(index=0, age=0, initialized=False, done=False,
                           sample_start_z=None, support_revision=0, mass=None, assay=None))
    offset = torch.tensor([0.,0.,.1], device=device).expand(n, -1)
    desired_quat = torch.tensor([0.,1.,0.,0.], device=device).expand(n, -1)
    started = time.perf_counter()
    last_heartbeat = started

    def event(i, **data):
        report['worlds'][i]['events'].append(dict(step=report['steps'], **data))
        print('NATIVE', i, data, flush=True)

    while report['steps'] < args.max_steps and not all(s['done'] for s in states):
        hand_pose = robot.data.body_pose_w.torch[:, hand_id]
        hand_pos = hand_pose[:, :3] + quat_apply(hand_pose[:, 3:], offset)
        root_pose = robot.data.root_pose_w.torch
        local_base = root_pose[:, :3] - origins
        sample_pos = sample.data.root_pose_w.torch[:, :3] - origins
        contact = sensor.data.normal_force_matrix_w.torch[:, 0]
        # Only active TCP commands run IK. Inactive worlds retain their joint
        # targets; a station command cannot overwrite another world's command.
        ik_goal = torch.cat((hand_pos.clone(), hand_pose[:, 3:].clone()), dim=-1)
        active_ik = []
        for i, s in enumerate(states):
            if s['done']:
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
                        target += torch.tensor(network['transport_tcp_offset_m'], device=device)
                    else:
                        target = torch.tensor(stations[q['station']]['sample_position_m'], device=device)
                        target[2] += q['z']
                    s['target_tcp'] = target + origins[i]
                if kind == 'fingers' and q['value'] == 0.:
                    s['sample_start_z'] = float(sample_pos[i,2])
                if kind == 'feet':
                    s['feet_start'] = joint_pos[i, foot_ids].clone()
                if kind == 'weigh':
                    s['force_samples'] = []
                if kind == 'withdraw':
                    s['support_start'] = support.data.root_pose_w.torch[i].clone()
                    s['mass'] = s['assay'] = None
                    s['support_revision'] += 1
            finished = False
            age = s['age']
            if kind == 'wait':
                finished = age >= q['ticks']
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
                dx,dy = q['goal'][0]-float(local_base[i,0]), q['goal'][1]-float(local_base[i,1])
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
                velocity[i,wheel_ids] = torch.tensor([(v-angular*.375)/.1,(v+angular*.375)/.1],device=device)
                if finished:
                    velocity[i,wheel_ids] = 0.
                    event(i, outcome='docked' if dock else 'waypoint', error_m=dist, yaw_rad=yaw)
                if q.get('carrying'):
                    if bool((torch.linalg.vector_norm(contact[i,:2],dim=-1)<.005).any()) or float(sample_pos[i,2])<.35:
                        raise RuntimeError(f'World {i} lost physical grasp during transit')
                if age > 12000:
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
                    raise RuntimeError(f'World {i} TCP tracking failed: {err}')
            elif kind == 'check_grasp':
                forces=torch.linalg.vector_norm(contact[i,:2],dim=-1)
                if bool((forces<.01).any()):
                    raise RuntimeError(f'World {i} lacks bilateral physical finger contact: {forces.tolist()}')
                event(i,outcome='bilateral_grasp',finger_forces_N=forces.tolist())
                finished=True
            elif kind == 'check_lift':
                lift=float(sample_pos[i,2])-s['sample_start_z']
                if lift<.07:
                    raise RuntimeError(f'World {i} specimen lift insufficient: {lift}')
                event(i,outcome='lift_verified',measured_lift_m=lift)
                finished=True
            elif kind == 'deposit':
                if age>=240:
                    target=torch.tensor(stations[q['station']]['sample_position_m'],device=device)
                    err=float(torch.linalg.vector_norm(sample_pos[i]-target))
                    indices=[2,4] if q['station']==measurement['id'] else [3]
                    force=float(torch.linalg.vector_norm(contact[i,indices],dim=-1).sum())
                    if err>.01 or force<.04:
                        raise RuntimeError(f'World {i} unverified deposit: {err} m, {force} N')
                    event(i,outcome='verified_deposit',station=q['station'],error_m=err,support_force_N=force)
                    finished=True
            elif kind == 'weigh':
                if age>=240:
                    s['force_samples'].append(abs(float(contact[i,2,2])))
                if age>=480:
                    clear=float(torch.linalg.vector_norm(contact[i,:2]))<.001
                    speed=float(torch.linalg.vector_norm(sample.data.root_vel_w.torch[i,:3]))
                    if not clear or speed>.001:
                        raise RuntimeError(f'World {i} sample not free and settled for weighing')
                    mass=sum(s['force_samples'])/len(s['force_samples'])/9.81
                    s['mass']=dict(kg=mass,revision=s['support_revision'])
                    event(i,outcome='mass',label=q['label'],mass_kg=mass,revision=s['support_revision'])
                    finished=True
            elif kind == 'inspect':
                event(i,outcome='support_observation',external_support_force_N=float(torch.linalg.vector_norm(contact[i,4])))
                finished=True
            elif kind == 'withdraw':
                pose=s['support_start'].clone()
                pose[2]-=.03*min(1.,age/240)
                support.write_root_pose_to_sim_index(root_pose=pose.unsqueeze(0),env_ids=[i])
                finished=age>=720
            elif kind == 'assay':
                from labenv.elastic_process import solve_specimens
                from labenv.mobile_science import PARAMETERS
                s['assay']=solve_specimens([{**PARAMETERS,'force_N':-10.}])[0]
                event(i,outcome='assay',job_id=f'world-{i}-assay',result=s['assay'])
                finished=True
            elif kind == 'accept':
                if s['mass'] is None or s['mass']['revision']!=s['support_revision'] or s['assay'] is None:
                    raise RuntimeError(f'World {i} invalid measurement lineage')
                error=abs(s['mass']['kg']/.008-1)
                valid=error<=.05 and s['assay']['within_declared_small_strain_domain']
                report['worlds'][i]['scientific_evaluation']=dict(scientifically_valid=valid,relative_mass_error=error,
                    specific_elastic_energy_J_per_kg=s['assay']['elastic_strain_energy_J']/s['mass']['kg'],
                    scope='Bounded linear axial elasticity, authored mass; reference recovery controller')
                if not valid:
                    raise RuntimeError(f'World {i} scientific validity failed: {error}')
                finished=True
            if finished:
                s.update(index=s['index']+1, initialized=False, age=0)
                if s['index']==len(queues[i]):
                    s['done']=True
                    report['worlds'][i].update(status='passed',final_sample_position_m=sample_pos[i].tolist())
                    event(i,outcome='workflow_complete' if args.stage=='workflow' else 'pickup_complete')
            else:
                s['age']+=8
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
        if time.perf_counter()-last_heartbeat>5:
            progress=dict(steps=report['steps'],worlds=[dict(id=i,command=queues[i][min(s['index'],len(queues[i])-1)],
                age=s['age'],base_m=local_base[i].tolist(),sample_m=sample_pos[i].tolist(),
                tcp_m=(hand_pos[i]-origins[i]).tolist(),done=s['done']) for i,s in enumerate(states)])
            (args.output/'progress.json').write_text(json.dumps(progress,indent=2)+'\n')
            last_heartbeat=time.perf_counter()
    if not all(s['done'] for s in states):
        raise RuntimeError('Native laboratory step budget exhausted')
    elapsed=time.perf_counter()-started
    report.update(status='passed' if args.stage=='workflow' else 'pickup_passed',
                  workflow_qualified=args.stage=='workflow', elapsed_seconds=elapsed,
                  environment_steps_per_second=(report['steps']-240)*n/elapsed,
                  timing_scope='Physical workflow after startup and initial settling')
