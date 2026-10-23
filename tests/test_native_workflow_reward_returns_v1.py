from copy import deepcopy
import unittest

from integrations.arena.furnished_workflow_audit_v3 import reward_return_checks, reward_stream_checks
from labenv.native_reward_contract_v1 import WEIGHTS, terminal_assessment
from tests.test_native_reward_contract_v1 import NETWORK, valid_events


def record_fixture():
    record = dict(num_envs=2, completed_episodes=[], training_reward_weights=dict(WEIGHTS),
        training_reward_compute_count=40, training_reward_events=[],
        training_reward_sdk_audit=dict(steps=40, all_actual_returns_match=True,
            world_totals=[1.979, 1.979], event_returns=[]))
    dt = 8 / 240
    for epoch in (1, 2):
        for world in (0, 1):
            record['completed_episodes'].append(dict(id=world, epoch=epoch,
                completed_step=epoch * 100 + 16,
                events=[dict(outcome='assay_submitted', step=epoch * 100 + 8)]))
            for terminal, assay_cost, step in ((0., -.01, epoch * 100 + 16), (1., 0., epoch * 100 + 24)):
                components = dict(terminal=terminal, assay_cost=assay_cost,
                    time_cost=-WEIGHTS['physical_second_cost'] * dt, duplicate=False)
                total = sum(components[name] for name in ('terminal', 'assay_cost', 'time_cost'))
                row = dict(world=world, epoch=epoch, step=step, dt_s=dt, components=components,
                    expected_sdk_reward=total, raw_rate=total / dt)
                record['training_reward_events'].append(row)
                record['training_reward_sdk_audit']['event_returns'].append(dict(world=world,
                    epoch=epoch, step=step, actual_returned_reward=total, expected_reward=total))
    return record


def authoritative_fixture():
    record = dict(num_envs=2, completed_episodes=[], worlds=[], resets=[], reset_scientific_lineage=[],
        training_reward_weights=dict(WEIGHTS), training_reward_compute_count=5, training_reward_events=[],
        training_reward_sdk_audit=dict(steps=5, all_actual_returns_match=True, world_totals=[0., 0.], event_returns=[]))
    for epoch in (1, 2):
        for world in (0, 1):
            events = valid_events()
            for index, event in enumerate(events):
                event.update(world=world, epoch=epoch, step=16 * (epoch - 1) + (0 if index < 2 else 8))
                if 'job_id' in event: event['job_id'] = f'world-{world}-epoch-{epoch}-job-1'
                if 'parameters' in event: event['parameters']['specimen_id'] = f'world-{world}-epoch-{epoch}-specimen'
                if 'result' in event: event['result']['specimen_id'] = f'world-{world}-epoch-{epoch}-specimen'
            record['completed_episodes'].append(dict(id=world, epoch=epoch, events=events,
                completed_step=16 * (epoch - 1) + 8, terminal_evaluation=dict(true_body_mass_kg=.008)))
    for world in (0, 1):
        record['worlds'].append(dict(id=world, epoch=3, events=[dict(world=world, epoch=3, step=32, outcome='episode_started')]))
    for epoch, step in ((1, 0), (2, 16), (3, 32)):
        record['resets'].append(dict(worlds=[0, 1], epochs=[epoch, epoch], step=step))
        record['reset_scientific_lineage'].append(dict(worlds=[0, 1], physics_step_before=step, physics_step_after=step))
    stream = []
    dt = 8 / 240
    for index, step in enumerate((8, 16, 24, 32, 40)):
        active = index < 4
        epoch = index // 2 + 1
        entry = dict(step=step, step_before=step - 8, compute_count_delta=1, active_before=[active, active],
            actual_rewards=[], rows=[], integrity_errors=[])
        for world in (0, 1):
            episode = next((e for e in record['completed_episodes'] if (e['id'], e['epoch']) == (world, epoch)), record['worlds'][world])
            done = active and index % 2 == 1
            assessment = terminal_assessment(dict(done=done, epoch=epoch),
                [e for e in episode['events'] if e['step'] < step], .008 if done else None, NETWORK, world)
            components = dict(terminal=1. if done else 0., assay_cost=-.01 if active and not done else 0.,
                time_cost=-WEIGHTS['physical_second_cost'] * dt if active else 0., duplicate=False)
            components['total'] = sum(components[name] for name in ('terminal', 'assay_cost', 'time_cost'))
            total = components['total']
            row = dict(world=world, epoch=epoch, step=step, actual_returned_reward=total,
                expected_reward=total, components=components, dt_s=dt, terminal_assessment=assessment)
            entry['rows'].append(row)
            entry['actual_rewards'].append(total)
            record['training_reward_sdk_audit']['world_totals'][world] += total
            if components['terminal'] or components['assay_cost']:
                record['training_reward_sdk_audit']['event_returns'].append(dict(world=world, epoch=epoch, step=step,
                    actual_returned_reward=total, expected_reward=total))
                record['training_reward_events'].append(dict(world=world, epoch=epoch, step=step, components=components,
                    dt_s=dt, expected_sdk_reward=total, raw_rate=total / dt, terminal_assessment=assessment))
        stream.append(entry)
    return record, stream


class ActualRewardReturnTests(unittest.TestCase):
    def test_distinct_epoch_real_return_cost_and_terminal_bindings(self):
        checks = reward_return_checks(record_fixture())
        self.assertTrue(checks and all(checks.values()), checks)

    def test_actual_sdk_return_tamper_or_missing_compute_rejected(self):
        for mutation in ('return', 'compute', 'episode', 'timing', 'duplicate', 'dt'):
            record = record_fixture()
            if mutation == 'return': record['training_reward_sdk_audit']['event_returns'][0]['actual_returned_reward'] = 1.
            if mutation == 'compute': record['training_reward_compute_count'] += 1
            if mutation == 'episode': record['training_reward_events'][0]['epoch'] = 99
            if mutation == 'timing': record['training_reward_events'][1]['step'] = record['completed_episodes'][0]['completed_step']
            if mutation == 'duplicate':
                record['training_reward_events'].append(deepcopy(record['training_reward_events'][-1]))
                record['training_reward_sdk_audit']['event_returns'].append(deepcopy(record['training_reward_sdk_audit']['event_returns'][-1]))
            if mutation == 'dt': record['training_reward_events'][0]['dt_s'] = .1
            with self.subTest(mutation=mutation):
                self.assertFalse(all(reward_return_checks(record).values()))

    def test_complete_authoritative_stream_includes_inactive_new_epochs(self):
        record, stream = authoritative_fixture()
        checks = reward_stream_checks(record, NETWORK, stream)
        self.assertTrue(checks and all(checks.values()), checks)
        self.assertTrue(all(reward_return_checks(record).values()))
        self.assertEqual(stream[-1]['active_before'], [False, False])
        self.assertEqual(stream[-1]['actual_rewards'], [0., 0.])

    def test_stream_cannot_hide_reward_time_reset_or_terminal_counterfeits(self):
        for mutation in ('payout', 'inactive', 'reset', 'terminal', 'duplicate', 'truth', 'dropped_step'):
            record, stream = authoritative_fixture()
            if mutation == 'payout':
                row = stream[0]['rows'][0]
                row['components']['total'] += .1
                row['actual_returned_reward'] = row['expected_reward'] = row['components']['total']
                stream[0]['actual_rewards'][0] = row['components']['total']
                record['training_reward_sdk_audit']['world_totals'][0] += .1
            if mutation == 'inactive': stream[-1]['active_before'][0] = True
            if mutation == 'reset': record['resets'][1]['worlds'] = [0]
            if mutation == 'terminal': stream[0]['rows'][0]['terminal_assessment']['reward_class'] = 'valid'
            if mutation == 'duplicate': stream.insert(1, deepcopy(stream[0]))
            if mutation == 'truth': record['completed_episodes'][0]['terminal_evaluation']['true_body_mass_kg'] = .003
            if mutation == 'dropped_step': stream.pop(0)
            with self.subTest(mutation=mutation):
                checks = reward_stream_checks(record, NETWORK, stream)
                self.assertFalse(all(checks.values()), checks)


if __name__ == '__main__':
    unittest.main()
