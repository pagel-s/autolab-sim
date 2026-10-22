import unittest
from labenv.room_scientific import compile_room_plan,public_room_evidence,route_for
from labenv.native_scientific_plan import compile_plan


class RoomScientificProfileTests(unittest.TestCase):
    def plan(self,*commands):return dict(schema_version='native-scientific-plan-1',commands=[*commands,dict(action='accept_result')])

    def test_spatial_commands_are_opt_in_and_do_not_prescribe_safe_order(self):
        plan=self.plan(dict(action='spatial_compression',strain=.2),dict(action='move_sample',destination='measurement'))
        self.assertEqual([c['kind'] for c in compile_room_plan(plan)],['assay','move_sample','accept'])
        with self.assertRaises(ValueError):compile_plan(plan)

    def test_force_and_strain_control_are_not_silently_interchanged(self):
        for c in [dict(action='elastic_test',force_N=-30),dict(action='spatial_compression',force_N=-30),dict(action='spatial_compression',strain=.9)]:
            with self.assertRaises(ValueError):compile_room_plan(self.plan(c))

    def test_public_location_is_derived_from_actual_custody_events(self):
        events=[dict(outcome='verified_deposit',station='measurement',error_m=.001,support_force_N=.08)]
        def project():return public_room_evidence(dict(control_protocol_version=2,worlds=[dict(id=0,events=events)]))['worlds'][0]['observations'][-1]
        self.assertEqual(project()['station'],'measurement')
        events.append(dict(outcome='bilateral_grasp'))
        self.assertIsNone(project()['station']);self.assertEqual(project()['custody'],'robot')
        events.append(dict(outcome='verified_deposit',station='compression',error_m=.001,support_force_N=.08))
        self.assertEqual(project()['station'],'compression')

    def test_unknown_transfers_fail_instead_of_inventing_navigation(self):
        network=dict(transfer=dict(source='a',destination='b',waypoints_m=[[0,0]]))
        self.assertIsNone(route_for(network,'a','a'))
        with self.assertRaises(ValueError):route_for(network,'b','a')
        route=route_for(network,'a','b');route['waypoints_m'][0][0]=1
        self.assertEqual(network['transfer']['waypoints_m'],[[0,0]])
