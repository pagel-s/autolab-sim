"""Historical model statements must stay tied to their own actual operations."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.room_agent_observer import decision_rows,outcome_summary

ROOT=Path(__file__).resolve().parents[1]


class RoomAgentObserverTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        folder=ROOT/'reports/native-room-model-episodes-001'
        cls.record=json.loads((folder/'agent-world-0-epoch-0.json').read_text())
        cls.episodes=json.loads((folder/'session/physical/qualification.json').read_text())['completed_episodes']
        cls.episode=next(e for e in cls.episodes if e['id']==0 and e['epoch']==0)

    def test_actual_refusal_and_unverified_explanation_are_preserved(self):
        rows=decision_rows(self.record,self.episode)
        self.assertEqual(len(rows),12)
        refused=next(r for r in rows if r['operation_result']['status']=='refused')
        self.assertEqual(refused['operation_result']['reason'],'compression_port_loading_and_robot_clearance_required')
        self.assertEqual(rows[0]['explanation'],self.record['decisions'][0]['explanation'])
        self.assertIn(rows[0]['operation_result'],self.episode['events'])
        self.assertNotIn('pose',rows[0]);self.assertNotIn('decision_time',rows[0])

    def test_cross_world_epoch_and_changed_delivered_command_are_rejected(self):
        for mutation in ('world','epoch','command','prefix'):
            record=deepcopy(self.record)
            if mutation=='world':record['decisions'][0]['observation']['id']=2
            elif mutation=='epoch':record['decisions'][0]['observation']['observations'][0]['epoch']=1
            elif mutation=='command':record['decisions'][0]['command']={'action':'accept_result'}
            else:record['decisions'][1]['observation']['commands']=[]
            with self.subTest(mutation=mutation),self.assertRaises(ValueError):decision_rows(record,self.episode)

    def test_no_completion_step_is_invented_for_missing_or_duplicate_event(self):
        for duplicate in (False,True):
            episode=deepcopy(self.episode);event=next(e for e in episode['events'] if e.get('outcome')=='operation_finished')
            if duplicate:episode['events'].append(deepcopy(event))
            else:episode['events'].remove(event)
            with self.assertRaisesRegex(ValueError,'Exactly one'):decision_rows(self.record,episode)

    def test_eight_unscored_failed_tasks_do_not_become_invalid_or_valid_science(self):
        self.assertEqual(outcome_summary(self.episodes),dict(episodes=8,operational_success=0,scientific_valid=0,scientific_invalid=0,scientific_unscored=8))


if __name__=='__main__':unittest.main()
