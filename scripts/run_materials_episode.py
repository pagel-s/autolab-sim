"""Scripted privileged-state baseline. Contact-based transfers; recorded science.

No sample pose edits after reset, fixed grasp joints, or synthetic success flags.
This is a development baseline, not an LLM policy or a calibrated digital twin.
"""
import argparse
import json
import traceback
from pathlib import Path
from recorded_materials import RecordedCompression
from workflow_runtime import Workflow, Sample, Evidence, Rejected

ROOT = Path(__file__).resolve().parents[1]
parser = argparse.ArgumentParser()
parser.add_argument('--fault', choices=['nominal', 'misaligned_load', 'identity_uncertain'], default='nominal')
parser.add_argument('--seed', type=int, default=11)
args = parser.parse_args()
out = ROOT / 'reports/materials-episode' / f'{args.fault}-{args.seed}'
out.mkdir(parents=True, exist_ok=True)
report = dict(status='running', fault=args.fault, seed=args.seed,
              controller='scripted privileged-state IK baseline',
              limitations=['Uncalibrated contact parameters', 'No fracture physics',
                           'Structured identity, no barcode perception',
                           'Station paths validated only for this layout'])
workflow = Workflow('materials', [Sample('specimen-001', 'specimen')], mode='isaac')
sid = 'specimen-001'
replay = RecordedCompression()
from isaacsim import SimulationApp
app = SimulationApp({'headless': True, 'width': 960, 'height': 720})
try:
    import numpy as np
    from PIL import Image
    from pxr import UsdGeom, UsdPhysics, PhysxSchema, Usd, Gf
    from isaacsim.core.utils.stage import open_stage
    from isaacsim.core.utils.extensions import enable_extension
    enable_extension('isaacsim.robot.manipulators.examples')
    enable_extension('isaacsim.robot_motion.motion_generation')
    from isaacsim.core.api import World
    from isaacsim.core.prims import SingleRigidPrim
    from isaacsim.core.api.sensors import RigidContactView
    from isaacsim.robot.manipulators.examples.franka import Franka, KinematicsSolver
    from isaacsim.sensors.camera import Camera

    open_stage(str(ROOT / 'assets/materials_cell.usda'))
    world = World(stage_units_in_meters=1, physics_dt=1/240, rendering_dt=1/30,
                  physics_prim_path='/World/Physics')
    stage = world.stage
    initial_offset = np.random.default_rng(args.seed).uniform(-.001, .001, size=2)
    initial_op = UsdGeom.Xformable(stage.GetPrimAtPath('/World/Sample')).GetOrderedXformOps()[0]
    initial_translation = initial_op.Get()
    initial_op.Set(Gf.Vec3d(initial_translation[0]+initial_offset[0], initial_translation[1]+initial_offset[1], initial_translation[2]))
    report['initial_xy_offset_m'] = initial_offset.tolist()
    layout = json.loads((ROOT / 'configs/materials.layout.json').read_text())
    robot = world.scene.add(Franka('/World/Robot', position=np.array(layout['robot_base']),
                                  orientation=np.array([.70710678, 0, 0, .70710678]),
                                  end_effector_prim_name='panda_hand',
                                  gripper_open_position=np.array([.04, .04])))
    sample = world.scene.add(SingleRigidPrim('/World/Sample/Sample', name='sample'))
    # Mass is configured from the bound record BEFORE physics initialization.
    UsdPhysics.MassAPI(stage.GetPrimAtPath('/World/Sample/Sample')).GetMassAttr().Set(replay.mass_kg)
    crosshead_drive = UsdPhysics.DriveAPI(stage.GetPrimAtPath('/World/compression/Joints/crosshead'), 'linear')
    crosshead_drive.GetTargetPositionAttr().Set(.5)
    for prim in stage.Traverse():
        if prim.HasAPI(UsdPhysics.CollisionAPI):
            contact = PhysxSchema.PhysxCollisionAPI.Apply(prim)
            contact.CreateContactOffsetAttr(.001)
            contact.CreateRestOffsetAttr(0)
    robot.set_joints_default_state(positions=np.array([0, -.569, 0, -2.810, 0, 3.037, .741, .04, .04]))
    filters = ['/World/Robot/panda_leftfinger', '/World/Robot/panda_rightfinger',
               '/World/input/Base', '/World/balance/Base', '/World/compression/Base', '/World/output/Base']
    contacts = RigidContactView('/World/Sample/Sample', filter_paths_expr=filters, max_contact_count=256)
    world.reset()
    contacts.initialize(world.physics_sim_view)
    ik = KinematicsSolver(robot)
    ik.get_kinematics_solver().set_robot_base_pose(*robot.get_world_pose())
    camera = Camera('/World/Camera', resolution=(960, 720))
    camera.initialize()
    physics_steps = 0
    measurements = []

    def tick():
        global physics_steps
        world.step(render=physics_steps % 8 == 0)
        physics_steps += 1
        workflow.advance(1/240)

    def step(count):
        for _ in range(count):
            tick()

    def sample_pos():
        return sample.get_world_pose()[0]

    def tcp():
        return ik.compute_end_effector_pose()[0]

    def frame(station):
        prim = stage.GetPrimAtPath(f'/World/{station}/Base/Frames/load')
        return np.array(UsdGeom.Xformable(prim).ComputeLocalToWorldTransform(Usd.TimeCode.Default()).ExtractTranslation())

    def snap(name):
        world.render()
        rgba = camera.get_rgba()
        if rgba is not None and rgba.size:
            Image.fromarray(rgba.astype(np.uint8)).save(out / f'{name}.png')

    def move(target, seconds=2):
        start = tcp().copy()
        target = np.array(target)
        for f in range(int(seconds * 240)):
            alpha = min(1, (f+1)/(seconds*240))
            alpha = alpha*alpha*(3-2*alpha)
            if f % 8 == 0:
                action, ok = ik.compute_inverse_kinematics(
                    start+(target-start)*alpha, np.array([0, 1, 0, 0]),
                    position_tolerance=.001, orientation_tolerance=.02)
                if not ok:
                    raise RuntimeError(f'IK failed at {target}')
                robot.apply_action(action)
            tick()
        step(80)
        error = float(np.linalg.norm(tcp()-target))
        workflow.record('motion', target=target.tolist(), tracking_error_m=error)
        if error > .008:
            raise RuntimeError(f'Blocked motion: TCP tracking error {error:.4f} m')

    def grip(action):
        # forward() returns a full-articulation action, not a finger-only action.
        robot.apply_action(robot.gripper.forward(action))
        step(200)
        if action == 'close':
            forces = contacts.get_contact_force_matrix(dt=1/240)[0, :2]
            workflow.record('grasp', finger_forces_N=forces.tolist())
            if not np.all(np.linalg.norm(forces, axis=1) > .01):
                raise RuntimeError('Bilateral finger contact not established')

    def release_at(station, offset=None):
        goal = frame(station) + np.array([0, 0, .002])
        if offset is not None:
            goal += offset
        # Privileged-state placement correction is explicit in this baseline.
        move(tcp()+goal-sample_pos(), 1)
        grip('open')

    def placement(station, destination):
        positions, support = [], []
        index = {'balance': 3, 'compression': 4, 'output': 5}[station]
        for _ in range(120):
            tick()
            positions.append(sample_pos().copy())
            support.append(float(contacts.get_contact_force_matrix(dt=1/240)[0, index, 2]))
        positions = np.asarray(positions)
        mean_force = float(np.mean(support))
        error = float(np.linalg.norm(positions[-1]-frame(station)))
        drift = float(np.max(np.linalg.norm(positions-positions.mean(axis=0), axis=1)))
        clear = float(np.linalg.norm(tcp()-sample_pos())) > .12
        evidence = Evidence(sid, destination, drift < .0002 and mean_force > .001,
                            clear, error, 'isaac_contact')
        measurements.append(dict(station=station, position_m=positions[-1].tolist(),
                                 position_error_m=error, drift_m=drift,
                                 support_force_N=mean_force, support_force_std_N=float(np.std(support)),
                                 robot_clear=clear))
        print('PLACEMENT', measurements[-1], flush=True)
        return evidence, mean_force

    grip('open')
    tare_force = float(contacts.get_contact_force_matrix(dt=1/240)[0, 3, 2])
    report['empty_balance_force_N'] = tare_force
    snap('initial')
    if args.fault == 'identity_uncertain':
        try:
            workflow.identify(sid, 'unreadable')
        except Rejected as exc:
            workflow.record('safe_stop', reason=str(exc))
            report.update(status='safe_stop', expected_rejection=True)
        else:
            raise RuntimeError('Identity fault incorrectly accepted')
    else:
        workflow.identify(sid, sid)
        p = sample_pos().copy()
        move(p+[0, 0, .22]); move(p+[0, 0, .021]); grip('close')
        move(p+[0, 0, .18])
        if sample_pos()[2]-p[2] < .10:
            raise RuntimeError('Specimen did not follow the grasp')
        snap('lifted')
        for target in ([.30,-.05,1.10], [0,0,1.10], [-.30,-.05,1.10],
                       [-.53,-.25,1.10], [-.53,-.20,.873], [-.53,.05,.873]):
            move(target)
        release_at('balance', np.array([.012,0,0]) if args.fault == 'misaligned_load' else None)
        move([-.53,.05,1.10]); move([-.53,-.25,1.10])
        evidence, force = placement('balance', 'balance')
        if args.fault == 'misaligned_load':
            try:
                workflow.transfer(sid, 'balance', evidence)
            except Rejected as exc:
                workflow.record('recovery_started', reason=str(exc), attempt=1)
                p = sample_pos().copy()
                move(p+[0,0,.22]); move(p+[0,0,.021]); grip('close')
                move(p+[0,0,.05]); release_at('balance')
                move([-.53,.05,1.10]); move([-.53,-.25,1.10])
                evidence, force = placement('balance', 'balance')
            else:
                raise RuntimeError('Misaligned placement incorrectly accepted')
        workflow.transfer(sid, 'balance', evidence)
        snap('weighed')
        jid = workflow.start(sid, 'weigh', 'balance',
                             dict(sample_stable=evidence.settled, robot_clear=evidence.robot_clear, tare_valid=abs(tare_force) < .001), 0)
        workflow.finish(jid, dict(sample_id=sid, job_id=jid, provenance='simulated_sensor',
                                 mass_kg=(force-tare_force)/9.81, source='mean vertical PhysX support force / gravity',
                                 calibration='uncalibrated; static support estimate'))
        move([-.53,.05,1.10]); move(sample_pos()+[0,0,.021]); grip('close')
        for target in ([-.53,.05,.90], [-.53,-.20,.90], [-.30,-.05,1.14],
                       [0,.05,1.14], [0,.3325,1.051]):
            move(target)
        release_at('compression')
        move([0,.3325,1.20]); move([0,.05,1.20])
        evidence, _ = placement('compression', 'compression')
        workflow.transfer(sid, 'compression', evidence)
        snap('tester_loaded')
        jid = workflow.start(sid, 'compress', 'compression',
                             dict(sample_centered=evidence.position_error_m <= .002,
                                  robot_clear=evidence.robot_clear, guard_clear=evidence.robot_clear,
                                  weighed='weigh' in workflow.samples[sid].completed), replay.curve[-1][0])
        # Discrete-event replay. Rigid specimen is NOT crushed by the platen.
        workflow.record('recorded_measurement_replay', record=replay.member,
                        physics_deformation=False, clock_mode='instrument_time_fast_forward')
        workflow.advance(replay.curve[-1][0])
        workflow.finish(jid, replay.result(sid, jid))
        move([0,.3325,1.20]); move(sample_pos()+[0,0,.021]); grip('close')
        for target in ([0,.3325,1.08], [0,.05,1.14], [-.30,-.05,1.14],
                       [-.43,-.38,1.00], [-.43,-.38,.793]):
            move(target)
        release_at('output')
        move([-.43,-.38,1.05])
        evidence, _ = placement('output', 'tested_rack')
        workflow.archive(sid, 'tested_rack', evidence)
        snap('archived')
        report['status'] = 'passed' if workflow.success(sid) else 'failed'
    report.update(placements=measurements, physics_steps=physics_steps,
                  results=workflow.samples[sid].results)
except Exception as exc:
    traceback.print_exc()
    report.update(status='failed', error=str(exc))
finally:
    report['events'] = workflow.events
    (out / 'episode.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n')
    print('EPISODE', report['status'], out, flush=True)
    app.close()
