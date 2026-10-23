"""Qualify live PhysX range queries before using them for online navigation.

Checks an actual kinematic collision body before/after motion in the pinned GPU
runtime. CPU scene-query staleness remains a separate retained negative result.
This is a sensor/backend qualification, not robot obstacle avoidance.
"""
import argparse
import hashlib
import json
from pathlib import Path
import signal
import sys
import traceback

ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv.gpu_lease import GpuLease,watch_owning_parent


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,required=True);args=parser.parse_args()
    output=args.output.resolve();output.mkdir(parents=True,exist_ok=False)
    source=Path(__file__).read_bytes();(output/'source.py').write_bytes(source)
    report=dict(status='waiting_for_gpu_lease',scope=__doc__,source_sha256=hashlib.sha256(source).hexdigest(),checks=[])
    def save():
        temp=output/'qualification.tmp';temp.write_text(json.dumps(report,indent=2)+'\n');temp.replace(output/'qualification.json')
    def interrupted(*_):raise KeyboardInterrupt('Owned range-query qualification interrupted')
    watch_owning_parent(interrupted)
    lease=GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock',legacy_flock=True);app=None
    try:
        save();lease.acquire();report.update(status='starting',gpu_lease=lease.metadata());save()
        from isaaclab.app import AppLauncher
        app=AppLauncher(headless=True).app
        signal.signal(signal.SIGINT,interrupted);signal.signal(signal.SIGTERM,interrupted)
        import torch
        import isaaclab.sim as sim_utils
        from isaaclab.assets import RigidObject,RigidObjectCfg
        from omni.physx import get_physx_scene_query_interface
        from pxr import PhysxSchema
        cfg=sim_utils.SimulationCfg(dt=1/240,device='cuda:0',enable_scene_query_support=True)
        sim=sim_utils.SimulationContext(cfg)
        obstacle=RigidObject(RigidObjectCfg(prim_path='/World/UnexpectedCart',
            spawn=sim_utils.CuboidCfg(size=(.5,.4,1.),
                rigid_props=sim_utils.RigidBodyPropertiesCfg(kinematic_enabled=True),
                collision_props=sim_utils.CollisionPropertiesCfg(),mass_props=sim_utils.MassPropertiesCfg(mass=10.)),
            init_state=RigidObjectCfg.InitialStateCfg(pos=(1.,0.,.5))))
        sim.reset();query=get_physx_scene_query_interface()
        def tick(count=24):
            for _ in range(count):obstacle.write_data_to_sim();sim.step(render=False);obstacle.update(cfg.dt)
        def read():
            hit=query.raycast_closest((0.,0.,.5),(1.,0.,0.),3.)
            return {key:(list(value) if key in ('position','normal') else value) for key,value in hit.items()}
        tick();first=read()
        pose=obstacle.data.root_pose_w.torch.clone();pose[:,0]=1.5
        obstacle.write_root_pose_to_sim_index(root_pose=pose)
        tick();second=read()
        miss=query.raycast_closest((0.,1.,.5),(1.,0.,0.),3.)
        actual=obstacle.data.root_pose_w.torch.cpu().tolist()
        enabled=PhysxSchema.PhysxSceneAPI(sim.stage.GetPrimAtPath(cfg.physics_prim_path)).GetEnableGPUDynamicsAttr().Get()
        report.update(first=first,after_motion=second,miss={key:(list(value) if key in ('position','normal') else value) for key,value in miss.items()},
            actual_body_pose=actual,gpu_dynamics_enabled=enabled,backend='Native PhysX scene query; live collision shapes, not cached static ray meshes')
        report['checks']=[dict(name=name,passed=bool(passed)) for name,passed in [
            ('actual_gpu_dynamics',enabled),
            ('actual_initial_collision_range',first.get('hit') is True and abs(first.get('distance',-1)-.75)<.002 and 'UnexpectedCart' in first.get('collision','')),
            ('actual_moved_body_range',second.get('hit') is True and abs(second.get('distance',-1)-1.25)<.002),
            ('scene_query_tracks_live_motion',abs(second.get('distance',0)-first.get('distance',0)-.5)<.002),
            ('clear_ray_does_not_invent_a_hit',miss.get('hit') is False),
            ('physical_actor_moved',abs(actual[0][0]-1.5)<.002)]]
        report['status']='passed' if all(c['passed'] for c in report['checks']) else 'failed';save()
    except BaseException as exc:
        report.update(status='failed',error=repr(exc),traceback=traceback.format_exc());save();raise
    finally:
        save()
        if app is not None:app.close(exit_code=0 if report['status']=='passed' else 1)
        lease.close()


if __name__=='__main__':main()
