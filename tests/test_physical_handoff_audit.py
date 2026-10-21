import json
import unittest
from pathlib import Path
from labenv.physical_handoff_audit import audit_handoffs

class HandoffAuditTests(unittest.TestCase):
    def setUp(self):
        network=json.loads((Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network-archive.json').read_text())
        self.report=dict(status='passed',station_network=network,station_handoffs=[
            dict(station='preparation',event='contact_grasp',physics_step=10),
            dict(station='measurement',event='docked_with_specimen',physics_step=20),
            dict(station='measurement',event='verified_deposit',physics_step=30,destination_error_m=.003,support_force_N=.078),
            dict(station='measurement',event='contact_grasp',physics_step=50,measured_lift_m=.1,bilateral_contact_N=[.1,.1]),
            dict(station='archive',event='docked_with_specimen',physics_step=60),
            dict(station='archive',event='verified_deposit',physics_step=70,destination_error_m=.003,support_force_N=.078)],
            pickup_transfer=dict(measured_lift_m=.1,bilateral_grasp_forces_N=[.1,.1]),final_sample_station='archive',peak_obstacle_contact_N=0.,
            scientific_process=dict(scientifically_valid=True,relative_mass_error=.001,relative_energy_error=1e-8,events=[dict(command=dict(action='weigh'),feedback=dict(measurement=dict(robot_clear=True,settled=True,physics_step=40,mass_kg=.008,provenance='simulated_sensor',sensor='target_pad_normal_contact')))]))
    def test_valid_sequence(self):
        self.assertEqual(audit_handoffs(self.report)['status'],'passed')
    def test_rejects_missing_physical_support_despite_pass_status(self):
        self.report['station_handoffs'][-1]['support_force_N']=0
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')
    def test_rejects_measurement_after_sample_removed(self):
        self.report['scientific_process']['events'][0]['feedback']['measurement']['physics_step']=55
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')
    def test_rejects_nan_grasp_evidence(self):
        self.report['station_handoffs'][3]['bilateral_contact_N'][0]=float('nan')
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')
    def test_rejects_wrong_station_and_missing_events(self):
        self.report['station_handoffs'][-1]['station']='preparation'
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')
        self.report['station_handoffs']=[]
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')

    def test_rejects_claimed_scientific_success_with_bad_error(self):
        self.report['scientific_process']['relative_mass_error']=.5
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')

    def test_physics_success_cannot_mask_failed_scheduler(self):
        self.report['facility_scheduler']=dict(success=False,backend_error=None,evidence_mode='live_isaac_physical_dispatch')
        self.assertEqual(audit_handoffs(self.report)['status'],'failed')
