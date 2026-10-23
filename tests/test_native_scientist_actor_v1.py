from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest
from labenv.native_scientist_actor_v1 import NativeScientistActor,DecisionBudgetExhausted,DecisionContextChanged,MAX_DECISIONS,MAX_TOKENS,check_context,rollout_failure_status
from labenv.native_skill_protocol import public_state
NETWORK={'transfer':{'source':'preparation','destination':'balance'},'spatial_instrument':{'station':'compression','archive_station':'archive'}}
STATE=dict(epoch=1,ready=False,running=True,done=False,awaiting_action=True,support_revision=0,mass={'kg':.003,'revision':0},assay=None,loaded_station='balance')
def context():return dict(world=0,event_count=8,step=1200,observation=public_state(STATE,[],NETWORK))
class Model:
 def __init__(self,choice):self.choice=choice;self.records=[];self.requests=[]
 def infer(self,messages,**settings):
  self.requests.append(deepcopy((messages,settings)));self.records.append({'unit_test_stub':True})
  return dict(text=json.dumps({'choice':self.choice}),output_tokens=5)
class NativeScientistActorTests(unittest.TestCase):
 def test_upstream_exception_wrapper_requires_actual_budget_cause(self):
  try:
   try:raise DecisionBudgetExhausted('budget')
   except DecisionBudgetExhausted:raise RuntimeError('upstream wrapper')
  except RuntimeError as wrapped:
   self.assertEqual(rollout_failure_status(wrapped,'unresolved_budget'),'unresolved_budget')
  self.assertIsNone(rollout_failure_status(RuntimeError('budget exhausted'),'unresolved_budget'))
  self.assertIsNone(rollout_failure_status(RuntimeError('physical loading failed'),'selected'))
 def test_idle_refusal_and_every_skill_remain_choices_with_no_repair(self):
  with tempfile.TemporaryDirectory()as folder:
   for i in range(10):
    model=Model(i);actor=NativeScientistActor(model,Path(folder)/f'{i}.json');value=context()
    self.assertEqual(actor.choose(value,lambda:deepcopy(value)),i)
    payload=json.loads(model.requests[0][0][1]['content']);self.assertEqual(payload['public_observation'],value['observation'])
    settings=model.requests[0][1];self.assertEqual(settings['max_tokens'],MAX_TOKENS)
    self.assertEqual([json.loads(x)['choice']for x in settings['allowed_outputs']],list(range(10)))
 def test_epoch_event_counter_or_physics_change_discards_reply(self):
  with tempfile.TemporaryDirectory()as folder:
   for i,key in enumerate(('world','event_count','step','observation','terminal')):
    model=Model(8);actor=NativeScientistActor(model,Path(folder)/f'{i}.json');before=context();after=deepcopy(before)
    if key=='terminal':after['observation']['terminal']=True
    elif key=='world':after[key]=1
    elif key=='observation':after[key]['epoch']+=1
    else:after[key]+=1
    with self.assertRaises(DecisionContextChanged):actor.choose(before,lambda:after)
    self.assertEqual(actor.record['decisions'][0]['status'],'discarded_context_changed');self.assertEqual(actor.record['deliveries'],[])
 def test_idles_consume_budget_and_exhaustion_cannot_insert_terminal_action(self):
  with tempfile.TemporaryDirectory()as folder:
   model=Model(0);actor=NativeScientistActor(model,Path(folder)/'actor.json');value=context()
   for _ in range(MAX_DECISIONS):self.assertEqual(actor.choose(value,lambda:deepcopy(value)),0)
   with self.assertRaises(DecisionBudgetExhausted):actor.choose(value,lambda:deepcopy(value))
   self.assertEqual(len(model.requests),MAX_DECISIONS);self.assertEqual(actor.record['status'],'unresolved_budget')
   self.assertEqual(actor.record['deliveries'],[])
 def test_boolean_choices_private_state_and_retargeted_delivery_are_rejected(self):
  with tempfile.TemporaryDirectory()as folder:
   actor=NativeScientistActor(Model(True),Path(folder)/'actor.json');value=context()
   with self.assertRaises(ValueError):actor.choose(value,lambda:deepcopy(value))
   for private in ('true_body_mass_kg','evaluation','reward','scientific_valid'):
    bad=deepcopy(value);bad['observation'][private]=.008
    with self.assertRaises(ValueError):check_context(bad)
   actor=NativeScientistActor(Model(2),Path(folder)/'actual.json');actor.choose(value,lambda:deepcopy(value))
   with self.assertRaises(ValueError):actor.delivered(0,dict(world=0,epoch=2,code=2))
   actor.delivered(0,dict(world=0,epoch=1,code=2,step=1200,event_count=8))
   with self.assertRaises(ValueError):actor.delivered(0,dict(world=0,epoch=1,code=2,step=1200,event_count=8))
if __name__=='__main__':unittest.main()
