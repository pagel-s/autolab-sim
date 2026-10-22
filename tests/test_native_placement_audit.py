"""Consequential mutations of the actual contact-checked placement fixture."""
from copy import deepcopy
import json
from pathlib import Path
import unittest
from labenv.native_placement_audit import audit_placement

ROOT=Path(__file__).resolve().parents[1]


class PlacementAuditTests(unittest.TestCase):
    def setUp(self):
        self.folder=ROOT/'reports/native-placement-fixture-001/session/physical'
        self.physical=json.loads((self.folder/'qualification.json').read_text())
        self.episode=next(e for e in self.physical['completed_episodes'] if e['id']==2)
    def failed(self,episode):
        return [c['name'] for c in audit_placement(self.physical,episode,self.folder) if not c['passed']]
    def test_actual_regrasp_is_supported_by_contact_lift_and_target_pose(self):
        self.assertEqual(self.failed(self.episode),[])
        changed=deepcopy(self.episode)
        next(e for e in changed['events'] if e.get('outcome')=='bilateral_grasp')['finger_forces_N']=[0.,0.]
        self.assertTrue(any('actual_contact' in s for s in self.failed(changed)))
    def test_asserted_recenter_without_a_correct_final_pose_is_rejected(self):
        changed=deepcopy(self.episode)
        next(e for e in changed['events'] if e.get('outcome')=='loading_recovery_completed')['sample_position_m'][0]+=.03
        self.assertTrue(any('actual_contact' in s for s in self.failed(changed)))
