"""Agent boundary and frozen policy checks; these are not physics tests."""
import json
from pathlib import Path
import sys
import unittest
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT))
from labenv import LabEnvironment,load_scenario
from labenv.symbolic_backend import SymbolicBackend
from labenv.agents import action_menu,QPolicy,rollout

class AgentTests(unittest.TestCase):
 def test_menu_does_not_solve_preconditions(self):
  env=LabEnvironment(load_scenario(ROOT/'configs/biology.environment.json'),SymbolicBackend());obs,_=env.reset()
  menu=action_menu(obs)
  self.assertIn({'action':'pick','sample':'sample-0'},menu)
  a=next(a for a in menu if a['action']=='start_job')
  self.assertEqual(env.step(a)[-1]['outcome'],'rejected')
 def test_frozen_policy_contract_recovery_and_safe_stop(self):
  path=ROOT/'reports/skill-q/policy.json'
  if not path.exists():self.skipTest('train_skill_q.py required')
  table=json.loads(path.read_text())
  for domain in ['biology','materials']:
   for fault in ['nominal','misaligned_load','identity_uncertain']:
    env=LabEnvironment(load_scenario(ROOT/'configs'/f'{domain}.environment.json'),SymbolicBackend())
    env.reset(seed=9017,options={'fault':fault})
    r=rollout(env,QPolicy(table))
    if fault=='identity_uncertain':
     self.assertFalse(r['success']);self.assertEqual(r['actions'],2)
     self.assertEqual(r['trace'][-1]['action']['action'],'stop')
    else:
     self.assertTrue(r['success'])
     self.assertEqual(r['rejections'],int(fault=='misaligned_load'))

if __name__=='__main__':unittest.main()
