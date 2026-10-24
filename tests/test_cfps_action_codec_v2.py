"""CPU source/Gym contract tests, never an actual model run."""
from copy import deepcopy
import json
import unittest

from labenv.cfps_action_codec_v1 import GYM_ABSTENTION_REASON
from labenv.cfps_action_codec_v2 import CFPSActionCodecV2
from labenv.cfps_actor_contract_v1 import V1, V2, get_contract
from labenv.cfps_gym_v1 import CFPSLysateTransferEnv, TransferConfig
from labenv.cfps_structured_actor_v1 import command_schema, parse_decision, validate_schema


class UnaryCFPSCodecTests(unittest.TestCase):
    def make(self, config=None):
        env = CFPSLysateTransferEnv(config=config); observation, _ = env.reset()
        public = json.loads(observation['public_json'])
        return env, public, CFPSActionCodecV2(public)

    def test_all337_roundtrip_actual_execution_and_generic_structured_schema(self):
        env, public, codec = self.make()
        schema = command_schema(codec)
        self.assertEqual(len({json.dumps(command, sort_keys=True) for command in codec.commands()}), 337)
        for index in range(337):
            command = codec.decode(index)
            self.assertEqual(codec.encode(command), index)
            value = dict(explanation='Unit fixture, not a model result.', command=command)
            validate_schema(schema, value)
            self.assertEqual(parse_decision(json.dumps(value), codec), value)
            env.reset(); _, _, terminated, truncated, info = env.step(codec.encode(command))
            self.assertEqual(info['executed_command'], codec.executed_command(command))
            self.assertEqual(terminated, index == 336); self.assertFalse(truncated)
        self.assertEqual(codec.decode(336), {'action': 'abstain'})
        self.assertEqual(codec.executed_command({'action': 'abstain'}), dict(action='abstain', reason=GYM_ABSTENTION_REASON))

    def test_all_six_context_orders_and_complete111recipe_identity_sets(self):
        contexts = ['AB', 'PS', 'DH5']
        for conditioning in contexts:
            targets = [c for c in contexts if c != conditioning]
            for order in [targets, targets[::-1]]:
                env, public, codec = self.make(TransferConfig(conditioning=conditioning, targets=tuple(order)))
                self.assertEqual(codec.decode(0), dict(action='acquire_controls', context=order[0]))
                self.assertEqual(codec.decode(1), dict(action='acquire_controls', context=order[1]))
                self.assertEqual({c['recipe_id'] for c in codec.commands() if c['action'] == 'recommend'},
                                 {r['recipe_id'] for r in public['candidate_recipes']})
                for index in range(337): self.assertEqual(codec.encode(codec.decode(index)), index)

    def test_selected_explanation_and_actual_fixed_gym_receipt_are_distinct(self):
        env, public, codec = self.make()
        parsed = parse_decision(json.dumps(dict(explanation='Unit fixture explanation.', command={'action':'abstain'})), codec)
        obs, _, terminated, _, info = env.step(codec.encode(parsed['command']))
        self.assertTrue(terminated)
        self.assertNotIn('reason', parsed['command'])
        self.assertEqual(info['executed_command']['reason'], GYM_ABSTENTION_REASON)
        self.assertEqual(json.loads(obs['public_json'])['final']['reason'], GYM_ABSTENTION_REASON)
        self.assertNotEqual(parsed['explanation'], GYM_ABSTENTION_REASON)

    def test_projection_removes_only_command_reason_and_retains_data_controls_history(self):
        env, public, _ = self.make(); before = deepcopy(public)
        old = get_contract(V1).projection(public); new = get_contract(V2).projection(public)
        for key in ['conditioning_columns','conditioning_table','composition_constant_fields','composition_levels',
                    'conditioning_controls','acquired_target_observations','budget','evidence_units','all_prior_actions']:
            self.assertEqual(new[key], old[key])
        self.assertEqual(len(new['conditioning_table']), 111)
        self.assertNotIn(GYM_ABSTENTION_REASON, json.dumps(new))
        self.assertNotIn(GYM_ABSTENTION_REASON, json.dumps(get_contract(V2).messages(new)))
        self.assertEqual(new['command_interface']['action_fields']['abstain'], ['action'])
        self.assertNotIn('abstention', new['command_interface'])
        self.assertEqual(public, before)
        for index in [0,2,2,224]: observation, *_ = env.step(index)
        current = json.loads(observation['public_json']); projection = get_contract(V2).projection(current)
        self.assertTrue(projection['all_prior_actions'][2]['cached'])
        self.assertTrue(projection['last_requested_analysis_current'])
        self.assertEqual(projection['data_revision'], 2)

    def test_cost_refusal_cache_and_terminal_boundaries_are_unchanged(self):
        config = TransferConfig(acquisition_budget=1, decision_budget=6)
        direct, _, _ = self.make(config); structured, public, codec = self.make(config)
        for index in [225,0,0,1,2,224]:
            self.assertEqual(direct.step(index), structured.step(codec.encode(codec.decode(index))))
        for index in [224,336]:
            with self.assertRaises(ValueError): structured.step(codec.encode(codec.decode(index)))
        direct, _, _ = self.make(); structured, _, codec = self.make()
        for index in [0,1,2,3,224,225]:
            self.assertEqual(direct.step(index), structured.step(codec.encode(codec.decode(index))))

    def test_old_reason_extras_partial_fields_bad_types_and_unknown_contract_reject(self):
        _, _, codec = self.make()
        for command in [dict(action='abstain',reason=GYM_ABSTENTION_REASON), dict(action='abstain',reason='model explanation'),
                        dict(action='abstain',context='PS'),dict(action='abstain',extra=None),{},None,[],dict(action=True)]:
            with self.assertRaises(ValueError): codec.encode(command)
        for value in [None,[],True,'unversioned','cfps-unary-abstention-command-3']:
            with self.assertRaises(ValueError):get_contract(value)


if __name__ == '__main__': unittest.main()
