import unittest
from labenv.facility import clear_segment
from labenv.facility_route_planner import plan_transit
class RoutePlannerTests(unittest.TestCase):
    def test_detours_around_loaded_robot_clearance(self):
        obstacles=[dict(center=[1.2,1.9],size=[.3,.3])]
        path=plan_transit([1.5,1.], [1.5,3.],obstacles,bounds=[-1.,1.6,.8,3.2])
        self.assertGreater(len(path),2)
        self.assertEqual(path[0],[1.5,1.]);self.assertEqual(path[-1],[1.5,3.])
        self.assertTrue(all(clear_segment(a,b,obstacles,.65) for a,b in zip(path,path[1:])))
    def test_blocked_endpoint_rejected(self):
        with self.assertRaisesRegex(ValueError,'free space'):plan_transit([0,0],[2,2],[dict(center=[0,0],size=[1,1])],bounds=[-3,3,-3,3])
    def test_no_route_fails_closed(self):
        with self.assertRaisesRegex(ValueError,'No collision-free'):plan_transit([-2,0],[2,0],[dict(center=[0,0],size=[.2,8])],bounds=[-3,3,-3,3])
    def test_clear_route_is_direct(self):
        self.assertEqual(plan_transit([0,0],[1,1],[],bounds=[-2,2,-2,2]),[[0,0],[1,1]])
    def test_network_plan_retains_scheduler_route_binding(self):
        import json
        from pathlib import Path
        from labenv.facility_route_planner import plan_network
        from labenv.physical_scheduler import scheduler_config
        c=json.loads((Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network-detour.json').read_text())
        planned=plan_network(c);scheduler_config(planned)
        self.assertEqual(c['transfer']['waypoints_m'][1],[1.5,2.5])
        self.assertNotEqual(planned['transfer']['waypoints_m'],c['transfer']['waypoints_m'])
        self.assertEqual(planned['transfer']['waypoints_m'][0],c['transfer']['waypoints_m'][0])
        self.assertEqual(planned['transfer']['waypoints_m'][-1],c['transfer']['waypoints_m'][-1])
