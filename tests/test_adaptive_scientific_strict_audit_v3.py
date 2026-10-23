from copy import deepcopy
from pathlib import Path
import unittest

from labenv.adaptive_scientific_strict_audit_v3 import domain_checks, mask_qualification_flags, owner_binding_checks
from labenv.native_token_assessment import assess_text


class AdaptiveStrictAuditTests(unittest.TestCase):
    def fixture(self):
        root = Path('/package'); folder = root/'reports/campaign'
        design = dict(split='test', seed=123, candidate_count=8, budget=3, max_decisions=14, measurement_kind='bear-recorded-specific-absorption')
        child = [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u', str(root/'scripts/run_adaptive_scientific_campaign_v3.py'), '--after-owner-record', str(root/'reports/development-owned-qualification-053/launch.json'), '--split', 'test', '--seed', '123', '--candidate-count', '8', '--budget', '3', '--max-decisions', '14', '--output', str(folder)]
        command = [str(root/'vendor/IsaacLab/.venv/bin/python'), '-X', 'faulthandler', '-u', str(root/'scripts/run_owned_command.py'), '--output', str(root/'reports/development-owned-qualification-088/command'), '--', *child]
        launch = dict(jobs=[dict(pid=100, start_ticks=1234, command=command)])
        owner = dict(status='running', coordinator_pid=100, owned_pid=101, owned_start_ticks=1235, command=child)
        terminal = {**deepcopy(owner), 'status': 'exited', 'returncode': 0, 'stopped': True, 'termination_signal': None, 'finished_utc': '2026-10-23T20:00:00+00:00'}
        def process(role, pid, parent, ticks, argv):
            fields = ['S', str(parent), *(['0'] * 17), str(ticks), '0', '0']
            return dict(role=role, pid=pid, start_ticks=ticks, command=argv, cwd=str(root), state='S', stat=f'{pid} (python) '+ ' '.join(fields))
        observation = dict(schema_version='adaptive-live-owner-observation-1', status='live_owner_generations_verified', scientific_success_inferred=False,
                           observed_utc='2026-10-23T19:00:00+00:00', processes=[process('supervisor', 100, 99, 1234, command), process('coordinator', 101, 100, 1235, child)])
        campaign = dict(coordinator_pid=101, measurement_kind='bear-recorded-specific-absorption')
        return launch, deepcopy(launch), owner, observation, terminal, campaign, design, root, folder

    def check_fixture(self, values):
        return owner_binding_checks(*values[:7], root=values[7], folder=values[8])

    def test_actual_preterminal_and_terminal_chain_accepts_only_exact_generation(self):
        values = list(self.fixture())
        self.assertTrue(all(r['passed'] for r in self.check_fixture(values)))
        values[4]['owned_start_ticks'] += 1
        failed = [r['name'] for r in self.check_fixture(values) if not r['passed']]
        self.assertIn('exact_child_pid_start_and_argv_across_terminal_boundary', failed)

    def test_coordinator_argv_substitution_fails_even_with_same_pid_and_ticks(self):
        values = list(self.fixture())
        values[4]['command'][-1] = '/package/reports/replacement'
        failed = [r['name'] for r in self.check_fixture(values) if not r['passed']]
        self.assertIn('exact_child_pid_start_and_argv_across_terminal_boundary', failed)
        self.assertIn('exact_actor_entrypoint_and_reserved_arguments', failed)

    def test_valid_vocabulary_ids_decoding_to_different_reply_are_not_enough(self):
        row = dict(native_request=dict(n_predict=4), native_response=dict(content='Hello', tokens=[1, 2], tokens_predicted=2, tokens_evaluated=5, stop_type='eos'), inference=dict(text='Hello'))
        result = assess_text(row, 'World<eos>', vocabulary_size=10, eos_id=2, eos_text='<eos>')
        self.assertFalse(result['token_text_integrity_passed'])

    def test_provider_domain_substitution_does_not_inherit_recorded_score(self):
        _, _, _, _, _, campaign, design, _, _ = self.fixture()
        agent = dict(measurement_kind='bear-recorded-specific-absorption', trials=[dict(public=dict(measurement_kind='native-spatial-elastic-at-eight-percent', measurement=dict(source_kind='recorded_data')))])
        self.assertFalse(domain_checks(campaign, agent, design)[0]['passed'])

    def test_any_strict_gap_masks_subordinate_qualification_flags(self):
        value = dict(execution_integrity_passed=True, recommendation_scientifically_valid=True, wire=dict(execution_integrity_passed=True, token_text_integrity_passed=True), discovery_established=False, count=3)
        result = mask_qualification_flags(value, False)
        self.assertFalse(result['recommendation_scientifically_valid'])
        self.assertFalse(result['wire']['execution_integrity_passed'])
        self.assertFalse(result['wire']['token_text_integrity_passed'])
        self.assertEqual(result['count'], 3)


if __name__ == '__main__': unittest.main()
