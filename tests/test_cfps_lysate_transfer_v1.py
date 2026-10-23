from copy import deepcopy
import json
from pathlib import Path
import tempfile
import unittest

from labenv.cfps_lysate_transfer_v1 import LysateTransferCampaign, TransferSources, normalized
from labenv.cfps_lysate_transfer_audit_v1 import assess_transcript

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT/'.cache/active_learning_cell_free'


def transcript(campaign, initial):
    return dict(configuration=dict(acquisition_budget=campaign.budget, conditioning=campaign.conditioning,
                                   targets=list(campaign.targets)), initial_observation=initial,
                events=deepcopy(campaign.events), final_observation=campaign.observe())


class TransferTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.sources = TransferSources(SOURCE)

    def test_actual_shared_recipe_identity_controls_and_exclusions(self):
        s = self.sources
        self.assertEqual(len(s.recipes), 111)
        self.assertEqual(len(s.exclusions), 6)
        for recipe in s.recipes:
            for context in ('AB', 'PS', 'DH5'):
                self.assertEqual(s.row(context, recipe)['recipe_id'], recipe)
        self.assertTrue(any(s.row('AB', r)['composition'] != s.row('DH5', r)['composition'] for r in s.recipes))
        self.assertEqual(s.controls('AB')['background']['source_csv_line'], 6)
        self.assertEqual(s.controls('AB')['reference']['source_csv_line'], 111)

    def test_target_readings_are_blinded_even_if_private_data_change(self):
        s = deepcopy(self.sources)
        c = LysateTransferCampaign(s)
        initial = c.observe()
        recipe = sorted(s.recipes)[0]
        s.panels['PS'][s.recipes[recipe]]['readings'][0]['fluorescence_au'] += 12345
        self.assertEqual(initial, c.observe())
        self.assertEqual(initial['acquired_target_observations'], {'PS': {'controls': None, 'recipes': {}}, 'DH5': {'controls': None, 'recipes': {}}})
        self.assertNotIn('oracle', json.dumps(initial))
        reply = c.apply(dict(action='acquire_recipe', context='PS', recipe_id=recipe))
        self.assertEqual(reply['observation'], s.row('PS', recipe))
        self.assertFalse(c.observe()['acquired_target_observations']['DH5']['recipes'])

    def test_acquisition_budget_caching_and_no_fake_independent_units(self):
        c = LysateTransferCampaign(self.sources, acquisition_budget=1)
        first = c.apply(dict(action='acquire_controls', context='PS'))
        again = c.apply(dict(action='acquire_controls', context='PS'))
        self.assertEqual(first['new_acquisitions'], 1)
        self.assertTrue(again['cached'])
        self.assertEqual(again['new_acquisitions'], 0)
        self.assertEqual(c.apply(dict(action='acquire_controls', context='DH5'))['outcome'], 'refused_budget_exhausted')
        self.assertEqual(c.spent, 1)
        self.assertEqual(c.analyze()['new_observations'], 0)
        self.assertEqual(c.observe()['evidence_units']['fresh_simulated_preparations'], 0)

    def test_recommendation_requires_actual_acquired_target_controls_and_recipe(self):
        c = LysateTransferCampaign(self.sources)
        r = sorted(self.sources.recipes)[1]
        self.assertEqual(c.apply(dict(action='recommend', recipe_id=r))['outcome'], 'refused_unacquired_evidence')
        for target in c.targets:
            c.apply(dict(action='acquire_recipe', context=target, recipe_id=r))
            incomplete = c.analyze()['rows']
            self.assertTrue(not incomplete or incomplete[0]['worst_target_normalized_mean'] is None)
            c.apply(dict(action='acquire_controls', context=target))
        result = c.apply(dict(action='recommend', recipe_id=r))['final']
        self.assertEqual(result['worst_target_normalized_mean'], min(normalized(self.sources.row(t, r), self.sources.controls(t)) for t in c.targets))
        self.assertFalse(result['empirical_recommendation_qualified'])
        with self.assertRaises(ValueError): c.apply(dict(action='analyze'))

    def test_replay_rejects_hidden_measurement_substitution_and_budget_mutation(self):
        c = LysateTransferCampaign(self.sources)
        initial = c.observe()
        c.apply(dict(action='acquire_controls', context='PS'))
        c.apply(dict(action='abstain', reason='Not enough acquired evidence.'))
        t = transcript(c, initial)
        self.assertTrue(assess_transcript(self.sources, t)['execution_integrity_passed'])
        changed = deepcopy(t)
        changed['events'][0]['response']['observation']['reference']['readings'][0]['fluorescence_au'] += 1
        self.assertFalse(assess_transcript(self.sources, changed)['execution_integrity_passed'])
        changed = deepcopy(t); changed['configuration']['acquisition_budget'] = 1
        self.assertFalse(assess_transcript(self.sources, changed)['execution_integrity_passed'])
        changed = deepcopy(t); changed['events'].append(deepcopy(changed['events'][0]))
        self.assertFalse(assess_transcript(self.sources, changed)['execution_integrity_passed'])

    def test_full_oracle_is_evaluator_only_and_all_contexts_required(self):
        c = LysateTransferCampaign(self.sources)
        initial = c.observe(); r = sorted(self.sources.recipes)[0]
        for target in c.targets:
            c.apply(dict(action='acquire_controls', context=target))
            c.apply(dict(action='acquire_recipe', context=target, recipe_id=r))
        c.apply(dict(action='recommend', recipe_id=r))
        report = assess_transcript(self.sources, transcript(c, initial))
        self.assertTrue(report['execution_integrity_passed'])
        self.assertTrue(report['evaluator_only'])
        self.assertGreaterEqual(report['result']['recommendation_regret'], 0)
        self.assertFalse(report['physical_execution_qualified'])
        self.assertFalse(report['new_biological_discovery_qualified'])

    def test_strict_actions_and_control_identity(self):
        for a in [dict(action='acquire_controls', context='AB'), dict(action='acquire_recipe', context='PS', recipe_id='unknown'),
                  dict(action='analyze', recovery='secret'), dict(action='abstain', reason='')]:
            with self.assertRaises(ValueError): LysateTransferCampaign(self.sources).apply(a)
        with self.assertRaises(ValueError): LysateTransferCampaign(self.sources, targets=('PS', 'PS'))
        with self.assertRaises(ValueError): LysateTransferCampaign(self.sources, acquisition_budget=True)

    def test_source_bytes_are_pinned(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'controls_analysis_plates/data_AB/raw_data/AB_everything.csv'
            path.parent.mkdir(parents=True); path.write_text('changed source')
            with self.assertRaises(ValueError): TransferSources(tmp)
