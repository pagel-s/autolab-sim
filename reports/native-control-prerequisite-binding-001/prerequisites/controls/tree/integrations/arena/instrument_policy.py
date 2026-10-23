"""Transparent reference policy through upstream Arena PolicyBase (not an LLM)."""
import torch
from isaaclab_arena.policy.policy_base import PolicyBase,PolicyCfg
class ScientificInstrumentPolicy(PolicyBase):
 def __init__(self):
  super().__init__(PolicyCfg());self.commands={str(i):0 for i in range(5)};self.reset_events=[]
 def reset(self,env_ids=None):self.reset_events.append(None if env_ids is None else env_ids.cpu().tolist())
 def get_action(self,env,observation):
  public=observation['policy']['instrument'];pan,external,speed,mass,fresh,accepted,ready=public.unbind(dim=-1)
  actions=torch.zeros((env.unwrapped.num_envs,1),device=env.unwrapped.device)
  still=(speed<.001)&(ready>.5)
  withdraw=(external>.001)&still
  reweigh=(external<=.001)&still&(pan>0)&((fresh<.5)|(mass<=0))
  accept=(external<=.001)&still&(fresh>.5)&(mass>0)&(accepted<.5)
  actions[withdraw,0]=2;actions[reweigh,0]=3;actions[accept,0]=4
  for i in range(5):self.commands[str(i)]+=int((actions[:,0]==i).sum())
  return actions
