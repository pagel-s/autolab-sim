import unittest
from labenv.gpu_rehearsal import GPUContactRehearsal


class GPURehearsalBoundaryTests(unittest.TestCase):
    def test_invalid_plan_does_not_spend_budget_or_touch_physics(self):
        env = GPUContactRehearsal.__new__(GPUContactRehearsal)
        env.remaining = 2
        for plan in (None, [], 'accept', ['teleport'], [None], ['accept']*5):
            self.assertIn('rejected', env.run(plan))
            self.assertEqual(env.remaining, 2)

    def test_exhausted_budget_rejects_before_touching_physics(self):
        env = GPUContactRehearsal.__new__(GPUContactRehearsal)
        env.remaining = 0
        self.assertIn('rejected', env.run(['inspect_support']))
        self.assertEqual(env.remaining, 0)
