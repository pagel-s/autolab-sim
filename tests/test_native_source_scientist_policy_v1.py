"""Real source policy methods with SDK constructors and model replies stubbed.

No Kit process, physics, source retrieval or actual model is run by this test.
"""
from copy import deepcopy
import importlib.util
from pathlib import Path
import tempfile
import types
import unittest
from unittest.mock import patch
import torch

from labenv.scientific_skill_actor_v2 import source_actor
from test_scientific_skill_actor_v2 import Model, context

ROOT = Path(__file__).resolve().parents[1]


class NativeSourcePolicyTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sdk = types.ModuleType('isaaclab_arena.policy.policy_base')
        sdk.PolicyBase = type('PolicyBase', (), {'__init__': lambda self, cfg: None})
        sdk.PolicyCfg = type('PolicyCfg', (), {})
        interface = types.ModuleType('integrations.arena.furnished_source_workflow_v1')
        interface.configuration = lambda *args, **kwargs: None
        interface.InteractiveSourceWorkflow = type('InteractiveSourceWorkflow', (), {'explicit_control': True})
        cls.workflow_type = interface.InteractiveSourceWorkflow
        with patch.dict('sys.modules', {'isaaclab_arena.policy.policy_base': sdk,
              'integrations.arena.furnished_source_workflow_v1': interface}):
            spec = importlib.util.spec_from_file_location('tested_source_policy_v1',
                ROOT/'integrations/arena/native_source_scientist_policy_v1.py')
            cls.module = importlib.util.module_from_spec(spec); spec.loader.exec_module(cls.module)

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        self.observation = context()['observation']
        self.workflow = self.workflow_type()
        self.workflow.report = {'worlds': [{'events': []}], 'scientific_actions': [], 'native_source_action_buffers': []}
        self.workflow.observe = lambda world: deepcopy(self.observation)
        self.term = types.SimpleNamespace(raw_actions=torch.zeros((1, 1)))
        self.base = types.SimpleNamespace(num_envs=1, device='cpu',
            cfg=types.SimpleNamespace(decimation=8),
            active_episode_mask=torch.tensor([True]), _sim_step_counter=0,
            furnished_workflow=self.workflow,
            action_manager=types.SimpleNamespace(get_term=lambda name: self.term))
        self.env = types.SimpleNamespace(unwrapped=self.base)

    def policy(self, choices):
        policy = object.__new__(self.module.NativeSourceScientistPolicy)
        policy.pending, policy.starts, policy.resets, policy.last_base = None, [], [], None
        policy.actor = source_actor(Model(choices), Path(self.tmp.name)/'actor.json')
        return policy

    def step_receipt(self, policy, choice, status='refused'):
        before = self.base._sim_step_counter
        self.base._sim_step_counter += self.base.cfg.decimation
        self.term.raw_actions[:] = choice
        row = policy.actor.record['decisions'][-1]
        actual = dict(world=0, epoch=1, code=choice,
            action=self.observation['actions'][choice]['name'], step=before,
            event_count=row['event_count'], observation=deepcopy(row['observation']), status=status)
        self.workflow.report['scientific_actions'].append(actual)
        self.buffer_receipt(policy, choice, actual['step'])
        return actual

    def buffer_receipt(self, policy, choice, step):
        start = policy.pending[1]
        self.workflow.report['native_source_action_buffers'].append(dict(
            world=0, epoch=policy.actor.record['decisions'][-1]['epoch'], code=choice,
            step=step, sdk_step=step+1, raw_actions=[[float(choice)]], processed_actions=[[float(choice)]],
            scientific_action_start=start, scientific_action_end=len(self.workflow.report['scientific_actions'])))

    def test_actual_choices_only_no_injected_start_diagnostic_or_acceptance(self):
        policy = self.policy([8, 7, 9])
        for choice in (8, 7, 9):
            self.assertEqual(policy.get_action(self.env, {}).tolist(), [[float(choice)]])
            self.step_receipt(policy, choice)
        policy.finish(self.base, 'unresolved')
        self.assertEqual(policy.starts, [])
        self.assertEqual([r['choice'] for r in policy.actor.record['decisions']], [8, 7, 9])
        self.assertEqual([r['receipt']['status'] for r in policy.actor.record['deliveries']], ['refused']*3)

    def test_held_clock_and_no_calls_during_a_running_physical_skill(self):
        policy = self.policy([1, 2]); self.assertEqual(policy.get_action(self.env, {}).tolist(), [[1.]])
        row = policy.actor.record['decisions'][0]
        self.assertEqual(row['step_before'], row['step_after'])
        self.step_receipt(policy, 1, 'delivery_started')
        self.observation.update(ready_to_start=False, awaiting_action=False, running=True)
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[0.]])
        self.assertEqual(len(policy.actor.record['calls']), 1)
        self.observation['awaiting_action'] = True
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[2.]])
        self.assertEqual(len(policy.actor.record['calls']), 2)

    def test_idle_is_no_request_and_requires_actual_zero_buffer(self):
        policy = self.policy([0]); self.assertEqual(policy.get_action(self.env, {}).tolist(), [[0.]])
        self.base._sim_step_counter += 8
        self.buffer_receipt(policy, 0, self.base._sim_step_counter-8)
        policy.finish(self.base, 'unresolved')
        self.assertEqual(self.workflow.report['scientific_actions'], [])
        self.assertEqual(policy.actor.record['deliveries'][0]['receipt']['native_action_buffer'], [[0.]])

    def test_retargeted_duplicate_or_changed_buffer_never_acknowledged(self):
        for attack in ('choice', 'duplicate', 'buffer', 'observation'):
            with self.subTest(attack=attack):
                self.workflow.report['scientific_actions'] = []
                self.workflow.report['native_source_action_buffers'] = []
                policy = self.policy([3]); policy.get_action(self.env, {})
                actual = self.step_receipt(policy, 3)
                if attack == 'choice': actual['code'] = 4
                elif attack == 'duplicate': self.workflow.report['scientific_actions'].append(deepcopy(actual))
                elif attack == 'buffer': self.workflow.report['native_source_action_buffers'][-1]['raw_actions'] = [[4.]]
                else: actual['observation']['support_revision'] = 1
                with self.assertRaises((ValueError, RuntimeError)): policy.finish(self.base, 'completed')
                self.assertEqual(policy.actor.record['deliveries'], [])

    def test_no_step_or_extra_step_cannot_credit_an_idle_model_choice(self):
        for advance in (0, 16):
            with self.subTest(advance=advance):
                self.base._sim_step_counter = 0
                self.workflow.report['scientific_actions'] = []
                self.workflow.report['native_source_action_buffers'] = []
                policy = self.policy([0]); policy.get_action(self.env, {})
                self.buffer_receipt(policy, 0, 0)
                self.base._sim_step_counter = advance
                with self.assertRaises(RuntimeError): policy.finish(self.base, 'completed')
                self.assertEqual(policy.actor.record['deliveries'], [])

    def test_one_world_exact_source_workflow_and_no_pending_reset_discard(self):
        policy = self.policy([9]); policy.get_action(self.env, {})
        with self.assertRaises(RuntimeError): policy.reset(torch.tensor([0]))
        self.assertIsNotNone(policy.pending)
        self.step_receipt(policy, 9, 'stopped_unresolved')
        # Actual Arena can reset before invoking Policy.reset. Preserve the
        # consumed9 receipt while resetting the current buffer and public epoch.
        self.term.raw_actions[:] = 0
        self.observation['epoch'] = 2
        self.workflow.report['worlds'][0]['events'] = []
        policy.reset(torch.tensor([0]))
        self.assertIsNone(policy.pending)
        self.assertEqual(policy.actor.record['deliveries'][0]['receipt']['native_action_buffer'], [[9.]])
        self.base.active_episode_mask[0] = False
        self.assertEqual(policy.get_action(self.env, {}).tolist(), [[0.]])
        policy.reset(torch.tensor([0]))
        self.assertEqual(len(policy.actor.record['calls']), 1)
        self.base.num_envs = 2
        with self.assertRaises(RuntimeError): policy.get_action(self.env, {})
        self.base.num_envs = 1; self.base.furnished_workflow = types.SimpleNamespace(explicit_control=True)
        with self.assertRaises(RuntimeError): policy.get_action(self.env, {})


if __name__ == '__main__':
    unittest.main()
