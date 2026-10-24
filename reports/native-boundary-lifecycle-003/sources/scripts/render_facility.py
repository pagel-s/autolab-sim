"""Isaac RTX scene inspection, not mobile manipulation acceptance."""
import argparse
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from labenv.facility import load_facility


def main():
    p = argparse.ArgumentParser()
    p.add_argument('--config', default='configs/facilities/materials.facility.json')
    a = p.parse_args()
    c = load_facility(a.config)
    out = ROOT/'reports/facilities'/c['id']
    out.mkdir(parents=True, exist_ok=True)
    report = dict(status='running', evidence_mode='isaac_scene_render',
                  mobile_physics_validated=False, images=[])
    (out/'render.json').write_text(json.dumps(report))
    from isaacsim import SimulationApp
    app = SimulationApp({'headless': True, 'width': 1280, 'height': 900})
    try:
        import numpy as np
        from PIL import Image
        from isaacsim.core.utils.stage import open_stage
        from isaacsim.core.utils.extensions import enable_extension
        enable_extension('isaacsim.robot.manipulators.examples')
        from isaacsim.core.api import World
        from isaacsim.robot.manipulators.examples.franka import Franka
        from isaacsim.sensors.camera import Camera
        open_stage(str(ROOT/'assets'/f"{c['id']}.usda"))
        world = World(stage_units_in_meters=1, physics_dt=1/120, rendering_dt=1/30,
                      physics_prim_path='/World/Physics')
        xy = c['layout']['nodes'][c['robot']['start_node']]
        robot = world.scene.add(Franka('/World/Robot', position=np.array([*xy, .65]),
                                      end_effector_prim_name='panda_hand'))
        robot.set_joints_default_state(positions=np.array([0, -.6, 0, -2.5, 0, 2, .8, .04, .04]))
        cameras = {n: Camera('/World/Cameras/'+n, resolution=(1280, 900))
                   for n in ('Overview', 'Aisle', 'Workstations')}
        world.reset()
        for cam in cameras.values():
            cam.initialize()
        for _ in range(90):
            world.step(render=True)
        for name, cam in cameras.items():
            for _ in range(8):
                world.render()
            rgba = cam.get_rgba()
            assert rgba is not None and rgba.size and np.isfinite(rgba).all() and rgba[:, :, :3].std() > 2
            Image.fromarray(rgba.astype(np.uint8)).save(out/(name.lower()+'.png'))
            report['images'].append(name.lower()+'.png')
        report['status'] = 'passed'
        report['physics_steps'] = 90
        report['scope'] = 'Stage load, stationary robot and cameras; no navigation, docking or grasp qualification.'
    except Exception as exc:
        import traceback
        traceback.print_exc()
        report.update(status='failed', error=repr(exc))
    finally:
        (out/'render.json').write_text(json.dumps(report, indent=2)+'\n')
        print(report, flush=True)
        app.close()


if __name__ == '__main__':
    main()
