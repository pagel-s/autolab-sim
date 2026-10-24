"""Exact145 arrays and explicit postterminal-contract provenance; no solver."""
import copy
import http.client
import json
from pathlib import Path
import tempfile
import threading
import unittest
from labenv.contact_cycle_observer_v1 import RecordedCycles as OriginalCycles
from labenv.contact_cycle_observer_v2 import RecordedCycles, digest, server

ROOT = Path(__file__).resolve().parents[1]
CAMPAIGN = 'reports/native-contact-short-cycle-cpu-003'
ORIGINAL = 'reports/native-contact-short-cycle-cpu-v3-independent-assessment-001/qualification.json'


class PostterminalReplayTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory(dir=ROOT/'reports')
        cls.folder = Path(cls.temp.name)
        cls.catalog = cls.folder/'catalog.json'
        cls.aggregate_sha = digest((ROOT/CAMPAIGN/'qualification.json').read_bytes())
        cls.original_sha = digest((ROOT/ORIGINAL).read_bytes())
        cls.catalog.write_text(json.dumps(dict(schema_version='contact-cycle-observer-catalog-1',
            campaign=CAMPAIGN, campaign_sha256=cls.aggregate_sha,
            assessment=ORIGINAL, assessment_sha256=cls.original_sha)))
        cls.cycles = RecordedCycles(ROOT, cls.catalog)

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def fixture_disclosure(self):
        return dict(schema_version='native-contact-short-cycle-independent-audit-4',
            posthoc_operational_audit=True, original_refusal_preserved=True,
            numerical_method_and_limits_unchanged=True,
            original_assessment_path=ORIGINAL, original_assessment_sha256=self.original_sha,
            original_assessment_status='not_qualified',
            operational_audit_scope='Explicit unit fixture of disclosure validation only; no qualification.')

    def test_actual145_projection_preserves_original_refusal_and_all_payload_bytes(self):
        old = OriginalCycles(ROOT, self.catalog)
        self.assertEqual(self.cycles.payloads, old.payloads)
        self.assertEqual(self.cycles.catalog['assessment']['status'], 'not_qualified')
        self.assertEqual(self.cycles.catalog['assessment']['error'],
            "FileNotFoundError(2, 'No such file or directory')")
        self.assertFalse(self.cycles.catalog['assessment']['posthoc_operational_audit'])
        self.assertEqual(sum(x['recorded_steps'] for x in self.cycles.catalog['cases']), 2160)
        for item in self.cycles.catalog['cases']:
            data = json.loads(self.cycles.payloads[item['id']])
            self.assertAlmostEqual(data['actual_mass_g'], 8.000001231948772, places=9)
            self.assertEqual(len(data['frames']), 97)
            self.assertEqual(len(data['surface_triangles']), 300)
        self.cycles.guard()

    def test_schema4_requires_each_explicit_disclosure_and_same_original_campaign(self):
        fixture = self.fixture_disclosure()
        value = self.cycles.audit_provenance(fixture, ROOT/CAMPAIGN, self.aggregate_sha)
        self.assertTrue(value['original_refusal_preserved'])
        for key in ('posthoc_operational_audit', 'original_refusal_preserved',
                    'numerical_method_and_limits_unchanged'):
            altered = copy.deepcopy(fixture)
            altered[key] = False
            with self.assertRaises(ValueError):
                self.cycles.audit_provenance(altered, ROOT/CAMPAIGN, self.aggregate_sha)
        for key, value in [('original_assessment_status', 'passed'), ('operational_audit_scope', ''),
                           ('original_assessment_sha256', '0'*64),
                           ('original_assessment_path', '/tmp/not-an-admitted-assessment.json')]:
            altered = copy.deepcopy(fixture)
            altered[key] = value
            with self.assertRaises(ValueError):
                self.cycles.audit_provenance(altered, ROOT/CAMPAIGN, self.aggregate_sha)
        with self.assertRaises(ValueError):
            self.cycles.audit_provenance(fixture, ROOT/'reports/unrelated', self.aggregate_sha)

    def test_new_gateway_root_and_script_share_fixed_host_and_source_guards(self):
        changed = False
        def guard():
            if changed:
                raise ValueError('Explicit changed-source fixture')
        web = server(ROOT, 0, self.cycles, guard)
        worker = threading.Thread(target=web.serve_forever, daemon=True)
        worker.start()
        def request(path, host=None):
            connection = http.client.HTTPConnection('127.0.0.1', web.server_port)
            connection.request('GET', path, headers={} if host is None else {'Host': host})
            response = connection.getresponse()
            code, body = response.status, response.read()
            connection.close()
            return code, body
        try:
            code, body = request('/')
            self.assertEqual(code, 200)
            self.assertIn(b'Audit provenance is not yet verified', body)
            self.assertIn(b'/contact-cycle-v2.js', body)
            self.assertEqual(request('/contact-cycle-v2.js')[0], 200)
            self.assertEqual(request('/api/cycles'), (200, self.cycles.catalog_bytes))
            self.assertEqual(request('/reports/private.json')[0], 404)
            self.assertEqual(request('/', 'external.invalid')[0], 403)
            changed = True
            self.assertEqual(request('/')[0], 503)
            self.assertEqual(request('/api/cycles')[0], 503)
        finally:
            web.shutdown()
            web.server_close()
            worker.join()


if __name__ == '__main__':
    unittest.main()
