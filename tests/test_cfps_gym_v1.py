from dataclasses import replace
import json
from pathlib import Path
import unittest

from labenv.cfps_gym_v1 import CFPSLysateTransferEnv,TransferConfig
from labenv.cfps_lysate_transfer_v1 import normalized
from labenv.cfps_transfer_agent_v1 import selected_action


class CFPSGymTests(unittest.TestCase):
    def env(self,**kwargs):
        return CFPSLysateTransferEnv(**kwargs)

    def test_actual_source_supported_recommendation_reward_and_terminal_boundary(self):
        env=self.env();obs,reset=env.reset(seed=17)
        self.assertTrue(env.observation_space.contains(obs))
        self.assertFalse(reset['seed_changes_source_data'])
        rewards=[]
        for action in [0,1,2,3,224,225]:
            obs,reward,terminated,truncated,info=env.step(action);rewards.append(reward)
        p=json.loads(obs['public_json']);final=p['final']
        self.assertTrue(terminated);self.assertFalse(truncated)
        self.assertTrue(info['recorded_source_recommendation_completed'])
        expected=min(normalized(v['recipes'][final['recipe_id']],v['controls'])for v in p['acquired_target_observations'].values())
        self.assertAlmostEqual(sum(rewards),expected-4*.01-6*.001)
        self.assertEqual(final['worst_target_normalized_mean'],expected)
        self.assertNotIn('oracle',final)
        self.assertFalse(info['hidden_oracle_used_for_reward'])
        with self.assertRaises(ValueError):env.step(224)

    def test_refusal_and_cached_read_consume_decisions_without_new_evidence(self):
        env=self.env(config=TransferConfig(acquisition_budget=1,decision_budget=4));env.reset()
        outcomes=[]
        for action in [225,0,0,1]:
            obs,reward,terminated,truncated,info=env.step(action);outcomes.append(info['public_response'])
        p=json.loads(obs['public_json'])
        self.assertEqual(outcomes[0]['outcome'],'refused_unacquired_evidence')
        self.assertTrue(outcomes[2]['cached'])
        self.assertEqual(outcomes[3]['outcome'],'refused_budget_exhausted')
        self.assertEqual(p['budget']['spent'],1)
        self.assertEqual(len(p['events']),4)
        self.assertTrue(truncated);self.assertFalse(terminated);self.assertIsNone(p['final'])
        self.assertEqual(info['stopped_for'],'decision_budget_exhausted')
        self.assertEqual(info['fresh_simulated_preparations'],0)

    def test_new_reset_clears_acquisitions_and_seeds_do_not_fabricate_replicates(self):
        env=self.env();initial,_=env.reset(seed=1);env.step(0)
        fresh,info=env.reset(seed=999)
        self.assertEqual(initial,fresh)
        self.assertEqual(info['new_empirical_experiments'],0)
        p=json.loads(fresh['public_json'])
        self.assertEqual(p['budget']['spent'],0)
        self.assertTrue(all(v['controls']is None for v in p['acquired_target_observations'].values()))

    def test_all337_actions_keep_existing_actor_encoding_and_refusals(self):
        env=self.env();initial,_=env.reset();public=json.loads(initial['public_json'])
        # Every action is actually stepped on a fresh episode, not masked away.
        for action in range(337):
            env.reset();obs,_,terminated,truncated,info=env.step(action)
            actual=info['executed_command']
            expected=selected_action(public,action,'Policy selected explicit Gymnasium abstention action336.')
            self.assertEqual(actual,expected)
            self.assertFalse(truncated)
            self.assertEqual(terminated,action==336)
            if 225<=action<336:self.assertEqual(info['public_response']['outcome'],'refused_unacquired_evidence')

    def test_context_rotation_keeps_unacquired_targets_blinded(self):
        for conditioning,targets in [('AB',('PS','DH5')),('PS',('AB','DH5')),('DH5',('PS','AB'))]:
            env=self.env(config=TransferConfig(conditioning=conditioning,targets=targets))
            obs,_=env.reset();p=json.loads(obs['public_json'])
            self.assertEqual(p['conditioning_context'],conditioning)
            self.assertEqual(p['target_contexts'],list(targets))
            self.assertEqual(len(p['candidate_recipes']),111)
            self.assertTrue(all(v==dict(controls=None,recipes={})for v in p['acquired_target_observations'].values()))
            self.assertEqual(p['evidence_units']['released_target_reported_reaction_well_values'],0)

    def test_invalid_configs_and_actions_never_mutate_a_valid_episode(self):
        for changes in [dict(targets=('PS','PS')),dict(conditioning='unknown'),dict(decision_budget=0),dict(acquisition_budget=9),dict(decision_cost=float('nan'))]:
            with self.assertRaises(ValueError):replace(TransferConfig(),**changes)
        env=self.env();before,_=env.reset()
        for action in [-1,337,'0']:
            with self.assertRaises(ValueError):env.step(action)
        self.assertEqual(env._public(),before)


if __name__=='__main__':unittest.main()
