"""GPU-cloned physical arm rollouts; a controller qualification, not a lab workflow.

Native Isaac Lab 3 runtime supplied by pinned Arena checkout. Gravity remains
active. All environments execute independently authored bounded joint paths.
No sample grasping, model decisions, collision planning or scientific outcomes.
"""
import argparse,json,time,sys
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--num-envs',type=int,default=4);p.add_argument('--output',type=Path,required=True);a=p.parse_args()
a.output.mkdir(parents=True,exist_ok=False)
from isaaclab.app import AppLauncher
launcher=AppLauncher(headless=True);app=launcher.app
report=dict(status='running',num_envs=a.num_envs,scope=__doc__,phases=[])
try:
 import torch
 import isaaclab.sim as sim_utils
 from isaaclab.assets import AssetBaseCfg
 from isaaclab.scene import InteractiveScene,InteractiveSceneCfg
 from isaaclab.utils import configclass
 from isaaclab_assets.robots.franka import FRANKA_PANDA_CFG
 @configclass
 class ArmScene(InteractiveSceneCfg):
  ground=AssetBaseCfg(prim_path='/World/Ground',spawn=sim_utils.GroundPlaneCfg())
  robot=FRANKA_PANDA_CFG.replace(prim_path='{ENV_REGEX_NS}/Robot')
 cfg=ArmScene(num_envs=a.num_envs,env_spacing=2.5)
 for actuator in cfg.robot.actuators.values():
  if 'panda_finger' not in actuator.joint_names_expr[0]:actuator.stiffness=800.;actuator.damping=40.
 sim=sim_utils.SimulationContext(sim_utils.SimulationCfg(dt=1/240,device='cuda:0'))
 scene=InteractiveScene(cfg);sim.reset();robot=scene['robot'];dt=sim.get_physics_dt()
 joint_ids,_=robot.find_joints('panda_joint[1-7]')
 base=robot.data.default_joint_pos.torch.clone();vel=robot.data.default_joint_vel.torch.clone()
 report['asset']=cfg.robot.spawn.usd_path;report['gravity_enabled']=not cfg.robot.spawn.rigid_props.disable_gravity
 started=time.perf_counter();steps=0
 for reset in range(2):
  robot.write_joint_position_to_sim_index(position=base);robot.write_joint_velocity_to_sim_index(velocity=vel);scene.reset()
  previous=base.clone()
  for phase,offset in enumerate((.15,-.15,0.)):
   target=base.clone();target[:,joint_ids[0]]+=offset*torch.linspace(.75,1.25,a.num_envs,device=sim.device)
   for step in range(720):
    t=min(1.,(step+1)/480);t=t*t*(3-2*t)
    robot.set_joint_position_target_index(target=previous+(target-previous)*t)
    scene.write_data_to_sim();sim.step(render=False);scene.update(dt);steps+=1
   error=torch.abs(robot.data.joint_pos.torch[:,joint_ids]-target[:,joint_ids]).max(dim=1).values
   report['phases'].append(dict(reset=reset,phase=phase,max_joint_errors_rad=error.cpu().tolist()))
   if not bool(torch.isfinite(error).all()) or bool((error>.04).any()):raise RuntimeError('Joint trajectory tracking exceeded 0.04 radians')
   previous=target
 elapsed=time.perf_counter()-started
 report.update(status='passed',steps=steps,elapsed_seconds=elapsed,environment_steps_per_second=steps*a.num_envs/elapsed,timing_scope='Two resets and joint rollouts, excluding startup and scene load')
except Exception as exc:report.update(status='failed',error=repr(exc));raise
finally:
 (a.output/'source.py').write_bytes(Path(__file__).read_bytes());(a.output/'qualification.json').write_text(json.dumps(report,indent=2)+'\n');app.close()
