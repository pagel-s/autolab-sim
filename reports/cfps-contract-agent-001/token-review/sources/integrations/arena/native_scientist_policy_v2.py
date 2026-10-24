"""Real local scientific decisions through the qualified native skill interface.

Single-world decision-stepped policy: native physics is held during HTTP calls
at released action boundaries. All robot/PhysX access stays on the simulation
thread. No scripted delivery, diagnosis, repair or final action is inserted.
"""
from copy import deepcopy
import torch
from isaaclab_arena.policy.policy_base import PolicyBase,PolicyCfg
from integrations.arena.furnished_interactive_workflow_v3 import configuration
from labenv.native_scientist_actor_v1 import NativeScientistActor,TASK
from labenv.quantized_cpu_inference import NativeCPUModel


class NativeScientistPolicy(PolicyBase):
 def __init__(self,root,output,service,guard):
  super().__init__(PolicyCfg());self.pending=None;self.starts=[];self.resets=[]
  self.actor=NativeScientistActor(NativeCPUModel(service,output/'model-wire',root=root,guard=guard,timeout=1800),output/'actor.json',task=TASK)
 def reset(self,env_ids=None):
  self.resets.append(None if env_ids is None else env_ids.cpu().tolist())
 def context(self,base):
  workflow=base.furnished_workflow
  return dict(world=0,event_count=len(workflow.report['worlds'][0]['events']),step=int(base._sim_step_counter),observation=deepcopy(workflow.observe(0)))
 def acknowledge(self,base):
  if self.pending is None:return
  decision,start=self.pending;row=self.actor.record['decisions'][decision];workflow=base.furnished_workflow
  new=workflow.report['scientific_actions'][start:]
  if row['choice']==0:
   if new:raise RuntimeError('Idle model choice inserted a scientific request')
   actual=base.action_manager.get_term('laboratory').raw_actions.detach().cpu().tolist()
   if actual!=[[0.]]:raise RuntimeError('Idle model choice differs from actual native action buffer')
   receipt=dict(world=0,epoch=row['epoch'],code=0,status='idle',step=int(base._sim_step_counter),event_count=row['event_count'],native_action_buffer=actual)
  else:
   if len(new)!=1:raise RuntimeError('Model choice must deliver exactly one native request')
   receipt=deepcopy(new[0])
   if receipt['observation']!=row['observation']or receipt['event_count']!=row['event_count']:raise RuntimeError('Native request received different public evidence')
  self.actor.delivered(decision,receipt);self.pending=None
 def get_action(self,env,observation):
  base=env.unwrapped
  if base.num_envs!=1:raise RuntimeError('Bounded native scientist policy owns exactly one laboratory')
  self.acknowledge(base);action=torch.zeros((1,1),device=base.device)
  if not bool(base.active_episode_mask[0]):return action
  context=self.context(base);public=context['observation']
  if public['terminal']or not (public['ready_to_start']or public['awaiting_action']):return action
  choice=self.actor.choose(context,lambda:self.context(base))
  index=len(self.actor.record['decisions'])-1
  self.pending=(index,len(base.furnished_workflow.report['scientific_actions']));action[0,0]=choice
  if choice==1:self.starts.append(dict(step=int(base._sim_step_counter),worlds=[0],request_id=self.actor.record['decisions'][index]['request_id']))
  return action
 def finish(self,base,status):
  self.acknowledge(base);self.actor.finish(status)
