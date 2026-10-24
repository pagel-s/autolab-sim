"""Training-only sparse rewards with explicit actual Torch/Warp readouts.

Version2 repairs native Warp root-view scalar extraction. The reward formula,
weights, ledger and actual SDK return audit remain unchanged from version1.

Does not change native physics, observations, termination or scientific choices.
It needs its own physical qualification before RL-readiness can be claimed.
"""
import math
import hashlib
import json
from pathlib import Path
import torch
import gymnasium as gym
from isaaclab.managers import ManagerTermBase,RewardTermCfg
from isaaclab.utils import configclass
from labenv.native_reward_contract_v1 import RewardLedger,WEIGHTS,terminal_assessment
from labenv.native_array_readback_v1 import tensor


class NativeScientificReward(ManagerTermBase):
 def __init__(self,cfg,env):
  super().__init__(cfg,env);self.ledger=RewardLedger(env.num_envs)
 def reset(self,env_ids=None):
  if env_ids is None:ids=list(range(self.num_envs))
  elif isinstance(env_ids,slice):ids=list(range(self.num_envs))[env_ids]
  else:ids=(torch.as_tensor(env_ids)if isinstance(env_ids,(list,tuple))else tensor(env_ids)).cpu().tolist()
  self.ledger.reset(ids)
 def __call__(self,env):
  workflow=env.furnished_workflow;now=int(env._sim_step_counter);dt=float(env.step_dt);active_mask=tensor(env.active_episode_mask)
  workflow.report['training_reward_compute_count']=workflow.report.get('training_reward_compute_count',0)+1
  values=[];receipts=[]
  for world,state in enumerate(workflow.states):
   events=workflow.report['worlds'][world]['events'];active=bool(active_mask[world])
   truth=float(tensor(workflow.sample.root_view.get_masses()).reshape(-1)[world])if state.get('done')else None
   assessment=terminal_assessment(state,events,truth,workflow.network,world);terminal=assessment['reward_class']
   attempts=len({e['job_id']for e in events if e.get('outcome')=='assay_submitted'})
   result=self.ledger.update(world,state['epoch'],now,dt,attempts,terminal,active)
   rate=result['total']/dt;values.append(rate)
   receipt=dict(world=world,epoch=state['epoch'],step=now,components=result,terminal_assessment=assessment,raw_rate=rate,dt_s=dt,expected_sdk_reward=result['total'],scope='Training-only evaluator reward; never a scientific-agent observation')
   receipts.append(receipt)
   if result['terminal']or result['assay_cost']:
    workflow.report.setdefault('training_reward_events',[]).append(receipt)
  workflow.report['training_reward_weights']=dict(WEIGHTS)
  workflow.report['training_reward_last']=receipts
  return torch.tensor(values,device=env.device,dtype=torch.float32)


@configclass
class NativeScientificRewardsCfg:
 experiment_utility=RewardTermCfg(func=NativeScientificReward,weight=1.)


def configure_rewards(cfg):
 existing=getattr(cfg,'rewards',None)
 if existing is not None and any(isinstance(v,RewardTermCfg)for v in vars(existing).values()):raise ValueError('Explicit merge required before replacing existing reward terms')
 cfg.rewards=NativeScientificRewardsCfg();return cfg


class RewardReturnAudit(gym.Wrapper):
 """Observe every actual returned reward; never step twice or replace a value."""
 def __init__(self,env):
  super().__init__(env)
  self._reward_path=Path(env.unwrapped.furnished_workflow.output)/'training-rewards.jsonl'
  self._reward_stream=self._reward_path.open('xb');self._reward_sha=hashlib.sha256();self._reward_rows=0
 def close(self):
  try:self._reward_stream.close()
  finally:super().close()
 def step(self,action):
  base=self.unwrapped;report=base.furnished_workflow.report
  before_count=report.get('training_reward_compute_count',0);before_step=int(base._sim_step_counter)
  before_epochs=[state['epoch']for state in base.furnished_workflow.states]
  active_before=tensor(base.active_episode_mask).detach().cpu().tolist()
  result=super().step(action)
  returned=tensor(result[1]).cpu().reshape(-1).tolist();expected=report.get('training_reward_last',[])
  audit=report.setdefault('training_reward_sdk_audit',dict(steps=0,all_actual_returns_match=True,world_totals=[0.]*len(returned),event_returns=[]))
  audit['steps']+=1;errors=[];step_rows=[]
  compute_delta=report.get('training_reward_compute_count',0)-before_count
  if compute_delta!=1 or int(base._sim_step_counter)-before_step!=int(base.cfg.decimation):errors.append('Expected one reward computation per ordinary upstream native environment step')
  if len(returned)!=len(expected):errors.append('Actual SDK reward shape differs from the native reward receipt')
  for world,(actual,row)in enumerate(zip(returned,expected)):
   matches=(row['world']==world and row['epoch']==before_epochs[world]and row['step']==int(base._sim_step_counter)
            and row['dt_s']==float(base.step_dt)and math.isfinite(actual)and math.isclose(actual,row['expected_sdk_reward'],rel_tol=1e-6,abs_tol=1e-9))
   if math.isfinite(actual):audit['world_totals'][world]+=actual
   else:errors.append('Nonfinite actual SDK reward')
   safe_actual=actual if math.isfinite(actual)else dict(nonfinite=repr(actual))
   if row['components']['terminal']or row['components']['assay_cost']:
    audit['event_returns'].append(dict(world=world,epoch=row['epoch'],step=row['step'],actual_returned_reward=safe_actual,expected_reward=row['expected_sdk_reward']))
   step_rows.append(dict(world=world,epoch=row['epoch'],step=row['step'],actual_returned_reward=safe_actual,expected_reward=row['expected_sdk_reward'],components=row['components'],dt_s=row['dt_s'],terminal_assessment=row['terminal_assessment']))
   if not matches:errors.append('Actual RewardManager dt-scaled payout or world/epoch differs from the declared components')
  entry=dict(step=int(base._sim_step_counter),step_before=before_step,compute_count_delta=compute_delta,active_before=active_before,
             actual_rewards=[v if math.isfinite(v)else dict(nonfinite=repr(v))for v in returned],rows=step_rows,integrity_errors=errors)
  raw=(json.dumps(entry,separators=(',',':'),allow_nan=False)+'\n').encode()
  self._reward_stream.write(raw);self._reward_stream.flush();self._reward_sha.update(raw);self._reward_rows+=1
  audit['step_returns_artifact']=dict(path=self._reward_path.name,sha256=self._reward_sha.hexdigest(),rows=self._reward_rows)
  audit['all_actual_returns_match']=audit['all_actual_returns_match']and not errors
  if errors:
   report['training_reward_integrity_error']=errors
   raise RuntimeError('; '.join(errors))
  return result
