"""Two preserved actual refusals and unchanged recorded data; no physics."""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from labenv.contact_cycle_observer_v2 import RecordedCycles as PriorCycles
from labenv.contact_cycle_observer_v3 import RecordedCycles, digest

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = 'reports/native-contact-short-cycle-cpu-003'
ORIGINAL = 'reports/native-contact-short-cycle-cpu-v3-independent-assessment-001/qualification.json'
PRIOR = 'reports/native-contact-short-cycle-cpu-v4-independent-assessment-001/qualification.json'


class PreservedComparisonRefusalTests(unittest.TestCase):
    def setUp(self):
        self.cycles = RecordedCycles.__new__(RecordedCycles)
        self.cycles.root = ROOT
        self.cycles.inputs = {}
        self.aggregate_sha = digest((ROOT/CAMPAIGN/'qualification.json').read_bytes())

    def fixture_disclosure(self):
        return dict(schema_version='native-contact-short-cycle-independent-audit-5',
            posthoc_operational_audit=True, original_refusal_preserved=True,
            numerical_method_and_limits_unchanged=True,
            original_assessment_path=ORIGINAL,
            original_assessment_sha256=digest((ROOT/ORIGINAL).read_bytes()),
            original_assessment_status='not_qualified',
            prior_operational_assessment_path=PRIOR,
            prior_operational_assessment_sha256=digest((ROOT/PRIOR).read_bytes()),
            prior_operational_assessment_status='not_qualified',
            prior_operational_refusal_preserved=True,
            operational_audit_scope='Disclosure-only unit fixture. No actual V5 qualification.')

    def test_schema5_preserves_both_exact_failed_assessments_in_public_provenance(self):
        fixture = self.fixture_disclosure()
        result = self.cycles.audit_provenance(fixture, ROOT/CAMPAIGN, self.aggregate_sha)
        self.assertEqual(result['original_assessment_status'], 'not_qualified')
        self.assertEqual(result['prior_operational_assessment_status'], 'not_qualified')
        self.assertIn(PRIOR, result['operational_audit_scope'])
        self.assertIn(fixture['prior_operational_assessment_sha256'], result['operational_audit_scope'])
        self.assertEqual(self.cycles.inputs[PRIOR], fixture['prior_operational_assessment_sha256'])
        self.cycles.guard()

    def test_unsupported_or_unrelated_prior_refusal_is_rejected(self):
        fixture = self.fixture_disclosure()
        for field, value in [('prior_operational_refusal_preserved', False),
                ('prior_operational_assessment_status', 'passed'),
                ('prior_operational_assessment_path', ORIGINAL),
                ('prior_operational_assessment_sha256', '0'*64)]:
            altered = copy.deepcopy(fixture)
            altered[field] = value
            with self.assertRaises(ValueError):
                self.cycles.audit_provenance(altered, ROOT/CAMPAIGN, self.aggregate_sha)

    def test_actual_legacy_campaign_payloads_and_acquisition_clocks_remain_exact(self):
        with tempfile.TemporaryDirectory(dir=ROOT/'reports') as folder:
            catalog = Path(folder)/'catalog.json'
            catalog.write_text(json.dumps(dict(schema_version='contact-cycle-observer-catalog-1',
                campaign=CAMPAIGN, campaign_sha256=self.aggregate_sha,
                assessment=ORIGINAL, assessment_sha256=digest((ROOT/ORIGINAL).read_bytes()))))
            old = PriorCycles(ROOT, catalog)
            new = RecordedCycles(ROOT, catalog)
            self.assertEqual(new.payloads, old.payloads)
            self.assertEqual(sum(x['recorded_steps'] for x in new.catalog['cases']), 2160)
            for body in new.payloads.values():
                data = json.loads(body)
                self.assertEqual(len(data['frames']), 97)
                for frame in data['frames']:
                    self.assertAlmostEqual(frame['time_s'], (frame['step']+1)*data['dt_s'])


if __name__ == '__main__':
    unittest.main()
