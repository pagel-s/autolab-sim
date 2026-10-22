"""Scientific action semantics and observation integrity, independent of the SDK."""
from copy import deepcopy
import unittest
import numpy as np
from labenv.native_gym import NativeScientificEnv,ACTIONS,command_for_action,encode_observation


def observation(mass=.003,*,mass_current=True,revision=0):
    return dict(id=0,revision=2,status='awaiting_action',commands=[dict(action='weigh')],observations=[
        dict(type='episode',epoch=1,command_budget=12),
        dict(type='balance',mass_kg=mass,revision=0),
        dict(type='external_support_sensor',force_N=.05,revision=0),
        dict(type='instrument_state',mass_current=mass_current,assay_current=False,support_revision=revision)])


class FakeClient:
    def __init__(self):self.commands=[];self.closed=False
    def reset(self):return observation(),dict(epoch=1)
    def step(self,command):
        self.commands.append(command)
        return observation(),0.,False,False,dict(epoch=1)


class GymContract(unittest.TestCase):
    def test_no_effect_has_a_distinct_public_result_without_masking_measurements(self):
        public=observation();public['observations'].append(dict(type='command_result',status='no_effect',reason='support_already_parked'))
        encoded=encode_observation(public)
        self.assertEqual(encoded['last_result'],4)
        self.assertEqual(encoded['measurements'][0],.003)
        self.assertTrue(NativeScientificEnv(FakeClient()).observation_space.contains(encoded))

    def test_expanded_regrasp_is_opt_in_and_preserves_legacy_ids(self):
        client=FakeClient();expanded=NativeScientificEnv(client,recovery=True)
        self.assertEqual(expanded.action_space.n,10)
        self.assertEqual(expanded.action_schema,'native-science-actions-2-regrasp')
        for action in range(9):
            self.assertEqual(command_for_action(action,recovery=True),command_for_action(action))
        expanded.reset();expanded.step(9)
        self.assertEqual(client.commands,[dict(action='recenter_on_balance')])
        legacy=NativeScientificEnv(FakeClient())
        self.assertEqual(legacy.action_space.n,9)
        with self.assertRaises(ValueError):legacy.step(9)
        self.assertEqual(command_for_action(9,recovery=True),dict(action='recenter_on_balance'))
        with self.assertRaises(ValueError):NativeScientificEnv(FakeClient(),recovery=1)

    def test_stationary_actions_include_unsafe_science_and_premature_acceptance(self):
        self.assertEqual(command_for_action(8),dict(action='accept_result'))
        self.assertEqual(command_for_action(7),dict(action='elastic_test',force_N=-50000.))
        for invalid in (True,np.bool_(False),-1,9,1.5,'0'):
            with self.assertRaises(ValueError):command_for_action(invalid)
        action=command_for_action(np.int64(0));action['action']='corrupted'
        self.assertEqual(ACTIONS[0]['action'],'weigh')

    def test_biased_mass_is_present_without_truth_or_scientific_score(self):
        value=encode_observation(observation())
        self.assertEqual(value['measurements'][0],.003)
        self.assertEqual(value['observed'].tolist(),[1,1,0])
        self.assertEqual(value['progress'].tolist(),[1,1,11,0])
        self.assertEqual(set(value),{'measurements','observed','domain','progress','last_result'})

    def test_invalidated_mass_and_stale_support_sensor_are_masked(self):
        value=encode_observation(observation(mass_current=False,revision=1))
        self.assertEqual(value['observed'].tolist(),[0,0,0]);self.assertEqual(value['measurements'].tolist(),[0.,0.,0.])

    def test_gym_lifetime_is_separate_from_shared_native_owner(self):
        client=FakeClient();env=NativeScientificEnv(client);other=NativeScientificEnv(FakeClient())
        obs,info=env.reset(seed=2);self.assertTrue(env.observation_space.contains(obs))
        obs,reward,terminated,truncated,info=env.step(8)
        self.assertEqual(client.commands,[dict(action='accept_result')])
        self.assertEqual((reward,terminated,truncated),(0.,False,False))
        env.close();self.assertFalse(client.closed);other.reset()
        with self.assertRaises(ValueError):env.step(0)


if __name__=='__main__':unittest.main()
