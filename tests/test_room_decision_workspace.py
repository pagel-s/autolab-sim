from copy import deepcopy
import unittest

from labenv.room_decision_workspace import public_workspace,actor_messages,author_messages


class DecisionWorkspaceTests(unittest.TestCase):
    def setUp(self):
        self.observation=dict(id=2,revision=3,status='awaiting_action',commands=[dict(action='weigh'),dict(action='spatial_compression',strain=.25)],
            observations=[dict(type='episode',epoch=0,command_budget=12),dict(type='balance',mass_kg=.002,step=100),
                dict(type='command_result',status='completed'),dict(type='support',force_N=.04,step=101),
                dict(type='command_result',status='refused',reason='loading_required'),dict(type='sample_location',station='measurement')])

    def test_uniform_projection_keeps_sensor_channels_and_exact_source_indices(self):
        view=public_workspace(self.observation)
        self.assertEqual(set(view['latest_by_event_type']),{o['type'] for o in self.observation['observations']})
        for typ,row in view['latest_by_event_type'].items():
            self.assertEqual(row['event'],self.observation['observations'][row['source_observation_index']])
            self.assertFalse(any(o['type']==typ for o in self.observation['observations'][row['source_observation_index']+1:]))
        self.assertEqual(view['latest_by_event_type']['balance']['event']['step'],100)
        self.assertEqual(view['latest_by_event_type']['support']['event']['step'],101)
        self.assertEqual(view['released_observation'],self.observation)

    def test_refusal_and_old_completed_attempt_both_remain_no_validity_is_invented(self):
        view=public_workspace(self.observation)
        self.assertEqual(view['latest_by_event_type']['command_result']['event']['status'],'refused')
        self.assertEqual(view['released_observation']['observations'][2]['status'],'completed')
        self.assertNotIn('scientifically_valid',view);self.assertNotIn('recommended_action',view)
        self.assertEqual([r['command'] for r in view['command_ledger']],self.observation['commands'])

    def test_projection_neither_mutates_nor_aliases_released_evidence(self):
        original=deepcopy(self.observation);view=public_workspace(self.observation)
        view['latest_by_event_type']['balance']['event']['mass_kg']=900
        view['released_observation']['commands'].clear()
        self.assertEqual(self.observation,original)

    def test_private_fields_in_any_channel_are_rejected(self):
        self.observation['observations'].append(dict(type='untrusted',private_evaluator_truth=dict(true_mass=8)))
        with self.assertRaises(ValueError):public_workspace(self.observation)

    def test_unknown_event_types_are_visible_and_choices_stay_unmasked(self):
        self.observation['observations'].append(dict(type='new_sensor',reading=17))
        menu=[dict(action='accept_result'),dict(action='spatial_compression',strain=.25)]
        import json
        messages=actor_messages(self.observation,dict(goal='test'),menu)
        self.assertIn('new_sensor',messages[2]['content'])
        self.assertEqual(list(json.loads(messages[-1]['content'])['choices'].values()),menu)
        self.assertEqual(json.loads(messages[-1]['content'])['command_budget_remaining'],10)

    def test_draft_is_explicitly_unexecuted_and_does_not_receive_unrequested_records(self):
        commands=[dict(action='weigh'),dict(action='weigh')]
        messages=author_messages(dict(goal='test'),commands,[],[dict(tool='append_command',command=dict(action='accept_result'))])
        self.assertIn('draft has not executed',messages[0]['content'])
        self.assertIn('1. {"action": "weigh"}\n2. {"action": "weigh"}',messages[2]['content'])
        self.assertNotIn('observations',messages[2]['content'])


if __name__=='__main__':unittest.main()
