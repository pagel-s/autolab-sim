from copy import deepcopy
import unittest
from scripts.qualify_parallel_facilities import summarize_worlds
class ParallelAcceptanceTests(unittest.TestCase):
    def setUp(self):
        a=dict(physical_status='passed',audit=dict(status='passed'),scheduler_success=True,started_offset_s=0.,finished_offset_s=100.,physics_steps=24000)
        self.worlds=[a,deepcopy(a)];self.worlds[1]['started_offset_s']=1.
    def test_two_overlapping_valid_labs(self):
        result=summarize_worlds(self.worlds,100.)
        self.assertEqual(result['status'],'passed');self.assertEqual(result['process_overlap_s'],99.)
        self.assertEqual(result['aggregate_environment_steps_per_second'],480.)
    def test_sequential_labs_do_not_pass_parallel_gate(self):
        self.worlds[1]['started_offset_s']=101.;self.worlds[1]['finished_offset_s']=200.
        self.assertEqual(summarize_worlds(self.worlds,200.)['status'],'failed')
    def test_scheduler_success_cannot_mask_physical_failure(self):
        self.worlds[0]['physical_status']='failed'
        result=summarize_worlds(self.worlds,100.)
        self.assertEqual(result['status'],'failed');self.assertEqual(result['complete_workflows_per_hour'],36.)
    def test_missing_audit_success_fails(self):
        self.worlds[1]['audit']['status']='failed'
        self.assertEqual(summarize_worlds(self.worlds,100.)['status'],'failed')
