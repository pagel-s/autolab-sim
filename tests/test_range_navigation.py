import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from labenv.range_navigation import OnlineMap,NativeRangeSensor
from labenv.room_layout import segment_hits


def config():
    return dict(schema_version='native-range-navigation-1',nominal_map=dict(bounds_xy_m=[-3.,-2.,8.,8.],rectangles_xy_m=[[3.8,-.2,4.8,1.7],[4.,2.,5.,3.4]]),
        sensor=dict(range_m=3.,height_m=.38,angular_step_degrees=2,period_steps=80,min_range_m=.05),planner=dict(grid_m=.1,robot_radius_m=.55,guard_margin_m=.04,max_replans=16,lookahead_m=1.3))


class RangeNavigationTests(unittest.TestCase):
    def test_unmapped_endpoint_changes_route_without_obstacle_parameters(self):
        planner=OnlineMap(config());start=[3.,1.];goal=[3.2,2.7]
        self.assertFalse(planner.blocked(start,goal));planner.update([[2.85+i*.025,1.775,.38] for i in range(21)])
        self.assertTrue(planner.blocked(start,goal));route=planner.plan(start,goal)
        self.assertGreater(len(route),2);self.assertEqual(route[0],start);self.assertEqual(route[-1],goal)
        self.assertTrue(all(not segment_hits(a,b,r) for a,b in zip(route,route[1:]) for r in planner.blockers()))

    def test_nominal_returns_do_not_invent_new_unknown_obstacles(self):
        planner=OnlineMap(config());self.assertEqual(planner.update([[4.,2.3,.38],[3.8,.3,.38]]),0);self.assertEqual(len(planner.cells),0)
        with self.assertRaises(ValueError):planner.update([[math.nan,1.,.38]])

    def test_unreachable_goal_is_refused(self):
        planner=OnlineMap(config());planner.update([[1.,1.,.38]])
        with self.assertRaises(ValueError):planner.plan([0.,0.],[1.,1.])

    def test_actual_sensor_adapter_selects_nearest_non_self_return_and_local_frame(self):
        class Query:
            def raycast_all(self,origin,direction,distance,report):
                report(SimpleNamespace(collision='/World/envs/env_1/Cell/Mobile/chassis',distance=.1,position=[10.1,0.,.38]))
                report(SimpleNamespace(collision='/World/envs/env_1/Cell/RoomShell/Anything',distance=1.,position=[origin[k]+direction[k] for k in range(3)]))
                report(SimpleNamespace(collision='/World/envs/env_1/Cell/Bench0/Top',distance=2.,position=[origin[k]+2*direction[k] for k in range(3)]))
        with tempfile.TemporaryDirectory() as tmp:
            sensor=NativeRangeSensor(config(),[10,0,0],1,tmp,Query());scan=sensor.scan([0.,0.],240)
            self.assertEqual(len(scan['rays']),180);self.assertEqual(scan['rays'][0]['hit']['point_m'],[1.,0.,.38]);self.assertEqual(scan['rays'][0]['hit']['distance_m'],1.)
            self.assertEqual(json.loads((Path(tmp)/'range-scans-world-1.jsonl').read_text())['step'],240)


if __name__=='__main__':unittest.main()
