"""CPU-only admission tests; no native room or model call is implied."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from integrations.arena import qualify_native_source_scientist_v1 as driver
from labenv.native_recorded_compression_v2 import RecordedCompressionFactory
from labenv.native_measurement_domain_v1 import RecordedCompressionDomain

ROOT = Path(__file__).resolve().parents[1]


class NativeSourceScientistDriverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = json.loads((ROOT/'reports/native-recorded-source-preflight-002/specimens.json').read_bytes())

    def test_one_world_uses_one_exact_published_specimen_and_matching_domain(self):
        for row in self.original['specimens']:
            selected = driver.select_specimen(self.original, row['id'])
            factory = RecordedCompressionFactory(selected)
            domain = RecordedCompressionDomain(selected, ROOT/'reports/UNEXECUTED-TEST-PATH')
            self.assertEqual(len(factory.contract['bindings']), 1)
            self.assertEqual(domain.specimens, factory.contract['native_specimens']['specimens'])
            self.assertEqual(domain.specimens[0], row)
            self.assertEqual(factory.contract['bindings'][0]['mass_kg'], row['mass_kg'])
            self.assertEqual(domain.compile_plan(driver.PLAN), [dict(kind='accept')])
        self.assertFalse((ROOT/'reports/UNEXECUTED-TEST-PATH').exists())

    def test_selection_preserves_identity_and_all_original_fields_without_aliases(self):
        original = deepcopy(self.original); original['selection_context'] = {'note': ['raw source identity']}
        expected = deepcopy(original)
        selected = driver.select_specimen(original, original['specimens'][1]['id'])
        self.assertEqual(selected['specimens'], [expected['specimens'][1]])
        self.assertEqual(selected['selection_context'], expected['selection_context'])
        selected['specimens'][0]['compression']['theta'] = 999
        selected['selection_context']['note'].append('mutated')
        self.assertEqual(original, expected)

    def test_ambiguous_partial_or_nonstring_specimen_selection_is_refused(self):
        for identity in ('candidate', '', ' ', None, 0, True, ['candidate-00']):
            with self.subTest(identity=identity), self.assertRaises(ValueError):
                driver.select_specimen(self.original, identity)
        for rows in ([], [{'id': 'same'}, {'id': 'same'}], [None], [{'id': True}]):
            with self.subTest(rows=rows), self.assertRaises(ValueError):
                driver.select_specimen({'specimens': rows}, 'same')

    def test_worker_is_exact_native_entry_with_explicit_model_service(self):
        output = ROOT/'reports/UNEXECUTED-SOURCE-MODEL'
        service = ROOT/'reports/local-cpu-quant-agent-002'
        self.assertEqual(driver.worker_command(output, service), [
            str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(ROOT/driver.ENTRY), '--worker', '--output', str(output), '--model-service', str(service)])
        self.assertEqual(driver.PLAN, dict(schema_version='native-source-scientific-plan-1',
                                          commands=[dict(action='accept_result')]))
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
