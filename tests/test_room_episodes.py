"""Mutation checks against actual native reset/pose records and public evidence."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.room_episode_audit import assess_boundaries,audit_run
from labenv.room_episode_policy import reference_command

ROOT=Path(__file__).resolve().parents[1]


class RoomEpisodeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        base=ROOT/'reports/native-support-endpoint-003/session/physical'
        cls.physical=json.loads((base/'qualification.json').read_text())
        cls.samples=[json.loads(line) for line in (base/'trajectory.jsonl').read_text().splitlines() if line.strip()]
        cls.network=json.loads((base/'station-network.json').read_text())

    def check_records(self,physical=None,samples=None,networks=None):
        return assess_boundaries(physical or self.physical,samples or self.samples,networks or [self.network]*2)

    def test_actual_fixture_boundaries_are_accepted_without_claiming_room_qualification(self):
        self.assertTrue(all(c['passed'] for c in self.check_records()))

    def test_reset_in_wrong_port_is_rejected(self):
        networks=[deepcopy(self.network),deepcopy(self.network)]
        for s in networks[1]['stations']:
            s['dock_xy_m'][0]+=.02;s['sample_position_m'][0]+=.02
        failed=[c['name'] for c in self.check_records(networks=networks) if not c['passed']]
        self.assertEqual(failed,['world-1-epoch-1-reset_at_own_layout'])

    def test_old_epoch_cannot_replace_reset_pose(self):
        samples=deepcopy(self.samples)
        for row in samples:
            if row.get('boundary')==dict(kind='episode_reset',world=1,epoch=1):
                next(w for w in row['worlds'] if w['id']==1)['epoch']=0
        self.assertFalse(all(c['passed'] for c in self.check_records(samples=samples)))

    def test_missing_terminal_pose_cannot_pass_from_reset_flags(self):
        samples=[row for row in self.samples if row.get('boundary')!=dict(kind='episode_end',world=0,epoch=0)]
        self.assertFalse(all(c['passed'] for c in self.check_records(samples=samples)))

    def test_duplicate_episode_cannot_satisfy_world_epoch_coverage(self):
        physical=deepcopy(self.physical);physical['completed_episodes'][-1]=deepcopy(physical['completed_episodes'][0])
        self.assertFalse(next(c['passed'] for c in self.check_records(physical=physical) if c['name']=='exact_independent_episode_set'))

    def test_sibling_change_is_not_hidden_by_valid_own_reset_pose(self):
        physical=deepcopy(self.physical);physical['episode_resets'][0]['immediate_other_state_unchanged']=False
        self.assertFalse(next(c['passed'] for c in self.check_records(physical=physical) if c['name']=='reset_preserves_active_sibling_state'))

    def test_successful_single_epoch_rooms_do_not_qualify_multi_episode_resets(self):
        result=audit_run(ROOT/'reports/native-room-spatial-heterogeneous-001')
        self.assertIsNone(result['error']);self.assertFalse(result['execution_integrity_passed'])
        self.assertFalse(next(c['passed'] for c in result['checks'] if c['name']=='exact_independent_episode_set'))

    def test_reference_routes_fresh_specimen_before_assay(self):
        observation=dict(observations=[dict(type='instrument_state',mass_current=True,assay_current=False,support_revision=1),
            dict(type='external_support_sensor',force_N=0.,revision=1),dict(type='sample_location',station='measurement')])
        network=dict(transfer=dict(destination='measurement'),spatial_instrument=dict(station='compression'))
        self.assertEqual(reference_command(observation,network),dict(action='move_sample',destination='compression'))
        observation['observations'][-1]['station']='compression'
        self.assertEqual(reference_command(observation,network),dict(action='spatial_compression',strain=.08))

    def test_stale_sensor_cannot_authorize_acceptance(self):
        observation=dict(observations=[dict(type='instrument_state',mass_current=True,assay_current=True,support_revision=1),
            dict(type='external_support_sensor',force_N=0.,revision=0),dict(type='sample_location',station='measurement')])
        network=dict(transfer=dict(destination='measurement'),spatial_instrument=dict(station='compression'))
        self.assertEqual(reference_command(observation,network),dict(action='inspect_support'))


if __name__=='__main__':unittest.main()
