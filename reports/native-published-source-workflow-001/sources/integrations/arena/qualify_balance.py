"""Build the contact task through upstream Arena; qualify negative/positive physics.

No robot or learned policy. Support withdrawal is an externally commanded
kinematic fixture motion. Does not qualify scientific measurement acceptance.
"""
import argparse,json,sys,time
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--num-envs',type=int,default=4);p.add_argument('--scientific-interface',action='store_true');p.add_argument('--isolation',action='store_true');a=p.parse_args()
if a.isolation and (not a.scientific_interface or a.num_envs<2):p.error('Isolation requires scientific interface and at least two environments')
a.output.mkdir(parents=True,exist_ok=False)
from isaaclab.app import AppLauncher
launcher=AppLauncher(headless=True);app=launcher.app
source_bytes=Path(__file__).read_bytes();interface_bytes=(ROOT/'integrations/arena/scientific_interface.py').read_bytes();task_bytes=(ROOT/'integrations/arena/balance_task.py').read_bytes()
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
    task=BalanceSupportTask(Fixture(),None,episode_length_s=60.,require_acceptance=a.scientific_interface)
    definition=IsaacLabArenaEnvironment(name='autolab_balance_support_qualification',scene=Scene(assets=[]),task=task)
    env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=a.num_envs,env_spacing=2.,solve_relations=False)).make_registered().unwrapped
    if a.scientific_interface:
        from integrations.arena.scientific_interface import ScientificBalanceInterface
        interface=ScientificBalanceInterface(env);env.scientific_interface=interface
        report['scope']='Arena public instrument commands, contact physics, freshness and scientific termination; no robot policy'
        report['scientific_checks']=[]
    start=time.perf_counter()
    for reset in range(2):
        env.reset()
        if a.scientific_interface:interface.reset()
        # Explicit fixture reset; never uses the eventual success predicate as control.
        for name in ('pan','support','sample'):
            asset=env.scene[name];state=asset.data.default_root_state.clone();state[:,:3]+=env.scene.env_origins
            asset.write_root_pose_to_sim(state[:,:7]);asset.write_root_velocity_to_sim(state[:,7:])
        actions=torch.zeros(env.action_space.shape,device=env.device)
        for _ in range(60):env.step(actions)
        negative=task.predicate(env).cpu().tolist()
        forces_before=env.scene.sensors['sample_contact'].data.normal_force_matrix_w.torch.cpu().tolist()
        if a.isolation:
            selected=list(range(0,a.num_envs,2))
            interface.command('reweigh');interface.command('accept')
            interface.command('withdraw_support',selected)
            if any(interface.command('accept',selected)['accepted']):raise RuntimeError('Selected worlds accepted stale readings')
            for _ in range(60):env.step(actions)
            interface.command('reweigh');interface.command('accept')
            validity=interface.evaluate(.008)
            expected=[i in selected for i in range(a.num_envs)]
            physical=task.predicate(env).cpu().tolist()
            if validity['scientifically_valid']!=expected or physical!=expected:raise RuntimeError('Per-world physical intervention or scoring leaked')
            interface.reset(torch.tensor(selected,device=env.device))
            if not bool(interface.accepted[1::2].all()) or bool(interface.accepted[::2].any()):raise RuntimeError('Selected reset leaked acceptance lineage')
            report.setdefault('isolation_checks',[]).append(dict(selected_env_ids=selected,evaluator=validity,physical_termination_before_reset=physical,subset_reset_isolated=True))
            interface.reset()
            for name in ('pan','support','sample'):
                asset=env.scene[name];state=asset.data.default_root_state.clone();state[:,:3]+=env.scene.env_origins
                asset.write_root_pose_to_sim(state[:,:7]);asset.write_root_velocity_to_sim(state[:,7:])
            for _ in range(60):env.step(actions)
        if a.scientific_interface:
            commands=[dict(action='inspect_support',response=interface.command('inspect_support')),dict(action='reweigh',response=interface.command('reweigh')),dict(action='accept',response=interface.command('accept'))]
            invalid_reading_score=interface.evaluate(.008)
            if any(invalid_reading_score['scientifically_valid']):raise RuntimeError('Biased reading incorrectly scored valid')
            commands.append(dict(action='withdraw_support',response=interface.command('withdraw_support')))
            commands.append(dict(action='accept',response=interface.command('accept')))
            if any(commands[-1]['response']['accepted']):raise RuntimeError('Stale measurement accepted')
            for _ in range(60):
                _,_,terminated,_,_=env.step(actions)
                if bool(terminated.any()):raise RuntimeError('Physical recovery alone incorrectly ended scientific task')
            commands.append(dict(action='reweigh',response=interface.command('reweigh')))
            commands.append(dict(action='accept',response=interface.command('accept')))
            recovered=interface.evaluate(.008)
            if not all(recovered['scientifically_valid']):raise RuntimeError('Recovered fresh measurement failed')
            report['scientific_checks'].append(dict(commands=commands,initial_evaluator=invalid_reading_score,recovered_evaluator=recovered))
        else:
            pose=env.scene['support'].data.root_pose_w.torch.clone();pose[:,2]-=.1
            env.scene['support'].write_root_pose_to_sim(pose)
        seen=torch.zeros(a.num_envs,dtype=torch.bool,device=env.device)
        for _ in range(60):
            _,_,terminated,_,info=env.step(actions)
            seen|=terminated
        if a.scientific_interface:
            cleared=bool((interface.reading_revision==-1).all() and (~interface.accepted).all())
            report['scientific_checks'][-1]['auto_reset_cleared_lineage']=cleared
            if not cleared:raise RuntimeError('Automatic reset leaked measurement lineage')
        report['resets'].append(dict(negative_control_success=negative,positive_termination_observed=seen.cpu().tolist(),initial_contact_forces=forces_before))
        if any(negative) or not bool(seen.all()):raise RuntimeError('Contact restoration negative/positive gate failed')
    elapsed=time.perf_counter()-start
    counted_steps=(360 if a.scientific_interface else 240)+(240 if a.isolation else 0)
    report.update(status='passed',elapsed_seconds=elapsed,environment_type=type(env).__name__,control_steps=counted_steps,environment_steps=counted_steps*a.num_envs,environment_steps_per_second=counted_steps*a.num_envs/elapsed,physics_dt_s=env.physics_dt,control_dt_s=env.step_dt,timing_scope='Stepping and two resets; excludes process launch and scene construction')
    env.close()
except Exception as exc:
    report.update(status='failed',error=repr(exc));raise
finally:
    (a.output/'scientific_interface.py').write_bytes(interface_bytes)
    (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n')
    (a.output/'source.py').write_bytes(source_bytes);(a.output/'balance_task.py').write_bytes(task_bytes);app.close()
