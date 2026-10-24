"""Measure the new test shield's travel and obstruction rejection in PhysX.

This is a fixture acceptance test, not a certified protective enclosure or a
mobile loading test. A kinematic obstacle is deliberately injected after opening.
"""
import json
import hashlib
from pathlib import Path
import traceback

ROOT = Path(__file__).resolve().parents[1]


def main():
    out = ROOT/'reports/guard-qualification'
    out.mkdir(parents=True, exist_ok=True)
    report = dict(status='running', evidence_mode='isaac_joint_position', tests=[])
    (out/'acceptance.json').write_text(json.dumps(report))
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': True, 'width': 960, 'height': 720})
    try:
        import numpy as np
        from PIL import Image
        from pxr import UsdGeom, UsdPhysics, Gf
        from isaacsim.core.utils.stage import open_stage
        from isaacsim.core.api import World
        from isaacsim.core.prims import SingleRigidPrim
        from isaacsim.sensors.camera import Camera
        open_stage(str(ROOT/'assets/compression_guarded.usda'))
        world = World(stage_units_in_meters=1, physics_dt=1/240, rendering_dt=1/30,
                      physics_prim_path='/Asset/Physics')
        stage = world.stage
        # Isolated fault fixture starts clear of the shield.
        block = UsdGeom.Cube.Define(stage, '/Asset/Obstruction')
        block.CreateSizeAttr(1)
        block.AddTranslateOp().Set(Gf.Vec3d(1, -.43, .36))
        block.AddScaleOp().Set(Gf.Vec3f(.25, .08, .08))
        block.CreateDisplayColorAttr([(.95, .30, .05)])
        UsdPhysics.CollisionAPI.Apply(block.GetPrim())
        UsdPhysics.RigidBodyAPI.Apply(block.GetPrim()).CreateKinematicEnabledAttr(True)
        cam = UsdGeom.Camera.Define(stage, '/Asset/TestCamera')
        cam.AddTransformOp().Set(Gf.Matrix4d().SetLookAt(
            Gf.Vec3d(2, -3, 2), Gf.Vec3d(0, 0, .8), Gf.Vec3d(0, 0, 1)).GetInverse())
        cam.CreateFocalLengthAttr(24)
        cam.CreateClippingRangeAttr((.01, 100))
        from pxr import UsdLux
        UsdLux.DomeLight.Define(stage, '/Asset/TestLight').CreateIntensityAttr(1200)
        guard = SingleRigidPrim('/Asset/Guard', name='guard')
        obstacle = SingleRigidPrim('/Asset/Obstruction', name='obstruction')
        camera = Camera('/Asset/TestCamera', resolution=(960, 720))
        world.reset()
        guard.initialize()
        obstacle.initialize()
        camera.initialize()
        drive = UsdPhysics.DriveAPI(stage.GetPrimAtPath('/Asset/Joints/guard'), 'linear')

        def measure(name, target):
            drive.GetTargetPositionAttr().Set(target)
            for _ in range(900):
                world.step(render=False)
            for _ in range(8):
                world.step(render=True)
            displacement = float(guard.get_world_pose()[0][2]-.54)
            data = dict(case=name, target_m=target, measured_travel_m=displacement,
                        position_error_m=abs(displacement-target),
                        obstruction_position_m=obstacle.get_world_pose()[0].tolist(),
                        close_authorized=abs(displacement) <= .005)
            report['tests'].append(data)
            rgba = camera.get_rgba()
            if rgba is not None and rgba.size:
                Image.fromarray(rgba.astype(np.uint8)).save(out/(name+'.png'))
            return data

        closed = measure('closed', 0.)
        opened = measure('open', .79)
        block.GetOrderedXformOps()[0].Set(Gf.Vec3d(0, -.43, .36))
        obstacle.set_world_pose(position=np.array([0, -.43, .36]))
        blocked = measure('blocked_close', 0.)
        # Clear the obstacle while the guard is commanded open.
        measure('reopen', .79)
        block.GetOrderedXformOps()[0].Set(Gf.Vec3d(1, -.43, .36))
        obstacle.set_world_pose(position=np.array([1, -.43, .36]))
        recovered = measure('recovered_close', 0.)
        assert closed['close_authorized'] and recovered['close_authorized']
        assert opened['position_error_m'] < .005
        assert blocked['measured_travel_m'] > .05 and not blocked['close_authorized']
        assert np.allclose(blocked['obstruction_position_m'], [0, -.43, .36], atol=1e-5)
        report['status'] = 'passed'
    except Exception as exc:
        traceback.print_exc()
        report.update(status='failed', error=repr(exc))
    finally:
        report['limitations'] = [
            'isolated fixture; not connected to facility robot backend',
            'declared joint-position gate; no certified interlock hardware',
            'obstruction injected kinematically; no mobile loading qualification']
        report['asset_sha256'] = {name: hashlib.sha256((ROOT/'assets'/name).read_bytes()).hexdigest()
                                 for name in ('compression_guarded.usda', 'compression.usda')}
        report['code_sha256'] = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
        (out/'acceptance.json').write_text(json.dumps(report, indent=2)+'\n')
        print('GUARD', report['status'], flush=True)
        app.close()
    if report['status'] != 'passed':
        raise SystemExit(1)


if __name__ == '__main__':
    main()
