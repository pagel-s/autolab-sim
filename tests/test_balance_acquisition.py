import unittest
from labenv.balance_acquisition import BalanceAcquisition


class BalanceAcquisitionTests(unittest.TestCase):
    def test_stationary_pose_with_solver_residual_can_acquire_biased_reading(self):
        a=BalanceAcquisition()
        for _ in range(16):mass,q=a.observe([1.,2.,.6],.02943,0.,.0014)
        self.assertAlmostEqual(mass,.003)
        self.assertEqual(q['solver_linear_speed_m_s'],.0014)
        self.assertEqual(q['observed_linear_speed_m_s'],0.)

    def test_motion_grasp_and_unstable_force_refuse_acquisition(self):
        for mode in ('moving','held','unstable_force'):
            a=BalanceAcquisition()
            for i in range(60):
                mass,q=a.observe([i*.0001 if mode=='moving' else 0.,0.,0.],
                                 .08 if mode!='unstable_force' or i%2 else .04,
                                 .01 if mode=='held' else 0.,0.)
                self.assertIsNone(mass,mode)

    def test_loss_of_stability_requires_new_contiguous_window(self):
        a=BalanceAcquisition()
        for _ in range(20):mass,_=a.observe([0.,0.,0.],.07848,0.,0.)
        self.assertAlmostEqual(mass,.008)
        mass,_=a.observe([0.,0.,0.],.07848,.1,0.);self.assertIsNone(mass)
        for _ in range(14):
            mass,_=a.observe([0.,0.,0.],.07848,0.,0.);self.assertIsNone(mass)
        mass,_=a.observe([0.,0.,0.],.07848,0.,0.);self.assertAlmostEqual(mass,.008)
