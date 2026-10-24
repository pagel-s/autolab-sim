"""GPU PhysX contact batches, measured separately from rendering/inference.

This qualifies independent fixture interventions, not a robot-policy or Arena task.
"""
import argparse
import hashlib
import json
import time
from pathlib import Path
from datetime import datetime, timezone
p = argparse.ArgumentParser()
p.add_argument('--count', type=int, choices=(1, 8, 32), required=True)
a = p.parse_args()
ROOT = Path(__file__).resolve().parents[1]
out = ROOT/'reports/gpu-contact'/datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
out.mkdir(parents=True)
report = dict(status='running', count=a.count, recorded_at_utc=datetime.now(timezone.utc).isoformat(),
              scope='GPU rigid contact fixtures; no robot, rendering, LLM or Arena timing',
              code_sha256=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())
from isaacsim import SimulationApp
app = SimulationApp({'headless': True})
try:
    import numpy as np
    import torch
    from pxr import UsdPhysics
    from isaacsim.core.api import World
    from isaacsim.core.api.objects import DynamicCuboid, FixedCuboid
    from isaacsim.core.api.sensors import RigidContactView
    world = World(stage_units_in_meters=1., physics_dt=1/240, rendering_dt=1/60,
                  backend='torch', device='cuda:0')
    context = world.get_physics_context()
    context.enable_gpu_dynamics(True)
    context.set_broadphase_type('GPU')
    supports, views = [], []
    for i in range(a.count):
        x, y = (i % 8)*.5, (i//8)*.5
        world.scene.add(FixedCuboid(f'/World/pan{i}', name=f'pan{i}',
            position=np.array([x-.03,y,0]), scale=np.array([.10,.14,.04])))
        supports.append(world.scene.add(DynamicCuboid(f'/World/support{i}', name=f'support{i}',
            position=np.array([x+.06,y,0]), scale=np.array([.06,.14,.04]))))
        UsdPhysics.RigidBodyAPI(supports[-1].prim).CreateKinematicEnabledAttr(True)
        world.scene.add(DynamicCuboid(f'/World/sample{i}', name=f'sample{i}',
            position=np.array([x+.003,y,.035]), scale=np.array([.12,.08,.02]), mass=.008))
        views.append(RigidContactView(f'/World/sample{i}',
            filter_paths_expr=[f'/World/pan{i}', f'/World/support{i}'], max_contact_count=128))
    world.reset()
    for view in views:
        view.initialize(world.physics_sim_view)
    report['gpu_dynamics_enabled'] = context.is_gpu_dynamics_enabled()
    report['broadphase'] = context.get_broadphase_type()
    report['gpu'] = torch.cuda.get_device_name(0)
    assert report['gpu_dynamics_enabled'] and report['broadphase'] == 'GPU'
    def measure():
        torch.cuda.synchronize()
        start = time.perf_counter()
        for _ in range(480):
            world.step(render=False)
        forces = []
        for _ in range(240):
            world.step(render=False)
            forces.append(torch.stack([v.get_contact_force_matrix(dt=1/240)[0,:,2] for v in views]))
        result = torch.stack(forces).mean(0).cpu().numpy()
        torch.cuda.synchronize()
        return result, time.perf_counter()-start
    shared, shared_time = measure()
    # Intervene in fixture 0 only; all other fixtures must retain load sharing.
    supports[0].set_world_pose(position=np.array([.06,0,-.2]))
    partial, partial_time = measure()
    for i, support in enumerate(supports):
        support.set_world_pose(position=np.array([(i%8)*.5+.06,(i//8)*.5,-.2]))
    released, released_time = measure()
    report.update(shared_forces_N=shared.tolist(), single_intervention_forces_N=partial.tolist(), released_forces_N=released.tolist())
    assert np.all(shared[:,1] > .001), shared
    assert abs(partial[0,0]/9.81-.008) < .0004, partial
    assert np.all(partial[1:,1] > .001), partial
    assert np.all(np.abs(partial[1:,0]-shared[1:,0]) < .0005), partial
    assert np.all(np.abs(released[:,0]/9.81-.008) < .0004), released
    assert np.all(np.abs(released[:,1]) < .001), released
    assert np.all(np.abs(shared.sum(axis=1)-.008*9.81) < .0005), shared
    report.update(status='passed', shared_forces_N=shared.tolist(),
                  single_intervention_forces_N=partial.tolist(), released_forces_N=released.tolist(),
                  seconds_per_720_steps=[shared_time,partial_time,released_time],
                  measured_world_steps=2160, fixture_steps=2160*a.count,
                  fixture_steps_per_second=2160*a.count/(shared_time+partial_time+released_time),
                  free_total_gpu_bytes=list(torch.cuda.mem_get_info()),
                  note='Wall time includes stepping and tensor sensor extraction. Warm-up included in first phase. One run per batch; not an RL or general lab throughput claim.')
except Exception as exc:
    report.update(status='failed', error=repr(exc))
    raise
finally:
    (out/'results.json').write_text(json.dumps(report, indent=2)+'\n')
    print(out, report['status'], flush=True)
    app.close()
