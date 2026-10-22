import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from labenv.range_navigation import OnlineMap,NativeRangeSensor,OnlineTransit,StationAlignment
from labenv.room_layout import segment_hits


def config():
    return dict(schema_version='native-range-navigation-1',nominal_map=dict(bounds_xy_m=[-3.,-2.,8.,8.],rectangles_xy_m=[[3.8,-.2,4.8,1.7],[4.,2.,5.,3.4]]),
        sensor=dict(range_m=3.,height_m=.38,angular_step_degrees=2,period_steps=80,min_range_m=.05),planner=dict(grid_m=.1,robot_radius_m=.55,guard_margin_m=.04,max_replans=16,lookahead_m=1.3))


class RangeNavigationTests(unittest.TestCase):
    def test_same_cart_goal_needs_measured_orientation_not_reduced_rotation_radius(self):
        c=config();c['schema_version']='native-range-navigation-2';c['planner'].update(endpoint_grid_m=.01,aligned_yaw_rad=.02)
        planner=OnlineMap(c);planner.use_footprint(dict(bounds_xy_m=[-.465,-.415,.465,.415],rotation_radius_m=math.hypot(.465,.415)))
        planner.update([[2.85+k*.01,y,.38] for k in range(51) for y in (1.775,2.225)])
        self.assertGreater(planner.radius,.62)
        self.assertFalse(planner.clear([3.2,2.7],[3.2,2.7]))
        path=planner.plan_aligned([3.,1.],[3.2,2.7])
        self.assertTrue(planner.clear(path[-2],path[-2]));self.assertTrue(planner.clear(path[-2],path[-1],aligned=True))
        self.assertEqual(path[-1],[3.2,2.7]);self.assertEqual(c['planner']['guard_margin_m'],.04)
        planner.update([[3.,2.3,.38]])
        with self.assertRaisesRegex(ValueError,'goal is occupied'):planner.plan_aligned([3.,1.],[3.2,2.7])

    def test_oriented_replan_persists_and_final_turn_requires_a_clear_anchor(self):
        c=config();c['schema_version']='native-range-navigation-2';c['planner'].update(endpoint_grid_m=.01,aligned_yaw_rad=.02)
        points=[[2.85+k*.01,y,.38] for k in range(51) for y in (1.775,2.225)]
        class Sensor:
            serial=0
            def scan(self,base,step,envelope):
                self.serial+=1;return dict(scan_id=self.serial,rays=[dict(hit=dict(point_m=p)) for p in points])
        events=[];nav=OnlineTransit(c,Sensor(),lambda **e:events.append(e));state={}
        envelope=lambda:dict(bounds_xy_m=[-.465,-.415,.465,.415],rotation_radius_m=math.hypot(.465,.415))
        target,hold=nav.target(state,[3.,1.],[3.2,2.7],100,yaw=0.,footprint=envelope)
        self.assertTrue(hold);self.assertEqual(nav.replans,1)
        for step in range(101,111):nav.target(state,[3.,1.],[3.2,2.7],step,yaw=0.,footprint=envelope)
        self.assertEqual(nav.replans,1)
        anchor=state['online_path'][-2];state['online_path_index']=len(state['online_path'])-2
        nav.target(state,anchor,[3.2,2.7],111,yaw=1.,footprint=envelope)
        self.assertEqual(state['online_mode'],'align_at_anchor')
        state['online_alignment'].phase='settle';state['online_alignment'].settled=60
        nav.target(state,anchor,[3.2,2.7],112,yaw=0.,footprint=envelope)
        self.assertEqual(state['online_mode'],'aligned')
        with self.assertRaisesRegex(ValueError,'yaw envelope'):nav.target(state,[3.,2.7],[3.2,2.7],113,yaw=.1,footprint=envelope)

    def test_alignment_corrects_recorded_anchor_drift_before_entering_corridor(self):
        # Retained attempt 003 ended at y=2.69248 while aligning for y=2.7.
        align=StationAlignment([2.098578453063965,2.6924798488616943],2.7)
        x,y=align.start;yaw=1.2;done=False;translated=False
        for _ in range(12000):
            v,angular,done=align.step(x,y,yaw)
            if v:translated=True;self.assertLess(abs(abs(yaw)-math.pi/2),.03)
            x+=v*math.cos(yaw)/240;y+=v*math.sin(yaw)/240;yaw+=angular/240
            if done:break
        self.assertTrue(done);self.assertTrue(translated);self.assertLess(abs(y-2.7),.0015);self.assertLess(abs(yaw),.006)
        with self.assertRaisesRegex(ValueError,'bounded anchor'):align.step(x+.1,y,yaw)

    def test_observed_turn_translation_changes_next_target_without_cart_metadata(self):
        align=StationAlignment([2.1,2.695],2.7);x,y=align.start;yaw=1.2;done=False;turns=0
        for _ in range(12000):
            before=align.phase;v,angular,done=align.step(x,y,yaw)
            x+=v*math.cos(yaw)/30;y+=v*math.sin(yaw)/30;yaw+=angular/30
            if before=='face_forward' and align.phase=='settle':
                # Measured native attempts show a 4..6 mm lateral shift when
                # turning. Exercise the observed response, not a cart position.
                y-=.006;turns+=1
            if done:break
        self.assertTrue(done);self.assertGreaterEqual(turns,2);self.assertLessEqual(align.corrections,2)
        self.assertLess(abs(y-2.7),.0015);self.assertAlmostEqual(align.last_turn_drift_y,-.006,places=5)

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
