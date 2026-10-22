"""Device contract checks; runtime integration is qualified separately."""
import unittest
from labenv.native_support import plan_withdrawal,withdrawal_pose,parked
from labenv.native_support_audit import audit_support,invalidates_measurements
from copy import deepcopy


class SupportActuatorTests(unittest.TestCase):
    def test_repetition_at_park_cannot_lower_support_again(self):
        initial=[4.1,2.9,.93,0.,0.,0.,1.]
        first=plan_withdrawal(initial,initial)
        endpoint=withdrawal_pose(first,720)
        self.assertAlmostEqual(endpoint[2],.90)
        second=plan_withdrawal(initial,endpoint)
        self.assertEqual(second['status'],'no_effect')
        self.assertFalse(second['invalidates_measurements'])
        self.assertEqual(withdrawal_pose(second,720),endpoint)
        self.assertTrue(parked(first,endpoint))

    def test_interrupted_stroke_resumes_to_same_absolute_endpoint(self):
        initial=[4.1,2.9,.93,0.,0.,0.,1.]
        first=plan_withdrawal(initial,initial);half=withdrawal_pose(first,120)
        resumed=plan_withdrawal(initial,half)
        self.assertEqual(resumed['status'],'motion_required')
        self.assertTrue(resumed['invalidates_measurements'])
        self.assertEqual(withdrawal_pose(resumed,240),withdrawal_pose(first,240))

    def test_world_and_episode_calibration_are_independent(self):
        a=[4.1,2.9,.93,0.,0.,0.,1.];b=[24.1,2.9,.928,0.,0.,0.,1.]
        end_a=withdrawal_pose(plan_withdrawal(a,a),240)
        end_b=withdrawal_pose(plan_withdrawal(b,b),240)
        self.assertNotEqual(end_a[:3],end_b[:3])
        self.assertEqual(plan_withdrawal(a,a)['status'],'motion_required')
        with self.assertRaisesRegex(ValueError,'axis'):plan_withdrawal(a,end_b)

    def test_out_of_stroke_pose_and_nonfinite_inputs_are_refused(self):
        initial=[4.1,2.9,.93,0.,0.,0.,1.]
        for observed in ([4.1,2.9,.88,0.,0.,0.,1.], [4.1,2.9,.94,0.,0.,0.,1.], [4.1,2.9,float('nan'),0.,0.,0.,1.]):
            with self.assertRaises(ValueError):plan_withdrawal(initial,observed)
        with self.assertRaises(ValueError):withdrawal_pose(plan_withdrawal(initial,initial),-1)

    def journal(self):
        initial=[4.1,2.9,.93,0.,0.,0.,1.];plan=plan_withdrawal(initial,initial)
        end=withdrawal_pose(plan,720);repeat=plan_withdrawal(initial,end)
        return [dict(outcome='support_actuator_calibrated',step=0,contract=plan['contract'],episode_initial_pose_m_xyzw=initial),
                dict(action='withdraw',step=8),dict(outcome='support_withdrawal_started',step=8,revision=1,**plan),
                dict(outcome='support_withdrawal_completed',step=728,revision=1,observed_pose_m_xyzw=end,external_support_force_N=0.),
                dict(outcome='mass',step=800,revision=1,mass_kg=.008),
                dict(action='withdraw',step=808),dict(outcome='support_withdrawal_no_effect',step=808,revision=1,**repeat)]

    def test_independent_audit_accepts_effect_then_observed_no_effect(self):
        events=self.journal();self.assertTrue(audit_support(events)['passed'])
        self.assertFalse(invalidates_measurements(events,events[5]))
        self.assertTrue(invalidates_measurements(events,events[2]))

    def test_false_no_effect_wrong_endpoint_and_missing_motion_are_rejected(self):
        original=self.journal()
        for index,key,value in [(6,'start_pose_m_xyzw',[4.1,2.9,.93,0.,0.,0.,1.]),
                                (6,'revision',2),(3,'observed_pose_m_xyzw',[4.1,2.9,.88,0.,0.,0.,1.]),
                                (3,'step',720),(4,'revision',0)]:
            events=deepcopy(original);events[index][key]=value
            self.assertFalse(audit_support(events)['passed'])
        events=deepcopy(original);del events[2]
        self.assertFalse(audit_support(events)['passed'])

    def test_legacy_journals_keep_their_own_relative_motion_contract(self):
        events=[dict(action='withdraw',step=0)]
        self.assertTrue(invalidates_measurements(events,events[0]))
        self.assertEqual(audit_support(events)['contract'],'legacy_relative')
        events=self.journal();events[0]['contract']='invented-contract'
        self.assertFalse(audit_support(events)['passed'])


if __name__=='__main__':unittest.main()
