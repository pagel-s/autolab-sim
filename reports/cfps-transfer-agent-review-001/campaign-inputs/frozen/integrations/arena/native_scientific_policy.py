"""Public numeric reference policy through upstream Arena PolicyBase.

For the NativeScientificEnv Gym interface. This is a sensor-based reference,
not an LLM or learned manipulation policy. The complete native mobile scene is
still a process-owned backend, not an Arena ManagerBasedRLEnv registration.
"""
import torch
from isaaclab_arena.policy.policy_base import PolicyBase,PolicyCfg


class NativeScientificPolicy(PolicyBase):
    def __init__(self):
        super().__init__(PolicyCfg());self.actions=[];self.reset_events=[]

    def reset(self,env_ids=None):
        self.reset_events.append(None if env_ids is None else env_ids.cpu().tolist())

    def get_action(self,env,observation):
        mass,sensor,assay=observation['observed'].tolist()
        external=float(observation['measurements'][1])
        if not mass:
            code=1 if observation['last_result']==3 and not sensor else 2 if sensor and external>.005 else 0
        elif not sensor:code=1
        elif external>.005:code=2
        elif not assay or observation['domain']==1:code=3
        else:code=8
        self.actions.append(code)
        return torch.tensor(code,dtype=torch.int64)
