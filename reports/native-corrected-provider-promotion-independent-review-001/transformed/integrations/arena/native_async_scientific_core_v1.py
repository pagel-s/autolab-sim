"""REPORTS-ONLY native core candidate with explicit asynchronous instrument jobs.

Literal new clone of frozen scientific_core_v1 motor/custody logic. No existing
source is edited. SDK imports occur only when make_native_workflow_type() is
called inside an actual qualified Arena runtime. This code has not run physics.
"""


def make_native_workflow_type():
    from copy import deepcopy
    import hashlib
    import json
    import math
    from pathlib import Path

    import torch
    from isaaclab.controllers import DifferentialIKController, DifferentialIKControllerCfg
    from isaaclab.managers import ActionTerm, ActionTermCfg
    from isaaclab.utils import configclass
    from isaaclab.utils.math import matrix_from_quat, quat_apply, quat_inv, quat_slerp, subtract_frame_transforms

    from labenv.balance_evidence_v1 import TracedBalanceAcquisition
    from labenv.native_navigation import NativeDockController
    from labenv.native_support import parked, plan_withdrawal, withdrawal_pose
    from labenv.room_scientific import route_for
    from labenv.native_array_readback_v1 import tensor



    class NativeAsyncScientificWorkflow:
        def __init__(self, env, network, output, plan, *, instrument_factory, measurement_domain, jobs_factory, native_session_id):
            self.env = env
            self.network = deepcopy(network)
            self.output = Path(output)
            self.device = env.device
            self.n = env.num_envs
            self.scene, self.sim = env.scene, env.sim
            self.origins = tensor(self.scene.env_origins)
            self.robot, self.sample, self.support = (self.scene[name] for name in ('robot', 'sample', 'support'))
            self.stations = {station['id']: station for station in network['stations']}
            self.source = network['transfer']['source']
            self.balance = network['transfer']['destination']
            self.archive = network['spatial_instrument']['archive_station']
            self.measurement_domain = measurement_domain
            self.compiled = measurement_domain.compile_plan(plan)
            if any(row['kind'] not in ('weigh', 'inspect', 'withdraw', 'move_sample', 'assay', 'accept') for row in self.compiled):
                raise ValueError('Native scientific workflow supports balance/support/transfer/domain assay/accept commands')
            self.arm_ids = self.robot.find_joints('panda_joint[1-7]')[0]
            self.finger_ids = self.robot.find_joints('panda_finger_joint.*')[0]
            self.wheel_ids = self.robot.find_joints(['leftJoint', 'rightJoint'], preserve_order=True)[0]
            self.foot_ids = self.robot.find_joints('stabilizerJoint.*')[0]
            self.hand_id = self.robot.find_bodies('panda_hand')[0][0]
            self.jacobian_id = self.hand_id - int(self.robot.is_fixed_base)
            self.joint_pos = tensor(self.robot.data.default_joint_pos).clone()
            self.velocity = torch.zeros_like(self.joint_pos)
            self.offset = torch.tensor([0., 0., .1], device=self.device).expand(self.n, -1)
            self.desired_quat = torch.tensor([0., 1., 0., 0.], device=self.device).expand(self.n, -1)
            self.ik = DifferentialIKController(DifferentialIKControllerCfg(command_type='pose', use_relative_mode=False, ik_method='dls'), num_envs=self.n, device=self.device)
            self.jobs = jobs_factory(self.n, native_session_id)
            if self.jobs.native_session_id != native_session_id:
                raise ValueError('Native admission and async jobs session mismatch')
            self.native_session_id = native_session_id
            self.states = [dict(epoch=0, ready=True, done=False, failed=False, running=False) for _ in range(self.n)]
            self.peak_contact = torch.zeros(self.n, device=self.device)
            self.report = dict(schema_version='native-async-stored-elastic-workflow-candidate-1', status='initialized', steps=0,
                               scope=__doc__, worlds=[dict(id=i, events=[]) for i in range(self.n)],
                               completed_episodes=[], resets=[], instrument_batches=self.jobs.batches,
                               controller='Privileged odometry/IK reference skills in native Arena ActionManager; no learned policy',
                               measurement_domain=deepcopy(measurement_domain.descriptor),
                               process_scope='Explicit measurement-domain instrument after actual rigid PhysX handling/loading; no generic empirical fidelity claim')
            self.report['robot_body_names'] = list(self.robot.body_names)
            self.report['robot_joint_names'] = list(self.robot.joint_names)
            self.report['material_readbacks'] = []
            if not callable(instrument_factory):
                raise ValueError('An explicit native instrument factory is required')
            self.spatial = instrument_factory(network=self.network, scene=self.scene, sim=self.sim, sample=self.sample,
                                                origins=self.origins, report=self.report, output=self.output, event=self.event,
                                                workflow=self, jobs=self.jobs, native_session_id=self.native_session_id)
            self.support_initial = tensor(self.support.data.default_root_state)[:, :7].clone()
            self.support_initial[:, :3] += self.origins
            self.frames = []

        def job_metadata(self, worlds):
            # Futures/locks are deliberately excluded from neighbor equality. Only
            # the native main thread changes these logical job fields.
            return {key:{name:value.get(name) for name in ('world','epoch','status','invalidated','launches','error')}
                    for key,value in self.jobs.jobs.items() if value['world'] in worlds}

        def event(self, world, **values):
            self.report['worlds'][world]['events'].append(dict(step=self.report['steps'], world=world, epoch=self.states[world]['epoch'], **values))

        @staticmethod
        def cmd(kind, **values):
            return dict(kind=kind, **values)

        def pickup(self, station):
            c = self.cmd
            return [c('fingers', value=.04), c('tcp', station=station, z=.18), c('tcp', station=station, z=.021),
                    c('fingers', value=0.), c('check_grasp'), c('tcp', station=station, z=.121), c('check_lift')]

        def transfer(self, route):
            c = self.cmd
            return [c('tcp', transport=True), c('feet', value=0.)] + [
                c('navigate', goal=point, reverse=k == 0, dock=k == len(route['waypoints_m']) - 1, carrying=True)
                for k, point in enumerate(route['waypoints_m'])] + [c('feet', value=-.03)]

        def place(self, station):
            c = self.cmd
            return [c('tcp', station=station, z=.14), c('tcp', station=station, z=.021), c('fingers', value=.04),
                    c('tcp', station=station, z=.18), c('deposit', station=station)]

        def queue(self, world):
            c = self.cmd
            return ([c('wait', ticks=240 + world * 48), c('feet', value=-.03)] + self.pickup(self.source)
                    + self.transfer(self.network['transfer']) + self.place(self.balance)
                    + deepcopy(self.compiled) + [c('archive_from_loaded'), c('complete')])

        def physical_snapshot(self):
            return {name: tensor(self.scene[name].data.root_pose_w).clone().cpu().tolist()
                    for name in ('robot', 'sample', 'support', 'compression_crosshead', 'compression_guard')}

        def reset(self, env_ids):
            ids = list(range(self.n)) if env_ids is None else tensor(env_ids).cpu().tolist()
            others = [world for world in range(self.n) if world not in ids]
            before = self.physical_snapshot()
            cursors = [(self.states[i].get('index'), self.states[i].get('age'), self.states[i]['epoch']) for i in others]
            other_jobs = self.job_metadata(others)
            other_results = {key: deepcopy(value) for key, value in self.jobs.results.items() if any(key.startswith(f'world-{i}-') for i in others)}
            targets = self.joint_pos[others].clone()
            for world in ids:
                index = torch.tensor([world], device=self.device, dtype=torch.long)
                for name in ('robot', 'sample', 'support'):
                    asset = self.scene[name]
                    state = tensor(asset.data.default_root_state)[index].clone()
                    state[:, :3] += self.origins[index]
                    if name == 'support' and world % 2 == 1:
                        state[:, 2] -= .03
                    asset.write_root_pose_to_sim(state[:, :7], env_ids=index)
                    asset.write_root_velocity_to_sim(state[:, 7:], env_ids=index)
                self.joint_pos[world] = tensor(self.robot.data.default_joint_pos)[world]
                self.velocity[world] = 0.
                self.robot.write_joint_state_to_sim(self.joint_pos[index], torch.zeros_like(self.joint_pos[index]), env_ids=index)
                self.jobs.reset(world)
                self.states[world] = dict(epoch=self.jobs.epochs[world], ready=True, done=False, failed=False, running=False,
                                          index=0, age=0, initialized=False, mass=None, assay=None, support_revision=0,
                                          loaded_station=self.source, accepted=False, scientific_valid=False, weighs=0)
                self.report['worlds'][world] = dict(id=world, epoch=self.jobs.epochs[world], events=[])
                self.spatial.reset(world)
                self.spatial.port.restore_actuators_on_world_reset(world)
                self.event(world, outcome='episode_started', initial_support='shared' if world % 2 == 0 else 'parked')
            after = self.physical_snapshot()
            intact = (all(before[name][i] == after[name][i] for name in before for i in others)
                      and cursors == [(self.states[i].get('index'), self.states[i].get('age'), self.states[i]['epoch']) for i in others]
                      and torch.equal(targets, self.joint_pos[others])
                      and other_jobs == self.job_metadata(others)
                      and other_results == {key: value for key, value in self.jobs.results.items() if any(key.startswith(f'world-{i}-') for i in others)})
            self.report['resets'].append(dict(step=self.report['steps'], worlds=ids, other_worlds=others,
                                              neighbor_state_and_jobs_unchanged=bool(intact), before=before, after=after,
                                              epochs=list(self.jobs.epochs)))
            if not intact:
                raise RuntimeError('Native workflow reset changed an unrelated laboratory')

        def start(self, world):
            state = self.states[world]
            if not state['ready'] or state['running'] or state['done']:
                raise ValueError('Only a ready native laboratory can start its reference workflow')
            state.update(ready=False, running=True, queue=self.queue(world))
            self.event(world, outcome='workflow_requested', provider='native_arena_action_term')

        def monitor(self):
            for name in self.scene.sensors:
                if not name.startswith('obstacle_contact_'):
                    continue
                raw = self.scene[name].data.normal_force_matrix_w
                if raw is not None:
                    force = torch.linalg.vector_norm(tensor(raw), dim=-1).amax(dim=(1, 2))
                    self.peak_contact.copy_(torch.maximum(self.peak_contact, force))
            if not bool(torch.isfinite(self.peak_contact).all()) or bool((self.peak_contact > 1.).any()):
                raise RuntimeError('Native robot/workstation monitored contact exceeded1N')
            self.report['peak_workstation_contact_N'] = self.peak_contact.cpu().tolist()

        def advance(self):
            self.report['steps'] = int(self.env._sim_step_counter) - 1
            self.monitor()
            raw = self.scene['sample_contacts'].data.normal_force_matrix_w
            if raw is None:
                return
            contact = tensor(raw)[:, 0]
            hand_pose = tensor(self.robot.data.body_pose_w)[:, self.hand_id]
            hand_pos = hand_pose[:, :3] + quat_apply(hand_pose[:, 3:], self.offset)
            root_pose = tensor(self.robot.data.root_pose_w)
            local_base = root_pose[:, :3] - self.origins
            sample_pos = tensor(self.sample.data.root_pose_w)[:, :3] - self.origins
            goal = torch.cat((hand_pos.clone(), hand_pose[:, 3:].clone()), dim=-1)
            active_ik = []
            for world, state in enumerate(self.states):
                if not state['running']:
                    continue
                command = state['queue'][state['index']]
                kind = command['kind']
                if not state['initialized']:
                    state.update(initialized=True, age=0)
                    self.event(world, action=kind, command=deepcopy(command))
                    if kind == 'tcp':
                        state['start_tcp'] = hand_pos[world].clone()
                        state['start_quat'] = hand_pose[world, 3:].clone()
                        if command.get('transport'):
                            target = local_base[world].clone()
                            target[2] = 0.
                            target += torch.tensor(self.network['transport_tcp_offset_m'], device=self.device)
                        else:
                            target = torch.tensor(self.stations[command['station']]['sample_position_m'], device=self.device)
                            target[2] += command['z']
                        state['target_tcp'] = target + self.origins[world]
                    elif kind == 'fingers' and command['value'] == 0.:
                        state['sample_start_z'] = float(sample_pos[world, 2])
                    elif kind == 'feet':
                        state['feet_start'] = self.joint_pos[world, self.foot_ids].clone()
                    elif kind == 'weigh':
                        state['acquisition'] = TracedBalanceAcquisition()
                        state['mass'] = None
                        state['weighs'] += 1
                    elif kind == 'withdraw':
                        state['support_plan'] = plan_withdrawal(self.support_initial[world].tolist(), tensor(self.support.data.root_pose_w)[world].tolist())
                        if state['support_plan']['invalidates_measurements']:
                            state['mass'] = state['assay'] = None
                            state['support_revision'] += 1
                        self.event(world, outcome='support_withdrawal_started' if state['support_plan']['invalidates_measurements'] else 'support_withdrawal_no_effect', revision=state['support_revision'], **state['support_plan'])
                    elif kind == 'navigate' and command.get('dock'):
                        state['dock_controller'] = NativeDockController(command['goal'], staging_clearance_m=self.network.get('dock_staging_clearance_m', .15))
                age = state['age']
                finished = False
                if kind == 'wait':
                    finished = age >= command['ticks']
                elif kind in ('move_sample', 'archive_from_loaded'):
                    destination = command.get('destination', self.archive)
                    if state['loaded_station'] is None:
                        raise RuntimeError('Native transfer requires physically released station custody')
                    route = route_for(self.network, state['loaded_station'], destination)
                    operations = [] if route is None else self.pickup(state['loaded_station']) + self.transfer(route) + self.place(destination) + [self.cmd('tcp', transport=True)]
                    state['queue'][state['index']:state['index'] + 1] = operations + [self.cmd('move_complete', destination=destination)]
                    state.update(initialized=False, age=0)
                    continue
                elif kind == 'move_complete':
                    if state['loaded_station'] != command['destination']:
                        raise RuntimeError('Native transfer ended without verified destination custody')
                    self.event(world, outcome='specimen_transfer_completed', station=command['destination'])
                    finished = True
                elif kind == 'feet':
                    fraction = min(1., age / 240)
                    self.joint_pos[world, self.foot_ids] = state['feet_start'] * (1 - fraction) + command['value'] * fraction
                    finished = age >= 480
                elif kind == 'fingers':
                    self.joint_pos[world, self.finger_ids] = command['value']
                    finished = age >= 240
                elif kind == 'navigate':
                    x, y, z, w = root_pose[world, 3:].tolist()
                    yaw = math.atan2(2 * (w * z + x * y), 1 - 2 * (y * y + z * z))
                    dx = command['goal'][0] - float(local_base[world, 0])
                    dy = command['goal'][1] - float(local_base[world, 1])
                    distance = math.hypot(dx, dy)
                    error = math.atan2(math.sin(math.atan2(dy, dx) - yaw), math.cos(math.atan2(dy, dx) - yaw))
                    if distance < .005:
                        finished = not command.get('dock') or abs(yaw) < math.radians(1.)
                        error = math.atan2(math.sin(-yaw), math.cos(-yaw))
                        velocity = 0.
                    else:
                        velocity = min(.10, max(.025, distance)) * max(0., math.cos(error))
                    if command.get('reverse') and distance >= .005:
                        error = math.atan2(math.sin(-yaw), math.cos(-yaw))
                        velocity = -min(.08, max(.02, distance))
                    if abs(error) > .15:
                        velocity = 0.
                    angular = max(-.3, min(.3, 2 * error))
                    if abs(error) > math.radians(1.) and abs(angular) < .06:
                        angular = math.copysign(.06, angular)
                    if command.get('dock'):
                        velocity, angular, finished = state['dock_controller'].step(float(local_base[world, 0]), float(local_base[world, 1]), yaw)
                    self.velocity[world, self.wheel_ids] = torch.tensor([(velocity - angular * .375) / .102, (velocity + angular * .375) / .102], device=self.device)
                    if finished:
                        self.velocity[world, self.wheel_ids] = 0.
                        self.event(world, outcome='docked' if command.get('dock') else 'waypoint', error_m=distance, yaw_rad=yaw)
                    if command.get('carrying') and (bool((torch.linalg.vector_norm(contact[world, :2], dim=-1) < .005).any()) or float(sample_pos[world, 2]) < .35):
                        raise RuntimeError(f'World{world} lost bilateral physical grasp during native transit')
                    if age > (24000 if command.get('dock') else 12000):
                        raise RuntimeError(f'Native navigation timeout world{world}:distance{distance},yaw{yaw}')
                elif kind == 'tcp':
                    fraction = min(1., age / 1440)
                    fraction = fraction * fraction * (3 - 2 * fraction)
                    goal[world, :3] = state['start_tcp'] + (state['target_tcp'] - state['start_tcp']) * fraction
                    goal[world, 3:] = quat_slerp(state['start_quat'], self.desired_quat[world].clone(), fraction)
                    active_ik.append(world)
                    error = float(torch.linalg.vector_norm(hand_pos[world] - state['target_tcp']))
                    finished = age >= 1680 and error < .004
                    if finished:
                        self.event(world, outcome='tcp_reached', error_m=error)
                    if age > 3840:
                        raise RuntimeError(f'Native TCP tracking failed world{world}:error{error}')
                elif kind == 'check_grasp':
                    forces = torch.linalg.vector_norm(contact[world, :2], dim=-1)
                    if bool((forces < .01).any()):
                        raise RuntimeError(f'World{world} lacks bilateral physical contact:{forces.tolist()}')
                    state['loaded_station'] = None
                    self.event(world, outcome='bilateral_grasp', finger_forces_N=forces.tolist())
                    finished = True
                elif kind == 'check_lift':
                    lift = float(sample_pos[world, 2]) - state['sample_start_z']
                    if lift < .07:
                        raise RuntimeError(f'Native lift insufficient world{world}:{lift}')
                    self.event(world, outcome='lift_verified', measured_lift_m=lift)
                    finished = True
                elif kind == 'deposit' and age >= 240:
                    target = self.stations[command['station']]['sample_position_m']
                    error = math.dist(sample_pos[world].tolist(), target)
                    indices = [2, 4] if command['station'] == self.balance else [5] if command['station'] == self.network['spatial_instrument']['station'] else [3]
                    force = float(torch.linalg.vector_norm(contact[world, indices], dim=-1).sum())
                    if error > .01 or force < .005:
                        raise RuntimeError(f'Native deposit unverified world{world}:{error}m,{force}N')
                    state['loaded_station'] = command['station']
                    self.event(world, outcome='verified_deposit', station=command['station'], error_m=error,
                               support_force_N=force, finger_contact_N=float(torch.linalg.vector_norm(contact[world, :2])),
                               sample_position_m=sample_pos[world].tolist())
                    finished = True
                elif kind == 'weigh':
                    if state['loaded_station'] != self.balance:
                        raise RuntimeError('Native balance command lacks verified balance custody')
                    mass, quality = state['acquisition'].observe(sample_pos[world].tolist(), float(contact[world, 2, 2]),
                        float(torch.linalg.vector_norm(contact[world, :2])), float(torch.linalg.vector_norm(tensor(self.sample.data.root_vel_w)[world, :3])), enabled=age >= 240, step=self.report['steps'])
                    if mass is not None:
                        state['mass'] = dict(kg=mass, revision=state['support_revision'])
                        self.event(world, outcome='mass', label='initial' if state['weighs'] == 1 else 'fresh' if state['support_revision'] else 'repeat',
                                   mass_kg=mass, revision=state['support_revision'], quality=quality,
                                   acquisition_inputs=deepcopy(state['acquisition'].inputs),
                                   accepted_force_window_N=list(state['acquisition'].forces))
                        finished = True
                    elif age >= 2400:
                        raise RuntimeError(f'Native stable balance acquisition exhausted world{world}:{quality}')
                elif kind == 'inspect':
                    self.event(world, outcome='support_observation', external_support_force_N=float(torch.linalg.vector_norm(contact[world, 4])), revision=state['support_revision'])
                    finished = True
                elif kind == 'withdraw':
                    if state['support_plan']['status'] == 'no_effect':
                        finished = True
                    else:
                        pose = torch.tensor(withdrawal_pose(state['support_plan'], age), device=self.device)
                        self.support.write_root_pose_to_sim(pose.unsqueeze(0), env_ids=torch.tensor([world], device=self.device))
                        finished = age >= 720
                        if finished:
                            observed = tensor(self.support.data.root_pose_w)[world].tolist()
                            if not parked(state['support_plan'], observed):
                                raise RuntimeError('Native calibrated support endpoint not physically reached')
                            self.event(world, outcome='support_withdrawal_completed', revision=state['support_revision'], observed_pose_m_xyzw=observed,
                                       external_support_force_N=float(torch.linalg.vector_norm(contact[world, 4])))
                elif kind == 'assay':
                    typed = self.measurement_domain.assay_command(world, command, epoch=state['epoch'], operation_index=state['index'])
                    status, reason = self.spatial.handle(world, state, typed, sample_position=sample_pos[world],
                        hand_position=hand_pos[world] - self.origins[world], contacts=contact[world], jobs=self.jobs, epoch=state['epoch'], step=self.report['steps'])
                    if status == 'refused':
                        raise RuntimeError('Native physically loaded scientific instrument refused:' + str(reason))
                    finished = status == 'completed'
                elif kind == 'accept':
                    if state['mass'] is None or state['mass']['revision'] != state['support_revision'] or state['assay'] is None:
                        raise RuntimeError('Native acceptance requires current mass and fresh assay')
                    actual_mass = float(tensor(self.sample.root_view.get_masses()).reshape(self.n)[world])
                    evaluation = self.measurement_domain.evaluate(assay=state['assay'], mass_measurement=state['mass'],
                        support_revision=state['support_revision'], body_mass_kg=actual_mass,
                        world=world, epoch=state['epoch'], job_id=state['assay_job_id'])
                    state['scientific_valid'] = evaluation['scientifically_valid']
                    state['accepted'] = True
                    state['evaluation'] = evaluation
                    observed = self.measurement_domain.public_projection(state['assay'])
                    self.event(world, outcome='result_accepted', mass_kg=state['mass']['kg'], revision=state['support_revision'],
                        energy_J=observed['energy_J'], measurement_domain=self.measurement_domain.domain_id,
                        source_kind=observed['source_kind'])
                    finished = True
                elif kind == 'complete':
                    if state['loaded_station'] != self.archive or not state['accepted']:
                        raise RuntimeError('Native workflow ended without accepted science and archived physical custody')
                    state.update(done=True, running=False)
                    self.event(world, outcome='workflow_complete', archive_station=self.archive)
                    episode = deepcopy(self.report['worlds'][world])
                    episode.update(operational_success=True, terminal_evaluation=deepcopy(state['evaluation']),
                                   final_sample_position_m=sample_pos[world].tolist(), completed_step=self.report['steps'])
                    self.report['completed_episodes'].append(episode)
                    finished = True
                if finished:
                    state.update(index=state['index'] + 1, initialized=False, age=0)
                else:
                    state['age'] += 8
            self.jobs.dispatch(self.report['steps'])
            if active_ik:
                root_quat = root_pose[:, 3:]
                goal_pos, goal_quat = subtract_frame_transforms(root_pose[:, :3], root_quat, goal[:, :3], goal[:, 3:])
                ee_pos, ee_quat = subtract_frame_transforms(root_pose[:, :3], root_quat, hand_pos, hand_pose[:, 3:])
                jacobian = tensor(self.robot.data.body_link_jacobian_w)[:, self.jacobian_id].clone()
                jacobian = jacobian[:, :, [joint + self.robot.num_base_dofs for joint in self.arm_ids]]
                offset = quat_apply(hand_pose[:, 3:], self.offset)
                jacobian[:, :3, :] += torch.cross(jacobian[:, 3:, :].transpose(1, 2), offset[:, None, :].expand(-1, 7, -1), dim=-1).transpose(1, 2)
                rotation = matrix_from_quat(quat_inv(root_quat))
                jacobian[:, :3, :] = torch.bmm(rotation, jacobian[:, :3, :])
                jacobian[:, 3:, :] = torch.bmm(rotation, jacobian[:, 3:, :])
                self.ik.set_command(torch.cat((goal_pos, goal_quat), dim=-1))
                actual = tensor(self.robot.data.joint_pos)[:, self.arm_ids]
                target = self.ik.compute(ee_pos, ee_quat, jacobian, actual)
                target = actual + (target - actual).clamp(-.03, .03)
                limits = tensor(self.robot.data.soft_joint_pos_limits)[:, self.arm_ids]
                target = torch.minimum(torch.maximum(target, limits[:, :, 0]), limits[:, :, 1])
                for world in active_ik:
                    self.joint_pos[world, self.arm_ids] = target[world]
            if self.report['steps'] % 240 == 0:
                roots = root_pose.clone(); roots[:, :3] -= self.origins
                links = tensor(self.robot.data.body_pose_w).clone(); links[:, :, :3] -= self.origins[:, None, :]
                sample_poses = tensor(self.sample.data.root_pose_w).clone(); sample_poses[:, :3] -= self.origins
                self.frames.append(dict(step=self.report['steps'], robot_root_pose_m_xyzw=roots.cpu().tolist(),
                                        robot_link_poses_m_xyzw=links.cpu().tolist(), sample_pose_m_xyzw=sample_poses.cpu().tolist(),
                                        sample_position_m=sample_pos.cpu().tolist(), joints=tensor(self.robot.data.joint_pos).cpu().tolist(),
                                        states=[dict(world=i, epoch=s['epoch'], running=s['running'], done=s['done'], index=s.get('index'), age=s.get('age'), loaded_station=s.get('loaded_station')) for i, s in enumerate(self.states)]))
                temporary = self.output / 'live.tmp'
                temporary.write_text(json.dumps(self.report, separators=(',', ':')) + '\n')
                temporary.replace(self.output / 'live.json')

        def capture_material_readbacks(self):
            from pxr import UsdGeom
            requests = list(self.spatial.render_requests)
            self.spatial.render_requests.clear()
            for request in requests:
                world = request['world']
                points = [list(point) for point in UsdGeom.Mesh(self.spatial.meshes[world]).GetPointsAttr().Get()]
                crosshead = tensor(self.scene['compression_crosshead'].data.root_pose_w)[world].clone()
                crosshead[:3] -= self.origins[world]
                guard = tensor(self.scene['compression_guard'].data.root_pose_w)[world].clone()
                guard[:3] -= self.origins[world]
                state = dict(**request, observed_step=int(self.env._sim_step_counter) - 1,
                             points_m=points, crosshead_pose_m_xyzw=crosshead.cpu().tolist(), guard_pose_m_xyzw=guard.cpu().tolist(),
                             scope='Actual local CPU-preview USD nodes and separate PhysX kinematic actuator after integration; no coupled deformation or camera.')
                raw = (json.dumps(state, separators=(',', ':')) + '\n').encode()
                name = 'material-readbacks/' + request['job_id'] + '-frame-' + str(request['frame']) + '.json'
                path = self.output / name
                path.parent.mkdir(exist_ok=True)
                path.write_bytes(raw)
                self.report['material_readbacks'].append(dict(world=world, job_id=request['job_id'], frame=request['frame'],
                    observed_step=state['observed_step'], path=name, sha256=hashlib.sha256(raw).hexdigest()))

        def apply(self):
            if (int(self.env._sim_step_counter) - 1) % 8 == 0:
                self.capture_material_readbacks()
                self.advance()
            gravity = tensor(self.robot.data.gravity_compensation_forces)
            self.robot.set_joint_effort_target_index(target=gravity[:, [joint + self.robot.num_base_dofs for joint in self.arm_ids]], joint_ids=self.arm_ids)
            self.robot.set_joint_position_target_index(target=self.joint_pos)
            self.robot.set_joint_velocity_target_index(target=self.velocity)

    return NativeAsyncScientificWorkflow
