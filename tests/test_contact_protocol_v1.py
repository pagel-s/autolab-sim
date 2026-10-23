import unittest

from labenv.contact_protocol_v1 import PROTOCOL_IDS,position_at,protocol_spec,validate_protocol


class ContactProtocolTests(unittest.TestCase):
    def test_declared_windows_and_full_work_scope(self):
        self.assertEqual([protocol_spec(p)['total_s'] for p in PROTOCOL_IDS],[2.,3.,5.,2.])
        self.assertEqual(protocol_spec('original-linear')['hold_sample_window_s'],[.85,1.05])
        self.assertEqual(protocol_spec('seated-smooth')['hold_sample_window_s'],[1.15,1.35])
        bad=protocol_spec('seated-smooth');bad['dwell_s']=0.
        with self.assertRaises(ValueError):validate_protocol(bad)
        with self.assertRaises(ValueError):protocol_spec('retuned-unregistered')

    def test_original_exact_trajectory_and_returns(self):
        spec=protocol_spec('original-linear');initial=.05;seat=.047;final=.043
        for k in range(2001):
            t=k/1000
            old=initial
            if .2<t<.7:old=initial+(final-initial)*(t-.2)/.5
            elif .7<=t<1.1:old=final
            elif 1.1<=t<1.6:old=final+(initial-final)*(t-1.1)/.5
            self.assertAlmostEqual(position_at(t,initial,seat,final,spec),old,places=14)

    def test_smooth_contact_stops_and_target_without_node_prescription(self):
        spec=protocol_spec('seated-smooth');initial=.05;seat=.047;final=.043
        for t,z in [(0.,initial),(.2,initial),(.4,seat),(.45,seat),(.5,seat),(1.,final),(1.4,final),(1.8,initial),(2.,initial)]:
            self.assertAlmostEqual(position_at(t,initial,seat,final,spec),z,places=13)
        for boundary in (.2,.4,.5,1.,1.4,1.8):
            h=1e-5
            velocity=(position_at(boundary+h,initial,seat,final,spec)-position_at(boundary-h,initial,seat,final,spec))/(2*h)
            self.assertLess(abs(velocity),1e-8)
        with self.assertRaises(ValueError):position_at(0.,initial,final,seat,spec)
        with self.assertRaises(ValueError):position_at(float('nan'),initial,seat,final,spec)


if __name__=='__main__':unittest.main()
