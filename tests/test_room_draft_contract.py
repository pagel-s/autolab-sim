from copy import deepcopy
import unittest
from labenv.room_draft_contract import inspect_draft


class PublicDraftTests(unittest.TestCase):
    def setUp(self):
        self.task=dict(ports=['prep','balance-bay','test-bay','storage'],balance_port='balance-bay',compression_port='test-bay',archive_port='storage',
            supported_strain=[.05,.1],target_strain=.08,routes=[dict(source='prep',destination='balance-bay'),dict(source='balance-bay',destination='test-bay'),
                dict(source='balance-bay',destination='storage'),dict(source='test-bay',destination='storage')])

    def commands(self):
        return [dict(action='withdraw_support'),dict(action='weigh'),dict(action='move_sample',destination='test-bay'),dict(action='spatial_compression',strain=.08),dict(action='accept_result')]

    def test_legal_prefix_uses_configured_ports_but_does_not_qualify_physics_or_science(self):
        result=inspect_draft(self.task,self.commands())
        self.assertEqual(result['conclusion'],'no_definite_contract_conflict')
        self.assertEqual(result['execution'],'not_executed');self.assertEqual(result['scientific_validity'],'not_assessed')
        self.assertEqual(result['physical_feasibility'],'not_assessed')
        self.assertTrue(result['terminal_acceptance_planned'])

    def test_wrong_loading_port_is_identified_without_supplying_a_recovery(self):
        commands=[dict(action='weigh'),dict(action='spatial_compression',strain=.08),dict(action='accept_result')];original=deepcopy(commands)
        result=inspect_draft(self.task,commands)
        self.assertIn('specimen_not_at_compression_port',result['operations'][1]['conflicts'])
        self.assertIn('no_current_assay_planned',result['operations'][2]['conflicts'])
        self.assertEqual(commands,original);self.assertNotIn('recommended_commands',result)

    def test_support_no_effect_ambiguity_is_not_falsely_resolved(self):
        commands=self.commands();commands.insert(-1,dict(action='withdraw_support'))
        result=inspect_draft(self.task,commands);end=result['operations'][-1]
        self.assertEqual(end['conditional_state_before']['mass'],'conditional')
        self.assertEqual(end['conditional_state_before']['assay'],'conditional')
        self.assertEqual(end['conflicts'],[]);self.assertEqual(len(end['unresolved']),2)

    def test_reweigh_does_not_invent_a_new_assay_after_uncertain_invalidation(self):
        commands=self.commands();commands[-1:]=[dict(action='withdraw_support'),dict(action='weigh'),dict(action='accept_result')]
        result=inspect_draft(self.task,commands)
        self.assertIn('specimen_not_at_balance_port',result['operations'][-2]['conflicts'])
        self.assertIn('no_current_mass_planned',result['operations'][-1]['conflicts'])
        self.assertIn('freshness_of_assay_depends_on_unobserved_support_movement',result['operations'][-1]['unresolved'])

    def test_fresh_but_wrong_target_assay_fails_requested_goal(self):
        commands=self.commands();commands[3]['strain']=.05
        result=inspect_draft(self.task,commands)
        self.assertIn('assay_does_not_match_requested_strain',result['operations'][-1]['conflicts'])

    def test_unavailable_routes_domain_and_bad_syntax_remain_conflicts(self):
        commands=[dict(action='move_sample',destination='prep'),dict(action='spatial_compression',strain=True),dict(action='weigh',injected='extra')]
        result=inspect_draft(self.task,commands)
        self.assertIn('no_declared_route_from_current_station',result['operations'][0]['conflicts'])
        self.assertIn('strain_outside_public_instrument_domain',result['operations'][1]['conflicts'])
        self.assertIn('unknown_operation_or_invalid_public_syntax',result['operations'][2]['conflicts'])

    def test_private_cases_and_extra_terminal_commands_are_rejected(self):
        task=deepcopy(self.task);task['private_evaluator_truth']=dict(true_mass_kg=1)
        with self.assertRaises(ValueError):inspect_draft(task,self.commands())
        result=inspect_draft(self.task,[*self.commands(),dict(action='inspect_support')])
        self.assertIn('command_follows_terminal_acceptance',result['operations'][-1]['conflicts'])


if __name__=='__main__':unittest.main()
