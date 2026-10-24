"""Gymnasium scientific-skill environment backed by an owned native GPU world.

Actions have stationary meanings, including unsafe loads and premature acceptance.
Device freshness is not scientific validity. Physics/transport use privileged
reference skills; this interface does not train low-level robot manipulation.
"""
from copy import deepcopy
import gymnasium as gym
import numpy as np

ACTIONS=(dict(action='weigh'),dict(action='inspect_support'),dict(action='withdraw_support'),
         dict(action='elastic_test',force_N=-30.),dict(action='elastic_test',force_N=-100.),
         dict(action='elastic_test',force_N=-1000.),dict(action='elastic_test',force_N=-10000.),
         dict(action='elastic_test',force_N=-50000.),dict(action='accept_result'))
# Opt-in expansion preserves every existing stationary ID and old policy space.
RECOVERY_ACTIONS=(*ACTIONS,dict(action='recenter_on_balance'))


def command_for_action(action,*,recovery=False):
    actions=RECOVERY_ACTIONS if recovery else ACTIONS
    if isinstance(action,(bool,np.bool_)) or not isinstance(action,(int,np.integer)) or not 0<=action<len(actions):
        raise ValueError('One integer stationary scientific action id required')
    return deepcopy(actions[int(action)])


def encode_observation(public):
    rows=public['observations'];state=next(o for o in rows if o['type']=='instrument_state')
    episode=next(o for o in rows if o['type']=='episode');revision=state['support_revision']
    balances=[o for o in rows if o['type']=='balance'];assays=[o for o in rows if o['type']=='assay']
    sensors=[o for o in rows if o['type']=='external_support_sensor' and o['revision']==revision]
    present=[bool(balances) and state['mass_current'],bool(sensors),bool(assays) and state['assay_current']]
    measurements=[balances[-1]['mass_kg'] if present[0] else 0.,sensors[-1]['force_N'] if present[1] else 0.,assays[-1]['energy_J'] if present[2] else 0.]
    domain=assays[-1]['numerical_model_domain']['within_declared_domain'] if present[2] else None
    outcomes=[o for o in rows if o['type']=='command_result']
    last={'completed':1,'refused':2,'measurement_refused':3,'no_effect':4}.get(outcomes[-1]['status'],0) if outcomes else 0
    used=len(public['commands']);budget=episode['command_budget']
    return dict(measurements=np.asarray(measurements,dtype=np.float64),observed=np.asarray(present,dtype=np.int8),
        domain=0 if domain is None else 2 if domain else 1,
        progress=np.asarray([episode['epoch'],used,max(0,budget-used),revision],dtype=np.int32),last_result=last)


class NativeScientificEnv(gym.Env):
    metadata={'render_modes':[]}

    def __init__(self,client,*,recovery=False):
        super().__init__();self.client=client;self.closed=False;self.device='cpu'
        if type(recovery)is not bool:raise ValueError('Recovery action set is an explicit boolean option')
        self.recovery=recovery;self.actions=RECOVERY_ACTIONS if recovery else ACTIONS
        self.action_schema='native-science-actions-2-regrasp' if recovery else 'native-science-actions-1'
        self.action_space=gym.spaces.Discrete(len(self.actions))
        self.observation_space=gym.spaces.Dict(dict(
            measurements=gym.spaces.Box(-np.inf,np.inf,shape=(3,),dtype=np.float64),
            observed=gym.spaces.MultiBinary(3),domain=gym.spaces.Discrete(3),
            progress=gym.spaces.Box(0,np.iinfo(np.int32).max,shape=(4,),dtype=np.int32),
            last_result=gym.spaces.Discrete(5)))

    def reset(self,*,seed=None,options=None):
        if self.closed:raise ValueError('World client is closed')
        if options:raise ValueError('Physical cases are frozen when the owning session starts')
        # Gym RNG initialization does not reauthor the already frozen physical case.
        super().reset(seed=seed)
        public,info=self.client.reset();obs=encode_observation(public)
        if not self.observation_space.contains(obs):raise RuntimeError('Public sensor encoding outside declared space')
        return obs,{**info,'public_observation':public,'seed_scope':'Gym RNG only; physical cases remain frozen session inputs'}

    def step(self,action):
        if self.closed:raise ValueError('World client is closed')
        public,reward,terminated,truncated,info=self.client.step(command_for_action(action,recovery=self.recovery))
        obs=encode_observation(public)
        if not self.observation_space.contains(obs):raise RuntimeError('Public sensor encoding outside declared space')
        return obs,reward,terminated,truncated,{**info,'public_observation':public}

    def close(self):
        # The owning session alone controls shared process/GPU lifetime.
        self.closed=True
