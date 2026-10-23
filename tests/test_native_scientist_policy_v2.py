"""Exercise the real policy/actor boundary without importing the Kit runtime.

Only SDK construction is stubbed. Model replies, actor request records, action
buffers, idle/refusal receipts and context binding use the production methods.
This does not qualify native physics or a real model deployment.
"""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch

import torch

from labenv.native_scientist_actor_v1 import NativeScientistActor
from labenv.native_skill_protocol import public_state

ROOT = Path(__file__).resolve().parents[1]


class Model:
    def __init__(self, choices):
        self.choices, self.records = iter(choices), []

    def infer(self, messages, **kwargs):
        result = dict(text=json.dumps({'choice': next(self.choices)}))
        self.records.append(dict(messages=deepcopy(messages), **result))
        return result


class NativeScientistPolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sdk = types.ModuleType('isaaclab_arena.policy.policy_base')
        sdk.PolicyBase = type('PolicyBase', (), {'__init__': lambda self, cfg: None})
        sdk.PolicyCfg = type('PolicyCfg', (), {})
        interface = types.ModuleType('integrations.arena.furnished_interactive_workflow_v3')
        interface.configuration = lambda *args, **kwargs: None
        with patch.dict('sys.modules', {
            'isaaclab_arena.policy.policy_base': sdk,
            'integrations.arena.furnished_interactive_workflow_v3': interface,
        }):
            spec = importlib.util.spec_from_file_location('tested_native_policy_v2',
                ROOT / 'integrations/arena/native_scientist_policy_v2.py')
            cls.module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(cls.module)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.network = json.loads((ROOT / 'reports/native-furnished-workflow-004/network.json').read_text())
        state = dict(epoch=1, ready=True, running=False, done=False,
            awaiting_action=False, mass=None, assay=None, loaded_station=None,
            support_revision=0)
        self.observation = public_state(state, [], self.network)
        self.events = []
        self.workflow = types.SimpleNamespace(
            report={'worlds': [{'events': self.events}], 'scientific_actions': []},
            observe=lambda world: deepcopy(self.observation))
        self.term = types.SimpleNamespace(raw_actions=torch.zeros((1, 1)))
        self.base = types.SimpleNamespace(num_envs=1, device='cpu',
            active_episode_mask=torch.tensor([True]), _sim_step_counter=0,
            furnished_workflow=self.workflow,
            action_manager=types.SimpleNamespace(get_term=lambda name: self.term))
        self.env = types.SimpleNamespace(unwrapped=self.base)

    def policy(self, choices):
        policy = object.__new__(self.module.NativeScientistPolicy)
        policy.pending, policy.starts, policy.resets = None, [], []
        policy.actor = NativeScientistActor(Model(choices), Path(self.tmp.name) / 'actor.json')
        return policy

    def deliver(self, policy, code, status):
        row = policy.actor.record['decisions'][-1]
        receipt = dict(world=0, epoch=1, step=self.base._sim_step_counter,
            code=code, action=self.observation['actions'][code]['name'],
            observation=deepcopy(row['observation']), event_count=row['event_count'],
            status=status)
        self.workflow.report['scientific_actions'].append(receipt)
        return receipt

    def test_only_actual_choice_enters_action_buffer_and_boundary_holds(self):
        policy = self.policy([1, 2])
        actual = policy.get_action(self.env, {})
        self.assertEqual(actual.tolist(), [[1.]])
        self.assertEqual(self.base._sim_step_counter, 0)
        self.assertEqual(len(policy.actor.record['calls']), 1)
        self.assertEqual(policy.actor.record['deliveries'], [])
        self.base._sim_step_counter = 8
        self.deliver(policy, 1, 'delivery_started')
        self.observation.update(ready_to_start=False, awaiting_action=False)
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[0.]])
        self.assertEqual(len(policy.actor.record['deliveries']), 1)
        self.assertEqual(len(policy.actor.record['calls']), 1)
        self.observation['awaiting_action'] = True
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[2.]])
        self.assertEqual(len(policy.actor.record['calls']), 2)

    def test_refusal_is_recorded_without_repair_or_forced_start(self):
        policy = self.policy([8, 9])
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[8.]])
        self.base._sim_step_counter = 8
        self.deliver(policy, 8, 'refused')
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[9.]])
        self.assertEqual(policy.starts, [])
        self.assertEqual(policy.actor.record['deliveries'][0]['receipt']['status'], 'refused')
        self.assertEqual([d['choice'] for d in policy.actor.record['decisions']], [8, 9])

    def test_idle_requires_actual_zero_native_buffer_and_no_inserted_request(self):
        policy = self.policy([0])
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[0.]])
        self.base._sim_step_counter = 8
        policy.finish(self.base, 'unresolved_budget')
        receipt = policy.actor.record['deliveries'][0]['receipt']
        self.assertEqual(receipt['native_action_buffer'], [[0.]])
        self.assertEqual(self.workflow.report['scientific_actions'], [])
        self.assertEqual(policy.starts, [])

    def test_mismatched_actual_native_request_is_never_acknowledged(self):
        policy = self.policy([3])
        policy.get_action(self.env, {})
        self.base._sim_step_counter = 8
        self.deliver(policy, 4, 'skill_enqueued')
        with self.assertRaises(ValueError):
            policy.finish(self.base, 'completed')
        self.assertEqual(policy.actor.record['deliveries'], [])

    def test_inactive_world_has_no_call_or_action(self):
        policy = self.policy([])
        self.base.active_episode_mask[0] = False
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[0.]])
        self.assertEqual(policy.actor.record['calls'], [])


if __name__ == '__main__':
    unittest.main()
