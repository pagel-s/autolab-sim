"""CPU-only admission tests; no native room or model call is implied."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from types import SimpleNamespace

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
            self.assertEqual(factory.contract['bindings'][0]['recorded_mass_kg'], row['mass_kg'])
            self.assertEqual(domain.compile_plan(driver.PLAN), [
                dict(kind='accept', requested_action=dict(action='accept_result'))])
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

    def test_different_valid_source_or_changed_mass_cannot_borrow_reference(self):
        for row in reversed(self.original['specimens']):
            selected = driver.select_specimen(self.original, row['id'])
            driver.verify_reference_selection(selected, self.original)
            for field in ('id', 'mass_kg', 'compression'):
                changed = deepcopy(selected)
                changed['specimens'][0][field] = {'id': 'foreign', 'mass_kg': .008,
                    'compression': dict(row['compression'], theta=999)}[field]
                with self.subTest(field=field), self.assertRaises(ValueError):
                    driver.verify_reference_selection(changed, self.original)

    def test_worker_is_exact_native_entry_with_explicit_model_service(self):
        output = ROOT/'reports/UNEXECUTED-SOURCE-MODEL'
        service = ROOT/'reports/local-cpu-quant-agent-002'
        self.assertEqual(driver.worker_command(output, service), [
            str(ROOT/'vendor/IsaacLab-Arena/.venv/bin/python'), '-X', 'faulthandler', '-u',
            str(ROOT/driver.ENTRY), '--worker', '--output', str(output), '--model-service', str(service)])
        self.assertEqual(driver.PLAN, dict(schema_version='native-source-scientific-plan-1',
                                          commands=[dict(action='accept_result')]))
        self.assertFalse(output.exists())

    def test_ack_clock_records_actual_post_step_without_delivering_or_stepping(self):
        record = dict(decisions=[dict(epoch=2)], deliveries=[])
        policy = SimpleNamespace(pending=(0, 0, 0), actor=SimpleNamespace(record=record), delivery_clocks=[])
        base = SimpleNamespace(_sim_step_counter=120, cfg=SimpleNamespace(decimation=8))
        def actual_acknowledger(current):
            self.assertIs(current, base)
            record['deliveries'].append(dict(receipt=dict(native_consumption=dict(step=112))))
            policy.pending = None
        driver.acknowledge_with_clock(policy, base, actual_acknowledger)
        self.assertEqual(policy.delivery_clocks, [dict(decision_index=0, world=0, epoch=2,
            actual_acknowledgment_step=120, actual_decimation=8, consumed_step=112, delivery_index=0)])
        self.assertEqual(base._sim_step_counter, 120)
        driver.acknowledge_with_clock(policy, base, lambda current: None)
        self.assertEqual(len(policy.delivery_clocks), 1)

    def test_ack_clock_cannot_count_missing_or_extra_native_step_as_evidence(self):
        for change in ('no_delivery', 'extra_step'):
            record = dict(decisions=[dict(epoch=0)], deliveries=[])
            policy = SimpleNamespace(pending=(0, 0, 0), actor=SimpleNamespace(record=record), delivery_clocks=[])
            base = SimpleNamespace(_sim_step_counter=8, cfg=SimpleNamespace(decimation=8))
            def broken(current):
                if change == 'extra_step':
                    current._sim_step_counter += 8
                    record['deliveries'].append(dict(receipt=dict(native_consumption=dict(step=0))))
                    policy.pending = None
            with self.subTest(change=change), self.assertRaises(RuntimeError):
                driver.acknowledge_with_clock(policy, base, broken)
            self.assertEqual(policy.delivery_clocks, [])


if __name__ == '__main__':
    unittest.main()
