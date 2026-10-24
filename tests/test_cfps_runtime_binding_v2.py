"""Explicit mixed-runtime contract fixtures; never actual agent/model calls."""
from copy import deepcopy
from pathlib import Path
import unittest

from labenv.cfps_runtime_binding_v2 import (campaign_command, environment, prepare_profile,
    review_command, supervisor_command, validate_host_role, validate_profile)
from labenv.cfps_structured_audit_v1 import token_command
from labenv.cfps_structured_terminal_v1 import owner_checks as v1_owner_checks
from labenv.cfps_structured_terminal_v2 import owner_checks
from tests import test_cfps_structured_terminal_v1 as receipt_fixtures

ROOT = Path(__file__).resolve().parents[1]


class MixedCFPSRuntimeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Reopens the actual immutable164 qualification and interpreter/bootstrap
        # bytes; no child, model, HTTP or GPU call is made.
        cls.profile = prepare_profile()

    def receipt(self):
        campaign = ROOT/'reports/UNIT-MIXED-CAMPAIGN'; owner = ROOT/'reports/UNIT-MIXED-OWNER/launch.json'
        value = receipt_fixtures.receipt_fixture(campaign, owner)
        child = campaign_command(campaign, value['design']['model_service'], self.profile)
        supervisor = supervisor_command(owner, child, self.profile)
        value['launch']['jobs'][0]['command'] = supervisor
        value['life']['command'] = child
        value['proof']['launch'] = receipt_fixtures.snap(value['launch'])
        live = value['proof']['child_owner']['record']; live['command'] = child
        value['proof']['child_owner'] = receipt_fixtures.snap(live)
        value['proof']['supervisor']['command'] = supervisor
        value['proof']['child']['command'] = child
        for row, role in [(value['proof']['supervisor'], 'supervisor'), (value['proof']['child'], 'actor'),
                          (value['token_proof']['child'], 'token')]:
            binding = self.profile['roles'][role]
            row['runtime'] = dict(role=role, executable=binding['resolved_executable'], executable_sha256=binding['sha256'],
                environment=deepcopy(self.profile['environment']), stat_before=row['stat_before'], stat_after=row['stat_after'])
        return campaign, owner, value

    def test_actual_gate_and_current_profile_bytes_validate_without_claiming_old_repair(self):
        self.assertEqual(validate_profile(self.profile), self.profile)
        self.assertEqual(self.profile['isolated_suite_test_count'], 1191)
        self.assertFalse(self.profile['legacy_token_runtime_stability_qualified'])
        self.assertFalse(self.profile['old_runtime_crash_root_cause_identified'])
        self.assertNotEqual(self.profile['roles']['actor']['executable'], self.profile['roles']['token']['executable'])

    def test_new_commands_use_isolated_actor_and_honest_installed_token(self):
        campaign, owner, value = self.receipt()
        self.assertEqual(value['life']['command'][0], self.profile['roles']['actor']['executable'])
        self.assertEqual(value['token_life']['command'], token_command(campaign, value['design']['model_service']))
        self.assertEqual(value['token_life']['command'][0], self.profile['roles']['token']['executable'])
        self.assertTrue(owner_checks(**value, profile=self.profile, campaign=campaign, owner_record=owner)['passed'])
        # This explicitly does NOT satisfy the immutable v1 outer canonical API.
        self.assertFalse(v1_owner_checks(**value, campaign=campaign, owner_record=owner)['passed'])

    def test_profile_rejects_alias_change_bootstrap_runtime_gate_or_environment(self):
        for mutation in ['actor', 'token', 'bootstrap', 'gate', 'env']:
            value = deepcopy(self.profile)
            if mutation in ('actor', 'token'): value['roles'][mutation]['sha256'] = 'wrong'
            elif mutation == 'bootstrap': value['bootstrap']['sha256'] = 'wrong'
            elif mutation == 'gate': value['qualification_inputs'].clear()
            else: value['environment']['CUDA_VISIBLE_DEVICES'] = '0'
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): validate_profile(value)

    def test_live_role_evidence_rejects_false_binary_env_role_and_runtime_ppid(self):
        _, _, value = self.receipt()
        original = value['proof']['child']
        validate_host_role(original, 'actor', self.profile)
        for mutation in ['executable', 'sha', 'env', 'role', 'parent']:
            row = deepcopy(original)
            if mutation == 'executable': row['runtime']['executable'] = self.profile['roles']['token']['resolved_executable']
            elif mutation == 'sha': row['runtime']['executable_sha256'] = 'wrong'
            elif mutation == 'env': row['runtime']['environment']['PYTHONMALLOC'] = 'malloc'
            elif mutation == 'role': row['runtime']['role'] = 'token'
            else: row['runtime']['stat_after'] = receipt_fixtures.stat(row['pid'], 999, row['start_ticks'])
            with self.subTest(mutation=mutation), self.assertRaises(ValueError): validate_host_role(row, 'actor', self.profile)

    def test_new_owner_rejects_false_token_runtime_generation_and_forced_receipt(self):
        campaign, owner, original = self.receipt()
        for mutation in ['token_binary', 'actor_ticks', 'token_parent', 'forced']:
            value = deepcopy(original)
            if mutation == 'token_binary': value['token_proof']['child']['runtime']['executable'] = self.profile['roles']['actor']['resolved_executable']
            elif mutation == 'actor_ticks': value['life']['owned_start_ticks'] += 1
            elif mutation == 'token_parent': value['token_proof']['child']['stat_after'] = receipt_fixtures.stat(42003, 999, 1003)
            else: value['token_life']['forced_kill'] = True
            with self.subTest(mutation=mutation):
                self.assertFalse(owner_checks(**value, profile=self.profile, campaign=campaign, owner_record=owner)['passed'])

    def test_explicit_environment_and_reviewer_command_are_scoped_not_global_mutations(self):
        original = {'KEEP': 'value', 'PYTHONMALLOC': 'debug', 'PYTHONHOME': '/wrong', 'LD_PRELOAD': '/wrong'}
        actual = environment(self.profile, original)
        self.assertEqual(original['PYTHONMALLOC'], 'debug')
        self.assertNotIn('PYTHONMALLOC', actual)
        self.assertNotIn('LD_PRELOAD', actual)
        self.assertEqual(actual['KEEP'], 'value')
        self.assertEqual(actual['CUDA_VISIBLE_DEVICES'], '')
        command = review_command(ROOT/'reports/C', ROOT/'reports/O/launch.json', ROOT/'reports/R',
                                 ROOT/'reports/P.json', self.profile)
        self.assertEqual(command[0], self.profile['roles']['reviewer']['executable'])
        self.assertIn('--runtime-profile', command)
        self.assertEqual(command[-2:], ['--after-owner-record', str(ROOT/'reports/O/launch.json')])


if __name__ == '__main__': unittest.main()
