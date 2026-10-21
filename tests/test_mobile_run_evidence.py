import unittest
from types import SimpleNamespace
from labenv.mobile_run_evidence import preserve_motion_evidence


class FailedRunEvidenceTests(unittest.TestCase):
    def test_science_failure_keeps_physical_facts_without_changing_score(self):
        report = {'status': 'failed', 'scientific_process': {'scientifically_valid': False}}
        pickup = {'measured_lift_m': .1, 'bilateral_grasp_forces_N': [.1, .2]}
        preserve_motion_evidence(report, dict(backend=SimpleNamespace(physics_steps=123),
            peak=.0, pickup_result=pickup, physical_backend=SimpleNamespace(sample_station='archive')))
        self.assertEqual(report['status'], 'failed')
        self.assertFalse(report['scientific_process']['scientifically_valid'])
        self.assertEqual(report['physics_steps'], 123)
        self.assertEqual(report['peak_obstacle_contact_N'], .0)
        self.assertEqual(report['final_sample_station'], 'archive')
        pickup['bilateral_grasp_forces_N'][0] = 100
        self.assertEqual(report['pickup_transfer']['bilateral_grasp_forces_N'], [.1, .2])

    def test_early_failure_does_not_manufacture_safe_or_completed_evidence(self):
        report = {'status': 'failed'}
        preserve_motion_evidence(report, {'peak': float('nan')})
        self.assertEqual(report, {'status': 'failed'})
        preserve_motion_evidence(report, {'physical_backend': SimpleNamespace(sample_station=None)})
        self.assertIsNone(report['final_sample_station'])
        self.assertNotIn('peak_obstacle_contact_N', report)
