"""Scientific policy uses only measured state and does not force final acceptance."""
from pathlib import Path
import sys
import unittest
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'vendor/IsaacLab-Arena'))
from integrations.arena.native_scientific_policy import NativeScientificPolicy
from isaaclab_arena.policy.policy_base import PolicyBase


class ArenaPublicPolicy(unittest.TestCase):
    def test_decisions_respect_freshness_refusal_domain_and_budget(self):
        policy=NativeScientificPolicy();self.assertIsInstance(policy,PolicyBase)
        obs=dict(observed=np.array([1,1,0]),measurements=np.array([.003,.05,0.]),domain=0,last_result=1,progress=np.array([0,11,1,0]))
        self.assertEqual(policy.get_action(None,obs).item(),2)
        # In the final slot it still requests the necessary measurement. The
        # environment may truncate; this policy does not force acceptance.
        obs['observed']=np.array([0,1,0]);obs['measurements'][1]=0.
        self.assertEqual(policy.get_action(None,obs).item(),0)
        obs['observed']=np.array([1,1,1]);obs['domain']=1
        self.assertEqual(policy.get_action(None,obs).item(),3)
        obs['domain']=2;self.assertEqual(policy.get_action(None,obs).item(),8)
        obs['observed']=np.array([0,0,0]);obs['last_result']=3
        self.assertEqual(policy.get_action(None,obs).item(),1)
