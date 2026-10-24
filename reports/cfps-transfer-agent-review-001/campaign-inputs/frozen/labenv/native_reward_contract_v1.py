"""Sparse training rewards, separate from public scientific observations.

A valid archived conclusion earns +1, an invalid accepted conclusion -1, and an
explicit unresolved outcome0. Fresh assay attempts and elapsed simulated time
have declared costs. Reads, inspections and cached/no-op actions earn no progress
bonus. This contract is not a trained-policy or general laboratory-safety result.
"""
from copy import deepcopy
import math

WEIGHTS=dict(valid=1.,invalid=-1.,unresolved=0.,assay_attempt_cost=.01,physical_second_cost=.0001)


def finite_positive(value):
 return type(value)in(int,float)and math.isfinite(value)and value>0


def archive_custody(events,body_mass_kg,network,world,epoch,after_index):
 """Handling qualification is independent of the accepted mass's correctness."""
 try:
  archive=network['spatial_instrument']['archive_station'];target=next(s['sample_position_m']for s in network['stations']if s['id']==archive)
  deposits=[(i,e)for i,e in enumerate(events)if i>after_index and e.get('outcome')=='verified_deposit'and e.get('station')==archive]
  complete=[i for i,e in enumerate(events)if e.get('outcome')=='workflow_complete']
  if len(deposits)!=1 or len(complete)!=1 or not deposits[0][0]<complete[0]:return False
  deposit=deposits[0][1]
  if any(e.get('world')!=world or e.get('epoch')!=epoch for e in (deposit,events[complete[0]])):return False
  if not all(type(deposit[k])in(int,float)and math.isfinite(deposit[k])and deposit[k]>=0 for k in ('error_m','finger_contact_N','support_force_N')):return False
  return (math.dist(deposit['sample_position_m'],target)<=.01 and deposit['error_m']<=.01 and deposit['finger_contact_N']<=.001
          and .9*body_mass_kg*9.81<=deposit['support_force_N']<=1.1*body_mass_kg*9.81)
 except (KeyError,TypeError,ValueError,IndexError,StopIteration,OverflowError):return False


def terminal_assessment(state,events,body_mass_kg,network,world):
 """Online training utility with separate science and custody components.

 This ignores state.scientific_valid. Numerical within_declared_domain is a
 runtime device gate; independent trace qualification is still required.
 """
 value=dict(reward_class=None,measurement_valid=None,archive_custody_qualified=None,
            scope='Online evaluator-only training utility. Separate physical/scientific assessments remain authoritative; no empirical or safety certification.')
 if not state.get('done'):return value
 accepted=[(i,e)for i,e in enumerate(events)if e.get('outcome')=='result_accepted']
 if state.get('unresolved')and not accepted:return {**value,'reward_class':'unresolved'}
 value.update(reward_class='invalid',measurement_valid=False)
 try:
  if len(accepted)!=1 or not finite_positive(body_mass_kg):return value
  epoch=state['epoch']
  value['archive_custody_qualified']=archive_custody(events,body_mass_kg,network,world,epoch,accepted[0][0])
  if not events or any(e.get('world')!=world or e.get('epoch')!=epoch for e in events):return value
  ai,accept=accepted[0];masses=[(i,e)for i,e in enumerate(events[:ai])if e.get('outcome')=='mass']
  assays=[(i,e)for i,e in enumerate(events[:ai])if e.get('outcome')=='assay']
  if not masses or not assays:return value
  mi,mass=masses[-1];ji,assay=assays[-1];result=assay['result']
  revision=sum(e.get('outcome')=='support_withdrawal_started'for e in events[:ai+1])
  if not(finite_positive(mass['mass_kg'])and mass['mass_kg']==accept['mass_kg']and mass['revision']==accept['revision']==revision):return value
  if any(e.get('outcome')=='support_withdrawal_started'or e.get('action')=='weigh'for e in events[mi+1:ai+1]):return value
  if abs(mass['mass_kg']/body_mass_kg-1)>.05:return value
  energy=result['elastic_strain_energy_J']
  if not(finite_positive(energy)and accept['energy_J']==energy and result.get('within_declared_domain')is True):return value
  submitted=[e for e in events[:ji]if e.get('outcome')=='assay_submitted'and e.get('job_id')==assay.get('job_id')]
  if len(submitted)!=1 or not math.isclose(submitted[0]['parameters']['mass_kg'],body_mass_kg,rel_tol=1e-6):return value
  if not assay['job_id'].startswith(f'world-{world}-epoch-{epoch}-job-'):return value
  if submitted[0]['parameters']['specimen_id']!=result.get('specimen_id')or result['specimen_id']!=f'world-{world}-epoch-{epoch}-specimen':return value
  if any(e.get('outcome')in('support_withdrawal_started','assay_submitted','spatial_loading_observation','spatial_process_started')or e.get('action')=='assay'for e in events[ji+1:ai+1]):return value
  value['measurement_valid']=True
  if value['archive_custody_qualified']:value['reward_class']='valid'
  return value
 except (KeyError,TypeError,ValueError,IndexError,StopIteration,OverflowError):return value


def terminal_outcome(state,events,body_mass_kg,network,world):
 return terminal_assessment(state,events,body_mass_kg,network,world)['reward_class']


class RewardLedger:
 """One payout per epoch; explicit selected-world reset and monotonic costs."""
 def __init__(self,num_worlds):
  if type(num_worlds)is not int or num_worlds<1:raise ValueError('Positive world count required')
  self.num_worlds=num_worlds;self.states={};self.pending_reset=set()
 def reset(self,worlds=None):
  ids=list(range(self.num_worlds))if worlds is None else list(worlds)
  if any(type(i)is not int or not 0<=i<self.num_worlds for i in ids)or len(set(ids))!=len(ids):raise ValueError('Exact distinct owned world IDs required')
  self.pending_reset.update(ids)
 def update(self,world,epoch,step,dt,assay_attempts,terminal=None,active=True):
  if type(world)is not int or not 0<=world<self.num_worlds or type(epoch)is not int or epoch<1 or type(step)is not int or step<0:raise ValueError('Exact native world/epoch/step required')
  if not finite_positive(dt)or dt>.1 or type(assay_attempts)is not int or assay_attempts<0 or terminal not in(None,'valid','invalid','unresolved'):raise ValueError('Known finite reward units required')
  previous=self.states.get(world)
  if previous and world in self.pending_reset and epoch<=previous['epoch']:raise ValueError('Reward reset requires a genuinely new native episode epoch')
  if previous and epoch<previous['epoch']:raise ValueError('Stale native epoch cannot earn reward')
  if previous and epoch>previous['epoch']and world not in self.pending_reset:raise ValueError('A new reward epoch requires an explicit selected-world native reset')
  if previous and epoch==previous['epoch']:
   if step<previous['step']or assay_attempts<previous['assay_attempts']:raise ValueError('Reward time/resource counters cannot roll back within an epoch')
   if previous['terminal']is not None and terminal!=previous['terminal']:raise ValueError('A paid terminal outcome cannot be rewritten')
   if step==previous['step']:
    if assay_attempts!=previous['assay_attempts']or terminal!=previous['terminal']:raise ValueError('Same-step evidence changed after reward calculation')
    return dict(total=0.,terminal=0.,assay_cost=0.,time_cost=0.,duplicate=True)
  else:previous=None
  self.pending_reset.discard(world)
  count=assay_attempts-(previous['assay_attempts']if previous else 0)
  payout=WEIGHTS[terminal]if terminal is not None and (previous is None or previous['terminal']is None)else 0.
  # Inactive completed worlds do not accrue costs while their neighbors execute.
  assay_cost=-WEIGHTS['assay_attempt_cost']*count if active else 0.
  time_cost=-WEIGHTS['physical_second_cost']*dt if active else 0.
  result=dict(total=payout+assay_cost+time_cost,terminal=payout,assay_cost=assay_cost,time_cost=time_cost,duplicate=False)
  self.states[world]=dict(epoch=epoch,step=step,assay_attempts=assay_attempts,terminal=terminal,components=deepcopy(result))
  return result
