from copy import deepcopy
import gzip
import json
from pathlib import Path
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/'scripts'))
from labenv.biology_agent_campaign import RepeatCampaign, preparation_analysis, public_plate, plate_summary
from labenv.biology_agent_audit import assess_initial_evidence, assess_physical_episode


def fixture(preparation=None, factor=1.):
    rows = [dict(id=role, role=role, composition=dict(A='1.0'), source_csv_line=i,
                 readings=[dict(fluorescence_au=factor*(center+j), quality='reported', well=None,
                                replicate_id=f'{preparation}:{role}:{j}') for j in range(3)])
            for i, (role, center) in enumerate([('background', 1.), ('reference', 10.), ('formulation', 20.)])]
    plate = dict(job_id='j', provenance='simulated_repeat' if preparation else 'recorded_data', formulations=rows,
                 sha256='private-source', source='private-source-location', parent_source=dict(sha256='parent'))
    if preparation:
        plate.update(preparation_id=preparation, model=dict(name='source_conditioned_lognormal_endpoint_v1',
                     batch_cv=.08, noise_floor_cv=.02, source_code_sha256='private'))
    return plate


class BiologyAgentCampaignTests(unittest.TestCase):
    def test_public_boundary_retains_model_and_independent_unit_but_not_private_sources(self):
        public = public_plate(fixture('new'))
        self.assertEqual(public['preparation_id'], 'new')
        self.assertEqual(public['model']['name'], 'source_conditioned_lognormal_endpoint_v1')
        self.assertNotIn('source_code_sha256', public['model'])
        self.assertNotIn('sha256', public)
        self.assertNotIn('source', public)
        self.assertNotIn('parent_source', public)
        self.assertNotIn('source_csv_line', public['formulations'][0])

    def test_cached_reads_never_increase_independent_preparations(self):
        campaign = RepeatCampaign(public_plate(fixture()))
        first = campaign.apply(1)
        second = campaign.apply(1)
        self.assertEqual(first, second)
        self.assertEqual(campaign.observe()['fresh_simulated_preparations'], 0)
        self.assertEqual(first['new_simulated_preparations'], 0)
        self.assertEqual(campaign.observe()['budget']['actions_remaining'], 6)

    def test_preparation_requires_independent_physical_assessment_and_unique_identity(self):
        campaign = RepeatCampaign(public_plate(fixture()))
        with self.assertRaisesRegex(ValueError, 'physical transaction'):
            campaign.apply(0)
        with self.assertRaisesRegex(ValueError, 'physical assessment'):
            campaign.apply(0, acquired=public_plate(fixture('a')), physical_receipt=dict(physical_device_jobs_qualified=False))
        campaign.apply(0, acquired=public_plate(fixture('a')), physical_receipt=dict(physical_device_jobs_qualified=True))
        with self.assertRaisesRegex(ValueError, 'Repeated preparation'):
            campaign.apply(0, acquired=public_plate(fixture('a')), physical_receipt=dict(physical_device_jobs_qualified=True))
        self.assertEqual(len(campaign.preparations), 1)
        changed = public_plate(fixture('b'))
        changed['formulations'][0]['composition']['A'] = '999'
        with self.assertRaisesRegex(ValueError, 'recipe fields'):
            campaign.apply(0, acquired=changed, physical_receipt=dict(physical_device_jobs_qualified=True))

    def test_independent_preparation_normalizes_its_own_controls(self):
        analysis = preparation_analysis([public_plate(fixture('a', 1.)), public_plate(fixture('b', 2.))])
        row = analysis['rows'][0]
        self.assertEqual(row['n_independent_simulated_preparations'], 2)
        self.assertAlmostEqual(row['mean'], 19/9)
        self.assertEqual(row['between_preparation_sd'], 0.)
        self.assertIsNone(analysis['calibrated_confidence_intervals'])
        self.assertIsNone(analysis['independent_lysate_batches'])
        self.assertFalse(analysis['empirical_prediction_qualified'])
        with self.assertRaisesRegex(ValueError, 'Distinct prepared'):
            preparation_analysis([public_plate(fixture('a')), public_plate(fixture('a'))])

    def test_finite_budget_refuses_extra_plate_and_new_observation_invalidates_old_analysis(self):
        campaign = RepeatCampaign(public_plate(fixture()), preparation_budget=2)
        receipt = dict(physical_device_jobs_qualified=True)
        campaign.apply(0, acquired=public_plate(fixture('a')), physical_receipt=receipt)
        campaign.apply(2)
        self.assertIsNotNone(campaign.analysis)
        campaign.apply(0, acquired=public_plate(fixture('b')), physical_receipt=receipt)
        self.assertIsNone(campaign.analysis)
        self.assertEqual(campaign.apply(0)['outcome'], 'refused')
        self.assertEqual(len(campaign.preparations), 2)
        self.assertEqual(campaign.apply(4)['outcome'], 'refused')
        campaign.apply(2)
        final = campaign.apply(4)['final']
        self.assertEqual(final['kind'], 'provisional_simulation_ranking')
        self.assertIsNone(final['empirical_recommendation'])
        with self.assertRaisesRegex(ValueError, 'Campaign has ended'):
            campaign.apply(1)

    def test_invalid_controls_and_source_as_new_preparation_refused(self):
        bad = fixture()
        bad['formulations'][1]['readings'] = deepcopy(bad['formulations'][0]['readings'])
        with self.assertRaisesRegex(ValueError, 'exceed'):
            plate_summary(bad)
        with self.assertRaisesRegex(ValueError, 'simulated new preparations'):
            preparation_analysis([dict(fixture(), preparation_id='source')])

    def test_actual_archived_source_plate_reconstructs_and_mutations_fail(self):
        folder = ROOT/'reports/biology-fresh-repeats-002'
        with gzip.open(folder/'episode-0.json.gz', 'rt') as stream:
            episode = json.load(stream)
        raw = json.loads((folder/'measurement-0.json').read_text())
        public = public_plate(raw)
        self.assertTrue(assess_initial_evidence(episode, raw, public))
        changed = deepcopy(public)
        changed['formulations'][0]['readings'][0]['fluorescence_au'] += 1.
        self.assertFalse(assess_initial_evidence(episode, raw, changed))

    def test_actual_old_physical_preparation_assessment_rejects_contact_and_identity_mutations(self):
        folder = ROOT/'reports/biology-fresh-repeats-002'
        with gzip.open(folder/'episode-1.json.gz', 'rt') as stream:
            episode = json.load(stream)
        config = json.loads((folder/'configuration.json').read_text())
        raw = next(r for r in episode['results'] if r.get('provenance') == 'simulated_repeat')
        args = dict(preparation_id=raw['preparation_id'], seed=episode['seed'],
                    sampler_source_sha256=raw['model']['source_code_sha256'])
        result = assess_physical_episode(episode, config, **args)
        # This historical episode predates mass-scaled support/release capture.
        # Its ~0.12 N archive channel is only16.5% of the configured plate weight.
        # Missing other-support/finger channels cannot become a new qualification.
        self.assertFalse(result['physical_device_jobs_qualified'])
        self.assertEqual([r['name'] for r in result['checks'] if not r['passed']], ['mass_scaled_supported_clear_placements'])
        self.assertFalse(result['empirical_biology_qualified'])
        changed = deepcopy(episode)
        changed['backend']['peak_unintended_contact_N'] = 1.001
        assessed = assess_physical_episode(changed, config, **args)
        self.assertFalse(next(r['passed'] for r in assessed['checks'] if r['name'] == 'unchanged_monitored_contact_limit'))
        args['preparation_id'] = 'invented-preparation'
        assessed = assess_physical_episode(episode, config, **args)
        self.assertFalse(next(r['passed'] for r in assessed['checks'] if r['name'] == 'declared_unvalidated_sampler_and_preparation_identity'))


class BiologySupportQualificationTests(unittest.TestCase):
    def fixture(self, mass=.075):
        from labenv import load_scenario
        config = load_scenario(ROOT/'configs/biology.agent-repeat.environment.json')
        config['samples'][0]['mass_kg'] = mass
        weight = mass*9.81
        placement = dict(station='output', sample='prepared-AB', orientation_ok=True, robot_clear=True,
                         position_error_m=.001, drift_m=.00001, support_force_N=weight,
                         support_channels_z_N={s: weight if s == 'output' else 0. for s in config['motion']['stations']},
                         released_finger_forces_N=[[0., 0., 0.], [0., 0., 0.]], released_finger_positions_m=[.04, .04],
                         linear_velocity_m_s=[0., 0., 0.], angular_velocity_rad_s=[0., 0., 0.],
                         configured_mass_kg=mass, authored_body_mass_kg=mass, gravity_m_s2=9.81,
                         gravity_direction=[0., 0., -1.])
        return config, placement

    def test_lightweight_plate_uses_its_weight_not_an_absolute_force_gate(self):
        from labenv.biology_support_qualification import supported_placement
        for mass in (.001, .01, .075):
            config, placement = self.fixture(mass)
            self.assertTrue(supported_placement(placement, config, 'output'))
        self.assertLess(placement['support_force_N'], 1.)

    def test_shared_support_overload_custody_and_drift_fail(self):
        from labenv.biology_support_qualification import supported_placement
        config, placement = self.fixture()
        for mutation in ('shared', 'overload', 'finger_contact', 'closed_gripper', 'velocity', 'robot_overlap'):
            bad = deepcopy(placement)
            if mutation == 'shared':
                bad['support_channels_z_N']['output'] *= .2
                bad['support_channels_z_N']['input'] = placement['support_force_N']*.8
            elif mutation == 'overload':
                bad['support_force_N'] *= 2.
            elif mutation == 'finger_contact':
                bad['released_finger_forces_N'][0][2] = placement['support_force_N']*.1
            elif mutation == 'closed_gripper':
                bad['released_finger_positions_m'][0] = .01
            elif mutation == 'velocity':
                bad['linear_velocity_m_s'][0] = .01
            else:
                bad['robot_clear'] = False
            with self.subTest(mutation=mutation):
                self.assertFalse(supported_placement(bad, config, 'output'))
        config['physical_support_qualification']['minimum_weight_ratio'] = .1
        with self.assertRaisesRegex(ValueError, 'Original predeclared'):
            supported_placement(placement, config, 'output')

    def test_preparation_scene_uses_only_the_four_qualified_stations(self):
        config, placement = self.fixture()
        self.assertEqual({s['id'] for s in config['layout']['instances']}, {'reader', 'incubator', 'input', 'output'})
        self.assertEqual(set(config['motion']['stations']), {'reader', 'incubator', 'input', 'output'})
        self.assertEqual(config['destination_bindings'], dict(output_rack='output'))


if __name__ == '__main__':
    unittest.main()
