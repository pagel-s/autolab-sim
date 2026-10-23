from copy import deepcopy
import json
from pathlib import Path
from statistics import mean
import unittest

from labenv.biology_agent_campaign import public_plate, digest
from labenv.biology_evidence_contract_v2 import EvidenceRepeatCampaign, plate_contrast, contrast_analysis

ROOT = Path(__file__).resolve().parents[1]


class BiologyEvidenceContractV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.initial = public_plate(json.loads((ROOT/'reports/biology-fresh-repeats-002/measurement-0.json').read_text()))
        # A completed real physical transaction is a fixture, not a migrated
        # future request or a newly claimed measurement in the v2 campaign.
        cls.prepared_fixture = json.loads((ROOT/'reports/biology-agent-repeat-002/preparations/preparation-000/assessment.json').read_text())['measurement']

    def prepared(self, name):
        value = deepcopy(self.__class__.prepared_fixture)
        value['preparation_id'] = name
        for row in value['formulations']:
            for i, reading in enumerate(row['readings']):
                reading['replicate_id'] = f'{name}:{row["id"]}:{i}'
        return value

    def test_source_contrast_is_fixed_before_fresh_leaderboard_changes(self):
        c = EvidenceRepeatCampaign(self.initial)
        target = c.observe()['matched_control_contrast']['target']
        self.assertEqual((target['leader'], target['challenger']), ('AB-row-95', 'AB-row-114'))
        self.assertEqual(target['source_public_sha256'], digest(self.initial))
        c.apply(0, acquired=self.prepared('fixture-1'), physical_receipt=dict(physical_device_jobs_qualified=True))
        observation = c.observe()
        self.assertEqual(observation['matched_control_contrast']['target'], target)
        self.assertEqual(observation['preparations'][0]['rows'][1]['formulation'], 'AB-row-101')
        contrast = observation['matched_control_contrast']['fresh_preparations']['per_preparation'][0]
        self.assertEqual(contrast['source_challenger'], 'AB-row-114')

    def test_paired_contrast_uses_same_plate_controls_and_shared_denominator(self):
        c = EvidenceRepeatCampaign(self.initial)
        raw = self.prepared('fixture-1')
        by_id = {r['id']: r for r in raw['formulations']}
        def avg(row): return mean(r['fluorescence_au'] for r in row['readings'] if r['quality'] == 'reported')
        background = avg(next(r for r in raw['formulations'] if r['role'] == 'background'))
        reference = avg(next(r for r in raw['formulations'] if r['role'] == 'reference'))
        result = plate_contrast(raw, c.target)
        expected = (avg(by_id['AB-row-95'])-avg(by_id['AB-row-114']))/(reference-background)
        self.assertAlmostEqual(result['leader_minus_challenger'], expected)
        transformed = deepcopy(raw)
        for row in transformed['formulations']:
            for r in row['readings']: r['fluorescence_au'] = 3*r['fluorescence_au']+170
        changed = plate_contrast(transformed, c.target)
        self.assertAlmostEqual(changed['leader_minus_challenger'], result['leader_minus_challenger'])
        self.assertAlmostEqual(changed['within_preparation_technical_delta_standard_error'], result['within_preparation_technical_delta_standard_error'])

    def test_repeated_analysis_is_explicitly_cached_and_does_not_create_evidence(self):
        c = EvidenceRepeatCampaign(self.initial)
        c.apply(0, acquired=self.prepared('fixture-1'), physical_receipt=dict(physical_device_jobs_qualified=True))
        a, b = c.apply(2), c.apply(2)
        self.assertFalse(a['cached']); self.assertTrue(b['cached'])
        self.assertEqual(a['analysis'], b['analysis'])
        self.assertEqual(a['analysis_receipt'], b['analysis_receipt'])
        self.assertEqual(b['evidence_delta']['new_prepared_plate_observations'], 0)
        o = c.observe()
        self.assertEqual(o['data_receipt']['input_preparation_ids'], ['fixture-1'])
        self.assertEqual(o['evidence_units']['candidate_formulations'], 113)
        self.assertEqual(o['evidence_units']['distinct_fresh_simulated_preparations'], 1)
        uncertainty = o['matched_control_contrast']['fresh_preparations']
        self.assertIsNone(uncertainty['between_preparation_sd'])
        self.assertEqual(uncertainty['between_preparation_uncertainty'], 'not_estimable_with_fewer_than_two_distinct_preparations')
        self.assertFalse(uncertainty['empirical_prediction_qualified'])

    def test_fresh_preparation_invalidates_analysis_without_forcing_an_action(self):
        c = EvidenceRepeatCampaign(self.initial)
        receipt = dict(physical_device_jobs_qualified=True)
        c.apply(0, acquired=self.prepared('fixture-1'), physical_receipt=receipt); c.apply(2)
        c.apply(0, acquired=self.prepared('fixture-2'), physical_receipt=receipt)
        self.assertFalse(c.observe()['analysis_state']['current'])
        self.assertEqual(c.observe()['data_receipt']['data_revision'], 2)
        self.assertEqual([m['choice'] for m in c.menu()], list(range(5)))
        self.assertFalse(c.menu()[0]['available'])
        self.assertEqual(c.apply(4)['outcome'], 'refused')
        analyzed = c.apply(2)
        self.assertFalse(analyzed['cached'])
        self.assertEqual(analyzed['matched_control_contrast']['n_independent_simulated_preparations'], 2)
        self.assertEqual(analyzed['matched_control_contrast']['between_preparation_uncertainty'], 'descriptive_uncalibrated')
        final = c.apply(4)['final']
        self.assertIsNone(final['empirical_recommendation'])
        self.assertFalse(final['empirical_prediction_qualified'])

    def test_source_and_duplicate_preparations_cannot_become_fresh_units(self):
        c = EvidenceRepeatCampaign(self.initial)
        with self.assertRaisesRegex(ValueError, 'Existing source'):
            contrast_analysis([dict(self.initial, preparation_id='renamed-source')], c.target)
        with self.assertRaisesRegex(ValueError, 'Distinct fresh'):
            contrast_analysis([self.prepared('same'), self.prepared('same')], c.target)
        unresolved = c.apply(3)
        self.assertEqual(unresolved['final']['kind'], 'unresolved')
        self.assertEqual(unresolved['final']['n_independent_simulated_preparations'], 0)
        self.assertEqual(c.preparations, [])

    def test_short_analysis_prefix_is_not_a_budget_exhausted_campaign(self):
        from labenv.biology_evidence_audit_v2 import terminal_budget_satisfied
        c = EvidenceRepeatCampaign(self.initial, action_budget=8)
        c.apply(1)
        self.assertFalse(terminal_budget_satisfied(c, c.events, 'action_budget_exhausted'))
        for _ in range(7): c.apply(1)
        self.assertTrue(terminal_budget_satisfied(c, c.events, 'action_budget_exhausted'))
        self.assertFalse(terminal_budget_satisfied(c, c.events, 'agent_finalized'))
        final = EvidenceRepeatCampaign(self.initial); final.apply(3)
        self.assertTrue(terminal_budget_satisfied(final, final.events, 'agent_finalized'))
        with self.assertRaisesRegex(ValueError, 'Campaign has ended'):
            final.apply(1)

    def test_conservative_source_snapshot_includes_package_and_dynamic_workers(self):
        from labenv.adaptive_source_closure_v3 import application_dependencies
        entries = ['scripts/run_biology_evidence_agent_v2.py', 'labenv/biology_evidence_audit_v2.py']
        paths = {str(p.relative_to(ROOT)) for p in application_dependencies(ROOT, entries)}
        required = {'labenv/__init__.py', 'scripts/__init__.py', 'scripts/run_biology_repeat_agent.py',
                    'scripts/qualify_native_token_integrity.py', 'scripts/run_multi_episode.py',
                    'labenv/biology_backend.py', 'labenv/biology_evidence_contract_v2.py', 'labenv/biology_support_qualification.py'}
        # scripts is a plain import directory in some checkouts.
        required = {p for p in required if (ROOT/p).exists()}
        self.assertTrue(required.issubset(paths))


if __name__ == '__main__':
    unittest.main()
