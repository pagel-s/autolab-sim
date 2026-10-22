import math
import unittest
from labenv.native_navigation import dock_velocity,NativeDockController


class DockApproachTests(unittest.TestCase):
    def test_aligns_at_staging_before_driving_into_dock(self):
        v,w,done=dock_velocity(.15,.004,1.26)
        self.assertEqual(v,0.);self.assertLess(w,0);self.assertFalse(done)
    def test_small_lateral_error_does_not_cause_large_near_bench_turn(self):
        v,w,done=dock_velocity(.018,-.003,-.09)
        self.assertEqual(v,0.);self.assertGreater(w,0.)
        v,w,done=dock_velocity(.018,-.003,0.)
        self.assertGreater(v,0.);self.assertLess(abs(w),.1)
    def test_dock_needs_both_position_and_heading(self):
        self.assertTrue(dock_velocity(.002,.002,0.)[-1])
        self.assertFalse(dock_velocity(.002,.002,math.radians(5))[-1])
        self.assertFalse(dock_velocity(.003,.02,0.)[-1])
    def test_physically_retracts_from_a_missed_dock_before_cross_alignment(self):
        controller=NativeDockController((1.8,3.))
        v,w,done=controller.step(1.799,3.0053,0.)
        self.assertEqual(controller.phase,'retreat');self.assertLess(v,0.);self.assertFalse(done)

    def test_more_staging_clearance_handles_rotation_translation_coupling(self):
        # Surrogate caster coupling based on the observed room failure, not a
        # substitute for the fresh native room physical qualification.
        controller=NativeDockController((2.,3.),staging_clearance_m=.3)
        x,y,yaw=1.85,3.,1.26
        for _ in range(12000):
            v,w,done=controller.step(x,y,yaw)
            if done:break
            dt=1/60
            x+=(v*math.cos(yaw)+.006*w)*dt
            y+=(v*math.sin(yaw)+.006*w)*dt
            yaw+=w*dt
            front=.43*abs(math.cos(yaw))+.38*abs(math.sin(yaw))+.035
            self.assertLess(x+front,2.5)
        self.assertTrue(done);self.assertLess(math.hypot(x-2.,y-3.),.005)
        self.assertLess(abs(yaw),math.radians(1))

    def test_staging_clearance_must_be_bounded(self):
        for clearance in (.1,.7,float('nan')):
            with self.assertRaises(ValueError):NativeDockController((2.,3.),staging_clearance_m=clearance)
    def test_ideal_kinematic_rollouts_converge_without_sweeping_into_bench(self):
        # Ideal unicycle check is an independent geometric/control test, not
        # Isaac qualification. Contact and actuator dynamics need actual runs.
        for x0,y0,yaw0 in [(1.65,3.006,1.26),(1.65,2.994,-.3),(1.799,3.0053,0.)]:
            controller=NativeDockController((1.8,3.));x,y,yaw=x0,y0,yaw0
            for _ in range(6000):
                v,w,done=controller.step(x,y,yaw)
                if done:break
                dt=1/30;x+=v*math.cos(yaw)*dt;y+=v*math.sin(yaw)*dt;yaw+=w*dt
                front=.43*abs(math.cos(yaw))+.38*abs(math.sin(yaw))+.035
                self.assertLess(x+front,2.3)
            self.assertTrue(done);self.assertLess(math.hypot(x-1.8,y-3.),.005)
