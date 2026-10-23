"""Software adversarial cases; these fixtures do not qualify physical execution."""
from copy import deepcopy
import unittest

from integrations.arena.furnished_workflow_audit_v2 import episode_lineage_checks


def fixture():
    events = []
    def event(outcome, **values):
        events.append(dict(world=0, epoch=1, step=len(events) * 8, outcome=outcome, **values))
    event('episode_started')
    def transfer(station):
        event('bilateral_grasp', finger_forces_N=[.05, .05])
        event('lift_verified', measured_lift_m=.1)
        event('verified_deposit', station=station, sample_position_m=[1., 0., .7])
    transfer('balance')
    event('mass', mass_kg=.004, revision=0)
    event('support_withdrawal_started', revision=1)
    event('support_withdrawal_completed', revision=1)
    event('mass', mass_kg=.008, revision=1)
    transfer('compression')
    job = 'world-0-epoch-1-job-1'
    parameters = dict(specimen_id='world-0-epoch-1-specimen', mass_kg=.008, dimensions_m=[.035, .03, .04], max_strain=.08)
    event('assay_submitted', job_id=job, parameters=parameters)
    event('assay', job_id=job, result=dict(specimen_id=parameters['specimen_id'], dimensions_m=parameters['dimensions_m'], max_strain=.08, elastic_strain_energy_J=.00008))
    event('result_accepted', mass_kg=.008, energy_J=.00008, revision=1)
    transfer('archive')
    event('workflow_complete', archive_station='archive')
    episode = dict(id=0, epoch=1, events=events, completed_step=events[-1]['step'], final_sample_position_m=[1., 0., .7],
                   terminal_evaluation=dict(measured_mass_kg=.008, true_body_mass_kg=.008, revision=1, relative_mass_error=0., elastic_energy_J=.00008, job_id=job))
    network = dict(spatial_instrument=dict(archive_station='archive'), stations=[dict(id='archive', sample_position_m=[1., 0., .7])])
    return episode, network


class NativeWorkflowLineageTests(unittest.TestCase):
    def test_complete_receipt_fixture_has_consistent_chronology(self):
        record, network = fixture()
        self.assertTrue(all(episode_lineage_checks(record, network).values()))

    def test_mass_within_scientific_tolerance_cannot_replace_actual_reading(self):
        record, network = fixture()
        accepted = next(e for e in record['events'] if e['outcome'] == 'result_accepted')
        accepted['mass_kg'] *= 1.02
        record['terminal_evaluation'].update(measured_mass_kg=accepted['mass_kg'], relative_mass_error=.02)
        self.assertFalse(episode_lineage_checks(record, network)['accepted_mass_is_exact_latest_measurement'])

    def test_acceptance_cannot_relabel_old_mass_after_new_intervention(self):
        record, network = fixture()
        accepted = next(e for e in record['events'] if e['outcome'] == 'result_accepted')
        index = record['events'].index(accepted)
        record['events'].insert(index, dict(world=0, epoch=1, step=accepted['step'], outcome='support_withdrawal_started', revision=2))
        accepted['revision'] = record['terminal_evaluation']['revision'] = 2
        checks = episode_lineage_checks(record, network)
        self.assertFalse(checks['support_revisions_follow_actual_interventions'])
        self.assertFalse(checks['no_consequential_intervention_after_accepted_reading'])

    def test_other_world_job_cannot_be_swapped_into_episode(self):
        record, network = fixture()
        for event in record['events']:
            if 'job_id' in event:
                event['job_id'] = event['job_id'].replace('world-0-', 'world-1-')
        record['terminal_evaluation']['job_id'] = 'world-1-epoch-1-job-1'
        self.assertFalse(episode_lineage_checks(record, network)['job_specimen_and_epoch_match_exactly'])

    def test_result_cannot_accept_another_specimens_trace(self):
        record, network = fixture()
        next(e for e in record['events'] if e['outcome'] == 'assay')['result']['specimen_id'] = 'other-specimen'
        self.assertFalse(episode_lineage_checks(record, network)['job_specimen_and_epoch_match_exactly'])

    def test_archive_cannot_precede_scientific_acceptance(self):
        record, network = fixture()
        events = record['events']
        accepted = next(e for e in events if e['outcome'] == 'result_accepted')
        events.remove(accepted)
        events.insert(len(events) - 1, accepted)
        self.assertFalse(episode_lineage_checks(record, network)['physically_released_custody_precedes_each_device'])

    def test_missing_bilateral_grasp_is_not_an_operational_transfer(self):
        record, network = fixture()
        record['events'] = [e for i, e in enumerate(record['events']) if i != 1]
        self.assertFalse(episode_lineage_checks(record, network)['custody_events_are_three_ordered_transfers'])

    def test_producer_complete_flag_cannot_replace_final_pose(self):
        record, network = fixture()
        record['final_sample_position_m'][0] += .05
        self.assertFalse(episode_lineage_checks(record, network)['archive_is_bound_to_final_measured_position_and_step'])


if __name__ == '__main__':
    unittest.main()
