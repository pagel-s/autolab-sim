"""Public Gym skills and concurrent episode scheduling for complete furnished labs.

The owner provisions native worlds/cases before this adapter attaches. Resets and
commands go through each world's existing client; closing an adapter never stops
the shared simulator. No command is masked or repaired for active episodes.
"""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
import json
import math
from pathlib import Path
from threading import Lock
from types import SimpleNamespace

import gymnasium as gym
from gymnasium.vector import AutoresetMode,VectorEnv
from gymnasium.vector.utils import batch_space
import numpy as np

from .native_control_audit import contains_private_fields
from .native_gym import encode_observation


def action_contract(ports):
    if not isinstance(ports,(list,tuple)) or not ports or any(not isinstance(p,str) or not p for p in ports) or len(set(ports))!=len(ports):
        raise ValueError('Unique public laboratory ports required')
    ports=sorted(ports)
    actions=[dict(action=a) for a in ('weigh','inspect_support','withdraw_support','accept_result')]
    actions += [dict(action='spatial_compression',strain=s) for s in (.05,.08,.25)]
    actions += [dict(action='move_sample',destination=p) for p in ports]
    return dict(schema_version='native-room-gym-actions-1',ports=ports,actions=actions)


def room_observation(public,contract):
    if contains_private_fields(public):raise ValueError('Private evaluator data cannot enter room Gym observations')
    encoded=encode_observation(public);location=next(o for o in public['observations'] if o['type']=='sample_location')
    if not np.isfinite(encoded['measurements']).all():raise ValueError('Only finite observed instrument values may enter Gym features')
    station=location.get('station')
    if station is not None and station not in contract['ports']:raise ValueError('Observed station outside public port contract')
    encoded['location']=0 if station is None else 1+contract['ports'].index(station)
    encoded['custody']={'not_observed':0,'instrument':1,'robot':2}[location['custody']]
    return encoded


class NativeRoomEnv(gym.Env):
    metadata={'render_modes':[]}

    def __init__(self,client,ports):
        super().__init__();self.client=client;self.closed=False;self.device='cpu';self.contract=action_contract(ports);self.public_observation=None
        self.action_space=gym.spaces.Discrete(len(self.contract['actions']))
        self.observation_space=gym.spaces.Dict(dict(measurements=gym.spaces.Box(-np.inf,np.inf,shape=(3,),dtype=np.float64),
            observed=gym.spaces.MultiBinary(3),domain=gym.spaces.Discrete(3),progress=gym.spaces.Box(0,np.iinfo(np.int32).max,shape=(4,),dtype=np.int32),
            last_result=gym.spaces.Discrete(5),location=gym.spaces.Discrete(len(self.contract['ports'])+1),custody=gym.spaces.Discrete(3)))

    def command(self,action):
        if isinstance(action,(bool,np.bool_)) or not isinstance(action,(int,np.integer)) or not self.action_space.contains(action):raise ValueError('Stationary integer room action required')
        return deepcopy(self.contract['actions'][int(action)])

    def encode(self,public):
        value=room_observation(public,self.contract)
        if not self.observation_space.contains(value):raise RuntimeError('Public room observation outside declared Gym space')
        return value

    def reset(self,*,seed=None,options=None):
        if self.closed:raise ValueError('Room adapter is closed')
        if options:raise ValueError('Layout/cases are frozen by the native session owner')
        super().reset(seed=seed);public,info=self.client.reset();encoded=self.encode(public);self.public_observation=deepcopy(public)
        return encoded,{**info,'public_observation':public,'seed_scope':'Gym RNG only; no physical case or layout is reauthored'}

    def step(self,action):
        if self.closed:raise ValueError('Room adapter is closed')
        public,reward,terminated,truncated,info=self.client.step(self.command(action))
        encoded=self.encode(public);self.public_observation=deepcopy(public)
        return encoded,reward,terminated,truncated,{**info,'public_observation':public}

    def close(self):self.closed=True


class ConcurrentRoomBatch(VectorEnv):
    """Barrier at policy steps; each room resets independently inside its worker.

    The provisioned episode capacity is exact, not silently changed by a runner.
    Completed rooms remain inactive and receive no further device commands.
    Terminal evaluations are evaluation/metrics data, never observation features.
    """
    metadata={'render_modes':[],'autoreset_mode':AutoresetMode.SAME_STEP}

    def __init__(self,environments,episodes_per_world,*,output=None):
        super().__init__()
        if not environments or type(episodes_per_world)is not int or episodes_per_world<1:raise ValueError('Rooms and positive fixed episode capacity required')
        if any(e.contract!=environments[0].contract for e in environments):raise ValueError('Common public action semantics required across room layouts')
        self.envs=list(environments);self.num_envs=len(self.envs);self.episodes_per_world=episodes_per_world;self.device='cpu'
        self.contract=deepcopy(self.envs[0].contract);self.single_action_space=self.envs[0].action_space;self.single_observation_space=self.envs[0].observation_space
        self._sensor_keys=tuple(self.single_observation_space.spaces)
        self.single_observation_space=gym.spaces.Dict({**self.single_observation_space.spaces,'active':gym.spaces.Discrete(2)})
        self.action_space=batch_space(self.single_action_space,self.num_envs);self.observation_space=batch_space(self.single_observation_space,self.num_envs)
        self.cfg=SimpleNamespace(metrics=None);self.closed=False
        self.output=Path(output) if output else None;self._lock=Lock();self._pool=ThreadPoolExecutor(max_workers=self.num_envs)
        self._initialized=False;self._closed=False;self._observations=[None]*self.num_envs;self._active=[False]*self.num_envs
        self._counts=[0]*self.num_envs;self._terminals=[];self._events=[];self._steps=0;self.reset_world_ids=np.empty(0,dtype=np.int64)

    @property
    def completed_episode_count(self):return len(self._terminals)

    def configure_episode_limit(self,total):
        if self._initialized or type(total)is not int or total!=self.num_envs*self.episodes_per_world:
            raise ValueError('Runner limit must match the preprovisioned native episode capacity before reset')

    def get_language_instruction(self):return 'Measure trustworthy recoverable elastic strain energy per specimen mass at 8% compression, then archive. Operational completion and scientific validity are separate.'

    def _record(self,event):
        with self._lock:
            self._events.append(deepcopy(event))
            if self.output:
                report=dict(schema_version='native-room-batch-1',contract=self.contract,num_worlds=self.num_envs,episodes_per_world=self.episodes_per_world,
                    events=self._events,terminal_evaluations=self._terminals,scope=__doc__)
                tmp=self.output.with_suffix('.tmp');tmp.write_text(json.dumps(report,indent=2)+'\n');tmp.replace(self.output)

    def _terminal(self,world,info,*,origin,result=None):
        value=info['terminal_evaluation']
        if (type(value.get('world'))is not int or value['world']!=world or type(value.get('epoch'))is not int or value['epoch']!=self._counts[world]
                or self._counts[world]>=self.episodes_per_world):raise ValueError('Cross-world/epoch terminal evaluation')
        if (type(value.get('reward'))not in(int,float) or not math.isfinite(value['reward']) or any(type(value.get(k))is not bool for k in ('terminated','truncated','operational_success'))
                or 'scientifically_valid'not in value or value.get('scientifically_valid')is not None and type(value['scientifically_valid'])is not bool
                or value['terminated']==value['truncated']):raise ValueError('Explicit finite terminal reward and outcome flags required')
        if result is not None and result!=(value['reward'],value['terminated'],value['truncated']):raise ValueError('Returned reward/termination differs from native evaluation')
        with self._lock:
            self._counts[world]+=1;self._terminals.append(deepcopy(value))
        self._record(dict(kind='terminal',world=world,epoch=value['epoch'],origin=origin))

    def _reset_world(self,world):
        resets=[];info={}
        while self._counts[world]<self.episodes_per_world:
            observation,info=self.envs[world].reset();self._observations[world]=observation
            epoch=int(observation['progress'][0])
            if epoch!=self._counts[world] or type(info['public_observation'].get('id'))is not int or info['public_observation']['id']!=world:raise ValueError('Native reset returned another world epoch')
            self._record(dict(kind='reset',world=world,epoch=epoch,public_observation=info['public_observation']))
            if epoch>0:resets.append(world)
            if 'terminal_evaluation'not in info:
                self._active[world]=True;return resets,info
            self._terminal(world,info,origin='terminal_before_action')
        self._active[world]=False;return resets,info

    def _batch(self):
        value={key:np.stack([np.asarray(obs[key]) for obs in self._observations]) for key in self._sensor_keys}
        value['active']=np.asarray(self._active,dtype=np.int64)
        if not self.observation_space.contains(value):raise RuntimeError('Batched public observations outside declared Gym space')
        return value

    def _add_info(self,vector_infos,env_info,env_num):
        # Gym chooses array dtype from the first world. A later None must not
        # become False (invalid science) or NaN (an invented numeric value).
        # Its recursive dictionary handling calls this method for nested fields.
        for key,value in env_info.items():
            existing=vector_infos.get(key)
            if value is None and isinstance(existing,np.ndarray) and existing.dtype!=object:
                vector_infos[key]=existing.astype(object)
        return super()._add_info(vector_infos,env_info,env_num)

    def reset(self,*,seed=None,options=None):
        if self._closed or self._initialized:raise ValueError('Initial batch reset is single-use; native per-world resets are automatic at terminal boundaries')
        if options:raise ValueError('Native cases/layouts cannot be changed through batch reset')
        super().reset(seed=seed);self._initialized=True
        results=[f.result() for f in [self._pool.submit(self._reset_world,i) for i in range(self.num_envs)]]
        self.reset_world_ids=np.asarray(sorted(set(i for ids,_ in results for i in ids)),dtype=np.int64)
        infos={}
        for i,(_,info) in enumerate(results):infos=self._add_info(infos,info,i)
        return self._batch(),infos

    def step(self,actions):
        if self._closed or not self._initialized:raise ValueError('Reset an open batch before stepping')
        values=np.asarray(actions)
        if values.shape==(self.num_envs,1):values=values[:,0]
        if values.shape!=(self.num_envs,) or values.dtype.kind not in 'iu' or any(not self.single_action_space.contains(a) for a in values):
            raise ValueError('One valid integer stationary action per room required; no coercion or mask')
        def step_world(i):
            if not self._active[i]:return 0.,False,False,dict(inactive=True),[]
            before=deepcopy(self._observations[i]);before_public=deepcopy(self.envs[i].public_observation);command=self.envs[i].command(values[i])
            observation,reward,terminated,truncated,info=self.envs[i].step(values[i]);self._observations[i]=observation
            if type(info['public_observation'].get('id'))is not int or info['public_observation']['id']!=i or int(observation['progress'][0])!=self._counts[i]:raise ValueError('Cross-world/epoch public step observation')
            self._record(dict(kind='action',world=i,epoch=int(before['progress'][0]),action=int(values[i]),command=command,
                before_public_observation=before_public,public_observation=info['public_observation'],reward=reward,terminated=terminated,truncated=truncated))
            resets=[]
            if terminated or truncated:
                final_observation={**deepcopy(observation),'active':np.int64(0)};final_info=info
                self._terminal(i,info,origin='action',result=(reward,terminated,truncated));self._active[i]=False
                if self._counts[i]<self.episodes_per_world:resets,info=self._reset_world(i)
                else:info=dict(inactive=True)
                info={**info,'final_obs':final_observation,'final_info':final_info}
            return reward,terminated,truncated,info,resets
        results=[f.result() for f in [self._pool.submit(step_world,i) for i in range(self.num_envs)]]
        self.reset_world_ids=np.asarray(sorted(set(i for row in results for i in row[4])),dtype=np.int64)
        self._steps+=1;self._record(dict(kind='batch_return',step=self._steps,actions=values.tolist(),reset_world_ids=self.reset_world_ids.tolist(),
            completed_episodes=self.completed_episode_count,active=list(self._active),terminated=[bool(r[1]) for r in results],truncated=[bool(r[2]) for r in results]))
        infos={}
        for i,row in enumerate(results):infos=self._add_info(infos,row[3],i)
        return self._batch(),np.asarray([r[0] for r in results],dtype=np.float32),np.asarray([r[1] for r in results],dtype=bool),np.asarray([r[2] for r in results],dtype=bool),infos

    def terminal_metrics(self):
        values=self._terminals;n=len(values)
        return dict(num_episodes=n,success_rate=sum(v['reward']>0 for v in values)/n if n else 0.,
            operational_success_rate=sum(v['operational_success']is True for v in values)/n if n else 0.,
            scientific_valid_rate=sum(v['scientifically_valid']is True for v in values)/n if n else 0.,
            scientific_invalid_rate=sum(v['scientifically_valid']is False for v in values)/n if n else 0.,
            unscored_rate=sum(v['scientifically_valid']is None for v in values)/n if n else 0.)

    def close_extras(self,**kwargs):
        self._closed=True;self._pool.shutdown(wait=True)
        for env in self.envs:env.close()
