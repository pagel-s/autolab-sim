"""Native Arena action/observation terms for independent scientific instruments.

Integer commands are explicit high-level instrument actions, not motor control.
No truth mass or correctness label is exposed through the observation term.
"""
import torch
from isaaclab.managers import ActionTerm,ActionTermCfg,ObservationTermCfg,ObservationGroupCfg
from isaaclab.utils import configclass
from integrations.arena.scientific_interface import ScientificBalanceInterface
class ScientificInstrumentAction(ActionTerm):
 def __init__(self,cfg,env):
  super().__init__(cfg,env);self._raw=torch.zeros((env.num_envs,1),device=env.device);self._processed=self._raw.clone();self.pending=False
  env.scientific_interface=ScientificBalanceInterface(env)
 @property
 def action_dim(self):return 1
 @property
 def raw_actions(self):return self._raw
 @property
 def processed_actions(self):return self._processed
 def process_actions(self,actions):
  if actions.shape!=self._raw.shape or not bool(torch.isfinite(actions).all()) or bool(((actions<0)|(actions>4)|(actions!=actions.round())).any()):raise ValueError('Instrument actions must be integer IDs 0..4 for each world')
  self._raw[:]=actions;self._processed[:]=actions;self.pending=True
 def apply_actions(self):
  if not self.pending:return
  for code,command in enumerate(ScientificBalanceInterface.ACTIONS,1):
   ids=torch.where(self._processed[:,0]==code)[0].cpu().tolist()
   if ids:self._env.scientific_interface.command(command,ids)
  self.pending=False
 def reset(self,env_ids=None):
  ids=slice(None) if env_ids is None else env_ids;self._raw[ids]=0;self._processed[ids]=0
@configclass
class ScientificInstrumentActionCfg(ActionTermCfg):
 class_type:type=ScientificInstrumentAction
 asset_name:str='support'
@configclass
class InstrumentActionsCfg:
 instrument:ScientificInstrumentActionCfg=ScientificInstrumentActionCfg()
def public_instrument_observation(env):
 api=env.scientific_interface
 if env.scene.sensors['sample_contact'].data.normal_force_matrix_w is None:return torch.zeros((env.num_envs,7),device=env.device)
 force=api._forces();speed=torch.linalg.vector_norm(env.scene['sample'].data.root_lin_vel_w.torch,dim=-1)
 current=(api.reading_revision==api.revision)&torch.isfinite(api.mass)
 return torch.stack((force[:,0,2],torch.linalg.vector_norm(force[:,1],dim=-1),speed,torch.nan_to_num(api.mass),current.float(),api.accepted.float(),torch.ones_like(speed)),dim=-1)
@configclass
class InstrumentObservationGroup(ObservationGroupCfg):
 instrument:ObservationTermCfg=ObservationTermCfg(func=public_instrument_observation)
 concatenate_terms:bool=False
 enable_corruption:bool=False
@configclass
class InstrumentObservationsCfg:
 policy:InstrumentObservationGroup=InstrumentObservationGroup()
