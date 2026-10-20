"""Build the contact task through upstream Arena; qualify negative/positive physics.

No robot or learned policy. Support withdrawal is an externally commanded
kinematic fixture motion. Does not qualify scientific measurement acceptance.
"""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--num-envs',type=int,default=4);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
from isaaclab.app import AppLauncher
launcher=AppLauncher(headless=True);app=launcher.app
report=dict(status='running',num_envs=a.num_envs,scope='Arena build/reset and contact predicate; no robot control',resets=[])
try:
    import torch
    import isaaclab.sim as sim
    from isaaclab.assets import RigidObjectCfg
    from isaaclab.sensors import ContactSensorCfg
    from isaaclab.utils import configclass
    from isaaclab_arena.scene.scene import Scene
    from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
    from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
    from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
    from integrations.arena.balance_task import BalanceSupportTask
    @configclass
    class Fixture:
        pan=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Pan',spawn=sim.CuboidCfg(size=(.045,.08,.02),rigid_props=sim.RigidBodyPropertiesCfg(kinematic_enabled=True),collision_props=sim.CollisionPropertiesCfg(),mass_props=sim.MassPropertiesCfg(mass=1.)),init_state=RigidObjectCfg.InitialStateCfg(pos=(-.0225,0,.01)))
        support=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Support',spawn=sim.CuboidCfg(size=(.025,.08,.02),rigid_props=sim.RigidBodyPropertiesCfg(kinematic_enabled=True),collision_props=sim.CollisionPropertiesCfg(),mass_props=sim.MassPropertiesCfg(mass=1.)),init_state=RigidObjectCfg.InitialStateCfg(pos=(.0125,0,.01)))
        sample=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Sample',spawn=sim.CuboidCfg(size=(.06,.04,.02),activate_contact_sensors=True,rigid_props=sim.RigidBodyPropertiesCfg(),collision_props=sim.CollisionPropertiesCfg(),mass_props=sim.MassPropertiesCfg(mass=.008)),init_state=RigidObjectCfg.InitialStateCfg(pos=(-.01,0,.0305)))
        sample_contact=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Sample',update_period=0.,filter_prim_paths_expr=['{ENV_REGEX_NS}/Pan','{ENV_REGEX_NS}/Support'])
    task=BalanceSupportTask(Fixture(),None,episode_length_s=60.)
    definition=IsaacLabArenaEnvironment(name='autolab_balance_support_qualification',scene=Scene(assets=[]),task=task)
    env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=a.num_envs,env_spacing=2.,solve_relations=False)).make_registered().unwrapped
    start=time.perf_counter()
    for reset in range(2):
        env.reset()
        # Explicit fixture reset; never uses the eventual success predicate as control.
        for name in ('pan','support','sample'):
            asset=env.scene[name];state=asset.data.default_root_state.clone();state[:,:3]+=env.scene.env_origins
            asset.write_root_pose_to_sim(state[:,:7]);asset.write_root_velocity_to_sim(state[:,7:])
        actions=torch.zeros(env.action_space.shape,device=env.device)
        for _ in range(60):env.step(actions)
        negative=task.predicate(env).cpu().tolist()
        forces_before=env.scene.sensors['sample_contact'].data.normal_force_matrix_w.torch.cpu().tolist()
        pose=env.scene['support'].data.root_pose_w.torch.clone();pose[:,2]-=.1
        env.scene['support'].write_root_pose_to_sim(pose)
        seen=torch.zeros(a.num_envs,dtype=torch.bool,device=env.device)
        for _ in range(60):
            _,_,terminated,_,info=env.step(actions)
            seen|=terminated
        report['resets'].append(dict(negative_control_success=negative,positive_termination_observed=seen.cpu().tolist(),initial_contact_forces=forces_before))
        if any(negative) or not bool(seen.all()):raise RuntimeError('Contact restoration negative/positive gate failed')
    elapsed=time.perf_counter()-start
    report.update(status='passed',elapsed_seconds=elapsed,environment_type=type(env).__name__,control_steps=240,environment_steps=240*a.num_envs,environment_steps_per_second=240*a.num_envs/elapsed,physics_dt_s=env.physics_dt,control_dt_s=env.step_dt,timing_scope='Stepping and two resets; excludes process launch and scene construction')
    env.close()
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'source.py').write_bytes(Path(__file__).read_bytes());(a.output/'balance_task.py').write_bytes((ROOT/'integrations/arena/balance_task.py').read_bytes());app.close()
