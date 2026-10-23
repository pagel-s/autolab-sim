"""Qualify native action terms, independent worlds and upstream policy rollout."""
import argparse,json,sys,hashlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--num-envs',type=int,default=16);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
paths=[Path(__file__),*(ROOT/'integrations/arena'/n for n in ('instrument_actions.py','instrument_policy.py','balance_task.py','scientific_interface.py'))]
for path in paths:(a.output/path.name).write_bytes(path.read_bytes())
report=dict(status='running',scope=__doc__,num_envs=a.num_envs,source_sha256={str(x.relative_to(ROOT)):hashlib.sha256(x.read_bytes()).hexdigest() for x in paths},limitations=['High-level instrument actions with kinematic support actuator, not robot motor actions.','Transparent sensor-based reference policy; not LLM reasoning or a learned policy.','Alternating authored clear/shared support worlds, not an empirical uncertainty distribution.'])
from isaaclab.app import AppLauncher
launcher=AppLauncher(headless=True);app=launcher.app
try:
 import torch
 import isaaclab.sim as sim
 from isaaclab.assets import RigidObjectCfg
 from isaaclab.sensors import ContactSensorCfg
 from isaaclab.managers import EventTermCfg
 from isaaclab.utils import configclass
 from isaaclab_arena.scene.scene import Scene
 from isaaclab_arena.environments.isaaclab_arena_environment import IsaacLabArenaEnvironment
 from isaaclab_arena.environments.arena_env_builder import ArenaEnvBuilder
 from isaaclab_arena.environments.arena_env_builder_cfg import ArenaEnvBuilderCfg
 from isaaclab_arena.evaluation.policy_runner import rollout_policy
 from isaaclab_arena.metrics.metrics_logger import metrics_to_plain_python_types
 from integrations.arena.balance_task import BalanceSupportTask
 from integrations.arena.instrument_actions import InstrumentActionsCfg,InstrumentObservationsCfg
 from integrations.arena.instrument_policy import ScientificInstrumentPolicy
 @configclass
 class Fixture:
  pan=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Pan',spawn=sim.CuboidCfg(size=(.045,.08,.02),rigid_props=sim.RigidBodyPropertiesCfg(kinematic_enabled=True),collision_props=sim.CollisionPropertiesCfg(),mass_props=sim.MassPropertiesCfg(mass=1.)),init_state=RigidObjectCfg.InitialStateCfg(pos=(-.0225,0,.01)))
  support=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Support',spawn=sim.CuboidCfg(size=(.025,.08,.02),rigid_props=sim.RigidBodyPropertiesCfg(kinematic_enabled=True),collision_props=sim.CollisionPropertiesCfg(),mass_props=sim.MassPropertiesCfg(mass=1.)),init_state=RigidObjectCfg.InitialStateCfg(pos=(.0125,0,.01)))
  sample=RigidObjectCfg(prim_path='{ENV_REGEX_NS}/Sample',spawn=sim.CuboidCfg(size=(.06,.04,.02),activate_contact_sensors=True,rigid_props=sim.RigidBodyPropertiesCfg(),collision_props=sim.CollisionPropertiesCfg(),mass_props=sim.MassPropertiesCfg(mass=.008)),init_state=RigidObjectCfg.InitialStateCfg(pos=(-.01,0,.0305)))
  sample_contact=ContactSensorCfg(prim_path='{ENV_REGEX_NS}/Sample',update_period=0.,filter_prim_paths_expr=['{ENV_REGEX_NS}/Pan','{ENV_REGEX_NS}/Support'])
 reset_audit=[]
 def reset_fixture(env,env_ids):
  if env_ids is None:env_ids=torch.arange(env.num_envs,device=env.device)
  for name in ('pan','support','sample'):
   asset=env.scene[name];state=asset.data.default_root_state[env_ids].clone();state[:,:3]+=env.scene.env_origins[env_ids]
   if name=='support':state[env_ids%2==1,2]-=.1
   asset.write_root_pose_to_sim(state[:,:7],env_ids=env_ids);asset.write_root_velocity_to_sim(state[:,7:],env_ids=env_ids)
  reset_audit.append(env_ids.cpu().tolist())
 @configclass
 class ResetEvents:
  fixture=EventTermCfg(func=reset_fixture,mode='reset')
 def configure(cfg):cfg.actions=InstrumentActionsCfg();cfg.observations=InstrumentObservationsCfg();return cfg
 task=BalanceSupportTask(Fixture(),ResetEvents(),episode_length_s=10.,require_acceptance=True)
 definition=IsaacLabArenaEnvironment(name='autolab_instrument_policy_qualification',scene=Scene(assets=[]),task=task,env_cfg_callback=configure)
 env=ArenaEnvBuilder(definition,ArenaEnvBuilderCfg(num_envs=a.num_envs,env_spacing=2.,solve_relations=False)).make_registered()
 policy=ScientificInstrumentPolicy();metrics=rollout_policy(env,policy,num_steps=None,num_episodes=2*a.num_envs)
 plain=metrics_to_plain_python_types(metrics)
 report.update(metrics=plain,completed_episodes=int(env.unwrapped.completed_episode_count),commands=policy.commands,policy_reset_events=policy.reset_events,physical_reset_events=reset_audit,action_space=str(env.action_space))
 if report['completed_episodes']!=2*a.num_envs:raise RuntimeError('Expected two episodes per world')
 if not all(policy.commands[str(i)]>0 for i in (2,3,4)):raise RuntimeError('Instrument actions were not all exercised')
 # Native success metrics remain explicit; no success inference from process exit.
 if plain.get('num_episodes')!=2*a.num_envs or plain.get('success_rate')!=1.:raise RuntimeError('Native Arena scientific success metric failed')
 if len(reset_audit)<3:raise RuntimeError('Physical fixture resets were not exercised')
 report['status']='passed';env.close()
except Exception as exc:report.update(status='failed',error=repr(exc));raise
finally:
 (a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');app.close()
