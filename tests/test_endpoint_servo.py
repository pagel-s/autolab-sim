"""Bounded endpoint recovery must never bypass the physical motion guard."""
import unittest
from types import SimpleNamespace
import numpy as np
import labenv.isaac_backend as module

class EndpointServoTests(unittest.TestCase):
    def controller(self, errors, ik_ok=True):
        module.np = np
        obj = object.__new__(module.IsaacBackend)
        obj.config = {'motion': {'robot': {'tcp_orientation_wxyz': [0,1,0,0]}}}
        obj.position = np.array([0.,0.,0.])
        obj.applied = []
        obj.events = []
        obj.tcp = lambda: obj.position.copy()
        obj.tick = lambda: None
        sequence = iter(errors)
        def settle(n): obj.position = np.array([next(sequence),0.,0.])
        obj.settle = settle
        obj.ik = SimpleNamespace(compute_inverse_kinematics=lambda *a, **k: ('joints',ik_ok))
        obj.robot = SimpleNamespace(apply_action=obj.applied.append,get_joint_positions=lambda: np.zeros(9))
        obj.record = lambda event, **fields: obj.events.append((event,fields))
        return obj
    def test_endpoint_can_converge_without_loosening_guard(self):
        obj=self.controller([.015,.004,.0004])
        obj.move_tcp([0,0,0],seconds=.1)
        self.assertEqual(obj.events[-1][1]['endpoint_corrections'],2)
        self.assertLess(obj.events[-1][1]['tracking_error_m'],.001)
    def test_stuck_controller_still_fails_after_bounded_attempts(self):
        obj=self.controller([.015,.015,.015,.015])
        with self.assertRaisesRegex(RuntimeError,'blocked motion'):obj.move_tcp([0,0,0],seconds=.1)
        self.assertEqual(obj.events[-1][1]['endpoint_corrections'],3)
    def test_already_settled_needs_no_correction(self):
        obj=self.controller([.0004])
        obj.move_tcp([0,0,0],seconds=.1)
        self.assertEqual(obj.events[-1][1]['endpoint_corrections'],0)
