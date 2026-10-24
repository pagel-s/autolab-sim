"""Own native Arena furnished-room manager/control qualification.

This qualifies native room/articulation/action-manager composition and a bounded
contact-based balance task, not the complete transport/compression/archive cycle.
"""
import argparse,hashlib,json,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from labenv.owned_command import run_owned,watch_parent
from labenv.gpu_lease import GpuLease


def main():
    watch_parent();p=argparse.ArgumentParser(description=__doc__);p.add_argument('--output',type=Path,required=True);p.add_argument('--num-envs',type=int,default=4);p.add_argument('--worker',action='store_true');a=p.parse_args();out=a.output.resolve()
    if not 2<=a.num_envs<=16:p.error('Two to sixteen native furnished laboratories required')
    if not a.worker:
        out.mkdir(parents=True,exist_ok=False);names=['integrations/arena/qualify_furnished_manager_v3.py','integrations/arena/furnished_manager_v3.py','integrations/arena/balance_task.py','integrations/arena/instrument_actions.py','integrations/arena/scientific_interface.py','integrations/arena/instrument_policy.py']
        hashes={}
        for name in names:
            raw=(ROOT/name).read_bytes();dest=out/'sources'/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.write_bytes(raw);hashes[name]=hashlib.sha256(raw).hexdigest()
        template=ROOT/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/native-room.usdc';network=template.with_name('station-network.json');backend=ROOT/'configs/facilities/native-mobile-backend.json'
        for name,path in [('source-room.usdc',template),('network.json',network),('backend.json',backend)]:
            (out/name).write_bytes(path.read_bytes());hashes[str(path.relative_to(ROOT))]=hashlib.sha256(path.read_bytes()).hexdigest()
        (out/'admission.json').write_text(json.dumps(dict(status='frozen',scope=__doc__,source_sha256=hashes,num_envs=a.num_envs),indent=2)+'\n')
        command=[sys.executable,'-X','faulthandler','-u',str(Path(__file__).resolve()),'--worker','--output',str(out),'--num-envs',str(a.num_envs)];owner=run_owned(command,out/'worker',cwd=ROOT)
        if owner['returncode']or owner.get('termination_signal'):raise RuntimeError('Native furnished manager worker failed; owned evidence preserved')
        if any(hashlib.sha256((ROOT/name).read_bytes()).hexdigest()!=sha for name,sha in hashes.items()):raise ValueError('Captured source/input changed')
        result=json.loads((out/'qualification.json').read_text());print(result['status'],result.get('checks'));return 0 if result['status']=='passed'else 1
    with GpuLease.from_environment(ROOT/'reports/.lab-gpu-owner.lock'):
        from isaaclab.app import AppLauncher
        launcher=AppLauncher(headless=True);app=launcher.app;result=dict(status='failed',scope=__doc__,num_envs=a.num_envs,complete_mobile_workflow_qualified=False,learned_control=False)
        try:
            import numpy as np
            from pxr import Usd,UsdGeom,UsdPhysics,PhysxSchema,Gf
            stage=Usd.Stage.Open(str(out/'source-room.usdc'));network=json.loads((out/'network.json').read_text());backend=json.loads((out/'backend.json').read_text());m=next(s for s in network['stations']if s['id']=='measurement');pos=m['sample_position_m']
            for name in ('left','right'):UsdGeom.Cylinder(stage.GetPrimAtPath('/World/Mobile/'+name)).GetRadiusAttr().Set(backend['wheel_radius_m'])
            pan=stage.GetPrimAtPath('/World/TargetTray');pan.GetAttribute('xformOp:scale').Set(Gf.Vec3d(backend['balance_pan_width_m'],.12,.01));pan.GetAttribute('xformOp:translate').Set(Gf.Vec3d(pos[0]+backend['balance_pan_center_offset_x_m'],pos[1],pos[2]-.025))
            UsdPhysics.MassAPI.Apply(stage.GetPrimAtPath('/World/PickSample')).CreateMassAttr(.008)
            for prim in stage.Traverse():
                if prim.HasAPI(UsdPhysics.RigidBodyAPI):PhysxSchema.PhysxContactReportAPI.Apply(prim).CreateThresholdAttr(0.)
            template=out/'manager-room.usdc';stage.GetRootLayer().Export(str(template))
            from isaaclab_arena.scene.scene import Scene
            from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
            from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
            from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
            from isaaclab_arena.evaluation.policy_runner import rollout_policy
            from isaaclab_arena.metrics.metrics_logger import metrics_to_plain_python_types
            from integrations.arena.furnished_manager_v3 import room_task,RoomActionsCfg,RoomObservationsCfg,FurnishedManagerPolicy
            resets=[]
            def configure(cfg):cfg.actions=RoomActionsCfg();cfg.observations=RoomObservationsCfg();cfg.sim.dt=1/240;cfg.decimation=4;return cfg
            definition=IsaacLabArenaEnvironment(name='autolab_furnished_native_managers',scene=Scene(assets=[]),task=room_task(template,network,backend,resets),env_cfg_callback=configure)
            env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=a.num_envs,env_spacing=16.,solve_relations=False)).make_registered();policy=FurnishedManagerPolicy();metrics=metrics_to_plain_python_types(rollout_policy(env,policy,num_steps=None,num_episodes=2*a.num_envs));base=env.unwrapped
            frames=policy.frames;poses=np.asarray([f['odometry']for f in frames]);joints=np.asarray([f['joints']for f in frames]);delta=np.linalg.norm(poses[:,:,:2]-poses[0,:,:2],axis=2)
            lineage=base.furnished_reset_lineage
            selected_clear=all(row['after']['revision'][i]==0 and row['after']['reading_revision'][i]==-1 and row['after']['mass'][i]is None and row['after']['accepted'][i]is False for row in lineage for i in row['worlds'])
            neighbors_preserved=all(row['before'][name][i]==row['after'][name][i] for row in lineage for name in row['before']for i in row['other_worlds'])
            checks=dict(native_manager_environment='IsaacLabArenaManagerBasedRLEnv'in type(base).__name__,actual_articulations=base.scene['robot'].num_instances==a.num_envs,
                all_control_groups_registered=set(base.action_manager.active_terms)=={'instrument','wheels','arm','gripper'},actual_wheel_motion_all_worlds=bool((delta.max(axis=0)>.005).all()),
                actual_joint_motion=bool(np.max(np.abs(joints-joints[0]))>.001),two_episodes_per_world=base.completed_episode_count==2*a.num_envs and all(sum(i in ids for ids in resets)==2 for i in range(a.num_envs)),
                robot_grounded_every_sample=bool(((poses[:,:,2]>.12)&(poses[:,:,2]<.25)).all()),
                scientifically_valid_balance_episodes=metrics.get('success_rate')==1.,own_world_resets=len(resets)>=3,
                actual_selected_scientific_lineage_cleared=bool(lineage)and selected_clear,
                unrelated_scientific_lineage_preserved=neighbors_preserved,
                accepted_actual_reading_exercised_before_reset=any(row['before']['accepted'][i]is True and row['before']['mass'][i]is not None for row in lineage for i in row['worlds']),
                scientific_reset_does_not_advance_physics=all(row['physics_step_before']==row['physics_step_after']for row in lineage))
            result.update(status='passed'if all(checks.values())else'failed_checks',checks=checks,metrics=metrics,reset_events=resets,environment_class=type(base).__name__,action_terms=base.action_manager.active_terms,action_dim=base.action_manager.total_action_dim,
                maximum_displacement_m_per_world=delta.max(axis=0).tolist(),maximum_joint_change_rad=float(np.max(np.abs(joints-joints[0]))),episodes_started_per_world=[sum(i in ids for ids in resets)for i in range(a.num_envs)],minimum_chassis_height_m=float(poses[:,:,2].min()),scientific_reset_lineage=lineage,scene_template_sha256=hashlib.sha256(template.read_bytes()).hexdigest())
            (out/'trajectories.json').write_text(json.dumps(frames,separators=(',',':'))+'\n');env.close()
        except BaseException as exc:result.update(error=repr(exc));raise
        finally:(out/'qualification.json').write_text(json.dumps(result,indent=2)+'\n');app.close()
        return 0 if result['status']=='passed'else 1

if __name__=='__main__':raise SystemExit(main())
