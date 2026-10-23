from copy import deepcopy
import unittest

from labenv.native_control_prerequisites_v1 import CONTROL_CHECKS, ISOLATION_CHECKS, receipt_kind


def normal():
    return dict(status='passed', checks=dict.fromkeys(CONTROL_CHECKS, True),
        complete_mobile_workflow_qualified=False, num_envs=4,
        environment_class='IsaacLabArenaManagerBasedRLEnv',
        action_terms=['instrument', 'wheels', 'arm', 'gripper'], action_dim=12,
        metrics=dict(num_episodes=8, success_rate=1.), episodes_started_per_world=[2] * 4)


class TypedControlPrerequisiteTests(unittest.TestCase):
    def test_distinct_exact_control_and_isolation_contracts(self):
        self.assertEqual(receipt_kind(normal()), 'controls')
        self.assertEqual(receipt_kind(dict(status='passed', checks=dict.fromkeys(ISOLATION_CHECKS, True),
            complete_mobile_workflow_qualified=False, bounded_native_controls_qualified=True)), 'isolation')

    def test_status_only_or_selective_checks_cannot_unlock_native_workflow(self):
        for value in (dict(status='passed'), dict(status='passed', checks={}),
                      dict(status='passed', checks={'some_check': True}),
                      dict(status='passed', checks=[dict(name='ok', passed=True)])):
            with self.subTest(value=value), self.assertRaises(ValueError):
                receipt_kind(value)

    def test_wrong_worlds_episodes_control_dim_or_false_gate_refused(self):
        for mutation in ('worlds', 'episodes', 'actions', 'gate', 'scope'):
            value = normal()
            if mutation == 'worlds': value['num_envs'] = 2
            if mutation == 'episodes': value['episodes_started_per_world'] = [1, 3, 1, 3]
            if mutation == 'actions': value['action_dim'] = 1
            if mutation == 'gate': value['checks']['actual_selected_scientific_lineage_cleared'] = False
            if mutation == 'scope': value['complete_mobile_workflow_qualified'] = True
            with self.subTest(mutation=mutation), self.assertRaises(ValueError):
                receipt_kind(value)


if __name__ == '__main__':
    unittest.main()
