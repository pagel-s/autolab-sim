import json
import math
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from labenv.range_navigation import OnlineMap,NativeRangeSensor,OnlineTransit,StationAlignment,SmallAngleStationAlignment,aligned_forward_reachable
from labenv.room_layout import segment_hits


def config():
    return dict(schema_version='native-range-navigation-1',nominal_map=dict(bounds_xy_m=[-3.,-2.,8.,8.],rectangles_xy_m=[[3.8,-.2,4.8,1.7],[4.,2.,5.,3.4]]),
        sensor=dict(range_m=3.,height_m=.38,angular_step_degrees=2,period_steps=80,min_range_m=.05),planner=dict(grid_m=.1,robot_radius_m=.55,guard_margin_m=.04,max_replans=16,lookahead_m=1.3))


class RangeNavigationTests(unittest.TestCase):
    def test_aligned_skill_admission_matches_forward_differential_drive_motion(self):
        self.assertTrue(aligned_forward_reachable([3.,4.4],[3.3,4.4001],.003))
        self.assertFalse(aligned_forward_reachable([3.,4.4],[3.3,4.8],.003))
        self.assertFalse(aligned_forward_reachable([3.,4.4],[2.7,4.4],.003))
        self.assertFalse(aligned_forward_reachable([3.,4.4],[3.3,4.4],.02))

    def test_recorded_archive_waypoint_cannot_enter_forward_only_mode(self):
        root=Path(__file__).resolve().parents[1];base=root/'reports/native-room-spatial-range-008/session/physical'
        data=json.loads((base/'live.json').read_text());event=next(e for e in data['worlds'][0]['events']
            if e.get('outcome')=='range_replanned' and e.get('goal_m')==[3.1725000001490113,4.902500000149012])
        with (base/'range-scans-world-0.jsonl').open() as stream:
            scan=next(s for s in (json.loads(line) for line in stream) if s['scan_id']==event['scan_id'])
        network=json.loads((base/'station-network.json').read_text())
        class Sensor:
            def scan(self,*args):return scan
        nav=OnlineTransit(network['online_navigation'],Sensor(),lambda **event:None)
        nav.map.cells={tuple(c) for c in event['occupied_cells']};state={}
        envelope=scan['robot_collision_envelope']
        target,_=nav.target(state,event['start_m'],event['goal_m'],event['step'],yaw=.0003,footprint=lambda:envelope)
        self.assertNotEqual(state['online_mode'],'aligned');self.assertNotEqual(target,event['goal_m'])
        path=state['online_path'];self.assertEqual(path[-1],event['goal_m'])
        self.assertLess(path[-2][0],path[-1][0]);self.assertEqual(path[-2][1],path[-1][1])
        self.assertTrue(nav.map.clear(path[-2],path[-2]));self.assertTrue(nav.map.clear(path[-2],path[-1],aligned=True))

    def test_cart_corridor_departure_reverses_before_any_rotation(self):
        c=config();c['schema_version']='native-range-navigation-2';c['planner'].update(endpoint_grid_m=.01,aligned_yaw_rad=.02)
        points=[[2.85+k*.01,y,.38] for k in range(51) for y in (1.775,2.225)]
        class Sensor:
            serial=0
            def scan(self,base,step,envelope):
                self.serial+=1;return dict(scan_id=self.serial,rays=[dict(hit=dict(point_m=p)) for p in points])
        events=[];nav=OnlineTransit(c,Sensor(),lambda **e:events.append(e));state={};start=[3.2044,2.7];goal=[3.4,4.4]
        own=lambda:dict(bounds_xy_m=[-.465,-.415,.465,.415],rotation_radius_m=math.hypot(.465,.415))
        anchor,hold=nav.target(state,start,goal,100,yaw=0.,footprint=own)
        self.assertTrue(hold);self.assertEqual(state['online_mode'],'aligned_departure');self.assertLess(anchor[0],start[0]);self.assertEqual(anchor[1],start[1])
        self.assertTrue(nav.map.clear(start,anchor,aligned=True));self.assertTrue(nav.map.clear(anchor,anchor))
        nav.target(state,anchor,goal,101,yaw=0.,footprint=own)
        self.assertEqual(state['online_mode'],'transit');self.assertEqual(events[-1]['outcome'],'range_departure_completed')

    def test_known_collider_heights_never_shrink_unmapped_obstacle_envelopes(self):
        c=config();c['schema_version']='native-range-navigation-3';c['planner'].update(endpoint_grid_m=.01,aligned_yaw_rad=.02)
        c['nominal_map']['rectangles_xy_m']=[[2.,-.5,3.,.5]];c['nominal_map']['colliders_xyz_m']=[[2.,-.5,0.,3.,.5,.2],[2.,-.5,1.3,3.,.5,1.4]]
        m=OnlineMap(c);m.use_footprint(dict(bounds_xy_m=[-.7,-.3,.7,.3],rotation_radius_m=.77,colliders_local_bounds_xyz_m=[[-.4,-.3,.02,.4,.3,.1],[-.7,-.1,.8,.7,.1,1.1]]))
        self.assertTrue(m.clear([1.45,0.],[1.45,0.],aligned=True))
        # A newly observed cell outside known XY footprints is always full height.
        m.update([[1.95,0.,.38]]);self.assertFalse(m.clear([1.45,0.],[1.45,0.],aligned=True))

    def test_corrected_compression_port_preserves_guard_and_original_cart(self):
        from labenv.native_footprint import capture
        root=Path(__file__).resolve().parents[1];base=root/'reports/native-room-spatial-range-005/session/physical'
        old=json.loads((base/'range-scan-world-0.json').read_text())['robot_collision_envelope'];model=json.loads((base/'range-robot-collision-model-world-0.json').read_text())
        own=capture(model,old['root_pose_m_xyzw'],old['body_poses_m_xyzw'],old['sample_pose_m_xyzw'])
        network=json.loads((root/'reports/native-range-room-template-005/station-network.json').read_text());m=OnlineMap(network['online_navigation']);m.use_footprint(own)
        for station in network['stations']:self.assertTrue(m.clear(station['dock_xy_m'],station['dock_xy_m'],aligned=True),station['id'])
        self.assertFalse(m.clear([3.7,4.4],[3.7,4.4],aligned=True));self.assertEqual(m.cfg['planner']['guard_margin_m'],.04)
        before=json.loads((root/'reports/native-range-room-template-003/build.json').read_text())['unmapped_obstacle'];after=json.loads((root/'reports/native-range-room-template-005/build.json').read_text())['unmapped_obstacle'];self.assertEqual(before,after)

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

    def test_small_angle_alignment_handles_turn_drift_without_relaxing_bounds(self):
        # Differential-drive kinematics with unmodelled lateral rotation slip;
        # this is a controller check, not native physical qualification.
        for initial_y,initial_yaw,slip in [(4.3988,1.56,.0045),(2.69248,-1.2,.003),(4.40176,0.,.006)]:
            x=3.377;y=initial_y;yaw=initial_yaw;goal_y=4.4 if initial_y>4 else 2.7
            align=SmallAngleStationAlignment([x,y],goal_y);dt=8/240;done=False
            for _ in range(20000):
                v,angular,done=align.step(x,y,yaw)
                if done:break
                # Independent actuator dead zone: small requested turns do
                # not necessarily produce any actual wheel/base rotation.
                actual_angular=angular if abs(angular)>=.03 else 0.
                x+=v*math.cos(yaw)*dt+.001*abs(actual_angular)*dt
                y+=v*math.sin(yaw)*dt-slip*abs(actual_angular)*dt
                yaw+=actual_angular*dt
                self.assertLessEqual(math.dist([x,y],align.start),.05)
            self.assertTrue(done)
            self.assertLess(abs(y-goal_y),.0015);self.assertLess(abs(yaw),.006)
            self.assertLessEqual(align.corrections,2)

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
