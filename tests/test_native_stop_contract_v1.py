from copy import deepcopy
import unittest
from labenv.native_stop_contract_v1 import can_stop,stop_requested
from labenv.native_skill_protocol import acknowledge

class Workflow:
 def __init__(self,state):
  self.states=[state,dict(epoch=8,ready=False,running=True,done=False,queue=['active_neighbor'])]
  self.report=dict(steps=0,worlds=[dict(id=0,epoch=1,events=[]),dict(id=1,epoch=8,events=[])],completed_episodes=[])
 def check_world(self,world):
  if type(world)is not int or not 0<=world<2:raise ValueError('Own native world required')
 def event(self,world,**values):self.report['worlds'][world]['events'].append(dict(world=world,epoch=self.states[world]['epoch'],step=0,**values))
 def acknowledge(self,state,row,**kwargs):return acknowledge(state,row,**kwargs)
class NativeStopTests(unittest.TestCase):
 def test_explicit_ready_abstention_does_not_start_delivery_or_change_neighbor(self):
  flow=Workflow(dict(epoch=1,ready=True,running=False,done=False));neighbor=deepcopy(flow.states[1])
  result=stop_requested(flow,0,dict(world=0,epoch=1,step=0,code=9,action='stop_unresolved'))
  self.assertEqual(result['status'],'stopped_unresolved');self.assertEqual(flow.states[1],neighbor)
  self.assertFalse(flow.states[0]['ready']);self.assertTrue(flow.states[0]['unresolved'])
  self.assertEqual([e['outcome']for e in flow.report['worlds'][0]['events']],['stopped_unresolved'])
  episode=flow.report['completed_episodes'][0];self.assertFalse(episode['operational_success']);self.assertIsNone(episode['terminal_evaluation']['scientifically_valid'])
 def test_active_physical_skills_terminal_and_nonstop_choices_cannot_be_aborted(self):
  for state,code in [(dict(epoch=1,ready=False,running=True,done=False,awaiting_action=False),9),
                     (dict(epoch=1,ready=False,running=False,done=True,awaiting_action=False),9),
                     (dict(epoch=1,ready=True,running=False,done=False),8)]:
   flow=Workflow(state);before=deepcopy(flow.states)
   with self.assertRaises(ValueError):stop_requested(flow,0,dict(world=0,epoch=1,step=0,code=code,action='stop_unresolved'))
   self.assertEqual(flow.states,before);self.assertEqual(flow.report['completed_episodes'],[])
 def test_request_cannot_be_retargeted_to_another_world_epoch_or_step(self):
  for key,value in [('world',1),('epoch',2),('step',8)]:
   flow=Workflow(dict(epoch=1,ready=True,running=False,done=False));row=dict(world=0,epoch=1,step=0,code=9,action='stop_unresolved');row[key]=value
   with self.assertRaises(ValueError):stop_requested(flow,0,row)
   self.assertFalse(flow.states[0]['done']);self.assertEqual(flow.report['completed_episodes'],[])
 def test_existing_released_boundary_allows_deliberate_unresolved_stop(self):
  self.assertTrue(can_stop(dict(ready=False,running=True,done=False,awaiting_action=True)))
if __name__=='__main__':unittest.main()
