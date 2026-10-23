"""Retain strict native checks while allowing an explicit unscored program stop."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.room_plan_audit import audit_run as audit_plan
from labenv.scientific_program_physical_audit import audit_physical_profile,audit_episode

ROOT=Path(__file__).resolve().parents[1]
PHASE=ROOT/'reports/native-room-probe-transfer-003/execution'


class ProgramPhysicalProfileTests(unittest.TestCase):
    def test_completed_actual_rooms_retain_the_original_scientific_and_physical_results(self):
        old=audit_plan(PHASE);new=audit_physical_profile(PHASE)
        self.assertTrue(old['execution_integrity_passed'],old['error'])
        self.assertTrue(new['execution_integrity_passed'],new['error'])
        for key in ('scientific_valid_episodes','scientific_invalid_episodes','scientific_unscored_episodes'):
            self.assertEqual(old[key],new[key])
        self.assertEqual(new['scientific_valid_episodes'],2);self.assertEqual(new['scientific_invalid_episodes'],2)

    def test_unscored_zero_command_terminal_cannot_be_promoted_to_a_scientific_result(self):
        physical=json.loads((PHASE/'session/physical/qualification.json').read_text())
        episode=deepcopy(physical['completed_episodes'][0]);events=episode['events']
        first=next(i for i,e in enumerate(events)if e.get('action')=='await_scientific_action')
        episode['events']=events[:first+1];episode['requested_commands']=[];episode['operations_completed']=False
        terminal=dict(world=0,epoch=0,status='aborted',termination_reason='policy_error',operational_success=False,scientifically_valid=None,terminated=False,truncated=True,reward=0.)
        episode['terminal_evaluation']=terminal;episode['scientific_evaluation']=dict(scientifically_valid=None)
        network=json.loads((PHASE/'session/frozen-worlds/world-0/station-network.json').read_text())
        trace=dict(events=[dict(kind='program_abort',terminal_evaluation=deepcopy(terminal))])
        def unexpected(*args):raise AssertionError('No assay belongs to this zero-command test fixture')
        result=audit_episode(physical,episode,trace,network,PHASE/'session/physical',unexpected,unexpected,cameras_required=True)
        self.assertTrue(all(c['passed']for c in result['checks']),[c['name']for c in result['checks']if not c['passed']])
        self.assertIsNone(result['scientifically_valid']);self.assertFalse(result['operational_success'])
        for mode in ('scientific_success','reward','missing_terminal_delivery'):
            changed=deepcopy(episode);traffic=deepcopy(trace)
            if mode=='scientific_success':changed['terminal_evaluation']['scientifically_valid']=True
            elif mode=='reward':changed['terminal_evaluation']['reward']=1.
            else:traffic['events']=[]
            result=audit_episode(physical,changed,traffic,network,PHASE/'session/physical',unexpected,unexpected)
            self.assertFalse(all(c['passed']for c in result['checks']))


if __name__=='__main__':unittest.main()
