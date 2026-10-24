"""Receipt fixtures and CPU replay; no processes or model calls are launched."""
from copy import deepcopy
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from labenv.cfps_gym_v1 import TransferConfig
from labenv.cfps_structured_audit_v1 import audit_campaign, token_command
from labenv.cfps_structured_terminal_v1 import (assess_terminal, campaign_command, mask_flags,
    owner_checks, supervisor_command)
from tests import test_cfps_structured_actor_v1 as actor_fixtures

ROOT = Path(__file__).resolve().parents[1]


def snap(value):
    raw = json.dumps(value, sort_keys=True)+'\n'
    return dict(record=deepcopy(value), raw=raw, sha256=hashlib.sha256(raw.encode()).hexdigest())


def stat(pid, parent, ticks):
    fields = ['S', str(parent)]+['0']*17+[str(ticks)]
    return f'{pid} (UNIT FIXTURE NOT HOST OBSERVATION) '+ ' '.join(fields)


def observed(pid, parent, ticks, command):
    return dict(pid=pid, start_ticks=ticks, command=command, cwd=str(ROOT), observed_live=True,
                stat_before=stat(pid, parent, ticks), stat_after=stat(pid, parent, ticks))


def receipt_fixture(campaign, owner_record):
    service = ROOT/'reports/UNIT-FIXTURE-NOT-A-SERVICE'
    design = dict(configuration=asdict(TransferConfig()), max_output_tokens=512, model_service=str(service))
    child = campaign_command(campaign, service)
    outer = supervisor_command(owner_record, child)
    launch = dict(output=str(campaign), jobs=[dict(pid=42001, start_ticks=1001, command=outer)])
    live = dict(status='running', coordinator_pid=42001, owned_pid=42002, owned_start_ticks=1002,
                command=child, started_utc='2026-10-24T00:00:00+00:00')
    life = dict(live, status='exited', returncode=0, stopped=True, termination_signal=None,
                finished_utc='2026-10-24T00:03:00+00:00')
    proof = dict(schema_version='cfps-structured-owner-observation-1', observed_utc='2026-10-24T00:01:00+00:00',
        launch=snap(launch), child_owner=snap(live), supervisor=observed(42001, 42000, 1001, outer),
        child=observed(42002, 42001, 1002, child))
    token_live = dict(status='running', coordinator_pid=42002, owned_pid=42003, owned_start_ticks=1003,
        command=token_command(campaign, service), started_utc='2026-10-24T00:02:00+00:00')
    token_life = dict(token_live, status='exited', returncode=0, stopped=True, termination_signal=None,
        finished_utc='2026-10-24T00:02:30+00:00')
    token_proof = dict(observed_utc='2026-10-24T00:02:10+00:00', owner=snap(token_live),
        child=observed(42003, 42002, 1003, token_live['command']))
    return dict(launch=launch, life=life, proof=proof, token_life=token_life, token_proof=token_proof,
                run=dict(coordinator_pid=42002), design=design)


class StructuredCFPSTerminalTests(unittest.TestCase):
    def test_canonical_config_commands_make_cwd_service_and_budgets_explicit(self):
        folder = ROOT/'reports/UNIT-FIXTURE'; owner = ROOT/'reports/UNIT-OWNER/launch.json'
        config = TransferConfig(conditioning='PS', targets=('DH5', 'AB'), acquisition_budget=3,
                                decision_budget=9, acquisition_cost=.2, decision_cost=.03)
        child = campaign_command(folder, ROOT/'reports/UNIT-SERVICE', configuration=asdict(config), max_output_tokens=256)
        self.assertEqual(child[child.index('--targets')+1:child.index('--targets')+3], ['DH5','AB'])
        self.assertEqual(child[child.index('--decision-budget')+1], '9')
        self.assertEqual(child[child.index('--output-tokens')+1], '256')
        outer = supervisor_command(owner, child)
        self.assertEqual(outer[outer.index('--cwd')+1], str(ROOT))
        self.assertEqual(outer[outer.index('--')+1:], child)

    def test_consistent_receipt_fields_bind_actor_token_parent_and_lifetimes(self):
        campaign = ROOT/'reports/UNIT-FIXTURE'; owner = ROOT/'reports/UNIT-OWNER/launch.json'
        receipt = receipt_fixture(campaign, owner)
        result = owner_checks(**receipt, campaign=campaign, owner_record=owner)
        self.assertTrue(result['passed'], result)

    def test_forged_commands_generations_ppid_and_terminal_receipts_fail(self):
        campaign = ROOT/'reports/UNIT-FIXTURE'; owner = ROOT/'reports/UNIT-OWNER/launch.json'
        original = receipt_fixture(campaign, owner)
        changes = [
            ('wrong cwd argv', lambda d: d['launch']['jobs'][0]['command'].remove('--cwd')),
            ('wrong service', lambda d: d['design'].update(model_service=str(ROOT/'reports/OTHER'))),
            ('wrong actor generation', lambda d: d['life'].update(owned_start_ticks=2002)),
            ('wrong supervisor', lambda d: d['life'].update(coordinator_pid=999)),
            ('wrong actor PPID', lambda d: d['proof']['child'].update(stat_after=stat(42002, 999, 1002))),
            ('wrong token PPID', lambda d: d['token_proof']['child'].update(stat_before=stat(42003, 999, 1003))),
            ('postterminal observation', lambda d: d['proof'].update(observed_utc='2026-10-24T00:04:00+00:00')),
            ('missing raw snapshot hash', lambda d: d['proof']['child_owner'].update(sha256='wrong')),
            ('failed actor', lambda d: d['life'].update(returncode=1)),
            ('actor interrupted', lambda d: d['life'].update(interruption_signal=2)),
            ('token interrupted', lambda d: d['token_life'].update(termination_signal=15)),
            ('token still running', lambda d: d['token_life'].update(stopped=False)),
            ('contradictory forced kill', lambda d: d['token_life'].update(forced_kill=True)),
            ('wrong token command', lambda d: d['token_life']['command'].append('--extra')),
            ('token outlives actor', lambda d: d['token_life'].update(finished_utc='2026-10-24T00:05:00+00:00')),
            ('not live', lambda d: d['token_proof']['child'].update(observed_live=False)),
        ]
        for label, change in changes:
            value = deepcopy(original); change(value)
            with self.subTest(label=label):
                self.assertFalse(owner_checks(**value, campaign=campaign, owner_record=owner)['passed'])

    def test_failed_owner_masks_nested_qualification_not_recorded_raw_failure(self):
        original = dict(execution_integrity_passed=True, recorded_source_recommendation_completed=True,
            inner=dict(token_text_integrity_passed=True, empirical_prediction_qualified=False), result=dict(reason='Retained failure'))
        masked = mask_flags(original, False)
        self.assertFalse(masked['execution_integrity_passed'])
        self.assertFalse(masked['recorded_source_recommendation_completed'])
        self.assertFalse(masked['inner']['token_text_integrity_passed'])
        self.assertEqual(masked['result'], original['result'])
        self.assertTrue(original['execution_integrity_passed'])

    def test_composition_reopens_fresh_replay_current_bytes_and_worker_cleanup(self):
        with tempfile.TemporaryDirectory(prefix='UNIT-FIXTURE-cfps-owner-', dir=ROOT/'reports') as name:
            directory = Path(name); campaign = directory/'campaign'; campaign.mkdir()
            helper = actor_fixtures.StructuredCFPSTests()
            helper.whole_wire_fixture(campaign)
            owner = directory/'owner/launch.json'
            receipt = receipt_fixture(campaign, owner)
            def write(path, data):
                path.parent.mkdir(parents=True, exist_ok=True); path.write_text(json.dumps(data, indent=2)+'\n')
            run = json.loads((campaign/'run.json').read_text()); run['coordinator_pid'] = 42002
            design = json.loads((campaign/'design.json').read_text())
            design['model_service'] = receipt['design']['model_service']
            write(campaign/'design.json', design)
            run['design_sha256'] = hashlib.sha256((campaign/'design.json').read_bytes()).hexdigest()
            extras = ['labenv/cfps_structured_terminal_v1.py', 'scripts/review_cfps_structured_terminal_v1.py',
                      'labenv/contact_acquisition_baseline_v1.py', 'labenv/contact_protocol_assessment_v1.py', 'labenv/owned_job_dependency.py']
            current_file = directory/'UNIT-current-source.txt'; current_file.write_text('original unit fixture source')
            extras.append(str(current_file.relative_to(ROOT)))
            token = json.loads((campaign/'token-review/qualification.json').read_text())
            for relative in extras:
                raw = (ROOT/relative).read_bytes(); sha = hashlib.sha256(raw).hexdigest()
                run['source_sha256'][relative] = sha
                for prefix in ['frozen', 'token-review/sources']:
                    target = campaign/prefix/relative; target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
                token['input_sha256']['sources/'+relative] = sha
            # The source fixture is an extra non-Python admitted byte; all
            # existing captured Python/source files remain untouched.
            write(campaign/'run.json', run)
            write(campaign/'token-review/qualification.json', token)
            write(campaign/'token-command/owner.json', receipt['token_life'])
            write(owner, receipt['launch']); write(owner.parent/'command/owner.json', receipt['life'])
            base = audit_campaign(campaign)
            self.assertTrue(base['execution_integrity_passed'], base)
            write(campaign/'qualification.json', base)
            with patch('labenv.cfps_structured_terminal_v1.active_generation', return_value=False):
                assessed = assess_terminal(campaign, owner, receipt['proof'], receipt['token_proof'])
            self.assertTrue(assessed['execution_integrity_passed'], assessed)
            self.assertTrue(assessed['terminal_supervisor_qualified'])
            self.assertFalse(assessed['recorded_source_recommendation_completed'])
            current_file.write_text('changed unit fixture source')
            with patch('labenv.cfps_structured_terminal_v1.active_generation', return_value=False):
                failed = assess_terminal(campaign, owner, receipt['proof'], receipt['token_proof'])
            self.assertFalse(failed['execution_integrity_passed'])
            self.assertFalse(failed['terminal_supervisor_qualified'])
            self.assertFalse(failed['assessment']['execution_integrity_passed'])
            current_file.write_text('original unit fixture source')
            with patch('labenv.cfps_structured_terminal_v1.active_generation', return_value=True):
                failed = assess_terminal(campaign, owner, receipt['proof'], receipt['token_proof'])
            self.assertFalse(failed['terminal_supervisor_qualified'])


if __name__ == '__main__': unittest.main()
