from copy import deepcopy
import json
import unittest

from labenv.cfps_action_codec_v1 import CFPSActionCodecV1, GYM_ABSTENTION_REASON
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig


class CFPSActionCodecTests(unittest.TestCase):
    def make(self, config=None):
        env = CFPSLysateTransferEnv(config=config)
        obs, _ = env.reset()
        return env, json.loads(obs['public_json'])

    def test_all337_roundtrip_and_actual_gym_command_identity(self):
        env, public = self.make()
        codec = CFPSActionCodecV1(public)
        self.assertEqual(len(codec.commands()), 337)
        self.assertEqual(len({json.dumps(c, sort_keys=True) for c in codec.commands()}), 337)
        for index in range(337):
            with self.subTest(index=index):
                command = codec.decode(index)
                self.assertEqual(codec.encode(command), index)
                env.reset()
                _, _, terminated, truncated, info = env.step(codec.encode(command))
                self.assertEqual(info['executed_command'], command)
                self.assertFalse(truncated)
                self.assertEqual(terminated, index == 336)
                if 225 <= index < 336:
                    self.assertEqual(info['public_response']['outcome'], 'refused_unacquired_evidence')

    def test_structured_and_integer_steps_have_exact_same_effects(self):
        integer, _ = self.make()
        structured, public = self.make()
        codec = CFPSActionCodecV1(public)
        # Includes premature recommendation, cached acquisition, repeated
        # analysis, then an actually supported terminal recommendation.
        for index in [225, 0, 0, 1, 2, 3, 224, 224, 225]:
            self.assertEqual(integer.step(index), structured.step(codec.encode(codec.decode(index))))
        with self.assertRaises(ValueError):
            structured.step(codec.encode({'action': 'analyze'}))

    def test_budget_cache_and_truncation_are_not_filtered_or_repaired(self):
        config = TransferConfig(acquisition_budget=1, decision_budget=6)
        integer, _ = self.make(config)
        structured, public = self.make(config)
        codec = CFPSActionCodecV1(public)
        results = []
        for index in [225, 0, 0, 1, 2, 224]:
            expected = integer.step(index)
            actual = structured.step(codec.encode(codec.decode(index)))
            self.assertEqual(expected, actual)
            results.append(actual)
        self.assertEqual(results[0][4]['public_response']['outcome'], 'refused_unacquired_evidence')
        self.assertTrue(results[2][4]['public_response']['cached'])
        self.assertEqual(results[2][4]['public_response']['new_acquisitions'], 0)
        self.assertEqual(results[3][4]['public_response']['outcome'], 'refused_budget_exhausted')
        self.assertEqual(results[4][4]['public_response']['outcome'], 'refused_budget_exhausted')
        self.assertFalse(results[-1][2])
        self.assertTrue(results[-1][3])
        self.assertIsNone(json.loads(results[-1][0]['public_json'])['final'])

    def test_all_context_orders_and_recipes_remain_explicit(self):
        for conditioning, targets in [('AB', ('PS', 'DH5')), ('AB', ('DH5', 'PS')), ('PS', ('AB', 'DH5')), ('PS', ('DH5', 'AB')), ('DH5', ('PS', 'AB')), ('DH5', ('AB', 'PS'))]:
            env, public = self.make(TransferConfig(conditioning=conditioning, targets=targets))
            codec = CFPSActionCodecV1(public)
            self.assertEqual(codec.decode(0), dict(action='acquire_controls', context=targets[0]))
            self.assertEqual(codec.decode(1), dict(action='acquire_controls', context=targets[1]))
            for index in range(337):
                self.assertEqual(codec.encode(codec.decode(index)), index)
            for index in [0, 1, 2, 223, 224, 335]:
                env.reset()
                self.assertEqual(env.step(index)[4]['executed_command'], codec.decode(index))
            ids = {c['recipe_id'] for c in codec.commands() if c['action'] == 'acquire_recipe'}
            self.assertEqual(ids, {r['recipe_id'] for r in public['candidate_recipes']})

    def test_rejects_extras_bad_types_partial_and_ambiguous_commands_without_mutation(self):
        env, public = self.make()
        before = deepcopy(public)
        codec = CFPSActionCodecV1(public)
        recipe = public['candidate_recipes'][0]['recipe_id']
        invalid = [None, [], 'analyze', {}, {'action': []}, {'action': 'analyze', 'context': 'PS'},
                   {'action': 'acquire_recipe', 'context': 'PS'},
                   {'action': 'acquire_recipe', 'context': ['PS', 'DH5'], 'recipe_id': recipe},
                   {'action': 'acquire_recipe', 'context': 'PS', 'recipe_id': [recipe]},
                   {'action': 'acquire_recipe', 'context': 'PS', 'recipe_id': recipe[:12]},
                   {'action': 'acquire_recipe', 'context': 'AB', 'recipe_id': recipe},
                   {'action': 'acquire_controls', 'context': 'ps'},
                   {'action': 'recommend', 'recipe_id': 0},
                   {'action': 'abstain'}, {'action': 'abstain', 'reason': 'Custom reason cannot be carried by raw Gym336.'}]
        for command in invalid:
            with self.subTest(command=command), self.assertRaises(ValueError):
                codec.encode(command)
        for index in [True, False, 0.0, '0', -1, 337, None]:
            with self.subTest(index=index), self.assertRaises(ValueError):
                codec.decode(index)
        self.assertEqual(public, before)
        self.assertEqual(json.loads(env._public()['public_json']), before)

    def test_rejects_foreign_missing_reordered_or_duplicate_catalogs(self):
        _, public = self.make()
        invalid = []
        for field, value in [('schema_version', 'other'), ('source_revision', 'wrong'), ('conditioning_context', True), ('target_contexts', ['PS', 'PS']), ('target_contexts', ['AB', 'PS']), ('target_contexts', ('PS', 'DH5')), ('candidate_recipes', [])]:
            changed = deepcopy(public); changed[field] = value; invalid.append(changed)
        changed = deepcopy(public); changed['candidate_recipes'].reverse(); invalid.append(changed)
        changed = deepcopy(public); changed['candidate_recipes'][1] = deepcopy(changed['candidate_recipes'][0]); invalid.append(changed)
        changed = deepcopy(public); changed['candidate_recipes'][0]['recipe_id'] = 1; invalid.append(changed)
        for changed in invalid:
            with self.assertRaises(ValueError):
                CFPSActionCodecV1(changed)

    def test_codec_is_public_catalog_only_and_returns_defensive_copies(self):
        _, public = self.make()
        codec = CFPSActionCodecV1(public)
        minimum = {k: deepcopy(public[k]) for k in ['schema_version', 'source_revision', 'conditioning_context', 'target_contexts', 'candidate_recipes']}
        self.assertEqual(codec.commands(), CFPSActionCodecV1(minimum).commands())
        public['target_contexts'].reverse()
        public['candidate_recipes'].clear()
        command = codec.decode(0); command['context'] = 'corrupt'
        commands = codec.commands(); commands[0]['context'] = 'corrupt'
        self.assertEqual(codec.decode(0), dict(action='acquire_controls', context='PS'))
        self.assertEqual(codec.decode(336), dict(action='abstain', reason=GYM_ABSTENTION_REASON))


if __name__ == '__main__':
    unittest.main()
