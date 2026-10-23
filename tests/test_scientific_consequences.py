from copy import deepcopy
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from labenv import scientific_consequences as science

ROOT = Path(__file__).resolve().parents[1]


class ScientificConsequencesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.report = science.build_report(ROOT)

    def test_all_eight_original_worlds_and_two_complete_independent_audits(self):
        self.assertEqual(tuple(self.report['runs']), science.RUNS)
        for run, payload in self.report['runs'].items():
            self.assertEqual([w['world'] for w in payload['worlds']], list(range(4)))
            self.assertEqual(payload['original_audit']['check_count'], 386)
            self.assertEqual(payload['original_audit']['operationally_completed_worlds'], 4)
            self.assertEqual(len(payload['all_pairwise_arithmetic']), 6)
            q = json.loads((ROOT/'reports'/run/'execution/session/physical/qualification.json').read_text())
            for w in payload['worlds']:
                self.assertEqual(w['native_physx_mass_kg'], q['specimen_dynamics']['body_mass_kg'][w['world']])
                # Authored specimen mass is close but is explicitly NOT the evaluator denominator.
                self.assertNotEqual(w['native_physx_mass_kg'], q['specimens']['specimens'][w['world']]['mass_kg']
                                    if isinstance(q['specimens'], dict) else q['specimens'][w['world']]['mass_kg'])
        self.assertEqual([p['original_audit']['scientifically_valid_worlds'] for p in self.report['runs'].values()], [4, 2])

    def test_actual_recorded_bias_changes_illustrative_pair_without_hiding_other_worlds(self):
        model = self.report['runs'][science.RUNS[1]]
        w1, w2, w3 = [model['worlds'][i] for i in (1, 2, 3)]
        self.assertAlmostEqual(w1['elastic_energy_per_accepted_mass_J_per_kg'], .13200550895659185)
        self.assertAlmostEqual(w3['elastic_energy_per_accepted_mass_J_per_kg'], .24077465061497866)
        self.assertAlmostEqual(w3['elastic_energy_per_physx_mass_J_per_kg'], .08909041355639198)
        self.assertAlmostEqual(w3['normalization_distortion_factor'], 2.7025876410661667)
        self.assertGreater(w2['elastic_energy_per_accepted_mass_J_per_kg'], w3['elastic_energy_per_accepted_mass_J_per_kg'])
        self.assertEqual(model['illustrative_pair']['apparent_higher_world'], 3)
        self.assertEqual(model['illustrative_pair']['physx_normalized_higher_world'], 1)
        self.assertTrue(model['illustrative_pair']['strict_rank_reversal'])
        # Equal normalized same-architecture results must remain ties.
        pair = next(p for p in model['all_pairwise_arithmetic'] if p['worlds'] == [0, 3])
        self.assertIsNone(pair['physx_normalized_higher_world'])

    def test_actual_sensor_inspection_is_distinct_from_post_hoc_mass_discrepancy(self):
        reference, model = self.report['runs'].values()
        self.assertTrue(all(not w['external_support_inspected_by_controller'] and not w['support_observations'] for w in model['worlds']))
        self.assertTrue(all(w['external_support_inspected_by_controller'] for w in reference['worlds']))
        for w in reference['worlds'][2:]:
            self.assertGreater(w['support_observations'][0]['external_vertical_force_N'], .05)
            self.assertEqual(w['recorded_balance_readings'], 2)
            self.assertGreater(w['accepted_mass_kg'], 2*w['initial_mass_kg'])
            self.assertEqual(w['accepted_revision'], 1)
        for payload in self.report['runs'].values():
            self.assertTrue(payload['evaluator_only'] and payload['never_agent_input'])
            self.assertFalse(any(payload['claims'].values()))

    def test_changed_original_mass_receipt_is_rejected_by_existing_audit_binding(self):
        original = science.sha256
        def changed(path):
            if str(path).endswith('/physical/qualification.json'):
                return '0'*64
            return original(path)
        with patch.object(science, 'sha256', side_effect=changed):
            with self.assertRaisesRegex(ValueError, 'Original audit input changed'):
                science.project_run(ROOT, science.RUNS[1])

    def test_omitted_world_changed_arithmetic_and_upgraded_claim_are_rejected(self):
        for mutation in ('omit', 'arithmetic', 'claim'):
            bad = deepcopy(self.report)
            payload = bad['runs'][science.RUNS[1]]
            if mutation == 'omit': payload['worlds'].pop()
            elif mutation == 'arithmetic': payload['worlds'][3]['elastic_energy_per_physx_mass_J_per_kg'] = .5
            else: payload['claims']['comparative_rehearsal_benefit_established'] = True
            with self.assertRaisesRegex(ValueError, 'differs from original evidence'):
                science.verify_report(ROOT, bad)


if __name__ == '__main__':
    unittest.main()
