"""Public capabilities and stage semantics across real recorded failures."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from labenv.room_device_contracts import operation_contracts
from labenv.room_rehearsal_author import planning_task,authoring_menu,messages_for_authoring
from labenv.room_draft_contract import inspect_draft

ROOT=Path(__file__).resolve().parents[1]


class RoomDeviceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.network=json.loads((ROOT/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/station-network.json').read_text())

    def test_capabilities_are_independent_of_hidden_geometry_mass_and_case_state(self):
        original=planning_task(self.network,presentation='evidence-ledger-5')
        changed=deepcopy(self.network);changed['stations'][0]['sample_position_m']=[99.,99.,99.]
        changed['spatial_architectures'][0]['solid_density_kg_m3']=1234
        changed['private_case']={'true_mass':999}
        self.assertEqual(planning_task(changed,presentation='evidence-ledger-5'),original)
        bad=deepcopy(original);bad['private_case']={'true_mass':999}
        with self.assertRaises(ValueError):operation_contracts(bad)
        bad=deepcopy(original);bad['balance_port']='missing'
        with self.assertRaises(ValueError):operation_contracts(bad)

    def test_all_v4_choices_remain_available_without_a_recovery_sequence(self):
        task=planning_task(self.network,presentation='evidence-ledger-5')
        old=planning_task(self.network,presentation='evidence-ledger-4')
        self.assertCountEqual(authoring_menu(task,0,4,presentation='evidence-ledger-5'),authoring_menu(old,0,4,presentation='evidence-ledger-4'))
        self.assertNotIn('plan',task['operation_contracts'])
        self.assertNotIn('recommended_next_action',task['operation_contracts'])
        for action in ('weigh','inspect_support','withdraw_support','move_sample','spatial_compression','accept_result'):
            self.assertIn(action,task['operation_contracts']['operations'])

    def test_whole_proposal_is_optional_and_keeps_every_existing_operation(self):
        task=planning_task(self.network,presentation='evidence-ledger-6')
        new=authoring_menu(task,0,4,presentation='evidence-ledger-6')
        old=authoring_menu(planning_task(self.network,presentation='evidence-ledger-5'),0,4,presentation='evidence-ledger-5')
        self.assertCountEqual([c for c in new if c!=dict(tool='propose_complete_plan')],old)
        self.assertEqual(new.count(dict(tool='propose_complete_plan')),1)

    def test_structured_loading_requirement_matches_actual_native_refusal(self):
        task=planning_task(self.network,presentation='evidence-ledger-5')
        q=json.loads((ROOT/'reports/native-room-probe-transfer-001/execution/session/physical/qualification.json').read_text())
        self.assertEqual(len(q['completed_episodes']),4)
        contract=task['operation_contracts']['operations']['spatial_compression']
        for episode in q['completed_episodes']:
            refused=next(e for e in episode['events']if e.get('outcome')=='spatial_loading_refused')
            self.assertEqual(refused['station'],contract['required_specimen_port'])
            self.assertGreater(refused['position_error_m'],0)
        self.assertEqual(contract['required_specimen_port'],task['compression_port'])
        commands=[dict(action='weigh'),dict(action='spatial_compression',strain=.08),dict(action='accept_result')]
        self.assertIn('specimen_not_at_compression_port',inspect_draft(task,commands)['operations'][1]['conflicts'])
        self.assertEqual(commands[1],dict(action='spatial_compression',strain=.08))

    def test_revision_stage_does_not_claim_an_unrequested_world_has_been_read(self):
        task=planning_task(self.network,presentation='evidence-ledger-5');menu=authoring_menu(task,0,4,presentation='evidence-ledger-5')
        previous=dict(schema_version='native-scientific-plan-1',commands=[dict(action='accept_result')])
        messages=messages_for_authoring(task,[],[],menu,previous=previous,world_count=4,presentation='evidence-ledger-5')
        packet=json.loads(messages[2]['content'])['procedure_context']
        self.assertEqual(packet['stage'],'post_rehearsal_revision');self.assertEqual(packet['current_draft_execution'],'not_executed')
        self.assertEqual(packet['public_rehearsal_worlds_available'],[0,1,2,3]);self.assertEqual(packet['requested_worlds_so_far'],[]);self.assertIsNone(packet['loaded_world'])
        initial=messages_for_authoring(task,[],[],authoring_menu(task,0,presentation='evidence-ledger-5'),presentation='evidence-ledger-5')
        self.assertEqual(json.loads(initial[2]['content'])['procedure_context']['stage'],'initial_authorship')
        self.assertIn('Revise your previous procedure',messages[0]['content'])


if __name__=='__main__':unittest.main()
