"""Own a differential native furnished-room action and partial-reset experiment.

Every world contains the room and a real mobile articulation. A finite motor
probe exercises wheel, arm and gripper drives. A selected instrument intervention
and explicit partial reset test whether other worlds and reading lineage change.
This is bounded manager/control validation, not full-workflow qualification.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from labenv.owned_command import run_owned, watch_parent
from labenv.owned_job_dependency import wait_for_owner
from labenv.gpu_lease import GpuLease


def main():
    watch_parent()
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--num-envs', type=int, default=4)
    parser.add_argument('--after-owner-record', type=Path)
    parser.add_argument('--worker', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    if not 2 <= args.num_envs <= 16:
        parser.error('Two to sixteen complete furnished scene instances required')
    output = args.output.resolve()
    if not args.worker:
        output.mkdir(parents=True, exist_ok=False)
        names = [
            'integrations/arena/qualify_furnished_manager_isolation_v3.py',
            'integrations/arena/furnished_manager_audit_v2.py',
            'integrations/arena/furnished_manager_v3.py',
            'integrations/arena/balance_task.py',
            'integrations/arena/instrument_actions.py',
            'integrations/arena/scientific_interface.py',
            'integrations/arena/instrument_policy.py',
            'labenv/owned_command.py', 'labenv/owned_job_dependency.py', 'labenv/gpu_lease.py',
        ]
        sources = {}
        for name in names:
            raw = (ROOT / name).read_bytes()
            path = output / 'sources' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            sources[name] = hashlib.sha256(raw).hexdigest()
        source = ROOT / 'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/native-room.usdc'
        for name, path in (
            ('source-room.usdc', source), ('network.json', source.with_name('station-network.json')),
            ('backend.json', ROOT / 'configs/facilities/native-mobile-backend.json'),
        ):
            (output / name).write_bytes(path.read_bytes())
        admission = dict(
            schema_version='furnished-native-control-isolation-1', scope=__doc__,
            started_utc=datetime.now(timezone.utc).isoformat(), num_envs=args.num_envs,
            source_sha256=sources,
            frozen_input_sha256={name: hashlib.sha256((output / name).read_bytes()).hexdigest() for name in ('source-room.usdc', 'network.json', 'backend.json')},
            limits=dict(translation_m=[.005, .3], wheel_motion_rad_gt=.01, arm_motion_rad_gt=.001,
                        gripper_motion_m_gt=.001, unaffected_state_abs_lt=1e-6, reset_default_abs_lt=1e-5),
            complete_mobile_workflow_qualified=False,
        )
        (output / 'admission.json').write_text(json.dumps(admission, indent=2) + '\n')
        if args.after_owner_record:
            def observation(value):
                (output / 'dependency.json').write_text(json.dumps(value, indent=2) + '\n')
            wait_for_owner(args.after_owner_record, on_observation=observation)
        for name, digest in sources.items():
            if hashlib.sha256((ROOT / name).read_bytes()).hexdigest() != digest:
                raise ValueError('Captured native control source changed while queued')
        command = [sys.executable, '-X', 'faulthandler', '-u', str(Path(__file__).resolve()),
                   '--worker', '--output', str(output), '--num-envs', str(args.num_envs)]
        owner = run_owned(command, output / 'worker', cwd=ROOT)
        if owner.get('returncode') != 0 or owner.get('termination_signal') or owner.get('interruption_signal'):
            raise RuntimeError('Native control worker did not complete cleanly; failure retained')
        from integrations.arena.furnished_manager_audit_v2 import audit
        assessment = audit(output, ROOT)
        (output / 'qualification.json').write_text(json.dumps(assessment, indent=2) + '\n')
        print(json.dumps(dict(status=assessment['status'], checks=assessment['checks']), indent=2))
        return 0 if assessment['bounded_native_controls_qualified'] else 1

    with GpuLease.from_environment(ROOT / 'reports/.lab-gpu-owner.lock'):
        from isaaclab.app import AppLauncher
        launcher = AppLauncher(headless=True)
        app = launcher.app
        evidence = dict(status='failed', num_envs=args.num_envs, scope=__doc__)
        env = None
        try:
            import torch
            from pxr import Usd, UsdPhysics, PhysxSchema, Gf
            stage = Usd.Stage.Open(str(output / 'source-room.usdc'))
            network = json.loads((output / 'network.json').read_text())
            backend = json.loads((output / 'backend.json').read_text())
            for name in ('left', 'right'):
                from pxr import UsdGeom
                UsdGeom.Cylinder(stage.GetPrimAtPath('/World/Mobile/' + name)).GetRadiusAttr().Set(backend['wheel_radius_m'])
            measurement = next(s for s in network['stations'] if s['id'] == 'measurement')
            position = measurement['sample_position_m']
            pan = stage.GetPrimAtPath('/World/TargetTray')
            pan.GetAttribute('xformOp:scale').Set(Gf.Vec3d(backend['balance_pan_width_m'], .12, .01))
            pan.GetAttribute('xformOp:translate').Set(Gf.Vec3d(position[0] + backend['balance_pan_center_offset_x_m'], position[1], position[2] - .025))
            UsdPhysics.MassAPI.Apply(stage.GetPrimAtPath('/World/PickSample')).CreateMassAttr(.008)
            for prim in stage.Traverse():
                if prim.HasAPI(UsdPhysics.RigidBodyAPI):
                    PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.)
            template = output / 'manager-room.usdc'
            stage.GetRootLayer().Export(str(template))
            from isaaclab_arena.scene.scene import Scene
            from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
            from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
            from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
            from integrations.arena.furnished_manager_v3 import room_task, RoomActionsCfg, RoomObservationsCfg
            resets = []
            def configure(cfg):
                cfg.actions = RoomActionsCfg()
                cfg.observations = RoomObservationsCfg()
                cfg.sim.dt = 1 / 240
                cfg.decimation = 4
                return cfg
            definition = IsaacLabArenaEnvironment(
                name='autolab_furnished_native_differential_controls', scene=Scene(assets=[]),
                task=room_task(template, network, backend, resets), env_cfg_callback=configure,
            )
            env = ArenaEnvBuilder(definition, ArenaEnvBuilderCfg(num_envs=args.num_envs, env_spacing=16., solve_relations=False)).make_registered()
            base = env.unwrapped
            env.reset()
            def tensor(value):
                return value.torch if hasattr(value, 'torch') else value
            def serial(value):
                if isinstance(value, list):
                    return [serial(item) for item in value]
                if isinstance(value, float) and not __import__('math').isfinite(value):
                    return None
                return value
            def snapshot():
                interface = base.scientific_interface
                state = dict(physics_step=int(base.common_step_counter) * int(base.cfg.decimation))
                for field, asset_name, property_name in (
                    ('robot_pose', 'robot', 'root_pose_w'), ('robot_velocity', 'robot', 'root_vel_w'),
                    ('joints', 'robot', 'joint_pos'), ('joint_velocity', 'robot', 'joint_vel'),
                    ('sample_pose', 'sample', 'root_pose_w'), ('sample_velocity', 'sample', 'root_vel_w'),
                    ('support_pose', 'support', 'root_pose_w'),
                ):
                    value = tensor(getattr(base.scene[asset_name].data, property_name)).clone()
                    if field.endswith('_pose'):
                        value[:, :3] -= base.scene.env_origins
                    state[field] = serial(value.cpu().tolist())
                for field in ('revision', 'reading_revision', 'mass', 'accepted'):
                    state[field] = serial(getattr(interface, field).cpu().tolist())
                return state
            zeros = torch.zeros((base.num_envs, base.action_manager.total_action_dim), device=base.device)
            for _ in range(60):
                env.step(zeros)
            frames = []
            for step in range(60):
                action = zeros.clone()
                action[:, 1:3] = .25
                action[:, 3] = .5
                action[:, -2:] = -.5
                frame = snapshot()
                frame['action'] = action.cpu().tolist()
                frames.append(frame)
                env.step(action)
            # Neutral motor commands settle the platform. Only world 0 receives
            # instrument commands; other worlds retain independent lineages.
            for _ in range(60):
                env.step(zeros)
            for command in (3, 4):
                action = zeros.clone()
                action[0, 0] = command
                env.step(action)
            evidence['intervention_before'] = snapshot()
            action = zeros.clone()
            action[0, 0] = 2
            env.step(action)
            evidence['intervention_after'] = snapshot()
            for _ in range(60):
                env.step(zeros)
            action = zeros.clone()
            action[:2, 0] = 3
            env.step(action)
            evidence['reset_before'] = snapshot()
            defaults = {}
            for field, name in (('robot_pose', 'robot'), ('sample_pose', 'sample'), ('support_pose', 'support')):
                defaults[field] = tensor(base.scene[name].data.default_root_state)[0, :7].cpu().tolist()
            defaults['joints'] = tensor(base.scene['robot'].data.default_joint_pos)[0].cpu().tolist()
            defaults['robot_velocity'] = [0.] * 6
            defaults['sample_velocity'] = [0.] * 6
            # Gymnasium's OrderEnforcing wrapper narrows reset kwargs. The
            # upstream native Arena API explicitly supports partial resets.
            base.reset(env_ids=[0])
            evidence['reset_after'] = snapshot()
            evidence.update(
                status='evidence_collected', environment_class=type(base).__name__,
                articulation_instances=int(base.scene['robot'].num_instances),
                joint_names=base.scene['robot'].joint_names,
                action_terms=base.action_manager.active_terms,
                action_dim=base.action_manager.total_action_dim,
                frames=frames, target_world=0, reset_env_ids=base.reset_env_ids.cpu().tolist(),
                reset_events=resets, selected_default_state=defaults,
                scene_template_sha256=hashlib.sha256(template.read_bytes()).hexdigest(),
                complete_mobile_workflow_qualified=False,
            )
        except BaseException as exc:
            evidence.update(status='failed', error=repr(exc))
            raise
        finally:
            (output / 'evidence.json').write_text(json.dumps(evidence, separators=(',', ':'), allow_nan=False) + '\n')
            if env is not None:
                env.close()
            app.close()
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
