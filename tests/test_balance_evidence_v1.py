"""Evidence retention must not alter the balance's original decision rule."""
import unittest
from labenv.balance_acquisition import BalanceAcquisition
from labenv.balance_evidence_v1 import TracedBalanceAcquisition


class BalanceEvidenceTests(unittest.TestCase):
    def test_motion_contact_and_force_variation_keep_identical_acceptance(self):
        original, traced = BalanceAcquisition(), TracedBalanceAcquisition()
        accepted=[]
        for i in range(65):
            position=[0.,0.,.001 if i == 4 else 0.]
            force=.03924 if i < 40 else .07848
            finger=.02 if i == 23 else 0.
            inputs=(position,force,finger,.3,i >= 5)
            expected=original.observe(*inputs)
            actual=traced.observe(*inputs,step=8*i)
            self.assertEqual(actual,expected)
            accepted.append(actual[0])
            position[2]=99.
            self.assertNotEqual(traced.inputs[-1]['position_m'],position)
        self.assertEqual(len(traced.inputs),65)
        self.assertEqual(traced.forces,original.forces)
        self.assertIn(.004,accepted)
        self.assertAlmostEqual(accepted[-1],.008)

    def test_noncontiguous_steps_are_not_labeled_contiguous_evidence(self):
        observer=TracedBalanceAcquisition()
        observer.observe([0.,0.,0.],.04,0.,0.,step=0)
        for step in (0,7,16,True):
            with self.subTest(step=step),self.assertRaises(ValueError):
                observer.observe([0.,0.,0.],.04,0.,0.,step=step)
        self.assertEqual(len(observer.inputs),1)


if __name__=='__main__':unittest.main()
