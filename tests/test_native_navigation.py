import math
import unittest
from labenv.native_navigation import dock_velocity


class DockApproachTests(unittest.TestCase):
    def test_aligns_at_staging_before_driving_into_dock(self):
        v,w,done=dock_velocity(.15,.004,1.26)
        self.assertEqual(v,0.);self.assertLess(w,0);self.assertFalse(done)
    def test_small_lateral_error_does_not_cause_large_near_bench_turn(self):
        v,w,done=dock_velocity(.018,-.003,-.09)
        self.assertEqual(v,0.);self.assertGreater(w,0.)
        v,w,done=dock_velocity(.018,-.003,0.)
        self.assertGreater(v,0.);self.assertLess(abs(w),.03)
    def test_dock_needs_both_position_and_heading(self):
        self.assertTrue(dock_velocity(.002,.002,0.)[-1])
        self.assertFalse(dock_velocity(.002,.002,math.radians(5))[-1])
        self.assertFalse(dock_velocity(.003,.02,0.)[-1])
