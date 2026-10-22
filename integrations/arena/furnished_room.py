"""Full-room external Gym bridge for upstream Arena rollout_policy.

Native GPU physics stays in its owned process. This uses the actual policy runner,
PolicyBase and metric schemas, not an Arena ManagerBasedRLEnv/action-manager scene
registration, learned motor policy or simultaneous policy-step scheduling.
"""
from copy import deepcopy
import numpy as np
import torch

from isaaclab_arena.metrics.metric_data import MetricData,MetricsDataCollection
from isaaclab_arena.metrics.metric_term_cfg import MetricTermCfg
from isaaclab_arena.policy.policy_base import PolicyBase,PolicyCfg
from labenv.room_gym import ConcurrentRoomBatch
from labenv.room_gym_policy import reference_action
from labenv.policy_trace import PolicyTrace


def mean_terminal_values(values):return float(np.mean(values)) if values else 0.


class ArenaRoomBatch(ConcurrentRoomBatch):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,**kwargs);self.cfg.metrics='native_terminal_evaluation'

    @property
    def reset_env_ids(self):return torch.from_numpy(self.reset_world_ids)

    def step(self,actions):
        if isinstance(actions,torch.Tensor):actions=actions.detach().cpu().numpy()
        return super().step(actions)

    def compute_metrics(self):
        metrics=self.terminal_metrics();entries={}
        fields=dict(success_rate=lambda v:v['reward']>0,operational_success_rate=lambda v:v['operational_success']is True,
            scientific_valid_rate=lambda v:v['scientifically_valid']is True,scientific_invalid_rate=lambda v:v['scientifically_valid']is False,
            unscored_rate=lambda v:v['scientifically_valid']is None)
        for name,fn in fields.items():
            recorded=[np.asarray(float(fn(v))) for v in self._terminals]
            entries[name]=MetricData(term_name=name,term_cfg=MetricTermCfg(compute_metric_func=mean_terminal_values,recorder_term_name='native_terminal_evaluations'),
                recorded_data=recorded,metric_value=metrics[name])
        return MetricsDataCollection(num_episodes=self.completed_episode_count,metric_data_entries=entries)


class FurnishedRoomReferencePolicy(PolicyBase):
    def __init__(self,*,refusal_control=True,output=None):
        super().__init__(PolicyCfg());self.refusal_control=refusal_control;self.trace=PolicyTrace(output)
        self.decisions=self.trace.decisions;self.reset_events=self.trace.reset_events

    def reset(self,env_ids=None):self.trace.reset(None if env_ids is None else env_ids.cpu().tolist())

    def get_action(self,env,observation):
        batch=env.unwrapped;actions=[];rows=[]
        for i in range(batch.num_envs):
            if not observation['active'][i]:actions.append(0);continue
            own={k:v[i] for k,v in observation.items() if k!='active'}
            action=batch.contract['actions'].index(dict(action='accept_result')) if self.refusal_control and i==0 and own['progress'][0]==0 else reference_action(own,batch.contract)
            actions.append(action);rows.append(dict(world=i,epoch=int(own['progress'][0]),action=action,command=deepcopy(batch.contract['actions'][action])))
        self.trace.select(rows)
        return torch.tensor(actions,dtype=torch.int64).reshape(batch.num_envs,1)
