from copy import deepcopy
import json
from pathlib import Path
import unittest
from labenv.native_skill_protocol import SKILLS, decode_skill, refusal, public_state, vector_schema, vector_observation, acknowledge, complete_operation, terminal_kind, validate_world

NETWORK={'transfer':{'source':'preparation','destination':'balance'},'spatial_instrument':{'station':'compression','archive_station':'archive'},
         'additional_transfers':[{'source':'balance','destination':'compression'},{'source':'compression','destination':'balance'},{'source':'compression','destination':'archive'}]}
STATE=dict(epoch=2,ready=False,running=True,done=False,awaiting_action=True,loaded_station='balance',support_revision=3,
           mass={'kg':.003,'revision':3},assay=None)


class NativeSkillProtocolTests(unittest.TestCase):
    def test_premature_acceptance_and_out_of_port_assay_are_refused_not_repaired(self):
        for code in (7,8):
            _,cmd=decode_skill(code,NETWORK);before=deepcopy(STATE)
            self.assertIsNotNone(refusal(cmd,STATE,NETWORK));self.assertEqual(STATE,before)
        self.assertEqual([x[0]for x in SKILLS],[decode_skill(i,NETWORK)[0]for i in range(10)])

    def test_private_scientific_truth_never_enters_public_native_observation(self):
        first=public_state(STATE,[],NETWORK)
        hidden={**STATE,'scientific_valid':False,'evaluation':{'true_body_mass_kg':.008,'reward':0.,'relative_mass_error':.625}}
        self.assertEqual(first,public_state(hidden,[],NETWORK))
        self.assertIsNone(first['external_support_sensor'])
        self.assertEqual(first['mass']['value_kg'],.003)
        receipt={**STATE,'last_action_result':{'status':'refused','reason':'wrong_station','true_body_mass_kg':.008}}
        self.assertEqual(public_state(receipt,[],NETWORK)['latest_action_result'],dict(status='refused',reason='wrong_station'))

    def test_observed_force_currentness_and_exact_skill_ids(self):
        events=[dict(outcome='support_observation',external_support_force_N=.05,revision=2,step=40)]
        view=public_state(STATE,events,NETWORK)
        self.assertFalse(view['external_support_sensor']['current'])
        self.assertEqual(view['external_support_sensor']['observed_step'],40)
        for code in (True,1.,-1,10):
            with self.assertRaises(ValueError):decode_skill(code,NETWORK)
        with self.assertRaises(ValueError):public_state({**STATE,'mass':{'kg':float('nan'),'revision':3}},[],NETWORK)

    def test_actual_qualified_room_routes_and_provider_contract_are_reused(self):
        root=Path(__file__).resolve().parents[1]
        network=json.loads((root/'reports/native-room-spatial-heterogeneous-001/session/frozen-worlds/world-0/station-network.json').read_text())
        _,command=decode_skill(6,network)
        state={**STATE,'loaded_station':network['transfer']['destination']}
        self.assertIsNone(refusal(command,state,network))
        _,command=decode_skill(7,network)
        self.assertTrue(command['spatial_compression'])
        self.assertIsNone(refusal(command,{**state,'loaded_station':network['spatial_instrument']['station']},network))

    def test_acceptance_without_archive_route_is_refused_even_with_measurements(self):
        _,command=decode_skill(8,NETWORK)
        self.assertEqual(refusal(command,{**STATE,'assay':{'energy':.1}},NETWORK),'archive_route_unavailable_from_current_station')

    def test_custody_change_invalidates_old_support_and_initial_port_is_not_observed(self):
        state={**STATE,'support_revision':2}
        events=[dict(outcome='support_observation',external_support_force_N=.05,revision=2,step=40)]
        self.assertTrue(public_state(state,events,NETWORK)['external_support_sensor']['current'])
        events.append(dict(outcome='bilateral_grasp',step=48))
        self.assertFalse(public_state(state,events,NETWORK)['external_support_sensor']['current'])
        self.assertIsNone(public_state(STATE,[],NETWORK)['physically_verified_station'])
        events.append(dict(outcome='verified_deposit',station='balance',step=56))
        view=public_state(state,events,NETWORK)
        self.assertEqual(view['physically_verified_station'],'balance')
        vector=vector_observation(view,NETWORK);schema=vector_schema(NETWORK)
        self.assertEqual(len(vector),len(schema['fields']))
        self.assertEqual(vector[schema['fields'].index('verified_station_id')],schema['stations'].index('balance'))

    def test_refusal_cannot_erase_completion_of_a_different_active_operation(self):
        state=deepcopy(STATE)
        acknowledge(state,dict(world=0,epoch=2,step=1,code=2,action='weigh'),status='skill_enqueued')
        acknowledge(state,dict(world=0,epoch=2,step=2,code=8,action='accept_and_archive'),status='refused',reason='another_physical_skill_is_active_or_episode_is_terminal')
        complete_operation(state,24)
        self.assertEqual(state['last_action_result']['status'],'refused')
        self.assertEqual(state['last_physical_completion']['code'],2)
        self.assertEqual(state['last_physical_completion']['step'],24)
        self.assertIsNone(state['active_scientific_operation'])

    def test_unresolved_is_separate_from_invalid_science_and_world_ids_are_exact(self):
        self.assertEqual(terminal_kind(dict(done=True,scientific_valid=False,unresolved=True)),'unresolved')
        self.assertEqual(terminal_kind(dict(done=True,scientific_valid=False)),'invalid_science')
        self.assertIsNone(terminal_kind(dict(done=False)))
        for value in (-1,True,0.,2):
            with self.assertRaises(ValueError):validate_world(value,2)


if __name__=='__main__':unittest.main()
