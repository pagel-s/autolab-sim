import json
import unittest
from pathlib import Path
from labenv.facility import Facility
from labenv.physical_scheduler import scheduler_config,PhysicalSchedulerBackend,PhysicalProviders
from scripts.run_facility import run_reference

class PhysicalSchedulerTests(unittest.TestCase):
    def setUp(self):
        self.network=json.loads((Path(__file__).resolve().parents[1]/'configs/facilities/materials.physical-network-archive.json').read_text())
        self.calls=[]
        def record(name):return lambda *a:self.calls.append((name,a))
        self.backend=PhysicalSchedulerBackend(self.network,pick=record('pick'),place=record('place'),secure=record('secure'),retained=record('retained'),transport=record('transport'),docking=lambda s,refine:dict(accepted=True,position_error_m=0.,yaw_error_deg=0.))
        class Science:
            events=[]
            def execute(_,a):
                self.calls.append((a['action'],self.backend.sample_station))
                return dict(outcome='accepted',measurement=dict(mass_kg=.008))
        self.env=Facility(scheduler_config(self.network),backend=self.backend,providers=PhysicalProviders(self.backend,Science(),'measurement'))
    def test_live_dispatch_order_and_capture_before_archive(self):
        run_reference(self.env)
        self.assertTrue(self.env.success)
        self.assertEqual(self.backend.sample_station,'archive')
        self.assertEqual([x[0] for x in self.calls].count('transport'),2)
        self.assertEqual(self.calls.count(('weigh','measurement')),1)
        self.assertTrue(all('result' in job for job in self.env.jobs.values()))
        self.assertIn(('elastic_test','measurement'),self.calls)
        self.assertLess([x[0] for x in self.calls].index('elastic_test'),len(self.calls)-1)
        self.assertEqual(self.env.c['robot']['transport_storage'],'secured_grasp')
    def test_failed_pick_preserves_logical_custody(self):
        def fail(s):raise RuntimeError('contact failed')
        self.backend.pick=fail
        with self.assertRaises(RuntimeError):run_reference(self.env)
        self.assertEqual(self.env.samples['specimen']['station'],'preparation')
        self.assertFalse(self.env.success)
    def test_failed_sensor_does_not_complete_job(self):
        def fail(*a):raise RuntimeError('unsettled sample')
        self.env.providers.result=fail
        with self.assertRaises(RuntimeError):run_reference(self.env)
        self.assertNotIn('weigh',self.env.samples['specimen']['completed'])
        self.assertEqual(self.backend.sample_station,'measurement')
    def test_provider_rejects_unloaded_instrument(self):
        with self.assertRaisesRegex(RuntimeError,'loaded'):self.env.providers.result('physical_contact_mass',dict(id='specimen'),'job-0')
    def test_refine_dispatches_a_distinct_physical_request(self):
        requests=[]
        def docking(station,refine):
            requests.append((station,refine))
            return dict(accepted=refine,position_error_m=.002 if refine else .006,yaw_error_deg=0.)
        self.backend.docking=docking
        self.env.step(dict(action='navigate',station='preparation'))
        self.assertFalse(self.env.step(dict(action='dock',station='preparation',refine=False))[1]['accepted'])
        self.assertTrue(self.env.step(dict(action='dock',station='preparation',refine=True))[1]['accepted'])
        self.assertEqual(requests,[('preparation',False),('preparation',True)])

    def test_physical_configuration_cannot_silently_use_replay_provider(self):
        with self.assertRaisesRegex(ValueError,'completion-time'):
            Facility(scheduler_config(self.network))

class DiagnosticSchedulerTests(unittest.TestCase):
    setUp = PhysicalSchedulerTests.setUp
    def test_diagnostic_invalidates_jobs_and_reacquires_before_archive(self):
        calls=[]
        class DiagnosticScience:
            events=[]
            supported=True
            def execute(self,a):
                calls.append(a['action'])
                if a['action']=='inspect_support':return dict(outcome='accepted',inspection=dict(support_contact_N=.03 if self.supported else 0.))
                if a['action']=='withdraw_support':self.supported=False;return dict(outcome='accepted')
                return dict(outcome='accepted',measurement=dict(mass_kg=.004 if self.supported else .008))
        self.env.providers.science=DiagnosticScience()
        run_reference(self.env,diagnostics=True)
        self.assertTrue(self.env.success)
        self.assertEqual(calls.count('weigh'),2)
        self.assertEqual(calls.count('elastic_test'),2)
        self.assertEqual(calls.count('withdraw_support'),1)
        self.assertEqual(sum(j.get('superseded',False) for j in self.env.jobs.values()),2)
        self.assertFalse(self.env.samples['specimen']['state']['support_contact_detected'])
    def test_repair_before_inspection_rejected_without_physical_action(self):
        self.env.step(dict(action='navigate',station='preparation'))
        self.env.step(dict(action='dock',station='preparation',refine=False))
        feedback=self.env.step(dict(action='repair_measurement',sample='specimen'))[1]
        self.assertFalse(feedback['accepted'])
        self.assertIsNone(self.env.terminal_error)
