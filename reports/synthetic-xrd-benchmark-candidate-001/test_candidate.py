"""Meaningful candidate checks; execute only in isolatedCPU after source review."""
from copy import deepcopy
import json
import unittest
from acquired_analysis import AtomicModel, digest, fit_unknown
from environment import EpisodeTruth, SyntheticXRDEpisode, default_config, validate_config
from evaluator import score_episode


class CandidateTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model = AtomicModel()

    def episode(self, **changes):
        config = default_config()
        config.update(changes)
        return SyntheticXRDEpisode(config, EpisodeTruth(.371923, -.12, .12, 1000., 64024), model=self.model)

    def acquire(self, env, specimen='unknown', window='partial', exposure=1.):
        return env.step(dict(action='acquire', specimen=specimen, window=window, exposure=exposure))

    def test_exact_config_and_domain_admission(self):
        config = default_config()
        validate_config(config)
        for key, value in [('phases', ['rutile']), ('decision_budget', True), ('extra', 'oracle')]:
            changed = deepcopy(config)
            changed[key] = value
            with self.assertRaises(ValueError):
                validate_config(changed)

    def test_public_projection_has_no_private_truth_or_means(self):
        env = self.episode()
        self.acquire(env)
        state = env.observe()
        forbidden = {'_truth', 'truth', 'seed', 'offset_degree', 'fwhm_degree', 'common_gain',
                     'expected_counts', 'means', 'private_construction_anatase_mass_fraction'}
        def walk(value):
            if isinstance(value, dict):
                self.assertTrue(forbidden.isdisjoint(value))
                for row in value.values():
                    walk(row)
            elif isinstance(value, list):
                for row in value:
                    walk(row)
        walk(state)
        self.assertEqual(set(state['available_actions']), {'acquire', 'analyze', 'report_fraction', 'abstain'})
        state['observations'][0]['counts'][0] = -999
        self.assertNotEqual(env.observe()['observations'][0]['counts'][0], -999)

    def test_fresh_repeat_costs_and_new_evidence_units(self):
        env = self.episode()
        first, second = self.acquire(env), self.acquire(env)
        self.assertNotEqual(first['observation']['counts'], second['observation']['counts'])
        self.assertEqual(first['time_cost_ticks'], 367)
        self.assertEqual(second['new_observations'], 1)
        self.assertEqual(second['new_independent_preparations'], 0)
        self.assertEqual(env.observe()['data_revision'], 2)
        scored = score_episode(env.evaluator_record(), env.public_trace(), model=self.model)
        self.assertTrue(scored['acquisition_and_budget_reconstruction_passed'])
        self.assertTrue(scored['unresolved'])

    def test_refused_scan_does_not_consume_future_rng_or_time(self):
        a, b = self.episode(), self.episode()
        refused = a.step(dict(action='acquire', specimen='unknown', window='not-admitted', exposure=1.))
        self.assertFalse(refused['accepted'])
        self.assertEqual(refused['time_cost_ticks'], 0)
        self.assertEqual(self.acquire(a)['observation']['counts'], self.acquire(b)['observation']['counts'])

    def test_acquisition_and_time_resource_refusals(self):
        env = self.episode(acquisition_budget=1)
        self.acquire(env)
        self.assertFalse(self.acquire(env)['accepted'])
        env = self.episode(time_budget_ticks=366)
        self.assertFalse(self.acquire(env)['accepted'])
        self.assertEqual(env.observe()['acquisitions_used'], 0)
        self.assertEqual(env.observe()['time_spent_ticks'], 0)

    def test_typed_command_refusals_no_extra_fields_or_bool_exposure(self):
        for command in [dict(action='acquire', specimen='unknown', window='partial', exposure=True),
                        dict(action='abstain', reason='harness-authored'),
                        dict(action='report_fraction', anatase_mass_fraction=True, evidence_ids=[]),
                        dict(action='acquire', specimen='unknown', window='partial', exposure=1., hidden='x')]:
            self.assertFalse(self.episode().step(command)['accepted'])

    def test_complete_menu_never_recommends_or_filters_by_oracle(self):
        env = self.episode()
        before = env.observe()['available_actions']
        self.acquire(env)
        self.assertEqual(before, env.observe()['available_actions'])
        refused = env.step(dict(action='analyze', mode='reference_calibrated',
                                unknown_ids=['scan-000'], reference_ids=[]))
        self.assertFalse(refused['accepted'])
        self.assertEqual(before, env.observe()['available_actions'])

    def test_analysis_cache_is_idempotent_not_an_acquisition(self):
        env = self.episode()
        self.acquire(env)
        command = dict(action='analyze', mode='nominal', unknown_ids=['scan-000'], reference_ids=[])
        a, b = env.step(command), env.step(command)
        self.assertTrue(a['accepted'])
        self.assertEqual(a['effect'], 'new_analysis')
        self.assertEqual(a['time_cost_ticks'], 100)
        self.assertEqual(b['effect'], 'cached_analysis')
        self.assertEqual((b['time_cost_ticks'], b['new_observations']), (0, 0))
        self.assertEqual(a['analysis'], b['analysis'])
        self.assertFalse(a['analysis']['estimate']['uncertainty_coverage_qualified'])
        self.assertIsNone(a['analysis']['estimate']['confidence_interval'])

    def test_analysis_uses_acquired_arrays_not_mutated_private_truth(self):
        env = self.episode()
        self.acquire(env)
        public = env.observe()
        expected = fit_unknown(self.model, public['observations'], public['config']['fit'])
        env._truth = EpisodeTruth(.813579, .2, .3, 99999., 123)
        actual = env.step(dict(action='analyze', mode='nominal', unknown_ids=['scan-000'], reference_ids=[]))
        self.assertEqual(actual['analysis']['estimate'], expected)

    def test_analysis_rejects_unacquired_or_wrong_specimen_ids(self):
        env = self.episode()
        self.acquire(env, specimen='reference')
        for ids in [['scan-999'], ['scan-000'], ['scan-000', 'scan-000']]:
            self.assertFalse(env.step(dict(action='analyze', mode='nominal',
                                           unknown_ids=ids, reference_ids=[]))['accepted'])

    def test_terminal_abstention_and_budget_exhaustion_are_distinct(self):
        env = self.episode()
        self.assertTrue(env.step(dict(action='abstain'))['accepted'])
        self.assertFalse(self.acquire(env)['accepted'])
        self.assertEqual(env.observe()['decisions_used'], 1)
        self.assertTrue(score_episode(env.evaluator_record(), env.public_trace(), model=self.model)['final_abstention'])
        env = self.episode(decision_budget=2)
        env.step(dict(action='unrecognized'))
        env.step(dict(action='unrecognized'))
        self.assertTrue(env.observe()['truncated'])
        self.assertIsNone(env.observe()['final'])
        self.assertTrue(score_episode(env.evaluator_record(), env.public_trace(), model=self.model)['unresolved'])

    def test_final_fraction_can_be_accepted_but_scientifically_wrong(self):
        env = self.episode()
        self.acquire(env)
        result = env.step(dict(action='report_fraction', anatase_mass_fraction=.99, evidence_ids=['scan-000']))
        self.assertTrue(result['accepted'])
        scored = score_episode(env.evaluator_record(), env.public_trace(), model=self.model)
        self.assertTrue(scored['accepted_biased_fraction'])
        self.assertFalse(scored['scientifically_correct_within_declared_synthetic_tolerance'])

    def test_scorer_rejects_consistently_rehashed_count_mutation(self):
        env = self.episode()
        self.acquire(env)
        trace = env.public_trace()
        trace[0]['receipt']['observation']['counts'][0] += 1
        trace[0]['receipt']['public_state']['observations'][0]['counts'][0] += 1
        private = env.evaluator_record()
        private['public_trace_sha256'] = digest(trace)
        with self.assertRaises(ValueError):
            score_episode(private, trace, model=self.model)

    def test_scorer_rejects_consistently_rehashed_budget_mutation(self):
        env = self.episode()
        self.acquire(env)
        trace = env.public_trace()
        trace[0]['receipt']['time_cost_ticks'] -= 1
        private = env.evaluator_record()
        private['public_trace_sha256'] = digest(trace)
        with self.assertRaises(ValueError):
            score_episode(private, trace, model=self.model)

    def test_high_count_matched_model_point_fit_correctness_not_CI_coverage(self):
        config = default_config()
        env = SyntheticXRDEpisode(config, EpisodeTruth(.37, 0., .12, 100000., 51001), model=self.model)
        self.acquire(env, window='broad')
        result = env.step(dict(action='analyze', mode='nominal', unknown_ids=['scan-000'], reference_ids=[]))
        self.assertTrue(result['accepted'])
        self.assertLess(abs(result['analysis']['estimate']['anatase_mass_fraction'] - .37), .001)
        self.assertFalse(result['analysis']['estimate']['uncertainty_coverage_qualified'])

    def test_high_count_acquired_reference_parameter_and_fraction_recovery(self):
        config = default_config()
        env = SyntheticXRDEpisode(config, EpisodeTruth(.63, -.12, .18, 100000., 51002), model=self.model)
        self.acquire(env, window='broad')
        self.acquire(env, specimen='reference', window='broad')
        result = env.step(dict(action='analyze', mode='reference_calibrated',
                               unknown_ids=['scan-000'], reference_ids=['scan-001']))
        self.assertTrue(result['accepted'])
        calibration = result['analysis']['calibration']
        self.assertLess(abs(calibration['offset_degree'] + .12), .001)
        self.assertLess(abs(calibration['fwhm_degree'] - .18), .001)
        self.assertLess(abs(calibration['fitted_common_gain'] / 100000. - 1), .01)
        self.assertLess(abs(result['analysis']['estimate']['anatase_mass_fraction'] - .63), .003)
        self.assertFalse(calibration['uncertainty_coverage_qualified'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
