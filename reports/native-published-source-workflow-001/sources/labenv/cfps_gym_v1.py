"""Gymnasium interface to the pinned historical CFPS transfer task.

This is a scientific acquisition/decision environment, not reaction physics.
All337 choices remain selectable. Refusals and rereads consume a decision; only
new historical source acquisitions consume acquisition credits. No policy is
trained here and no independent biological preparation is generated.
"""
from dataclasses import dataclass
from copy import deepcopy
import json
from pathlib import Path
import string

import gymnasium as gym
from gymnasium import spaces

from .cfps_lysate_transfer_v1 import SOURCES,LysateTransferCampaign,TransferSources

ROOT=Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class TransferConfig:
    conditioning:str='AB'
    targets:tuple[str,str]=('PS','DH5')
    acquisition_budget:int=8
    decision_budget:int=14
    acquisition_cost:float=.01
    decision_cost:float=.001

    def __post_init__(self):
        import math
        if not isinstance(self.conditioning,str)or not isinstance(self.targets,(tuple,list))or not all(isinstance(t,str)for t in self.targets):
            raise ValueError('Explicit source context strings required')
        object.__setattr__(self,'targets',tuple(self.targets))
        if self.conditioning not in SOURCES or len(self.targets)!=2 or set(self.targets)!=set(SOURCES)-{self.conditioning}:
            raise ValueError('One conditioning and two other distinct source contexts required')
        if type(self.acquisition_budget)is not int or not 1<=self.acquisition_budget<=8:
            raise ValueError('Acquisition budget must be1..8')
        if type(self.decision_budget)is not int or not 1<=self.decision_budget<=24:
            raise ValueError('Decision budget must be1..24')
        if any(type(v)not in(int,float)or not math.isfinite(v)or not 0<=v<=1 for v in(self.acquisition_cost,self.decision_cost)):
            raise ValueError('Finite nonnegative costs up to1 required')


class CFPSLysateTransferEnv(gym.Env):
    """Text observation, discrete actions, acquired-data reward and exact ledger.

    Actors should receive only this interface's outputs. In-process Python and
    the publicly available historical dataset are not a filesystem sandbox.
    Reset seeds do not manufacture new source observations or random replicates.
    """
    metadata={'render_modes':['ansi']}

    def __init__(self,source_root=None,*,config=None,render_mode=None):
        super().__init__()
        if render_mode not in(None,'ansi'):
            raise ValueError('Only source-backed text rendering is available')
        self.config=config or TransferConfig()
        if not isinstance(self.config,TransferConfig):
            raise ValueError('Versioned TransferConfig required')
        self._sources=TransferSources(source_root or ROOT/'.cache/active_learning_cell_free')
        self.action_space=spaces.Discrete(337)
        self.observation_space=spaces.Dict({'public_json':spaces.Text(min_length=1,max_length=524288,charset=string.printable)})
        self.render_mode=render_mode
        self._campaign=None
        self._decisions=0
        self._done=True

    def _public(self):
        public=self._campaign.observe()
        public['gym_decision_budget']=dict(limit=self.config.decision_budget,spent=self._decisions,
            remaining=self.config.decision_budget-self._decisions)
        public['gym_action_encoding']=dict(controls='0,1: target_contexts[index]',
            acquire_recipe='2..223: recipe_index=(action-2)//2, context_index=(action-2)%2; sorted candidate_recipes order',
            analyze=224,recommend='225..335: candidate_recipes[action-225]',abstain=336,
            abstention_reason='Policy selected the explicit Gymnasium abstention action; no model-authored explanation is inferred.')
        public['gym_reward_contract']=dict(terminal_utility='Supported recommendation: acquired worst-target normalized mean. Abstention/unresolved:0.',
            acquisition_cost=self.config.acquisition_cost,decision_cost=self.config.decision_cost,
            hidden_catalog_oracle_used=False,independent_biological_replicates_created=False)
        raw=json.dumps(public,sort_keys=True,separators=(',',':'),ensure_ascii=True,allow_nan=False)
        value={'public_json':raw}
        if not self.observation_space.contains(value):
            raise ValueError('Complete released observation exceeds its declared space; no truncation is applied')
        return value

    def reset(self,*,seed=None,options=None):
        super().reset(seed=seed)
        if options not in(None,{}):
            raise ValueError('Configure the environment explicitly; reset does not change its task contract')
        c=self.config
        self._campaign=LysateTransferCampaign(self._sources,acquisition_budget=c.acquisition_budget,
            conditioning=c.conditioning,targets=c.targets)
        self._decisions=0;self._done=False
        return self._public(),dict(source_manifest_sha256=self._sources.manifest_sha256,
            provider='historical_source_acquisition',physical_execution=False,
            new_empirical_experiments=0,fresh_simulated_preparations=0,seed_changes_source_data=False)

    def step(self,action):
        if self._campaign is None or self._done:
            raise ValueError('Reset a fresh episode before stepping a terminated/truncated environment')
        if not self.action_space.contains(action):
            raise ValueError('Discrete action0..336 required')
        index=int(action)
        public=self._campaign.observe()
        ids=[r['recipe_id']for r in public['candidate_recipes']]
        if index<2:
            command=dict(action='acquire_controls',context=public['target_contexts'][index])
        elif index<224:
            offset=index-2
            command=dict(action='acquire_recipe',recipe_id=ids[offset//2],context=public['target_contexts'][offset%2])
        elif index==224:
            command=dict(action='analyze')
        elif index<336:
            command=dict(action='recommend',recipe_id=ids[index-225])
        else:
            command=dict(action='abstain',reason='Policy selected explicit Gymnasium abstention action336.')
        response=self._campaign.apply(command)
        self._decisions+=1
        terminated=self._campaign.final is not None
        truncated=not terminated and self._decisions>=self.config.decision_budget
        self._done=terminated or truncated
        utility=0.
        if terminated and self._campaign.final['kind']=='recommendation':
            utility=float(self._campaign.final['worst_target_normalized_mean'])
        components=dict(acquired_data_terminal_utility=utility,
            acquisition_cost=-self.config.acquisition_cost*response['new_acquisitions'],
            decision_cost=-self.config.decision_cost)
        info=dict(selected_action=index,executed_command=deepcopy(command),public_response=deepcopy(response),
            reward_components=components,remaining_decisions=self.config.decision_budget-self._decisions,
            stopped_for='policy_finalized'if terminated else'decision_budget_exhausted'if truncated else None,
            recorded_source_recommendation_completed=terminated and self._campaign.final['kind']=='recommendation',
            physical_execution=False,new_empirical_experiments=0,fresh_simulated_preparations=0,
            hidden_oracle_used_for_reward=False)
        return self._public(),float(sum(components.values())),terminated,truncated,info

    def render(self):
        if self._campaign is None:
            return 'Reset required. Historical CFPS transfer; no physical reaction.'
        p=self._campaign.observe()
        return f'CFPS {p["conditioning_context"]} → {p["target_contexts"]}; historical acquisitions {p["budget"]["spent"]}/{p["budget"]["limit"]}; decisions {self._decisions}/{self.config.decision_budget}; final={p["final"]}'
